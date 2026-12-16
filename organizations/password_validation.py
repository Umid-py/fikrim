"""Parol tekshiruvlari o'zbekcha xabarlar bilan.

Django'ning o'zbekcha tarjimasida parol xatolari yo'q, shuning uchun
standart tekshiruvchilar shu yerda kengaytirilib, xabarlari almashtiriladi.
Tekshirish mantiqi o'zgarmaydi.
"""

from django.contrib.auth import password_validation as pv
from django.core.exceptions import ValidationError


class UserAttributeSimilarityValidator(pv.UserAttributeSimilarityValidator):
    def validate(self, password, user=None):
        try:
            super().validate(password, user)
        except ValidationError:
            raise ValidationError(
                "Parol emailingizga juda o'xshash.", code='password_too_similar'
            )

    def get_help_text(self):
        return "Parol emailingizga o'xshamasin."


class MinimumLengthValidator(pv.MinimumLengthValidator):
    def validate(self, password, user=None):
        if len(password) < self.min_length:
            raise ValidationError(
                f"Parol juda qisqa: kamida {self.min_length} ta belgi bo'lsin.",
                code='password_too_short',
            )

    def get_help_text(self):
        return f"Kamida {self.min_length} ta belgi."


class CommonPasswordValidator(pv.CommonPasswordValidator):
    def validate(self, password, user=None):
        try:
            super().validate(password, user)
        except ValidationError:
            raise ValidationError(
                "Bu parol juda keng tarqalgan, boshqasini tanlang.", code='password_too_common'
            )

    def get_help_text(self):
        return "Keng tarqalgan parol bo'lmasin."


class NumericPasswordValidator(pv.NumericPasswordValidator):
    def validate(self, password, user=None):
        if password.isdigit():
            raise ValidationError(
                "Parol faqat raqamlardan iborat bo'lmasin.", code='password_entirely_numeric'
            )

    def get_help_text(self):
        return "Faqat raqamlardan iborat bo'lmasin."
