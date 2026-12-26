-- v12_protect_consent_fields — consent and age fields can only be written by the backend.
--
-- Same hole v8 closed for `role`: user_profiles_own (FOR ALL USING auth.uid() = id) plus the
-- table-wide grants let any signed-in user INSERT/UPDATE their own profile row through
-- PostgREST with the public anon key, every column included. That means anyone could set
-- their own `parental_consent_at`, or change `birth_year` / `parent_email` to dodge the
-- under-13 rule in backend/routes/account.py. A consent record that the person it is about
-- can write is no record. From now on only the service role (the trusted backend, which
-- applies the under-13 check) or direct SQL may change these three columns; end-user
-- requests may not set them on INSERT and may not change them on UPDATE.
-- Raises (SQLSTATE 42501) instead of silently ignoring, so a client bug is visible.
CREATE OR REPLACE FUNCTION public.protect_consent_fields() RETURNS trigger
LANGUAGE plpgsql SET search_path = public AS $$
BEGIN
  IF coalesce(auth.role(), '') IN ('authenticated', 'anon') THEN
    IF TG_OP = 'INSERT' THEN
      IF NEW.parental_consent_at IS NOT NULL
         OR NEW.parent_email IS NOT NULL
         OR NEW.birth_year IS NOT NULL THEN
        RAISE EXCEPTION 'consent and age fields can only be set by the server' USING ERRCODE = '42501';
      END IF;
    ELSIF NEW.parental_consent_at IS DISTINCT FROM OLD.parental_consent_at
       OR NEW.parent_email        IS DISTINCT FROM OLD.parent_email
       OR NEW.birth_year          IS DISTINCT FROM OLD.birth_year THEN
      RAISE EXCEPTION 'consent and age fields can only be changed by the server' USING ERRCODE = '42501';
    END IF;
  END IF;
  RETURN NEW;
END $$;

DROP TRIGGER IF EXISTS user_profiles_protect_consent ON public.user_profiles;
CREATE TRIGGER user_profiles_protect_consent
  BEFORE INSERT OR UPDATE ON public.user_profiles
  FOR EACH ROW EXECUTE FUNCTION public.protect_consent_fields();
