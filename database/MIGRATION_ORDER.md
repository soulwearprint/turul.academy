# Turul Academy — Migration Order

Apply migrations in order via Supabase SQL Editor.
Supabase project: https://tqsrwhvvghryycgsxfsj.supabase.co

## Applied

| Version | File | Description | Status |
|---|---|---|---|
| v1 | v1_foundation.sql | Core schema: curriculum, lessons, quiz, progress, gamification, RLS, grants | ⬜ pending |
| v7 | v7_study_stats_badges.sql | NAT time tracking (accumulated + per mode), daily study seconds, `nat_quiz_attempts` log (backfilled), unique badges, card-count view, atomic increment RPCs | ✅ applied 2026-09-24 |
| v8 | v8_content_reports.sql | `content_reports` („Hibát találtál?” queue) + trigger stopping users from changing their own `role` (was self-promotable to admin via REST) | ✅ applied 2026-09-28 |
| v9 | v9_content_edit_history.sql | `content_edits` log (before/after/who/when) + `edit_content_card` RPC: reviewer card edits are compare-and-set, logged in the same transaction, and undoable | ✅ applied 2026-09-29 |
| v10 | v10_media_refs.sql | `media_refs` licence/review trail for images on „visual” cards (backend-only, RLS on, service_role grants) | ✅ applied 2026-09-29 |
| v11 | v11_narration_audio.sql | `narration_audio` (text hash → mp3 path) + public Storage bucket `content-audio` for „Felolvasás” audio files (backend-only, RLS on, service_role grants) | ⬜ pending — apply before running `generate_audio.py` |
| v12 | v12_protect_consent_fields.sql | Trigger: `parental_consent_at`, `parent_email`, `birth_year` can only be written by the backend (service role) or SQL; user REST requests are refused (42501). Test: `bash database/tests/test_protect_consent_fields.sh` | ✅ applied 2026-12-26 |
| v13 | v13_birth_month.sql | `birth_month` column (CHECK 1-12) on `user_profiles`; widens the v12 trigger so end users cannot write it either. Apply **after v12**, before deploying the backend/frontend of the age prompt. Test: same script as v12 | ✅ applied 2026-12-26 |
| v14 | v14_guardianships.sql | `guardianships` (parent ↔ child link, consent version, withdrawn/ended) and `child_login_codes` (keyed hash of the login code + synthetic login email). Backend-only: RLS on, no browser grants. Test: `bash database/tests/test_guardianships.sh` | ⬜ pending — not applied; needs `CHILD_CODE_PEPPER` set on the backend first |

## Rules

- Never edit an applied migration — create a new version instead
- Always include RLS policies AND explicit GRANTs in every new table
- Naming: `v{N}_{description}.sql`
- Update this file when applying each migration
