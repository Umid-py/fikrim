from django.db import models
from django.contrib.auth.models import User
import uuid

from .org_types import ORG_TYPE_CHOICES, sector_config


class Organization(models.Model):
    # Turlar ro'yxati sohalar bo'yicha guruhlangan va org_types.py da
    # saqlanadi: shifoxona, kafe, o'quv markazi, game center va boshqalar.
    ORG_TYPES = ORG_TYPE_CHOICES

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organizations')
    name = models.CharField(max_length=255, verbose_name="Tashkilot nomi")
    org_type = models.CharField(max_length=50, choices=ORG_TYPES, verbose_name="Tashkilot turi")
    address = models.TextField(verbose_name="Manzili")
    # Eskirgan: QR endi diskda saqlanmaydi, so'rov kelganda generatsiya qilinadi.
    # Maydon eski yozuvlar uchun qoldirilgan.
    qr_code = models.ImageField(upload_to='qr_codes/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    @property
    def sector(self):
        """Tashkilot sohasining sozlamalari (org_types.SECTORS dan)."""
        return sector_config(self.org_type)

    def category_choices(self):
        """Shu tashkilot uchun toifalar ro'yxati.

        Toifa kalitlari hamma sohada bir xil (statistika va filtr shunga
        tayanadi), faqat 'asosiy' toifaning nomi sohaga qarab o'zgaradi:
        shifoxonada "Tibbiy xizmat", kafeda "Taom va ichimliklar sifati".
        """
        asosiy = self.sector['asosiy_label']
        return [
            (kalit, asosiy if kalit == 'asosiy' else nom)
            for kalit, nom in Feedback.CATEGORY_CHOICES
        ]


class Room(models.Model):
    """Tashkilot ichidagi joy: xona, stol, kabinet yoki zal.

    Har bir joyning o'z QR kodi bo'ladi.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='rooms')
    number = models.CharField(max_length=32, verbose_name="Joy raqami (xona, stol, kabinet)")
    name = models.CharField(max_length=120, blank=True, verbose_name="Bo'lim, zal yoki izoh")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Bitta tashkilotda xona raqami takrorlanmasin
        unique_together = ('organization', 'number')
        # Raqam bo'yicha saralash "10" ni "2" dan oldin qo'yardi, shuning uchun
        # yaratilgan tartib saqlanadi (ommaviy yaratishda 1, 2, 3 ... tartibida)
        ordering = ['created_at']

    def __str__(self):
        # "-xona" qo'shimchasi kafe stoli yoki o'quv auditoriyasiga mos
        # kelmaydi, shuning uchun neytral ko'rinish ishlatiladi.
        if self.name:
            return f"№{self.number} ({self.name})"
        return f"№{self.number}"


class Feedback(models.Model):
    CATEGORY_CHOICES = [
        ('xodimlar', 'Xodimlar va xizmat ko\'rsatish'),
        ('sharoit', 'Texnik ta\'minot va sharoitlar'),
        # Tashkilotning asosiy xizmati: shifoxonada davolash, kafeda taom,
        # o'quv markazida dars. Panelda nomi sohaga moslab ko'rsatiladi
        # (Organization.category_choices). Avval kalit 'tibbiy' edi.
        ('asosiy', 'Asosiy xizmat sifati'),
        ('moliyaviy', 'Moliyaviy masalalar va narxlar'),
        ('boshqa', 'Boshqa masalalar'),
    ]

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='feedbacks')
    # Xona o'chirilsa fikr yo'qolmasin, faqat bog'lanish uzilsin
    room = models.ForeignKey(
        Room, on_delete=models.SET_NULL, null=True, blank=True, related_name='feedbacks'
    )
    text = models.TextField(verbose_name="Fikr va mulohaza")
    # Eskirgan: rasmlar endi FeedbackImage modelida saqlanadi. Maydon eski
    # yozuvlar uchun qoldirilgan va yangi kod uni ishlatmaydi. Ustunni
    # o'chirish alohida, kod deploy bo'lgandan keyingi qadam bo'ladi.
    image = models.ImageField(
        upload_to='feedback/', blank=True, null=True, verbose_name="Rasm"
    )
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='boshqa',
        verbose_name="Toifa",
        db_index=True,
    )
    # Toifalash muvaffaqiyatli bajarilgan vaqt. NULL bo'lsa — toifa hali
    # aniqlanmagan: chaqiruv yiqilgan yoki umuman bajarilmagan.
    #
    # Bu maydonsiz haqiqiy 'boshqa' bilan "aniqlab bo'lmadi" bir xil
    # ko'rinadi. Aynan shuning uchun avval qayta urinish imkonsiz edi:
    # 'boshqa' larni qayta so'rasak, chin 'boshqa' fikrlar har safar
    # qaytadan Gemini'ga yuborilaverardi va kvota behuda sarflanardi.
    classified_at = models.DateTimeField(
        null=True, blank=True, db_index=True, verbose_name="Toifalangan vaqt"
    )
    # Takrorlanishni aniqlash uchun sha256(salt + xona + IP). Xom IP manzil
    # bazaga yozilmaydi va hashdan qayta tiklab bo'lmaydi, shuning uchun
    # fikr egasi anonim qoladi.
    submitter_hash = models.CharField(max_length=64, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Feedback for {self.organization.name} at {self.created_at}"

    @property
    def category_label(self):
        """Toifa nomi tashkilot sohasiga moslangan holda.

        org.feedbacks orqali olingan fikrlarda self.organization keshda
        turadi, shuning uchun qo'shimcha so'rov yuborilmaydi.
        """
        if self.category == 'asosiy':
            return self.organization.sector['asosiy_label']
        return self.get_category_display()


class FeedbackImage(models.Model):
    """Fikrga biriktirilgan rasm. Bitta fikrda bir nechta rasm bo'lishi mumkin.

    Saqlashdan oldin har bir rasm images.sanitize_image() orqali o'tkaziladi:
    EXIF (GPS koordinatalari, telefon modeli, sana) tozalanadi va hajmi
    kichraytiriladi.
    """

    feedback = models.ForeignKey(
        Feedback, on_delete=models.CASCADE, related_name='images'
    )
    image = models.ImageField(upload_to='feedback/', verbose_name="Rasm")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Foydalanuvchi tanlagan tartib saqlanadi
        ordering = ['created_at', 'id']

    def __str__(self):
        return f"Rasm #{self.pk} (fikr {self.feedback_id})"



class Recommendation(models.Model):
    """Sun'iy intellekt tavsiyasi: bitta tashkilot, bitta davr uchun.

    Har safar sahifa ochilganda Gemini'ga so'rov yuborilmaydi: tavsiya
    saqlanadi va davrda yangi fikr paydo bo'lmaguncha qayta ishlatiladi.
    Shunda kvota tejaladi va sahifa darhol ochiladi.
    """

    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name='recommendations'
    )
    period = models.CharField(max_length=10, verbose_name="Davr")
    # Tuzilma: summary, strengths[], issues[{title, detail, category,
    # priority}], actions[{action, reason, when}]
    content = models.JSONField(verbose_name="Tavsiya")
    # Tavsiya qaysi ma'lumot asosida yozilganini bildiradi: davrdagi fikrlar
    # soni va eng oxirgi fikr. Ikkalasi o'zgarmasa, eski tavsiya amalda.
    feedback_count = models.PositiveIntegerField(default=0)
    last_feedback_id = models.BigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['organization', 'period', '-created_at'])]

    def __str__(self):
        return f"Tavsiya: {self.organization.name} ({self.period})"
