"""Parent/child endpoints and the child login, with the database and the Auth API stubbed out."""
import asyncio
import os
import sys
import unittest
from datetime import date
from unittest import mock

os.environ.setdefault("SUPABASE_URL", "http://supabase.invalid")
os.environ.setdefault("SUPABASE_ANON_KEY", "anon")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "service")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fastapi import HTTPException  # noqa: E402
from core import child_codes, family as F  # noqa: E402
from core.auth import SupabaseUser  # noqa: E402
from routes import child as child_route, family as fam  # noqa: E402

PARENT = SupabaseUser(id="p1", email="szulo@example.org", email_confirmed=True)
NOW = date.today()


def run(coro):
    return asyncio.run(coro)


class Db:
    """Records writes; `rows` maps table -> list returned by db_get (filters are not applied)."""
    def __init__(self, rows=None, fail_on=None):
        self.rows, self.posts, self.patches, self.fail_on = rows or {}, [], [], fail_on

    async def get(self, table, params, **kw):
        return self.rows.get(table, [])

    async def post(self, table, payload, **kw):
        if table == self.fail_on:
            raise RuntimeError("boom")
        self.posts.append((table, payload))
        return payload

    async def patch(self, table, params, payload, **kw):
        self.patches.append((table, params, payload))
        return [payload]


def patched(db, extra=None):
    stack = [
        mock.patch.object(F, "db_get", db.get), mock.patch.object(fam, "db_get", db.get),
        mock.patch.object(fam, "db_post", db.post), mock.patch.object(fam, "db_patch", db.patch),
        mock.patch.object(F.settings, "child_code_pepper", "test-pepper"),
    ] + (extra or [])
    return stack


class With:
    def __init__(self, patches): self.patches = patches
    def __enter__(self): [p.start() for p in self.patches]
    def __exit__(self, *a): mock.patch.stopall()


def child_body(**kw):
    base = dict(nickname="Panni", grade=6, birth_year=NOW.year - 11, birth_month=1, consent=True,
                consent_text_version=F.CONSENT_TEXT_VERSION)
    base.update(kw)
    return fam.NewChild(**base)


class GuardianshipTests(unittest.TestCase):
    def test_unknown_child_is_404(self):
        with With(patched(Db({"guardianships": []}))):
            with self.assertRaises(HTTPException) as cm:
                run(F.require_guardianship("p1", "c1"))
        self.assertEqual(cm.exception.status_code, 404)

    def test_active_link_is_returned(self):
        with With(patched(Db({"guardianships": [{"id": "g"}]}))):
            self.assertEqual(run(F.require_guardianship("p1", "c1")), {"id": "g"})


class AddChildTests(unittest.TestCase):
    def add(self, body, user=PARENT, db=None, created=None):
        db = db or Db({"guardianships": []})
        calls = created if created is not None else []

        async def create(email, password):
            calls.append((email, password))
            return "c1"

        deleted = []

        async def delete(uid):
            deleted.append(uid)

        extra = [mock.patch.object(fam, "auth_admin_create_user", create), mock.patch.object(fam, "delete_user", delete)]
        with With(patched(db, extra)):
            try:
                return run(fam.add_child(body, user)), db, calls, deleted
            except HTTPException as e:
                return e, db, calls, deleted

    def test_creates_account_profile_link_and_code(self):
        out, db, calls, deleted = self.add(child_body())
        self.assertEqual(out["child"], {"id": "c1", "display_name": "Panni"})
        code = child_codes.normalize(out["code"])
        self.assertTrue(code)
        self.assertEqual([t for t, _ in db.posts], ["user_profiles", "guardianships", "child_login_codes"])
        profile = dict(db.posts)["user_profiles"]
        self.assertEqual((profile["id"], profile["parent_email"]), ("c1", "szulo@example.org"))
        self.assertIsNotNone(profile["parental_consent_at"])
        self.assertEqual(dict(db.posts)["guardianships"]["consent_text_version"], F.CONSENT_TEXT_VERSION)
        stored = dict(db.posts)["child_login_codes"]
        self.assertEqual(stored["code_hash"], child_codes.code_hash("test-pepper", code))
        self.assertEqual(calls[0][1], child_codes.auth_password("test-pepper", code))
        self.assertEqual(calls[0][0], stored["login_email"])
        self.assertNotIn(code, repr(db.posts))   # the code itself is never stored
        self.assertEqual(deleted, [])

    def test_refusals(self):
        cases = {
            "unconfirmed parent": (child_body(), SupabaseUser("p1", "a@b.hu", False), 403),
            "no consent": (child_body(consent=False), PARENT, 422),
            "stale consent text": (child_body(consent_text_version="old"), PARENT, 409),
            "blank nickname": (child_body(nickname="  "), PARENT, 422),
            "bad grade": (child_body(grade=20), PARENT, 422),
            "future birth": (child_body(birth_year=NOW.year + 1), PARENT, 422),
            "already 16": (child_body(birth_year=NOW.year - 20), PARENT, 422),
        }
        for name, (body, user, status) in cases.items():
            out, db, calls, _ = self.add(body, user)
            self.assertIsInstance(out, HTTPException, name)
            self.assertEqual(out.status_code, status, name)
            self.assertEqual((db.posts, calls), ([], []), name)   # nothing created

    def test_a_child_account_cannot_add_children(self):
        out, *_ = self.add(child_body(), db=Db({"guardianships": [{"id": "g"}]}))
        self.assertEqual(out.status_code, 403)

    def test_no_pepper_means_503(self):
        db = Db({"guardianships": []})
        with With(patched(db)):
            with mock.patch.object(F.settings, "child_code_pepper", ""):
                with self.assertRaises(HTTPException) as cm:
                    run(fam.add_child(child_body(), PARENT))
        self.assertEqual(cm.exception.status_code, 503)

    def test_cleanup_deletes_the_half_made_child(self):
        db = Db({"guardianships": []}, fail_on="child_login_codes")
        deleted = []

        async def create(email, password): return "c1"
        async def delete(uid): deleted.append(uid)

        extra = [mock.patch.object(fam, "auth_admin_create_user", create), mock.patch.object(fam, "delete_user", delete)]
        with With(patched(db, extra)):
            with self.assertRaises(RuntimeError):
                run(fam.add_child(child_body(), PARENT))
        self.assertEqual(deleted, ["c1"])


class ConsentAndResetTests(unittest.TestCase):
    def test_withdraw_suspends_and_clears_the_consent_date(self):
        db = Db({"guardianships": [{"id": "g", "consent_withdrawn_at": None}]})
        with With(patched(db)):
            out = run(fam.set_consent("c1", fam.Consent(granted=False), PARENT))
        self.assertEqual(out["suspended"], True)
        self.assertIn(("user_profiles", {"id": "eq.c1"}, {"parental_consent_at": None}), db.patches)
        self.assertIsNotNone(db.patches[0][2]["consent_withdrawn_at"])

    def test_granting_again_needs_the_current_text(self):
        db = Db({"guardianships": [{"id": "g"}]})
        with With(patched(db)):
            with self.assertRaises(HTTPException) as cm:
                run(fam.set_consent("c1", fam.Consent(granted=True, consent_text_version="old"), PARENT))
        self.assertEqual(cm.exception.status_code, 409)

    def test_reset_code_changes_password_then_hash(self):
        db, order = Db({"guardianships": [{"id": "g"}]}), []

        async def setpw(uid, pw): order.append(("pw", uid, pw))
        async def patch(table, params, payload, **kw): order.append(("patch", table, payload))

        extra = [mock.patch.object(fam, "auth_admin_set_password", setpw), mock.patch.object(fam, "db_patch", patch)]
        with With(patched(db, extra)):
            out = run(fam.reset_code("c1", PARENT))
        code = child_codes.normalize(out["code"])
        self.assertEqual(order[0], ("pw", "c1", child_codes.auth_password("test-pepper", code)))
        self.assertEqual(order[1][2]["code_hash"], child_codes.code_hash("test-pepper", code))

    def test_someone_elses_child_is_404_everywhere(self):
        db = Db({"guardianships": []})
        with With(patched(db)):
            for call in (fam.reset_code("c1", PARENT), fam.child_summary("c1", PARENT),
                         fam.set_consent("c1", fam.Consent(granted=False), PARENT),
                         fam.export_child("c1", PARENT), fam.delete_child("c1", "DELETE", PARENT)):
                with self.assertRaises(HTTPException) as cm:
                    run(call)
                self.assertEqual(cm.exception.status_code, 404)

    def test_delete_needs_the_confirm_word(self):
        db = Db({"guardianships": [{"id": "g"}]})
        with With(patched(db)):
            with self.assertRaises(HTTPException) as cm:
                run(fam.delete_child("c1", "", PARENT))
        self.assertEqual(cm.exception.status_code, 422)


class SummaryTests(unittest.TestCase):
    def test_totals_only(self):
        out = F.summarise(
            {"id": "c1", "display_name": "Panni", "grade": 6, "birth_year": 2015, "birth_month": 1, "parent_email": "x"},
            {"level": 3, "total_xp": 120, "streak_days": 2},
            [{"date": "2026-12-26", "seconds_spent": 600}, {"date": "2026-11-01", "seconds_spent": 300}],
            [{"topic_id": "t1"}, {"topic_id": "t1"}, {"topic_id": "t2"}],
            [{"topic_id": "t1", "score": 60}, {"topic_id": "t1", "score": 90}, {"topic_id": "t3", "score": None}],
            {"t1": "Ókor", "t2": "Középkor"}, date(2026, 12, 26), suspended=False)
        self.assertEqual(out["child"], {"id": "c1", "display_name": "Panni", "grade": 6, "birth_year": 2015, "birth_month": 1})
        self.assertEqual((out["total_seconds"], out["last7_seconds"]), (900, 600))
        self.assertEqual((out["completed_lessons"], out["quizzes_taken"], out["quiz_average"]), (3, 3, 75))
        self.assertEqual([(t["title"], t["lessons_completed"], t["best_score"]) for t in out["topics"]],
                         [("Középkor", 1, None), ("Ókor", 2, 90)])
        self.assertNotIn("answers", repr(out))
        self.assertNotIn("parent_email", repr(out))

    def test_empty_child(self):
        out = F.summarise({"id": "c1"}, None, [], [], [], {}, date(2026, 12, 26), suspended=True)
        self.assertEqual((out["level"], out["total_xp"], out["quiz_average"], out["topics"], out["suspended"]),
                         (1, 0, None, [], True))


class ChildLoginTests(unittest.TestCase):
    CODE = "ABCDE23456"

    def login(self, code, rows, link, status=200, key="1.2.3.4"):
        class Resp:
            status_code = status
            def json(self_inner): return {"access_token": "at", "refresh_token": "rt", "expires_in": 3600, "user": {"id": "c1"}, "secret": "no"}

        class Http:
            def __init__(self): self.sent = None
            async def post(self_inner, url, **kw):
                self_inner.sent = (url, kw)
                return Resp()

        h, req = Http(), mock.Mock(headers={"x-forwarded-for": key}, client=None)

        async def get(table, params, **kw): return rows

        async def guardian(cid): return link

        with mock.patch.object(F.settings, "child_code_pepper", "test-pepper"), \
             mock.patch.object(child_route, "db_get", get), mock.patch.object(child_route, "http", lambda: h), \
             mock.patch.object(child_route, "active_guardianship_of", guardian):
            try:
                return run(child_route.child_login(child_route.CodeLogin(code=code), req)), h
            except HTTPException as e:
                return e, h

    def setUp(self):
        child_route.limiter = child_route.FailureLimiter(8, 600)

    def test_good_code_returns_a_session_and_no_extras(self):
        out, h = self.login("abcde-23456", [{"child_id": "c1", "login_email": "child-x@child.invalid"}], {"consent_withdrawn_at": None})
        self.assertEqual(set(out), {"access_token", "refresh_token", "expires_in", "expires_at", "token_type"})
        self.assertEqual(h.sent[1]["json"], {"email": "child-x@child.invalid", "password": child_codes.auth_password("test-pepper", self.CODE)})

    def test_wrong_codes_are_401_and_get_rate_limited(self):
        for i in range(8):
            out, _ = self.login("ZZZZZ-ZZZZZ", [], None)
            self.assertEqual(out.status_code, 401)
        out, _ = self.login("ZZZZZ-ZZZZZ", [], None)
        self.assertEqual(out.status_code, 429)
        out, _ = self.login("ZZZZZ-ZZZZZ", [], None, key="9.9.9.9")   # another client is not affected
        self.assertEqual(out.status_code, 401)

    def test_malformed_code_counts_as_a_failure_without_a_lookup(self):
        out, _ = self.login("nope", [{"child_id": "c1", "login_email": "x"}], {"consent_withdrawn_at": None})
        self.assertEqual(out.status_code, 401)

    def test_paused_account_is_refused(self):
        out, _ = self.login(self.CODE, [{"child_id": "c1", "login_email": "x"}], {"consent_withdrawn_at": "2026-12-26"})
        self.assertEqual(out.status_code, 403)

    def test_ended_guardianship_cannot_use_the_code(self):
        out, _ = self.login(self.CODE, [{"child_id": "c1", "login_email": "x"}], None)
        self.assertEqual(out.status_code, 401)


if __name__ == "__main__":
    unittest.main()
