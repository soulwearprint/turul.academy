"""export_user_data / delete_user with the database and the auth API stubbed out."""
import asyncio
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("SUPABASE_URL", "http://supabase.invalid")
os.environ.setdefault("SUPABASE_ANON_KEY", "anon")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "service")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fastapi import HTTPException  # noqa: E402
from core import account_data as A  # noqa: E402

UID = "00000000-0000-0000-0000-000000000001"


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


class FakeHttp:
    def __init__(self, status_code):
        self.status_code, self.calls = status_code, []

    async def delete(self, url, **kw):
        self.calls.append(url)
        return FakeResponse(self.status_code)


class ExportTests(unittest.TestCase):
    def test_every_table_is_queried_by_the_users_id_and_pages_are_followed(self):
        seen = []

        async def fake_get(table, params, service=False):
            seen.append((table, params))
            assert service and params[[k for k in params if k in ("id", "user_id")][0]] == f"eq.{UID}"
            if table == "quiz_results" and params["offset"] == 0:
                return [{"id": i} for i in range(A.PAGE)]
            return [{"id": 1}] if table == "user_subjects" else []

        with mock.patch.object(A, "db_get", fake_get):
            out = asyncio.run(A.export_user_data(UID, "a@example.org"))

        self.assertEqual(out["user"], {"id": UID, "email": "a@example.org"})
        self.assertEqual(list(out["tables"]), [t for t, _ in A.USER_TABLES])
        self.assertEqual(len(out["tables"]["quiz_results"]), A.PAGE)   # second (empty) page followed
        self.assertEqual(out["tables"]["user_subjects"], [{"id": 1}])
        self.assertEqual([p["offset"] for t, p in seen if t == "quiz_results"], [0, A.PAGE])

    def test_the_table_list_matches_the_migrations(self):
        root = os.path.join(os.path.dirname(__file__), "..", "..", "database", "migrations")
        parts = []
        for f in sorted(os.listdir(root)):
            with open(os.path.join(root, f), encoding="utf8") as fh:
                parts.append(fh.read())
        sql = " ".join(parts)
        for table, _ in A.USER_TABLES:
            self.assertIn(table, sql, table)


class DeleteTests(unittest.TestCase):
    def run_delete(self, status):
        fake, patches = FakeHttp(status), []

        async def fake_patch(table, params, payload, service=False):
            patches.append((table, params, payload, service))

        with mock.patch.object(A, "http", lambda: fake), mock.patch.object(A, "db_patch", fake_patch):
            asyncio.run(A.delete_user(UID))
        return fake, patches

    def test_blanks_report_comments_then_deletes_the_auth_user(self):
        fake, patches = self.run_delete(200)
        self.assertEqual(patches, [("content_reports", {"user_id": f"eq.{UID}"}, {"comment": None}, True)])
        self.assertEqual(fake.calls, [f"{A.settings.supabase_url}/auth/v1/admin/users/{UID}"])

    def test_already_deleted_is_not_an_error(self):
        self.run_delete(404)

    def test_a_refusal_becomes_a_409(self):
        with self.assertRaises(HTTPException) as cm:
            self.run_delete(500)
        self.assertEqual(cm.exception.status_code, 409)


if __name__ == "__main__":
    unittest.main()
