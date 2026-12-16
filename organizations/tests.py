import io
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, TransactionTestCase
from django.urls import reverse
from PIL import Image

from core.settings import _db_from_url, _split_csv_env
from .images import sanitize_image, validate_images
from .models import Feedback, Organization


class DatabaseUrlParsingTests(SimpleTestCase):
    def test_supabase_transaction_pooler_sets_ssl_and_disables_cursors(self):
        cfg = _db_from_url(
            "postgresql://postgres.ref123:p%40ss%3Aword@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
        )
        self.assertEqual(cfg["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(cfg["NAME"], "postgres")
        self.assertEqual(cfg["USER"], "postgres.ref123")
        self.assertEqual(cfg["PASSWORD"], "p@ss:word")
        self.assertEqual(cfg["HOST"], "aws-0-eu-central-1.pooler.supabase.com")
        self.assertEqual(cfg["PORT"], "6543")
        self.assertEqual(cfg["CONN_MAX_AGE"], 0)
        self.assertEqual(cfg["OPTIONS"], {"sslmode": "require"})
        self.assertTrue(cfg["DISABLE_SERVER_SIDE_CURSORS"])

    def test_supabase_session_pooler_keeps_cursors_enabled(self):
        cfg = _db_from_url(
            "postgres://postgres.ref123:secret@aws-0-eu-central-1.pooler.supabase.com:5432/postgres"
        )
        self.assertEqual(cfg["PORT"], "5432")
        self.assertEqual(cfg["OPTIONS"], {"sslmode": "require"})
        self.assertNotIn("DISABLE_SERVER_SIDE_CURSORS", cfg)

    def test_explicit_sslmode_and_pgbouncer_param_respected(self):
        cfg = _db_from_url(
            "postgresql://user:pass@db.example.com:5432/mydb?sslmode=verify-full&pgbouncer=true"
        )
        self.assertEqual(cfg["OPTIONS"], {"sslmode": "verify-full"})
        self.assertTrue(cfg["DISABLE_SERVER_SIDE_CURSORS"])

    def test_localhost_does_not_force_ssl(self):
        cfg = _db_from_url("postgresql://postgres:secret@localhost:5432/fikrim")
        self.assertNotIn("OPTIONS", cfg)
        self.assertNotIn("DISABLE_SERVER_SIDE_CURSORS", cfg)


class CsvEnvParsingTests(SimpleTestCase):
    def test_strips_whitespace_and_skips_empty_entries(self):
        import os
        from unittest.mock import patch

        with patch.dict(os.environ, {"TEST_CSV": " .vercel.app , , localhost "}):
            self.assertEqual(_split_csv_env("TEST_CSV", "*"), [".vercel.app", "localhost"])


class FeedbackCancelAndResubmitTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="rahbar", password="Password123!")
        self.org = Organization.objects.create(
            user=self.user,
            name="Test Klinika",
            org_type="xususiy_klinika",
            address="Toshkent",
        )

    @patch("organizations.views.classify_feedback_async")
    def test_submit_shows_cancel_and_resubmit_buttons(self, mock_classify):
        resp = self.client.post(
            reverse("submit_feedback", args=[self.org.id]),
            {"text": "Xizmat sifati yaxshi"},
        )
        self.assertRedirects(resp, reverse("feedback_success"))
        self.assertEqual(Feedback.objects.count(), 1)
        mock_classify.assert_called_once()

        success_resp = self.client.get(reverse("feedback_success"))
        self.assertContains(success_resp, "Yana fikr bildirish")
        self.assertContains(success_resp, "Fikrni yuborishni bekor qilish")
        self.assertContains(success_resp, reverse("submit_feedback", args=[self.org.id]))

    @patch("organizations.views.classify_feedback_async")
    def test_cancel_deletes_only_session_feedback_and_keeps_resubmit_link(self, _mock):
        other_feedback = Feedback.objects.create(
            organization=self.org,
            text="Boshqa bemor fikri",
        )
        self.client.post(
            reverse("submit_feedback", args=[self.org.id]),
            {"text": "Mening fikrim"},
        )
        self.assertEqual(Feedback.objects.count(), 2)

        cancel_resp = self.client.post(reverse("cancel_feedback"), follow=True)
        self.assertEqual(cancel_resp.status_code, 200)
        self.assertEqual(Feedback.objects.count(), 1)
        self.assertTrue(Feedback.objects.filter(pk=other_feedback.pk).exists())

        self.assertContains(cancel_resp, "Fikr yuborish bekor qilindi")
        self.assertContains(cancel_resp, "Yana fikr bildirish")
        self.assertNotContains(cancel_resp, "Fikrni yuborishni bekor qilish")

    def test_cancel_requires_post_and_is_noop_without_session(self):
        Feedback.objects.create(organization=self.org, text="Saqlanadigan fikr")
        get_resp = self.client.get(reverse("cancel_feedback"))
        self.assertEqual(get_resp.status_code, 405)

        post_resp = self.client.post(reverse("cancel_feedback"), follow=True)
        self.assertEqual(post_resp.status_code, 200)
        self.assertEqual(Feedback.objects.count(), 1)


class ImageValidationAndSanitizeTests(SimpleTestCase):
    def _make_png_bytes(self):
        buf = io.BytesIO()
        Image.new("RGBA", (2000, 1000), (10, 20, 30, 128)).save(buf, format="PNG")
        return buf.getvalue()

    def test_rejects_corrupt_or_non_image_file(self):
        bad = SimpleUploadedFile("fake.jpg", b"not-an-image", content_type="image/jpeg")
        error = validate_images([bad])
        self.assertIsNotNone(error)
        self.assertIn("haqiqiy rasm emas", error)

    def test_valid_image_passes_validation_and_sanitizes_to_jpeg(self):
        good = SimpleUploadedFile(
            "IMG_secret_name.png", self._make_png_bytes(), content_type="image/png"
        )
        self.assertIsNone(validate_images([good]))

        cleaned = sanitize_image(good)
        self.assertTrue(cleaned.name.endswith(".jpg"))
        self.assertNotIn("secret_name", cleaned.name)

        img = Image.open(cleaned)
        self.assertEqual(img.format, "JPEG")
        self.assertEqual(img.size, (1600, 800))
        self.assertEqual(img.getexif(), {})





class OrgTypesTests(SimpleTestCase):
    def test_type_keys_are_unique_and_fit_field(self):
        from .org_types import SECTORS, TYPE_TO_SECTOR

        jami = sum(len(s['turlar']) for s in SECTORS.values())
        self.assertEqual(jami, len(TYPE_TO_SECTOR), "Tur kaliti takrorlangan")
        for kalit in TYPE_TO_SECTOR:
            self.assertLessEqual(len(kalit), 50)

    def test_legacy_medical_keys_still_exist(self):
        from .org_types import sector_for

        for kalit in ('xususiy_kasalxona', 'davlat_shifoxonasi', 'xususiy_klinika'):
            self.assertEqual(sector_for(kalit), 'tibbiyot')

    def test_unknown_type_falls_back_to_boshqa(self):
        from .org_types import sector_for

        self.assertEqual(sector_for('mavjud_emas'), 'boshqa')

    def test_prompt_adapts_to_sector(self):
        from .utils import build_prompt

        kafe = build_prompt('kafe')
        self.assertIn("Umumiy ovqatlanish", kafe)
        self.assertIn("taom va ichimliklar sifati", kafe)
        self.assertNotIn("dori-darmon", kafe)
        self.assertIn("dori-darmon", build_prompt('xususiy_klinika'))
        self.assertIn("o'yin kompyuterlari", build_prompt('game_center'))


class MultiSectorTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="egasi", password="Password123!")
        self.client.force_login(self.user)

    def test_can_create_cafe_and_type_list_is_grouped(self):
        resp = self.client.get(reverse("add_organization"))
        self.assertContains(resp, '<optgroup label="Umumiy ovqatlanish">', html=False)
        self.assertContains(resp, "Game center / kompyuter klubi")

        resp = self.client.post(reverse("add_organization"), {
            "name": "Rayhon kafe", "org_type": "kafe", "address": "Toshkent",
        })
        org = Organization.objects.get(name="Rayhon kafe")
        self.assertRedirects(resp, reverse("org_detail", args=[org.id]))
        self.assertEqual(org.get_org_type_display(), "Kafe")

    def test_dashboard_shows_sector_specific_category_label(self):
        org = Organization.objects.create(
            user=self.user, name="Rayhon", org_type="kafe", address="Toshkent"
        )
        Feedback.objects.create(organization=org, text="Osh sovuq edi", category="asosiy")
        resp = self.client.get(reverse("org_detail", args=[org.id]))
        self.assertContains(resp, "Taom va ichimliklar sifati")
        self.assertNotContains(resp, "Tibbiy xizmat")

        klinika = Organization.objects.create(
            user=self.user, name="Shifo", org_type="xususiy_klinika", address="Toshkent"
        )
        Feedback.objects.create(organization=klinika, text="Dori yo'q", category="asosiy")
        resp = self.client.get(reverse("org_detail", args=[klinika.id]))
        self.assertContains(resp, "Tibbiy xizmat va dori-darmon")

    @patch("organizations.utils.classify_feedback", return_value="asosiy")
    def test_background_classifier_passes_org_type(self, mock_classify):
        from .utils import classify_feedback_async

        org = Organization.objects.create(
            user=self.user, name="Cyber", org_type="game_center", address="Toshkent"
        )
        fikr = Feedback.objects.create(organization=org, text="Kompyuterlar qotyapti")
        with patch("organizations.utils.threading.Thread") as thread_cls:
            classify_feedback_async(fikr.pk)
            ish = thread_cls.call_args.kwargs["target"]
        with patch("django.db.connection.close"):
            ish()
        mock_classify.assert_called_once_with("Kompyuterlar qotyapti", "game_center")
        fikr.refresh_from_db()
        self.assertEqual(fikr.category, "asosiy")
        self.assertIsNotNone(fikr.classified_at)


class TibbiyToAsosiyMigrationTests(TransactionTestCase):
    """0007 migratsiyasi eski 'tibbiy' fikrlarni 'asosiy' ga o'tkazadi."""

    oldin = [('organizations', '0006_feedback_classified_at')]
    keyin = [('organizations', '0007_kop_sohali_tashkilotlar')]

    def test_tibbiy_category_is_renamed(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor

        executor = MigrationExecutor(connection)
        executor.migrate(self.oldin)
        apps = executor.loader.project_state(self.oldin).apps
        OldUser = apps.get_model('auth', 'User')
        OldOrg = apps.get_model('organizations', 'Organization')
        OldFeedback = apps.get_model('organizations', 'Feedback')
        org = OldOrg.objects.create(
            user=OldUser.objects.create(username='eski'),
            name='Eski klinika', org_type='xususiy_klinika', address='Toshkent',
        )
        tibbiy = OldFeedback.objects.create(organization=org, text='Dori', category='tibbiy')
        xodim = OldFeedback.objects.create(organization=org, text='Qo\'pol', category='xodimlar')

        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(self.keyin)

        self.assertEqual(Feedback.objects.get(pk=tibbiy.pk).category, 'asosiy')
        self.assertEqual(Feedback.objects.get(pk=xodim.pk).category, 'xodimlar')
        self.assertEqual(
            Feedback.objects.get(pk=tibbiy.pk).category_label,
            "Tibbiy xizmat va dori-darmon",
        )


class PublicPagesTests(TestCase):
    def test_landing_for_guests(self):
        resp = self.client.get(reverse("home"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Bepul boshlash")
        self.assertContains(resp, "Hozircha bepul")
        self.assertContains(resp, reverse("account_signup"))

    def test_home_redirects_signed_in_owner_to_dashboard(self):
        user = User.objects.create_user(username="egasi2", password="Password123!")
        self.client.force_login(user)
        self.assertRedirects(self.client.get(reverse("home")), reverse("dashboard"))

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("account_login"), resp["Location"])

    def test_privacy_page(self):
        resp = self.client.get(reverse("privacy"))
        self.assertContains(resp, "IP manzil saqlanmaydi")

    def test_old_register_link_redirects_to_signup(self):
        self.assertRedirects(self.client.get("/register/"), reverse("account_signup"))

    def test_dashboard_lists_orgs_with_category_bar(self):
        user = User.objects.create_user(username="egasi3", password="Password123!")
        org = Organization.objects.create(user=user, name="Rayhon", org_type="kafe", address="Toshkent")
        Feedback.objects.create(organization=org, text="Osh sovuq", category="asosiy")
        self.client.force_login(user)
        resp = self.client.get(reverse("dashboard"))
        self.assertContains(resp, "Rayhon")
        self.assertContains(resp, 'class="cat-asosiy"')


class PeriodTests(SimpleTestCase):
    def test_bucket_counts(self):
        from . import periods
        self.assertEqual(len(periods.buckets('kun')), 24)
        self.assertEqual(len(periods.buckets('oy')), 30)
        self.assertEqual(len(periods.buckets('6oy')), 26)
        self.assertEqual(len(periods.buckets('yil')), 12)

    def test_unknown_period_falls_back_to_month(self):
        from . import periods
        self.assertEqual(periods.normalize('xato'), 'oy')

    def test_trend_places_rows_in_buckets(self):
        from datetime import timedelta
        from django.utils import timezone
        from . import periods
        now = timezone.now()
        rows = [(now, 'sharoit'), (now, 'asosiy'), (now - timedelta(days=2), 'xodimlar'),
                (now - timedelta(days=400), 'boshqa')]
        cols, peak = periods.trend('oy', rows)
        self.assertEqual(peak, 2)
        self.assertEqual(cols[-1]['total'], 2)
        self.assertEqual(sum(c['total'] for c in cols), 3)

    def test_previous_window_has_same_elapsed_length(self):
        from . import periods
        start, prev_start, prev_end = periods.window('kun')
        self.assertEqual(start - prev_start, __import__('datetime').timedelta(days=1))
        self.assertLessEqual(prev_end, start)


class AdviceCleaningTests(SimpleTestCase):
    def test_invalid_values_are_normalised(self):
        from .ai_advice import clean_content
        data = clean_content({
            'summary': '  Umumiy   holat  ',
            'strengths': ['Yaxshi', ''],
            'issues': [{'title': 'Tozalik', 'detail': 'x', 'category': 'nomalum',
                        'mentions': 'abc', 'priority': 'shoshilinch'}, {'title': ''}],
            'actions': [{'action': 'Jadval osish', 'reason': 'y', 'when': 'ertaga'}],
        })
        self.assertEqual(data['summary'], 'Umumiy holat')
        self.assertEqual(data['strengths'], ['Yaxshi'])
        self.assertEqual(len(data['issues']), 1)
        self.assertEqual(data['issues'][0]['category'], 'boshqa')
        self.assertEqual(data['issues'][0]['priority'], "o'rta")
        self.assertEqual(data['issues'][0]['mentions'], 0)
        self.assertEqual(data['actions'][0]['when'], 'shu hafta')

    def test_empty_summary_is_an_error(self):
        from .ai_advice import AdviceError, clean_content
        with self.assertRaises(AdviceError):
            clean_content({'summary': '', 'strengths': [], 'issues': [], 'actions': []})


ADVICE = {
    'summary': 'Tozalik haqida fikrlar ko\'p.',
    'strengths': ['Taom mazali'],
    'issues': [{'title': 'Stollar iflos', 'detail': 'Uch fikrda', 'category': 'sharoit',
                'mentions': 3, 'priority': 'yuqori'}],
    'actions': [{'action': 'Tozalash jadvalini osing', 'reason': 'Tozalik fikrlari', 'when': 'bugun'}],
}


class DashboardTests(TestCase):
    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone
        self.user = User.objects.create_user(username="rahbar5", password="Password123!")
        self.org = Organization.objects.create(user=self.user, name="Rayhon", org_type="kafe", address="Toshkent")
        self.client.force_login(self.user)
        now = timezone.now()
        self.eski = Feedback.objects.create(organization=self.org, text="Qadimgi fikr osh haqida", category="asosiy")
        Feedback.objects.filter(pk=self.eski.pk).update(created_at=now - timedelta(days=60))
        for i in range(3):
            Feedback.objects.create(organization=self.org, text=f"Stol iflos {i}", category="sharoit", classified_at=now)
        self.url = reverse("org_detail", args=[self.org.id])

    def test_period_scopes_stats_and_list(self):
        resp = self.client.get(self.url, {"davr": "oy"})
        self.assertEqual(resp.context["total_count"], 3)
        self.assertNotContains(resp, "Qadimgi fikr")
        resp = self.client.get(self.url, {"davr": "yil"})
        self.assertEqual(resp.context["total_count"], 4)
        self.assertContains(resp, "Qadimgi fikr")

    def test_every_period_renders(self):
        for davr in ("kun", "oy", "6oy", "yil", "hammasi"):
            resp = self.client.get(self.url, {"davr": davr})
            self.assertEqual(resp.status_code, 200, davr)
            self.assertContains(resp, "Fikrlar dinamikasi")

    def test_search_and_sort(self):
        resp = self.client.get(self.url, {"davr": "yil", "q": "osh"})
        self.assertEqual(resp.context["filtered_count"], 1)
        resp = self.client.get(self.url, {"davr": "yil", "tartib": "eski"})
        self.assertEqual(resp.context["feedbacks"][0].pk, self.eski.pk)

    def test_pagination(self):
        for i in range(25):
            Feedback.objects.create(organization=self.org, text=f"Fikr {i}", category="boshqa")
        resp = self.client.get(self.url)
        self.assertEqual(len(resp.context["feedbacks"]), 20)
        self.assertIsNotNone(resp.context["pagination"]["next"])
        resp = self.client.get(self.url, {"page": 2})
        self.assertEqual(len(resp.context["feedbacks"]), 8)

    @patch("organizations.ai_advice.request_advice", return_value=ADVICE)
    def test_generate_saves_and_reuses_recommendation(self, mock_ai):
        from .models import Recommendation
        gen = reverse("generate_recommendation", args=[self.org.id])
        resp = self.client.post(gen, {"davr": "oy"}, HTTP_X_REQUESTED_WITH="fetch")
        self.assertContains(resp, "Stollar iflos")
        self.assertContains(resp, "Tozalash jadvalini osing")
        self.assertEqual(Recommendation.objects.count(), 1)
        mock_ai.assert_called_once()
        prompt = mock_ai.call_args.args[0]
        self.assertIn("Stol iflos", prompt)
        self.assertNotIn("Qadimgi fikr", prompt)

        # Yangi fikr yo'q: Gemini qayta chaqirilmaydi
        resp = self.client.post(gen, {"davr": "oy"}, HTTP_X_REQUESTED_WITH="fetch")
        self.assertContains(resp, "oxirgi tavsiya amalda")
        mock_ai.assert_called_once()

        # Yangi fikr keldi: sahifa eskirganini ko'rsatadi
        Feedback.objects.create(organization=self.org, text="Yangi", category="boshqa")
        page = self.client.get(self.url)
        self.assertContains(page, "ta yangi fikr keldi")

    @patch("organizations.ai_advice.request_advice")
    def test_too_few_feedbacks_skips_ai(self, mock_ai):
        Feedback.objects.filter(organization=self.org, category="sharoit").first().delete()
        gen = reverse("generate_recommendation", args=[self.org.id])
        resp = self.client.post(gen, {"davr": "oy"}, HTTP_X_REQUESTED_WITH="fetch")
        self.assertContains(resp, "kamida 3 ta fikr kerak")
        mock_ai.assert_not_called()

    @patch("organizations.ai_advice.request_advice")
    def test_ai_error_is_shown_and_nothing_saved(self, mock_ai):
        from .ai_advice import AdviceError
        from .models import Recommendation
        mock_ai.side_effect = AdviceError("Sun'iy intellekt javob bermadi.")
        gen = reverse("generate_recommendation", args=[self.org.id])
        resp = self.client.post(gen, {"davr": "oy"}, HTTP_X_REQUESTED_WITH="fetch")
        self.assertContains(resp, "Sun&#x27;iy intellekt javob bermadi.")
        self.assertEqual(Recommendation.objects.count(), 0)

    def test_without_js_redirects_back(self):
        gen = reverse("generate_recommendation", args=[self.org.id])
        with patch("organizations.ai_advice.request_advice", return_value=ADVICE):
            resp = self.client.post(gen, {"davr": "oy"})
        self.assertEqual(resp.status_code, 302)
        self.assertIn("davr=oy", resp["Location"])

    def test_other_owner_cannot_generate(self):
        other = User.objects.create_user(username="begona", password="Password123!")
        self.client.force_login(other)
        gen = reverse("generate_recommendation", args=[self.org.id])
        self.assertEqual(self.client.post(gen, {"davr": "oy"}).status_code, 404)
        self.assertEqual(self.client.get(self.url).status_code, 404)


class FounderDashboardTests(TestCase):
    def setUp(self):
        self.founder = User.objects.create_user(username="founder", password="Password123!")
        self.founder.is_superuser = True
        self.founder.is_staff = True
        self.founder.save()
        self.owner = User.objects.create_user(username="kafe_egasi", password="Password123!")
        self.org = Organization.objects.create(user=self.owner, name="Rayhon", org_type="kafe", address="Toshkent")
        Feedback.objects.create(organization=self.org, text="Maxfiy matn osh sovuq", category="asosiy")
        self.url = reverse("founder_dashboard")

    def test_only_superuser_can_open(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.client.force_login(self.founder)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_shows_counts_but_never_feedback_text(self):
        self.client.force_login(self.founder)
        resp = self.client.get(self.url)
        self.assertEqual(resp.context["users_total"], 2)
        self.assertEqual(resp.context["orgs_total"], 1)
        self.assertEqual(resp.context["fb_total"], 1)
        self.assertEqual(resp.context["activation"], 50)
        self.assertContains(resp, "Rayhon")
        self.assertContains(resp, "kafe_egasi")
        self.assertContains(resp, "Umumiy ovqatlanish")
        self.assertNotContains(resp, "Maxfiy matn")

    def test_every_period_renders(self):
        self.client.force_login(self.founder)
        for davr in ("kun", "oy", "6oy", "yil", "hammasi"):
            self.assertEqual(self.client.get(self.url, {"davr": davr}).status_code, 200, davr)

    def test_nav_link_only_for_founder(self):
        self.client.force_login(self.owner)
        self.assertNotContains(self.client.get(reverse("dashboard")), self.url)
        self.client.force_login(self.founder)
        self.assertContains(self.client.get(reverse("dashboard")), self.url)

    def test_founder_qil_command(self):
        from io import StringIO
        from django.core.management import call_command
        self.owner.email = "egasi@example.com"
        self.owner.save()
        call_command("founder_qil", "Egasi@Example.com", stdout=StringIO())
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.is_superuser)
        call_command("founder_qil", "egasi@example.com", "--olib-tashlash", stdout=StringIO())
        self.owner.refresh_from_db()
        self.assertFalse(self.owner.is_superuser)


class EmailAuthTests(TestCase):
    """Ro'yxatdan o'tish va kirish: parolsiz. Google yoki emailga keladigan kod."""

    def setUp(self):
        # allauth urinishlar sonini keshda sanaydi; testlar bir-biriga ta'sir qilmasin
        from django.core.cache import cache
        cache.clear()

    @staticmethod
    def _code(xat):
        return xat.subject.rsplit(" ", 1)[-1]

    def _verified_user(self, email="egasi@example.com"):
        from allauth.account.models import EmailAddress
        user = User.objects.create_user(username=email.split("@")[0], email=email)
        user.set_unusable_password()
        user.save()
        EmailAddress.objects.create(user=user, email=email, verified=True, primary=True)
        return user

    def test_signup_page_asks_only_email(self):
        resp = self.client.get(reverse("account_signup"))
        self.assertContains(resp, 'name="email"')
        self.assertNotContains(resp, 'name="username"')
        self.assertNotContains(resp, 'name="password')
        self.assertContains(resp, "Bepul hisob oching")

    def test_signup_sends_code_and_code_activates_account(self):
        from django.core import mail
        resp = self.client.post(reverse("account_signup"), {"email": "yangi@example.com"})
        self.assertRedirects(resp, reverse("account_email_verification_sent"), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)
        xat = mail.outbox[0]
        self.assertEqual(xat.to, ["yangi@example.com"])
        self.assertIn("Tasdiqlash kodi", xat.subject)
        code = self._code(xat)
        self.assertIn(code, xat.body)
        self.assertTrue(any("text/html" in alt[1] for alt in xat.alternatives))

        page = self.client.get(reverse("account_email_verification_sent"))
        self.assertContains(page, "Emailingizni tasdiqlang")
        resp = self.client.post(reverse("account_email_verification_sent"), {"code": code})
        self.assertEqual(resp.status_code, 302)
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 200)
        user = resp.context["user"]
        self.assertEqual(user.email, "yangi@example.com")
        self.assertFalse(user.has_usable_password())

    def test_wrong_signup_code_is_rejected(self):
        self.client.post(reverse("account_signup"), {"email": "yangi@example.com"})
        resp = self.client.post(reverse("account_email_verification_sent"), {"code": "XXXXXX"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_login_page_has_no_password(self):
        resp = self.client.get(reverse("account_login"))
        self.assertContains(resp, "Kabinetga kirish")
        self.assertContains(resp, "Kirish kodini yuborish")
        self.assertNotContains(resp, 'name="password')
        self.assertContains(resp, reverse("account_signup"))

    def test_login_by_email_code(self):
        from django.core import mail
        self._verified_user()
        resp = self.client.post(reverse("account_login"), {"login": "egasi@example.com"})
        self.assertRedirects(resp, reverse("account_confirm_login_code"), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)
        xat = mail.outbox[0]
        self.assertIn("Kirish kodi", xat.subject)
        page = self.client.get(reverse("account_confirm_login_code"))
        self.assertContains(page, "Kirish kodini kiriting")
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        self.client.post(reverse("account_confirm_login_code"), {"code": self._code(xat)})
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_wrong_login_code_keeps_user_out(self):
        self._verified_user()
        self.client.post(reverse("account_login"), {"login": "egasi@example.com"})
        resp = self.client.post(reverse("account_confirm_login_code"), {"code": "XXXX-XXXX"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_unknown_email_gets_no_code(self):
        from django.core import mail
        self.client.post(reverse("account_login"), {"login": "begona@example.com"})
        # Hisob borligini oshkor qilmaslik uchun sahifa bir xil ko'rinadi,
        # lekin kirish kodi o'rniga "bunday hisob yo'q" xati boradi
        self.assertTrue(all("Kirish kodi" not in x.subject for x in mail.outbox))

    def test_google_button_shown_when_configured(self):
        providers = {"google": {"APPS": [{"client_id": "test-id", "secret": "s", "key": ""}],
                                "SCOPE": ["profile", "email"]}}
        with self.settings(SOCIALACCOUNT_PROVIDERS=providers):
            for name in ("account_login", "account_signup"):
                resp = self.client.get(reverse(name))
                self.assertContains(resp, "Google orqali davom etish")
                self.assertContains(resp, "/accounts/google/login/")


class FounderByEmailTests(TestCase):
    def setUp(self):
        from allauth.account.models import EmailAddress
        self.user = User.objects.create_user(username="boss", email="boss@fikrim.uz", password="Kuchli-parol-2026")
        self.address = EmailAddress.objects.create(user=self.user, email="boss@fikrim.uz", verified=True, primary=True)
        self.client.force_login(self.user)
        self.url = reverse("founder_dashboard")

    def test_verified_founder_email_opens_panel(self):
        with self.settings(FOUNDER_EMAILS=["boss@fikrim.uz"]):
            resp = self.client.get(self.url)
            self.assertEqual(resp.status_code, 200)
            self.assertContains(self.client.get(reverse("dashboard")), self.url)

    def test_unverified_founder_email_gets_nothing(self):
        self.address.verified = False
        self.address.save()
        with self.settings(FOUNDER_EMAILS=["boss@fikrim.uz"]):
            self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_other_email_gets_404(self):
        with self.settings(FOUNDER_EMAILS=["boshqa@fikrim.uz"]):
            self.assertEqual(self.client.get(self.url).status_code, 404)
            self.assertNotContains(self.client.get(reverse("dashboard")), self.url)
