-- v14_guardianships — parent-created child accounts.
--
-- A child is a separate Supabase Auth user (own auth.users + user_profiles row, own progress) created by
-- a parent through the backend. Nothing here makes the child a "sub-profile" of the parent: the link is
-- this table, and the backend checks it before a parent sees or changes anything of the child's.
--
-- guardianships       who may act for which child, when consent was given (and which text version),
--                     whether it was withdrawn (login suspended) or the link ended (handover at 16).
-- child_login_codes   how a child signs in: a keyed hash (HMAC with a server secret) of the login code,
--                     and the synthetic email the backend signs the child in with. The code itself is
--                     never stored; the child's Auth password is derived from it (see backend/core/child_codes.py).
--
-- Backend-only tables (same pattern as media_refs / narration_audio): RLS on, no client policies, no
-- grants for anon/authenticated; the API reads and writes them with the service role.

CREATE TABLE IF NOT EXISTS public.guardianships (
  id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  guardian_id           uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  child_id              uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  consent_at            timestamptz NOT NULL DEFAULT now(),
  consent_text_version  text NOT NULL,
  consent_withdrawn_at  timestamptz,
  ended_at              timestamptz,
  created_at            timestamptz NOT NULL DEFAULT now(),
  CHECK (guardian_id <> child_id),
  UNIQUE (guardian_id, child_id)
);
CREATE INDEX IF NOT EXISTS guardianships_guardian ON public.guardianships(guardian_id) WHERE ended_at IS NULL;
CREATE INDEX IF NOT EXISTS guardianships_child ON public.guardianships(child_id) WHERE ended_at IS NULL;

CREATE TABLE IF NOT EXISTS public.child_login_codes (
  child_id     uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  code_hash    text NOT NULL UNIQUE CHECK (code_hash ~ '^[0-9a-f]{64}$'),
  login_email  text NOT NULL,
  created_at   timestamptz NOT NULL DEFAULT now(),
  rotated_at   timestamptz
);

ALTER TABLE public.guardianships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.child_login_codes ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.guardianships, public.child_login_codes FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.guardianships, public.child_login_codes TO service_role;
