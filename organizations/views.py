from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.http import HttpResponse
from django.db.models import Count
from django.views.decorators.http import require_POST
from .models import Organization, Feedback, FeedbackImage
from .forms import OrganizationForm, FeedbackForm, UzRegisterForm
from .utils import classify_feedback_async
from .images import sanitize_image, validate_images, MAX_IMAGES, MAX_TOTAL_MB
from django.urls import reverse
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

@login_required
def organization_detail(request, org_id):
    org = get_object_or_404(Organization, id=org_id, user=request.user)
    # prefetch_related bo'lmasa har bir fikr uchun rasmlar alohida so'rov
    # bilan olinadi (N+1). Bitta tashkilotda yuzlab fikr bo'lishi mumkin.
    feedbacks = org.feedbacks.all().prefetch_related('images').order_by('-created_at')

    # Toifa bo'yicha filtrlash (URL parametri: ?category=xodimlar)
    selected_category = request.GET.get('category', '')
    category_choices = org.category_choices()
    if selected_category and selected_category in dict(category_choices):
        feedbacks = feedbacks.filter(category=selected_category)

    # Har bir toifadagi fikrlar soni — statistika uchun
    category_stats = (
        org.feedbacks.values('category')
        .annotate(count=Count('id'))
        .order_by('category')
    )
    stats_dict = {item['category']: item['count'] for item in category_stats}
    total_count = sum(stats_dict.values())

    # Template uchun qulay formatda toifalar ro'yxati. 'asosiy' toifa nomi
    # tashkilot sohasiga moslangan (kafe — taom, o'quv markazi — dars).
    #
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
        })

    # Absolute URL for display
    feedback_link = request.build_absolute_uri(reverse('submit_feedback', args=[org.id]))

    return render(request, 'organizations/org_detail.html', {
        'org': org,
        'feedbacks': feedbacks,
        'feedback_link': feedback_link,
        'categories': categories,
        'selected_category': selected_category,
        'total_count': total_count,
        'block_value': blok_qiymati,
    })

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
