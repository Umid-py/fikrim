"""Hisobga founder (superuser) huquqini qo'lda beradi yoki oladi.

Odatda bu kerak emas: founder emaili Vercel'dagi FOUNDER_EMAILS sozlamasiga
yoziladi va shu email tasdiqlangan hisob avtomatik founder bo'ladi. Bu
buyruq zaxira yo'l sifatida qoldirilgan.

Misollar:
    python manage.py founder_qil siz@gmail.com
    python manage.py founder_qil siz@gmail.com --olib-tashlash
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Email bo'yicha hisobga founder (superuser) huquqini beradi"

    def add_arguments(self, parser):
        parser.add_argument('email', help="Hisob emaili")
        parser.add_argument('--olib-tashlash', action='store_true',
                            help="Founder huquqini olib tashlash")

    def handle(self, *args, **options):
        User = get_user_model()
        user = User.objects.filter(email__iexact=options['email']).first()
        if user is None:
            raise CommandError(
                f"{options['email']} emailli hisob topilmadi. Avval saytda ro'yxatdan o'ting."
            )
        qiymat = not options['olib_tashlash']
        user.is_staff = qiymat
        user.is_superuser = qiymat
        user.save(update_fields=['is_staff', 'is_superuser'])
        if qiymat:
            self.stdout.write(self.style.SUCCESS(f"{user.email} endi founder. Panel: /founder/"))
        else:
            self.stdout.write(self.style.WARNING(f"{user.email} founder huquqidan mahrum qilindi."))
