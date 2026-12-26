#!/usr/bin/env bash
# Runs v12 (and v8's role trigger for company) on a throwaway local Postgres with a minimal
# stand-in for Supabase's auth schema. Needs postgres binaries (e.g. /usr/lib/postgresql/16/bin).
#   bash database/tests/test_protect_consent_fields.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PGBIN="${PGBIN:-$(ls -d /usr/lib/postgresql/*/bin | tail -1)}"
DIR="$(mktemp -d)"; PORT=54329
if [ "$(id -u)" = 0 ]; then
  chown postgres "$DIR"; RUN() { su postgres -c "$*"; }
else RUN() { bash -c "$*"; }; fi
cleanup() { RUN "'$PGBIN/pg_ctl' -D '$DIR/data' -m immediate stop" >/dev/null 2>&1 || true; rm -rf "$DIR"; }
trap cleanup EXIT
RUN "'$PGBIN/initdb' -D '$DIR/data' -A trust >/dev/null"
RUN "'$PGBIN/pg_ctl' -D '$DIR/data' -o \"-c listen_addresses='' -p $PORT -k $DIR\" -l '$DIR/log' -w start >/dev/null"
PSQL() { RUN "'$PGBIN/psql' -h '$DIR' -p $PORT -U postgres -v ON_ERROR_STOP=1 -q -X $*"; }

# Stand-in for Supabase: auth.users, auth.role() reading the JWT role claim, and the roles.
PSQL -d postgres <<'SQL'
create role anon nologin; create role authenticated nologin; create role service_role nologin;
create schema auth;
create table auth.users (id uuid primary key);
create function auth.role() returns text language sql stable as
  $$ select nullif(current_setting('request.jwt.claim.role', true), '') $$;
grant usage on schema auth to anon, authenticated, service_role;
grant usage on schema public to anon, authenticated, service_role;
create table public.user_profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  role text default 'student', display_name text, birth_year int, parent_email text,
  parental_consent_at timestamptz
);
grant select, insert, update, delete on public.user_profiles to authenticated, service_role;
insert into auth.users values ('00000000-0000-0000-0000-000000000001'),('00000000-0000-0000-0000-000000000002'),('00000000-0000-0000-0000-000000000003');
SQL
# Only the role trigger from v8 (the rest of v8 needs the content tables), then v12.
PSQL -d postgres <<SQL
$(sed -n '/^CREATE OR REPLACE FUNCTION public.protect_user_role/,/^  FOR EACH ROW EXECUTE FUNCTION public.protect_user_role();/p' "$ROOT/database/migrations/v8_content_reports.sql")
SQL
PSQL -d postgres -f "$ROOT/database/migrations/v12_protect_consent_fields.sql"
PSQL -d postgres -f "$ROOT/database/migrations/v12_protect_consent_fields.sql"   # idempotent
PSQL -d postgres -f "$ROOT/database/migrations/v13_birth_month.sql"
PSQL -d postgres -f "$ROOT/database/migrations/v13_birth_month.sql"   # idempotent

PSQL -d postgres <<'SQL'
-- helper: expect a statement to fail with 42501 as the given role
create function pg_temp.denied(r text, stmt text) returns void language plpgsql as $$
begin
  perform set_config('request.jwt.claim.role', r, false);
  execute 'set role ' || r;
  begin execute stmt; exception when insufficient_privilege then reset role; return; end;
  reset role;
  raise exception 'NOT DENIED for % : %', r, stmt;
end $$;
create function pg_temp.allowed(r text, stmt text) returns void language plpgsql as $$
begin
  perform set_config('request.jwt.claim.role', r, false);
  execute 'set role ' || r;
  execute stmt; reset role;
end $$;

-- backend (service_role) may write everything
select pg_temp.allowed('service_role', $$insert into public.user_profiles(id,birth_year,parent_email,parental_consent_at)
  values ('00000000-0000-0000-0000-000000000001', 2015, 'p@example.org', now())$$);
select pg_temp.allowed('service_role', $$update public.user_profiles set birth_year = 2014, parent_email = 'q@example.org',
  parental_consent_at = null where id = '00000000-0000-0000-0000-000000000001'$$);

-- a signed-in user may not set them on INSERT ...
select pg_temp.denied('authenticated', $$insert into public.user_profiles(id,birth_year) values ('00000000-0000-0000-0000-000000000002', 2000)$$);
select pg_temp.denied('authenticated', $$insert into public.user_profiles(id,parental_consent_at) values ('00000000-0000-0000-0000-000000000002', now())$$);
select pg_temp.denied('anon', $$insert into public.user_profiles(id,parent_email) values ('00000000-0000-0000-0000-000000000002', 'x@example.org')$$);
-- ... but a plain row insert and harmless updates still work
select pg_temp.allowed('authenticated', $$insert into public.user_profiles(id,display_name) values ('00000000-0000-0000-0000-000000000002', 'Panni')$$);
select pg_temp.allowed('authenticated', $$update public.user_profiles set display_name = 'Panna' where id = '00000000-0000-0000-0000-000000000002'$$);
select pg_temp.allowed('authenticated', $$update public.user_profiles set birth_year = birth_year where id = '00000000-0000-0000-0000-000000000001'$$);

-- ... and may not change them on UPDATE
select pg_temp.denied('authenticated', $$update public.user_profiles set parental_consent_at = now() where id = '00000000-0000-0000-0000-000000000002'$$);
select pg_temp.denied('authenticated', $$update public.user_profiles set birth_year = 1990 where id = '00000000-0000-0000-0000-000000000001'$$);
select pg_temp.denied('authenticated', $$update public.user_profiles set parent_email = null where id = '00000000-0000-0000-0000-000000000001'$$);
select pg_temp.denied('anon', $$update public.user_profiles set parent_email = 'z@example.org' where id = '00000000-0000-0000-0000-000000000002'$$);
-- birth_month (v13) is covered too
select pg_temp.allowed('service_role', $$update public.user_profiles set birth_month = 5 where id = '00000000-0000-0000-0000-000000000001'$$);
select pg_temp.denied('authenticated', $$update public.user_profiles set birth_month = 6 where id = '00000000-0000-0000-0000-000000000001'$$);
select pg_temp.denied('authenticated', $$insert into public.user_profiles(id,birth_month) values ('00000000-0000-0000-0000-000000000003', 3)$$);
select pg_temp.denied('authenticated', $$update public.user_profiles set birth_month = 13 where id = '00000000-0000-0000-0000-000000000002'$$);  -- trigger or CHECK, either way refused
-- the CHECK itself rejects an impossible month even for the backend
select set_config('request.jwt.claim.role', 'service_role', false);
do $$ begin
  begin update public.user_profiles set birth_month = 13 where id = '00000000-0000-0000-0000-000000000001';
  exception when check_violation then return; end;
  raise exception 'CHECK did not reject birth_month 13';
end $$;
-- v8's role trigger still works next to it
select pg_temp.denied('authenticated', $$update public.user_profiles set role = 'admin' where id = '00000000-0000-0000-0000-000000000002'$$);
SQL
echo "OK: consent/age fields are server-only; v12/v13 are idempotent"
