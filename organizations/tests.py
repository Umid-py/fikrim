from django.test import SimpleTestCase

from core.settings import _db_from_url, _split_csv_env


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

