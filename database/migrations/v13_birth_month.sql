-- v13_birth_month — month of birth, so the age (and the 16th birthday) can be worked out.
--
-- Only birth_year was stored, which is off by up to a year in either direction. The backend
-- (POST /api/account/me/birth-date) is the only writer; like the other consent/age columns the
-- column is refused to end-user REST requests by the v12 trigger, which this migration widens.
ALTER TABLE public.user_profiles
  ADD COLUMN IF NOT EXISTS birth_month smallint CHECK (birth_month BETWEEN 1 AND 12);

CREATE OR REPLACE FUNCTION public.protect_consent_fields() RETURNS trigger
LANGUAGE plpgsql SET search_path = public AS $$
BEGIN
  IF coalesce(auth.role(), '') IN ('authenticated', 'anon') THEN
    IF TG_OP = 'INSERT' THEN
      IF NEW.parental_consent_at IS NOT NULL
         OR NEW.parent_email IS NOT NULL
         OR NEW.birth_year IS NOT NULL
         OR NEW.birth_month IS NOT NULL THEN
        RAISE EXCEPTION 'consent and age fields can only be set by the server' USING ERRCODE = '42501';
      END IF;
    ELSIF NEW.parental_consent_at IS DISTINCT FROM OLD.parental_consent_at
       OR NEW.parent_email        IS DISTINCT FROM OLD.parent_email
       OR NEW.birth_year          IS DISTINCT FROM OLD.birth_year
       OR NEW.birth_month         IS DISTINCT FROM OLD.birth_month THEN
      RAISE EXCEPTION 'consent and age fields can only be changed by the server' USING ERRCODE = '42501';
    END IF;
  END IF;
  RETURN NEW;
END $$;
-- The trigger from v12 keeps pointing at this function; nothing else to re-create.
-- The table-wide grants already cover the new column.
