import io
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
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



