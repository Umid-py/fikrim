"""Founder paneli: butun platforma bo'yicha ko'rsatkichlar.

Kim ko'radi: FOUNDER_EMAILS sozlamasidagi emaillardan biri TASDIQLANGAN
holda biriktirilgan hisob (email kodi yoki Google orqali), yoki superuser.
Boshqalarga sahifa umuman mavjud emasdek 404 qaytariladi.

Tasdiqlash sharti muhim: aks holda istalgan odam founder emailini yozib
ro'yxatdan o'tishga urinishi mumkin edi. Tasdiqlanmagan email hech narsa
bermaydi.

Bu panelda fikr MATNLARI va rasmlar ko'rsatilmaydi. Maxfiylik sahifasida
"fikrni faqat tashkilot egasi ko'radi" deb va'da berilgan: founder faqat
sonlarni ko'radi (nechta hisob, tashkilot, fikr, qaysi sohada).
"""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Q
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone

from allauth.account.models import EmailAddress

from . import periods
from .models import Feedback, FeedbackImage, Organization, Recommendation
from .org_types import SECTORS, sector_for
from .views import _url, chart_columns


def is_founder(user):
    """Foydalanuvchi founder panelini ko'ra oladimi."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    # Bitta so'rov ichida bir necha marta chaqirilsa, bazaga qayta bormaymiz
    cached = getattr(user, '_fikrim_is_founder', None)
    if cached is not None:
        return cached
    emails = set(getattr(settings, 'FOUNDER_EMAILS', []))
    result = bool(emails) and any(
        e.lower() in emails
        for e in EmailAddress.objects.filter(user=user, verified=True).values_list('email', flat=True)
    )
    user._fikrim_is_founder = result
    return result


def _pct_change(now_value, prev_value):
    if prev_value is None or not prev_value:
        return None
    return round((now_value - prev_value) * 100 / prev_value)


@login_required
def dashboard(request):
    if not is_founder(request.user):
        raise Http404
    User = get_user_model()
    base_url = reverse('founder_dashboard')
    davr = periods.normalize(request.GET.get('davr'))
    start, prev_start, prev_end = periods.window(davr)
    now = timezone.localtime()

    def in_period(qs, field='created_at'):
        return qs.filter(**{f'{field}__gte': start}) if start else qs

    def in_prev(qs, field='created_at'):
        if prev_start is None:
            return None
        return qs.filter(**{f'{field}__gte': prev_start, f'{field}__lt': prev_end}).count()

    # ---- Hisoblar ---------------------------------------------------------
    users = User.objects.all()
    users_total = users.count()
    users_new = in_period(users, 'date_joined').count()
    users_prev = in_prev(users, 'date_joined')
    owners = users.filter(organizations__isnull=False).distinct().count()
    activation = round(owners * 100 / users_total) if users_total else 0

    # ---- Tashkilotlar -----------------------------------------------------
    orgs = Organization.objects.all()
    orgs_total = orgs.count()
    orgs_new = in_period(orgs).count()
    orgs_with_feedback = orgs.filter(feedbacks__isnull=False).distinct().count()
    period_fb_filter = Q(feedbacks__created_at__gte=start) if start else Q(feedbacks__isnull=False)
    active_orgs = orgs.filter(period_fb_filter).distinct().count()

    # ---- Fikrlar ----------------------------------------------------------
    feedbacks = Feedback.objects.all()
    fb_total = feedbacks.count()
    fb_period_qs = in_period(feedbacks)
    fb_period = fb_period_qs.count()
    fb_prev = in_prev(feedbacks)
    with_images = fb_period_qs.filter(images__isnull=False).distinct().count()
    images_total = FeedbackImage.objects.count()
    pending = feedbacks.filter(classified_at__isnull=True)
    pending_count = pending.count()
    oldest_pending = pending.order_by('created_at').values_list('created_at', flat=True).first()
    recs_period = in_period(Recommendation.objects.all()).count()
    recs_total = Recommendation.objects.count()

    # ---- Grafiklar ----------------------------------------------------------
    order = [k for k, _ in Feedback.CATEGORY_CHOICES]
    first_fb = feedbacks.order_by('created_at').values_list('created_at', flat=True).first()
    fb_cols, fb_peak = chart_columns(
        davr, list(fb_period_qs.values_list('created_at', 'category')), order,
        unit="ta fikr", first=first_fb,
    )
    first_user = users.order_by('date_joined').values_list('date_joined', flat=True).first()
    signup_rows = [(t, 'hisob') for t in in_period(users, 'date_joined').values_list('date_joined', flat=True)]
    signup_rows += [(t, 'tashkilot') for t in in_period(orgs).values_list('created_at', flat=True)]
    signup_cols, signup_peak = chart_columns(
        davr, signup_rows, ['hisob', 'tashkilot'], unit="ta yangi", first=first_user,
    )

    # ---- Sohalar ------------------------------------------------------------
    by_type = orgs.values('org_type').annotate(
        n=Count('id', distinct=True),
        fb=Count('feedbacks', filter=Q(feedbacks__created_at__gte=start) if start else Q(feedbacks__isnull=False)),
    )
    sectors = {}
    for row in by_type:
        key = sector_for(row['org_type'])
        item = sectors.setdefault(key, {'key': key, 'label': SECTORS[key]['label'], 'orgs': 0, 'feedbacks': 0})
        item['orgs'] += row['n']
        item['feedbacks'] += row['fb']
    sectors = sorted(sectors.values(), key=lambda x: (-x['orgs'], -x['feedbacks']))
    max_orgs = max((s['orgs'] for s in sectors), default=0)
    for s in sectors:
        s['bar'] = round(s['orgs'] * 100 / max_orgs) if max_orgs else 0

    # ---- Jadvallar ----------------------------------------------------------
    top_orgs = (
        orgs.select_related('user')
        .annotate(fb=Count('feedbacks', filter=period_fb_filter), last=Max('feedbacks__created_at'))
        .filter(fb__gt=0).order_by('-fb', '-last')[:10]
    )
    recent_users = list(
        users.annotate(org_n=Count('organizations', distinct=True),
                       fb_n=Count('organizations__feedbacks', distinct=True))
        .order_by('-date_joined')[:12]
    )
    founder_emails = set(getattr(settings, 'FOUNDER_EMAILS', []))
    for u in recent_users:
        u.founder_flag = u.is_superuser or (u.email or '').lower() in founder_emails

    storage_backend = settings.STORAGES.get('default', {}).get('BACKEND', '')
    health = [
        {'ok': bool(getattr(settings, 'GEMINI_API_KEY', '')), 'title': "Gemini kaliti",
         'note': "O'rnatilgan" if getattr(settings, 'GEMINI_API_KEY', '') else "GEMINI_API_KEY yo'q: toifalash va tavsiyalar ishlamaydi"},
        {'ok': 'S3' in storage_backend, 'title': "Rasm ombori (Cloudflare R2)",
         'note': "Ulangan" if 'S3' in storage_backend else "R2 sozlanmagan: rasmlar Vercel'da saqlanmaydi"},
        {'ok': pending_count == 0 or (oldest_pending and now - oldest_pending < timedelta(hours=1)),
         'title': "Toifalash navbati",
         'note': (f"{pending_count} ta fikr navbatda, eng eskisi {timezone.localtime(oldest_pending):%d.%m.%Y %H:%M}"
                  if pending_count else "Navbat bo'sh")},
    ]

    period_tabs = [
        {'key': k, 'label': v['label'], 'active': k == davr, 'url': _url(base_url, davr=k)}
        for k, v in periods.PERIODS.items()
    ]
    if davr == 'kun':
        range_label = f"Bugun, {now:%d.%m.%Y}"
    elif start:
        range_label = f"{timezone.localtime(start):%d.%m.%Y} – {now:%d.%m.%Y}"
    else:
        range_label = "Butun vaqt"

    return render(request, 'founder/dashboard.html', {
        'davr': davr,
        'period': periods.PERIODS[davr],
        'period_tabs': period_tabs,
        'range_label': range_label,
        'users_total': users_total, 'users_new': users_new,
        'users_delta': _pct_change(users_new, users_prev), 'users_prev': users_prev,
        'owners': owners, 'activation': activation,
        'orgs_total': orgs_total, 'orgs_new': orgs_new,
        'orgs_with_feedback': orgs_with_feedback, 'active_orgs': active_orgs,
        'fb_total': fb_total, 'fb_period': fb_period,
        'fb_delta': _pct_change(fb_period, fb_prev), 'fb_prev': fb_prev,
        'with_images': with_images, 'images_total': images_total,
        'pending_count': pending_count,
        'recs_period': recs_period, 'recs_total': recs_total,
        'fb_cols': fb_cols, 'fb_peak': fb_peak,
        'signup_cols': signup_cols, 'signup_peak': signup_peak,
        'categories': [{'key': k, 'label': l} for k, l in Feedback.CATEGORY_CHOICES],
        'sectors': sectors,
        'top_orgs': top_orgs,
        'recent_users': recent_users,
        'health': health,
    })
