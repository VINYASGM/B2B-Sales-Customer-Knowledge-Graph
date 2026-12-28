-- Postgres 17 Role & Extension Initialization (ADR-0010)
-- Executed on fresh database cluster init by postgres superuser / owner.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Dedicated Procrastinate schema (excluded from Alembic autogenerate)
CREATE SCHEMA IF NOT EXISTS procrastinate;

-- Least-privilege runtime application role (NOBYPASSRLS enforced for native RLS)
DO $$
DECLARE
    app_user TEXT := coalesce(nullif(current_setting('app.ckg_app_user', true), ''), 'ckg_app');
    app_pass TEXT := coalesce(nullif(current_setting('app.ckg_app_password', true), ''), 'ckg_app_dev_only');
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = app_user) THEN
        EXECUTE format(
            'CREATE ROLE %I WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',
            app_user,
            app_pass
        );
    ELSE
        EXECUTE format('ALTER ROLE %I WITH NOBYPASSRLS NOSUPERUSER', app_user);
    END IF;
END
$$;

GRANT USAGE ON SCHEMA public TO ckg_app;
GRANT USAGE, CREATE ON SCHEMA procrastinate TO ckg_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO ckg_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO ckg_app;
