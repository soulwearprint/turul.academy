#!/usr/bin/env bash
# Applies v14 (guardianships, child_login_codes) to a throwaway local Postgres with a stand-in auth schema
# and checks grants, cascades and constraints.
#   bash database/tests/test_guardianships.sh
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

PSQL -d postgres <<'SQL'
create role anon nologin; create role authenticated nologin; create role service_role nologin bypassrls;
create schema auth;
create table auth.users (id uuid primary key);
grant usage on schema auth, public to anon, authenticated, service_role;
insert into auth.users values ('00000000-0000-0000-0000-00000000000a'),('00000000-0000-0000-0000-00000000000b');
SQL
PSQL -d postgres -f "$ROOT/database/migrations/v14_guardianships.sql"
PSQL -d postgres -f "$ROOT/database/migrations/v14_guardianships.sql"   # idempotent

PSQL -d postgres <<'SQL'
create function pg_temp.denied(r text, stmt text) returns void language plpgsql as $$
begin
  execute 'set role ' || r;
  begin execute stmt; exception when insufficient_privilege then reset role; return; end;
  reset role;
  raise exception 'NOT DENIED for % : %', r, stmt;
end $$;
create function pg_temp.fails(sqlstate_ text, stmt text) returns void language plpgsql as $$
begin
  begin execute stmt; exception when others then
    if sqlstate = sqlstate_ then return; end if; raise; end;
  raise exception 'DID NOT FAIL: %', stmt;
end $$;

-- browser roles see and change nothing
select pg_temp.denied(r, s) from (values ('anon'),('authenticated')) roles(r),
  (values ('select * from public.guardianships'), ('select * from public.child_login_codes'),
          ('insert into public.guardianships(guardian_id,child_id,consent_text_version) values (''00000000-0000-0000-0000-00000000000a'',''00000000-0000-0000-0000-00000000000b'',''v'')'),
          ('delete from public.child_login_codes')) stmts(s);

-- the backend (service_role) can use them
set role service_role;
insert into public.guardianships(guardian_id, child_id, consent_text_version) values ('00000000-0000-0000-0000-00000000000a','00000000-0000-0000-0000-00000000000b','v1');
insert into public.child_login_codes(child_id, code_hash, login_email) values ('00000000-0000-0000-0000-00000000000b', repeat('a',64), 'child-x@child.invalid');
reset role;

-- constraints
select pg_temp.fails('23514', $$insert into public.guardianships(guardian_id,child_id,consent_text_version) values ('00000000-0000-0000-0000-00000000000a','00000000-0000-0000-0000-00000000000a','v')$$);  -- a user cannot be their own guardian
select pg_temp.fails('23505', $$insert into public.guardianships(guardian_id,child_id,consent_text_version) values ('00000000-0000-0000-0000-00000000000a','00000000-0000-0000-0000-00000000000b','v')$$);  -- one link per pair
select pg_temp.fails('23514', $$update public.child_login_codes set code_hash = 'not-a-hash'$$);
select pg_temp.fails('23505', $$insert into public.child_login_codes(child_id, code_hash, login_email) values ('00000000-0000-0000-0000-00000000000a', repeat('a',64), 'x')$$);  -- code hashes are unique

-- deleting the child's auth user removes the link and the code (the delete-account path relies on this)
delete from auth.users where id = '00000000-0000-0000-0000-00000000000b';
do $$ begin
  if (select count(*) from public.guardianships) <> 0 or (select count(*) from public.child_login_codes) <> 0 then
    raise exception 'rows survived the deletion of the child';
  end if;
end $$;
SQL
echo "OK: v14 tables are backend-only, constrained and cascade with the child"
