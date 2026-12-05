"""Gemini API yordamida fikr-mulohazalarni avtomatik toifalash."""

import json
import logging
import threading
import urllib.request
import urllib.error

from django.conf import settings

from .org_types import sector_config

logger = logging.getLogger(__name__)

# O'lchangan javob vaqti barqaror ravishda 16-18 soniya. Limit 15 edi va
# shu sababli har bir so'rov uzilib, fikrlar 'boshqa' toifasiga tushardi.
# Sekinroq tarmoq uchun zaxira bilan 40 soniya qo'yildi.
REQUEST_TIMEOUT = 40

# Ruxsat etilgan toifa kalitlari — modelda CATEGORY_CHOICES bilan mos
ALLOWED_CATEGORIES = {'xodimlar', 'sharoit', 'asosiy', 'moliyaviy', 'boshqa'}


def build_prompt(org_type=None):
    """Gemini uchun tizim ko'rsatmasini tashkilot sohasiga moslab tuzadi.

    'xodimlar', 'sharoit', 'moliyaviy' va 'boshqa' hamma sohada bir xil
    ma'noda. 'asosiy' esa tashkilotning bosh xizmati: shifoxonada
    davolash, kafeda taom, o'quv markazida dars. Model aynan nimani
    "asosiy" deb hisoblashini bilishi uchun soha va misollar beriladi.
    """
    soha = sector_config(org_type)
    return (
        "Sen tashkilotlarga QR kod orqali kelib tushgan mijoz "
        "fikr-mulohazalarini tasniflovchi yordamchisan. "
        f"Tashkilot sohasi: {soha['label']}. "
        "Har bir fikrni faqat bitta toifaga ajrat.\n\n"
        "Toifalar:\n"
        "- xodimlar — xodimlar, ofitsiant, o'qituvchi, shifokor, administrator, "
        "kassir va boshqa xodimlarning muomalasi, xushmuomalaligi, "
        "xizmat ko'rsatish madaniyati, kutish va navbat\n"
        "- sharoit — bino va xona holati, tozalik, gigiyena, hojatxona, "
        "jihozlar, mebel, sovuq/issiqlik, konditsioner, Wi-Fi, avtoturargoh, "
        "shovqin, xavfsizlik\n"
        f"- asosiy — {soha['asosiy_label'].lower()}: {soha['asosiy_izoh']}\n"
        "- moliyaviy — narxlar, to'lov, chek, ortiqcha pul undirish, "
        "chegirma, aksiya, qimmatlik\n"
        "- boshqa — yuqoridagi toifalarga kirmagan fikrlar\n\n"
        "Javobingda FAQAT toifa kalitini yoz (masalan: xodimlar). "
        "Boshqa hech narsa yozma."
    )


# Soha noma'lum bo'lganda ishlatiladigan umumiy ko'rsatma
# (gemini_holati buyrug'i va eski import qilgan joylar uchun).
SYSTEM_PROMPT = build_prompt()


def classify_feedback(text: str, org_type=None):
    """Berilgan matnni Gemini API orqali toifaga ajratadi.

    org_type berilsa, ko'rsatma tashkilot sohasiga moslanadi (masalan,
    kafe uchun "asosiy" = taom sifati).

    Qaytaradi:
        str  — aniqlangan toifa kaliti (chin 'boshqa' ham shu yerga kiradi)
        None — toifalab bo'lmadi: kalit yo'q, so'rov yiqildi yoki javob
               tushunarsiz. Chaqiruvchi buni keyinroq qayta urinishi kerak.

    Muvaffaqiyatsizlikda 'boshqa' qaytarilmaydi. Aks holda xato jimgina
    haqiqiy natijaga o'xshab qolardi va tasniflanmagan fikr abadiy
    'boshqa' bo'lib qolardi — aynan shu sababdan oldingi versiyada
    nosozlikni sezish ham, tuzatish ham imkonsiz edi.
    """
    api_key = getattr(settings, 'GEMINI_API_KEY', '')
    if not api_key:
        logger.warning(
            "GEMINI_API_KEY o'rnatilmagan — toifalash o'tkazib yuborildi. "
            "Railway > Variables ichida kalit borligini tekshiring."
        )
        return None

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-3.5-flash:generateContent?key={api_key}"
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": f"{build_prompt(org_type)}\n\nFikr matni:\n{text}"}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.0,
            "maxOutputTokens": 256,
            # gemini-3.5-flash "thinking" modeli. Tasniflash oddiy vazifa
            # bo'lgani uchun fikrlash o'chiriladi: aks holda thinking butun
            # token limitini yeb qo'yadi va javob MAX_TOKENS bilan uziladi.
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }

    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            body = json.loads(resp.read().decode('utf-8'))

        # Gemini 3.5-flash "thinking" model — javob parts ichida
        # thinking va oddiy text alohida keladi.
        # Oxirgi non-empty text part'ni olamiz.
        candidate = body.get("candidates", [{}])[0]
        parts = candidate.get("content", {}).get("parts", [])

        # Javob token limitiga urilib uzilgan bo'lsa, qaytgan matn to'liq
        # emas va tasniflash ishonchsiz bo'ladi — buni jimgina o'tkazmaymiz.
        if candidate.get("finishReason") == "MAX_TOKENS":
            logger.warning(
                "Gemini javobi token limitida uzildi, toifa aniqlanmadi. "
                "maxOutputTokens yoki thinkingConfig sozlamasini tekshiring."
            )
            return None

        raw = ""
        for part in parts:
            part_text = part.get("text", "").strip()
            # "thought" flagli part'lar thinking bo'ladi, ularni o'tkazamiz
            if part.get("thought"):
                continue
            if part_text:
                raw = part_text.lower()

        # Javobda noto'g'ri yoki kutilmagan qiymat bo'lsa 'boshqa' qaytariladi
        if raw in ALLOWED_CATEGORIES:
            return raw

        # Ba'zan model qo'shimcha so'z yozishi mumkin, shuning uchun
        # har bir ruxsat etilgan kalit mavjudligini tekshiramiz
        for cat in ALLOWED_CATEGORIES:
            if cat in raw:
                return cat

        logger.info("Gemini kutilmagan javob qaytardi: %r", raw)
        return None

    except urllib.error.HTTPError as exc:
        # Xato tanasida sabab yoziladi (noto'g'ri kalit, tugagan kvota,
        # topilmagan model). Statusning o'zi bularni ajratmaydi, shuning
        # uchun tanasi ham logga tushadi.
        try:
            tafsilot = exc.read().decode('utf-8', 'replace')[:400]
        except Exception:
            tafsilot = "(javob tanasi o'qilmadi)"
        logger.error("Gemini API HTTP %s: %s", exc.code, tafsilot)
        return None

    except (urllib.error.URLError, json.JSONDecodeError,
            KeyError, IndexError, TimeoutError) as exc:
        logger.error("Gemini API so'rovida xatolik: %s: %s", type(exc).__name__, exc)
        return None


def classify_feedback_async(feedback_id):
    """Fikrni fon oqimida toifalab, yozuvni yangilaydi.

    Gemini javobi taxminan 17 soniyada keladi. Agar tasniflash fikr
    yuborish so'rovining ichida bajarilsa, foydalanuvchi shuncha vaqt kutadi va
    sahifa qotib qolgandek ko'rinadi. Shuning uchun fikr avval saqlanadi,
    toifa esa keyin fonda yangilanadi.
    """
    def ish():
        # Django har bir oqimga alohida DB ulanishi ochadi, oxirida uni
        # yopmasak ulanish ochiq qolib ketadi.
        from django.db import connection
        from django.utils import timezone
        from .models import Feedback
        # Boshlanish va natija alohida yoziladi: shunda loglarda "oqim
        # umuman ishga tushmadi" holati "ishga tushdi, lekin xato berdi"
        # dan ajraladi. Aks holda har ikkalasi ham jimgina 'boshqa' bo'lib
        # ko'rinadi va sababni aniqlab bo'lmaydi.
        logger.info("Fikr %s: fon toifalash boshlandi", feedback_id)
        try:
            fikr = Feedback.objects.select_related('organization').get(pk=feedback_id)
            toifa = classify_feedback(fikr.text, fikr.organization.org_type)
            if toifa is None:
                # classified_at NULL bo'lib qoladi, ya'ni classify_pending
                # buni keyinroq o'zi topib qayta uradi. Fikr yo'qolmaydi.
                logger.warning(
                    "Fikr %s: toifalanmadi, navbatda qoldi", feedback_id
                )
                return
            Feedback.objects.filter(pk=feedback_id).update(
                category=toifa, classified_at=timezone.now()
            )
            logger.info("Fikr %s: toifa = %s", feedback_id, toifa)
        except Exception as exc:
            logger.error(
                "Fikr %s: fon toifalashda xatolik: %s: %s",
                feedback_id, type(exc).__name__, exc,
            )
        finally:
            connection.close()

    # daemon=True: server o'chirilayotganda oqim jarayonni ushlab turmaydi.
    # Tasniflash ulgurmay qolsa fikr 'boshqa' bo'lib qoladi, lekin fikrning
    # o'zi hech qachon yo'qolmaydi.
    threading.Thread(target=ish, daemon=True).start()

