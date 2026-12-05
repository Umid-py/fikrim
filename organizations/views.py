from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.http import HttpResponse
from django.db.models import Case, Count, IntegerField, Value, When
from django.contrib import messages
from django.core.paginator import Paginator
from urllib.parse import urlencode
from django.views.decorators.http import require_POST
from .models import Organization, Feedback, FeedbackImage, Recommendation
from . import ai_advice, periods
from .forms import OrganizationForm, FeedbackForm, UzRegisterForm
from .utils import classify_feedback_async
from .images import sanitize_image, validate_images, MAX_IMAGES, MAX_TOTAL_MB
from django.urls import reverse
from django.utils import timezone
from io import BytesIO
import math
import qrcode

def home(request):
    """Bosh sahifa: mehmonga landing, tizimga kirganga kabinet."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    # Landingdagi "fikrlar devori" namunasi uchun bo'sh qatorlar;
    # sonlar va bloklar sahifada JS orqali (namuna ma'lumot) to'ldiriladi.
    demo_categories = [
        {'key': key, 'label': label, 'count': 0, 'percent': 0, 'blocks': ()}
        for key, label in Feedback.CATEGORY_CHOICES
    ]
    return render(request, 'organizations/landing.html', {
        'demo_categories': demo_categories,
    })


def privacy(request):
    return render(request, 'pages/maxfiylik.html')


def register(request):
    if request.method == 'POST':
        form = UzRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = UzRegisterForm()
    return render(request, 'registration/register.html', {'form': form})

@login_required
def dashboard(request):
    organizations = list(request.user.organizations.all().order_by('-created_at'))
    # Har bir tashkilot kartasidagi toifa chizig'i uchun bitta so'rov
    sanoq = {}
    for qator in (
        Feedback.objects.filter(organization__user=request.user)
        .values('organization_id', 'category')
        .annotate(n=Count('id'))
    ):
        sanoq.setdefault(qator['organization_id'], {})[qator['category']] = qator['n']
    for org in organizations:
        toifalar = sanoq.get(org.id, {})
        org.total = sum(toifalar.values())
        org.segments = [
            {'key': key, 'label': label, 'count': toifalar.get(key, 0),
             'percent': toifalar.get(key, 0) * 100 / org.total if org.total else 0}
            for key, label in org.category_choices()
            if toifalar.get(key, 0)
        ]
    return render(request, 'organizations/dashboard.html', {'organizations': organizations})

@login_required
def add_organization(request):
    if request.method == 'POST':
        form = OrganizationForm(request.POST)
        if form.is_valid():
            org = form.save(commit=False)
            org.user = request.user
            # build site_url if needed dynamically, though settings is used in save()
            # To ensure it uses the correct host dynamically we can pass it, 
            # but model save() does not have request. So we can update it before saving
            # Actually, doing it in the model is fine for local.
            # But let's build absolute URI and save it as a custom attribute just in case.
            org.save()
            return redirect('org_detail', org_id=org.id)
    else:
        form = OrganizationForm()
    return render(request, 'organizations/add_organization.html', {'form': form})

def _period_feedbacks(org, davr):
    """Tanlangan davrdagi fikrlar va davr chegaralari."""
    start, prev_start, prev_end = periods.window(davr)
    qs = org.feedbacks.all()
    if start:
        qs = qs.filter(created_at__gte=start)
    return qs, start, prev_start, prev_end


def _url(base, **params):
    """Bo'sh qiymatlarni tashlab, query string yig'adi."""
    toza = {k: v for k, v in params.items() if v not in (None, '', 1, '1') or k == 'davr'}
    return f"{base}?{urlencode(toza)}" if toza else base


def chart_columns(davr, rows, order, unit, first=None):
    """Ustunli grafik uchun ma'lumot: har ustun toifa bo'laklaridan yig'iladi.

    rows — (vaqt, toifa) juftliklari; order — bo'laklarning pastdan yuqoriga
    tartibi; unit — maslahat matnidagi birlik ("ta fikr", "ta hisob").
    """
    cols, peak = periods.trend(davr, rows, first=first)
    for col in cols:
        col['segments'] = [
            {'key': k, 'count': col['cats'][k],
             'height': round(col['cats'][k] * 100 / peak, 2)}
            for k in order if col['cats'].get(k)
        ]
        col['title'] = f"{col['label']}: {col['total']} {unit}"
    # Ustun ko'p bo'lsa har bir yorliq sig'maydi: taxminan 8 ta yorliq.
    # Oxirgi (eng yangi) ustundan boshlab sanaladi: yorliqlar teng oraliqda.
    label_step = max(1, math.ceil(len(cols) / 8))
    for i, col in enumerate(cols):
        col['show_label'] = (len(cols) - 1 - i) % label_step == 0
    return cols, peak


SORTS = [
    ('yangi', "Avval yangilari"),
    ('eski', "Avval eskilari"),
    ('rasmli', "Avval rasmlilari"),
    ('toifa', "Toifa bo'yicha"),
]
PAGE_SIZE = 20


@login_required
def organization_detail(request, org_id):
    org = get_object_or_404(Organization, id=org_id, user=request.user)
    base_url = reverse('org_detail', args=[org.id])
    category_choices = org.category_choices()
    labels = dict(category_choices)

    # ---- So'rov parametrlari -------------------------------------------
    davr = periods.normalize(request.GET.get('davr'))
    selected_category = request.GET.get('category', '')
    if selected_category not in labels:
        selected_category = ''
    tartib = request.GET.get('tartib', 'yangi')
    if tartib not in dict(SORTS):
        tartib = 'yangi'
    qidiruv = request.GET.get('q', '').strip()[:100]

    period_qs, start, prev_start, prev_end = _period_feedbacks(org, davr)
    bugun = timezone.localtime()
    if davr == 'kun':
        range_label = f"Bugun, {bugun:%d.%m.%Y}"
    elif start:
        range_label = f"{timezone.localtime(start):%d.%m.%Y} – {bugun:%d.%m.%Y}"
    else:
        range_label = "Barcha fikrlar"

    # ---- Davr statistikasi ---------------------------------------------
    stats_dict = {
        row['category']: row['count']
        for row in period_qs.values('category').annotate(count=Count('id'))
    }
    total_count = sum(stats_dict.values())
    prev_count = None
    delta = None
    if prev_start is not None:
        prev_count = org.feedbacks.filter(
            created_at__gte=prev_start, created_at__lt=prev_end
        ).count()
        if prev_count:
            delta = round((total_count - prev_count) * 100 / prev_count)
    pending_count = period_qs.filter(classified_at__isnull=True).count()
    with_images = period_qs.filter(images__isnull=False).distinct().count()
    top = None
    if total_count:
        top_key = max(stats_dict, key=stats_dict.get)
        top = {
            'key': top_key,
            'label': labels.get(top_key, top_key),
            'percent': round(stats_dict[top_key] * 100 / total_count),
        }

    # "Fikrlar devori": har bir fikr bitta blok. Fikr ko'p bo'lsa qator
    # sahifadan chiqib ketmasligi uchun bitta blok bir nechta fikrni
    # bildiradi (eng uzun qator ko'pi bilan WALL_MAX blok).
    WALL_MAX = 60
    eng_kop = max(stats_dict.values(), default=0)
    blok_qiymati = max(1, math.ceil(eng_kop / WALL_MAX))
    categories = []
    for key, label in category_choices:
        count = stats_dict.get(key, 0)
        categories.append({
            'key': key,
            'label': label,
            'count': count,
            'percent': round(count * 100 / total_count) if total_count else 0,
            'blocks': range(math.ceil(count / blok_qiymati)),
            'url': _url(base_url, davr=davr, category=key, tartib=tartib, q=qidiruv) + '#fikrlar',
        })

    # ---- Dinamika grafigi ----------------------------------------------
    first = org.feedbacks.order_by('created_at').values_list('created_at', flat=True).first()
    rows = list(period_qs.values_list('created_at', 'category'))
    order = [k for k, _ in category_choices]
    cols, peak = chart_columns(davr, rows, order, unit="ta fikr", first=first)

    # ---- Fikrlar ro'yxati: filtr, qidiruv, saralash, sahifalash --------
    feedbacks = period_qs.prefetch_related('images')
    if selected_category:
        feedbacks = feedbacks.filter(category=selected_category)
    if qidiruv:
        feedbacks = feedbacks.filter(text__icontains=qidiruv)
    if tartib == 'eski':
        feedbacks = feedbacks.order_by('created_at')
    elif tartib == 'rasmli':
        feedbacks = feedbacks.annotate(image_count=Count('images')).order_by('-image_count', '-created_at')
    elif tartib == 'toifa':
        feedbacks = feedbacks.annotate(cat_order=Case(
            *[When(category=k, then=Value(i)) for i, k in enumerate(order)],
            default=Value(len(order)), output_field=IntegerField(),
        )).order_by('cat_order', '-created_at')
    else:
        feedbacks = feedbacks.order_by('-created_at')
    page_obj = Paginator(feedbacks, PAGE_SIZE).get_page(request.GET.get('page'))
    filtered_count = page_obj.paginator.count

    def page_url(n):
        return _url(base_url, davr=davr, category=selected_category, tartib=tartib, q=qidiruv, page=n) + '#fikrlar'

    pagination = None
    if page_obj.paginator.num_pages > 1:
        pagination = {
            'prev': page_url(page_obj.previous_page_number()) if page_obj.has_previous() else None,
            'next': page_url(page_obj.next_page_number()) if page_obj.has_next() else None,
            'current': page_obj.number,
            'total': page_obj.paginator.num_pages,
        }

    period_tabs = [
        {'key': k, 'label': v['label'], 'active': k == davr,
         'url': _url(base_url, davr=k, tartib=tartib)}
        for k, v in periods.PERIODS.items()
    ]

    # ---- AI tavsiyasi ----------------------------------------------------
    advice = _advice_context(org, davr, period_qs, total_count)

    feedback_link = request.build_absolute_uri(reverse('submit_feedback', args=[org.id]))

    return render(request, 'organizations/org_detail.html', {
        'org': org,
        'feedbacks': page_obj.object_list,
        'page_obj': page_obj,
        'pagination': pagination,
        'filtered_count': filtered_count,
        'feedback_link': feedback_link,
        'categories': categories,
        'selected_category': selected_category,
        'selected_category_label': labels.get(selected_category, ''),
        'all_url': _url(base_url, davr=davr, tartib=tartib, q=qidiruv) + '#fikrlar',
        'total_count': total_count,
        'block_value': blok_qiymati,
        'davr': davr,
        'range_label': range_label,
        'period': periods.PERIODS[davr],
        'period_tabs': period_tabs,
        'prev_count': prev_count,
        'delta': delta,
        'pending_count': pending_count,
        'with_images': with_images,
        'top': top,
        'trend': cols,
        'trend_peak': peak,
        'sorts': SORTS,
        'tartib': tartib,
        'q': qidiruv,
        'advice': advice,
    })


def _advice_context(org, davr, period_qs, total_count, error=None, reused=False):
    """AI tavsiyasi bloki uchun kontekst (sahifa va AJAX javobi uchun umumiy)."""
    rec = org.recommendations.filter(period=davr).first()
    last_id = period_qs.order_by('-id').values_list('id', flat=True).first()
    new_since = 0
    stale = False
    if rec:
        stale = rec.feedback_count != total_count or rec.last_feedback_id != last_id
        new_since = max(0, total_count - rec.feedback_count)
    labels = dict(org.category_choices())
    issues = []
    if rec:
        for it in rec.content.get('issues', []):
            issues.append({**it, 'category_label': labels.get(it.get('category'), '')})
    return {
        'rec': rec,
        'issues': issues,
        'stale': stale,
        'new_since': new_since,
        'can_generate': total_count >= ai_advice.MIN_FEEDBACKS,
        'min_feedbacks': ai_advice.MIN_FEEDBACKS,
        'total_count': total_count,
        'davr': davr,
        'period': periods.PERIODS[davr],
        'error': error,
        'reused': reused,
        'org': org,
    }


@login_required
@require_POST
def generate_recommendation(request, org_id):
    """Tanlangan davr uchun Gemini tavsiyasini yaratadi (yoki eskisini qaytaradi).

    Sahifa JS orqali chaqiradi va faqat tavsiya blokini qayta chizadi.
    JS bo'lmasa oddiy forma yuboriladi va sahifaga qaytariladi.
    """
    org = get_object_or_404(Organization, id=org_id, user=request.user)
    davr = periods.normalize(request.POST.get('davr'))
    period_qs, start, prev_start, prev_end = _period_feedbacks(org, davr)
    total = period_qs.count()
    last_id = period_qs.order_by('-id').values_list('id', flat=True).first()
    existing = org.recommendations.filter(period=davr).first()

    error = None
    reused = False
    if total < ai_advice.MIN_FEEDBACKS:
        error = f"Tavsiya uchun bu davrda kamida {ai_advice.MIN_FEEDBACKS} ta fikr kerak."
    elif existing and existing.feedback_count == total and existing.last_feedback_id == last_id:
        # Yangi fikr yo'q: Gemini'ga qayta so'rov yuborib kvota sarflamaymiz
        reused = True
    else:
        counts = {
            row['category']: row['count']
            for row in period_qs.values('category').annotate(count=Count('id'))
        }
        prev_count = None
        if prev_start is not None:
            prev_count = org.feedbacks.filter(
                created_at__gte=prev_start, created_at__lt=prev_end
            ).count()
        recent = list(
            period_qs.annotate(image_count=Count('images'))
            .order_by('-created_at')[:ai_advice.MAX_FEEDBACKS]
        )
        prompt = ai_advice.build_prompt(
            org, periods.PERIODS[davr]['short'], recent, total, counts, prev_count
        )
        try:
            content = ai_advice.request_advice(prompt)
        except ai_advice.AdviceError as exc:
            error = str(exc)
        else:
            Recommendation.objects.create(
                organization=org, period=davr, content=content,
                feedback_count=total, last_feedback_id=last_id,
            )
            # Har davr uchun oxirgi 5 ta tavsiya yetarli
            eski = org.recommendations.filter(period=davr).values_list('id', flat=True)[5:]
            Recommendation.objects.filter(id__in=list(eski)).delete()

    if request.headers.get('x-requested-with') == 'fetch':
        ctx = _advice_context(org, davr, period_qs, total, error=error, reused=reused)
        return render(request, 'partials/advice.html', {'advice': ctx})
    if error:
        messages.error(request, error)
    return redirect(_url(reverse('org_detail', args=[org.id]), davr=davr) + '#maslahat')


def organization_qr(request, org_id):
    """Tashkilotning QR kodini har safar so'rov kelganda PNG qilib generatsiya qiladi.

    Diskda saqlamaymiz: shunda QR ichidagi havola doim joriy domenga mos keladi
    va deploy paytida fayllar yo'qolib qolsa ham rasm buzilmaydi.
    """
    org = get_object_or_404(Organization, id=org_id)
    feedback_url = request.build_absolute_uri(reverse('submit_feedback', args=[org.id]))

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(feedback_url)
    qr.make(fit=True)

    buffer = BytesIO()
    qr.make_image(fill_color="black", back_color="white").save(buffer, format="PNG")

    response = HttpResponse(buffer.getvalue(), content_type='image/png')
    if 'download' in request.GET:
        filename = f"qr_{org.id}.png"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response

@login_required
def edit_organization(request, org_id):
    org = get_object_or_404(Organization, id=org_id, user=request.user)
    if request.method == 'POST':
        form = OrganizationForm(request.POST, instance=org)
        if form.is_valid():
            form.save()
            return redirect('org_detail', org_id=org.id)
    else:
        form = OrganizationForm(instance=org)
    return render(request, 'organizations/edit_organization.html', {'form': form, 'org': org})

@login_required
def delete_organization(request, org_id):
    org = get_object_or_404(Organization, id=org_id, user=request.user)
    if request.method == 'POST':
        if org.qr_code:
            # eski yozuvlarda qolgan QR fayli bo'lsa, u ham tozalansin
            org.qr_code.delete(save=False)
        org.delete()
        return redirect('dashboard')
    return render(request, 'organizations/delete_organization.html', {'org': org})

def submit_feedback(request, org_id):
    org = get_object_or_404(Organization, id=org_id)
    rasm_xatosi = None
    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        rasmlar = request.FILES.getlist('images')
        rasm_xatosi = validate_images(rasmlar)
        if form.is_valid() and rasm_xatosi is None:
            feedback = form.save(commit=False)
            feedback.organization = org
            feedback.save()
            # Har bir rasm saqlashdan oldin tozalanadi: EXIF ichidagi GPS
            # koordinatalari va telefon ma'lumotlari mijozning anonimligini
            # buzib qo'yishi mumkin.
            for rasm in rasmlar:
                FeedbackImage.objects.create(
                    feedback=feedback, image=sanitize_image(rasm)
                )
            # Toifalash fonda bajariladi: Gemini javobi ~17 soniya oladi va
            # mijoz uni kutib turmasligi kerak. Fikr darhol saqlanadi,
            # toifa esa bir necha soniyadan keyin yangilanadi.
            classify_feedback_async(feedback.pk)
            # Sessiyada faqat joriy brauzerning oxirgi fikrini saqlaymiz:
            # mijoz "Bekor qilish" va "Yana fikr bildirish" tugmalaridan
            # boshqa birovning fikrini o'chira olmasligi uchun.
            request.session['last_feedback_id'] = feedback.pk
            request.session['last_feedback_org_id'] = str(org.id)
            return redirect('feedback_success')
    else:
        form = FeedbackForm()
    return render(request, 'organizations/submit_feedback.html', {
        'form': form,
        'org': org,
        'rasm_xatosi': rasm_xatosi,
        'max_images': MAX_IMAGES,
        'max_total_mb': MAX_TOTAL_MB,
    })

def feedback_success(request):
    org_id = request.session.get('last_feedback_org_id')
    last_feedback_id = request.session.get('last_feedback_id')
    cancelled = request.GET.get('cancelled') == '1'
    can_cancel = bool(
        last_feedback_id and Feedback.objects.filter(pk=last_feedback_id).exists()
    )
    if not can_cancel and last_feedback_id:
        request.session.pop('last_feedback_id', None)
    return render(request, 'organizations/feedback_success.html', {
        'org_id': org_id,
        'can_cancel': can_cancel,
        'cancelled': cancelled,
    })


@require_POST
def cancel_feedback(request):
    """Joriy sessiyada hozirgina yuborilgan fikrni bekor qiladi (o'chiradi)."""
    feedback_id = request.session.pop('last_feedback_id', None)
    if feedback_id:
        feedback = (
            Feedback.objects.filter(pk=feedback_id)
            .prefetch_related('images')
            .first()
        )
        if feedback:
            for rasm in feedback.images.all():
                rasm.image.delete(save=False)
            feedback.delete()
    return redirect(f"{reverse('feedback_success')}?cancelled=1")
