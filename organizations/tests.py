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
        self.assertContains(resp, reverse("register"))

    def test_home_redirects_signed_in_owner_to_dashboard(self):
        user = User.objects.create_user(username="egasi2", password="Password123!")
        self.client.force_login(user)
        self.assertRedirects(self.client.get(reverse("home")), reverse("dashboard"))

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp["Location"])

    def test_privacy_page(self):
        resp = self.client.get(reverse("privacy"))
        self.assertContains(resp, "IP manzil saqlanmaydi")

    def test_login_and_register_are_in_uzbek(self):
        self.assertContains(self.client.get(reverse("login")), "Foydalanuvchi nomi")
        self.assertContains(self.client.get(reverse("register")), "Parolni tasdiqlang")

    def test_dashboard_lists_orgs_with_category_bar(self):
        user = User.objects.create_user(username="egasi3", password="Password123!")
        org = Organization.objects.create(user=user, name="Rayhon", org_type="kafe", address="Toshkent")
        Feedback.objects.create(organization=org, text="Osh sovuq", category="asosiy")
        self.client.force_login(user)
        resp = self.client.get(reverse("dashboard"))
        self.assertContains(resp, "Rayhon")
        self.assertContains(resp, 'class="cat-asosiy"')
