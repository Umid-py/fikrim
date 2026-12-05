"""Kabinetdagi vaqt davrlari: bugun, 30 kun, 6 oy, 1 yil va hammasi.

Har bir davr uchun:
  * boshlanish vaqti (mahalliy vaqt, Asia/Tashkent);
  * oldingi teng uzunlikdagi davr (o'sish/kamayishni solishtirish uchun);
  * dinamika grafigining bo'laklari: bugun — soatlar, 30 kun — kunlar,
    6 oy — haftalar, 1 yil — oylar.

Oldingi davr "shu vaqtgacha" bilan solishtiriladi: bugun soat 15:00 da
bugungi fikrlar kechagi 00:00–15:00 oralig'i bilan taqqoslanadi. Aks
holda kun yarmida doim "kamaydi" ko'rinib qolardi.
"""

from datetime import datetime, timedelta

from django.utils import timezone

DEFAULT_PERIOD = 'oy'

PERIODS = {
    'kun': {'label': "Bugun", 'short': "bugun", 'prev': "kechaga"},
    'oy': {'label': "30 kun", 'short': "oxirgi 30 kun", 'prev': "oldingi 30 kunga"},
    '6oy': {'label': "6 oy", 'short': "oxirgi 6 oy", 'prev': "oldingi 6 oyga"},
    'yil': {'label': "1 yil", 'short': "oxirgi 12 oy", 'prev': "oldingi yilga"},
    'hammasi': {'label': "Hammasi", 'short': "butun vaqt", 'prev': None},
}

OY_NOMLARI = ['Yan', 'Fev', 'Mar', 'Apr', 'May', 'Iyn',
              'Iyl', 'Avg', 'Sen', 'Okt', 'Noy', 'Dek']


def normalize(key):
    return key if key in PERIODS else DEFAULT_PERIOD


def _midnight(dt):
    return dt.replace(hour=0, minute=0, second=0, microsecond=0)


def _add_months(dt, n):
    m = dt.month - 1 + n
    return dt.replace(year=dt.year + m // 12, month=m % 12 + 1, day=1)


def window(key, now=None, first=None):
    """Davr chegaralari: (start, prev_start, prev_end). start=None — cheklovsiz.

    first — eng birinchi fikr vaqti ("hammasi" grafigi uchun kerak emas,
    lekin imzo bir xil bo'lishi uchun qabul qilinadi).
    """
    now = timezone.localtime(now)
    today = _midnight(now)
    if key == 'kun':
        start, length = today, timedelta(days=1)
    elif key == 'oy':
        start, length = today - timedelta(days=29), timedelta(days=30)
    elif key == '6oy':
        monday = today - timedelta(days=today.weekday())
        start, length = monday - timedelta(weeks=25), timedelta(weeks=26)
    elif key == 'yil':
        start = _add_months(today.replace(day=1), -11)
        length = start - _add_months(start, -12)
    else:
        return None, None, None
    elapsed = now - start
    prev_start = start - length
    return start, prev_start, prev_start + elapsed


def buckets(key, now=None, first=None):
    """Grafik bo'laklari: [(boshlanish, keyingi_boshlanish, yorliq), ...]."""
    now = timezone.localtime(now)
    today = _midnight(now)
    out = []
    if key == 'kun':
        for h in range(24):
            s = today + timedelta(hours=h)
            out.append((s, s + timedelta(hours=1), f"{h:02d}"))
    elif key == 'oy':
        start = today - timedelta(days=29)
        for i in range(30):
            s = start + timedelta(days=i)
            out.append((s, s + timedelta(days=1), s.strftime('%d.%m')))
    elif key == '6oy':
        monday = today - timedelta(days=today.weekday())
        start = monday - timedelta(weeks=25)
        for i in range(26):
            s = start + timedelta(weeks=i)
            out.append((s, s + timedelta(weeks=1), s.strftime('%d.%m')))
    else:
        if key == 'yil':
            start = _add_months(today.replace(day=1), -11)
        else:
            f = timezone.localtime(first) if first else today
            start = _midnight(f).replace(day=1)
            # Juda uzoq tarixni oylarga bo'lsak ustunlar ingichka bo'lib
            # ketadi: ko'pi bilan oxirgi 24 oy ko'rsatiladi.
            start = max(start, _add_months(today.replace(day=1), -23))
        s = start
        while s <= now:
            e = _add_months(s, 1)
            nom = OY_NOMLARI[s.month - 1]
            # Yil almashgan joyda va birinchi ustunda yil ham yoziladi
            if s.month == 1 or s == start:
                nom = f"{nom} {str(s.year)[2:]}"
            out.append((s, e, nom))
            s = e
    return out


def trend(key, rows, now=None, first=None):
    """Fikrlarni bo'laklarga taqsimlaydi.

    rows — (created_at, category) juftliklari ro'yxati.
    Qaytaradi: bo'laklar ro'yxati (label, total, segments) va eng katta qiymat.
    """
    parts = buckets(key, now=now, first=first)
    cols = [{'label': lbl, 'start': s, 'total': 0, 'cats': {}} for s, _, lbl in parts]
    if not cols:
        return [], 0
    starts = [s for s, _, _ in parts]
    ends = [e for _, e, _ in parts]
    for created, cat in rows:
        t = timezone.localtime(created)
        if t < starts[0] or t >= ends[-1]:
            continue
        # bo'laklar soni kichik (ko'pi bilan 30), oddiy qidiruv yetarli
        for i in range(len(starts)):
            if starts[i] <= t < ends[i]:
                cols[i]['total'] += 1
                cols[i]['cats'][cat] = cols[i]['cats'].get(cat, 0) + 1
                break
    peak = max(c['total'] for c in cols)
    return cols, peak
