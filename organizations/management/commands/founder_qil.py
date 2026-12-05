"""Mavjud hisobni founder (superuser) qiladi yoki huquqini oladi.

Founder /founder/ panelini va Django admin'ni ko'radi.

Misollar:
    python manage.py founder_qil umid
    python manage.py founder_qil umid --olib-tashlash
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Hisobga founder (superuser) huquqini beradi"

    def add_arguments(self, parser):
        parser.add_argument('username', help="Saytdagi foydalanuvchi nomi")
        parser.add_argument('--olib-tashlash', action='store_true',
                            help="Founder huquqini olib tashlash")

    def handle(self, *args, **options):
        User = get_user_model()
        try:
            user = User.objects.get(username=options['username'])
        except User.DoesNotExist:
            raise CommandError(
                f"'{options['username']}' nomli hisob topilmadi. Avval saytda ro'yxatdan o'ting."
            )
        qiymat = not options['olib_tashlash']
        user.is_staff = qiymat
        user.is_superuser = qiymat
        user.save(update_fields=['is_staff', 'is_superuser'])
        if qiymat:
            self.stdout.write(self.style.SUCCESS(
                f"{user.username} endi founder. Panel: /founder/"
            ))
        else:
            self.stdout.write(self.style.WARNING(f"{user.username} founder huquqidan mahrum qilindi."))
