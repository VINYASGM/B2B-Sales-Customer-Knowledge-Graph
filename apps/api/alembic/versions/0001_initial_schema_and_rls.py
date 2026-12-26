"""Initial PostgreSQL 17 schema, 4-tier hierarchy, bi-temporal constraints, RLS, audit logs, and DPDP tables.

Revision ID: 0001_initial_schema_and_rls
Revises:
Create Date: 2026-12-26 00:00:00+00:00
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0001_initial_schema_and_rls"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Extensions & Procrastinate isolation schema
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist;")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
    op.execute("CREATE SCHEMA IF NOT EXISTS procrastinate;")

    # 2. 4-Tier Corporate, Tax & Institutional Hierarchy (ADR-0007 / ADR-0010)
    op.execute(
        """
        CREATE TABLE commercial_groups (
            group_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            canonical_name TEXT NOT NULL,
            institution_type TEXT NOT NULL DEFAULT 'corporate',
            resolution_version INTEGER NOT NULL DEFAULT 1,
            contested_review BOOLEAN NOT NULL DEFAULT FALSE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_commercial_groups_tenant ON commercial_groups (tenant_id);
        CREATE INDEX idx_commercial_groups_name_trgm ON commercial_groups USING gin (canonical_name gin_trgm_ops);
        """
    )

    op.execute(
        """
        CREATE TABLE legal_entities (
            entity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            group_id UUID NOT NULL REFERENCES commercial_groups(group_id) ON DELETE RESTRICT,
            legal_name TEXT NOT NULL,
            pan CHAR(10),
            cin CHAR(21),
            epistemic_tier TEXT NOT NULL DEFAULT 'OBSERVED_FACT',
            resolution_version INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_legal_entities_tenant_group ON legal_entities (tenant_id, group_id);
        CREATE INDEX idx_legal_entities_pan ON legal_entities (tenant_id, pan) WHERE pan IS NOT NULL;
        CREATE INDEX idx_legal_entities_cin ON legal_entities (tenant_id, cin) WHERE cin IS NOT NULL;
        CREATE INDEX idx_legal_entities_name_trgm ON legal_entities USING gin (legal_name gin_trgm_ops);
        """
    )

    op.execute(
        """
        CREATE TABLE tax_units (
            tax_unit_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            entity_id UUID NOT NULL REFERENCES legal_entities(entity_id) ON DELETE RESTRICT,
            gstin_or_tan VARCHAR(15) NOT NULL,
            unit_type TEXT NOT NULL CHECK (unit_type IN ('GSTIN', 'TAN')),
            state_code CHAR(2) NOT NULL,
            legacy_state_warning BOOLEAN NOT NULL DEFAULT FALSE,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, gstin_or_tan)
        );
        CREATE INDEX idx_tax_units_tenant_entity ON tax_units (tenant_id, entity_id);
        """
    )

    op.execute(
        """
        CREATE TABLE sites_or_labs (
            site_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            group_id UUID NOT NULL REFERENCES commercial_groups(group_id) ON DELETE RESTRICT,
            tax_unit_id UUID REFERENCES tax_units(tax_unit_id) ON DELETE SET NULL,
            site_name TEXT NOT NULL,
            site_type TEXT NOT NULL CHECK (site_type IN ('plant', 'branch', 'warehouse', 'lab', 'office')),
            territory_id TEXT NOT NULL DEFAULT 'unassigned',
            domain TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_sites_or_labs_tenant_territory ON sites_or_labs (tenant_id, territory_id);
        CREATE INDEX idx_sites_or_labs_name_trgm ON sites_or_labs USING gin (site_name gin_trgm_ops);
        """
    )

    # 3. Immutable Raw Episodes
    op.execute(
        """
        CREATE TABLE raw_episodes (
            episode_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            source_system TEXT NOT NULL,
            source_record_id TEXT NOT NULL,
            ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            raw_payload JSONB NOT NULL,
            payload_hash CHAR(64) NOT NULL,
            connector_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            UNIQUE (tenant_id, source_system, source_record_id, payload_hash)
        );
        CREATE INDEX idx_raw_episodes_tenant_source ON raw_episodes (tenant_id, source_system, ingested_at DESC);
        """
    )

    # 4. Contacts (with DPDP lawful basis, staleness & opt-out)
    op.execute(
        """
        CREATE TABLE contacts (
            contact_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            site_id UUID REFERENCES sites_or_labs(site_id) ON DELETE SET NULL,
            territory_id TEXT NOT NULL DEFAULT 'unassigned',
            canonical_name TEXT NOT NULL,
            primary_email TEXT,
            primary_phone TEXT,
            title TEXT,
            persona TEXT,
            lawful_basis TEXT NOT NULL DEFAULT 'legitimate_interest',
            notice_version TEXT,
            opt_out BOOLEAN NOT NULL DEFAULT FALSE,
            verified_at TIMESTAMPTZ,
            stale BOOLEAN NOT NULL DEFAULT FALSE,
            erased_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE INDEX idx_contacts_tenant_territory ON contacts (tenant_id, territory_id);
        CREATE INDEX idx_contacts_name_trgm ON contacts USING gin (canonical_name gin_trgm_ops);
        """
    )

    # 5. Bi-Temporal Assertions & Graph Edges with btree_gist non-overlapping exclusion + pgvector HNSW (1024 dims)
    op.execute(
        """
        CREATE TABLE assertions (
            assertion_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            subject_id UUID NOT NULL,
            predicate TEXT NOT NULL,
            object_or_value TEXT NOT NULL,
            epistemic_tier TEXT NOT NULL CHECK (epistemic_tier IN ('OBSERVED_FACT', 'SUBJECTIVE_ASSERTION', 'AI_INFERENCE')),
            authority_rank INTEGER NOT NULL DEFAULT 50,
            confidence NUMERIC(4, 3) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
            valid_from TIMESTAMPTZ NOT NULL,
            valid_until TIMESTAMPTZ NOT NULL DEFAULT 'infinity'::timestamptz,
            ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            invalidated_at TIMESTAMPTZ,
            evidence_ids UUID[] NOT NULL,
            prov_agent TEXT NOT NULL,
            prov_activity TEXT NOT NULL,
            resolution_version INTEGER NOT NULL DEFAULT 1,
            territory_id TEXT NOT NULL DEFAULT 'unassigned',
            embedding vector(1024),
            CHECK (valid_until > valid_from),
            CHECK (cardinality(evidence_ids) >= 1)
        );

        ALTER TABLE assertions
            ADD CONSTRAINT excl_assertions_bitemporal_active
            EXCLUDE USING gist (
                tenant_id WITH =,
                subject_id WITH =,
                predicate WITH =,
                tstzrange(valid_from, valid_until, '[)') WITH &&
            )
            WHERE (invalidated_at IS NULL);

        CREATE INDEX idx_assertions_tenant_subject ON assertions (tenant_id, subject_id, valid_from DESC);
        CREATE INDEX idx_assertions_embedding_hnsw ON assertions USING hnsw (embedding vector_cosine_ops)
            WHERE embedding IS NOT NULL;
        """
    )

    op.execute(
        """
        CREATE TABLE graph_edges (
            edge_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            src_id UUID NOT NULL,
            dst_id UUID NOT NULL,
            edge_type TEXT NOT NULL,
            epistemic_tier TEXT NOT NULL CHECK (epistemic_tier IN ('OBSERVED_FACT', 'SUBJECTIVE_ASSERTION', 'AI_INFERENCE')),
            confidence NUMERIC(4, 3) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
            valid_from TIMESTAMPTZ NOT NULL,
            valid_until TIMESTAMPTZ NOT NULL DEFAULT 'infinity'::timestamptz,
            ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            invalidated_at TIMESTAMPTZ,
            evidence_ids UUID[] NOT NULL,
            territory_id TEXT NOT NULL DEFAULT 'unassigned',
            CHECK (valid_until > valid_from),
            CHECK (cardinality(evidence_ids) >= 1)
        );

        ALTER TABLE graph_edges
            ADD CONSTRAINT excl_graph_edges_bitemporal_active
            EXCLUDE USING gist (
                tenant_id WITH =,
                src_id WITH =,
                dst_id WITH =,
                edge_type WITH =,
                tstzrange(valid_from, valid_until, '[)') WITH &&
            )
            WHERE (invalidated_at IS NULL);

        CREATE INDEX idx_graph_edges_tenant_src ON graph_edges (tenant_id, src_id);
        CREATE INDEX idx_graph_edges_tenant_dst ON graph_edges (tenant_id, dst_id);
        """
    )

    # 6. SCIM 2.0 Identity & Territory Tables
    op.execute(
        """
        CREATE TABLE scim_users (
            user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            external_id TEXT NOT NULL,
            user_name TEXT NOT NULL,
            display_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'rep',
            active BOOLEAN NOT NULL DEFAULT TRUE,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, external_id)
        );

        CREATE TABLE scim_groups (
            group_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            external_id TEXT NOT NULL,
            display_name TEXT NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, external_id)
        );

        CREATE TABLE scim_territories (
            assignment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            user_id UUID NOT NULL REFERENCES scim_users(user_id) ON DELETE CASCADE,
            territory_id TEXT NOT NULL,
            assigned_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, user_id, territory_id)
        );
        """
    )

    # 7. DPDP Act 2023 / GDPR Compliance Tables
    op.execute(
        """
        CREATE TABLE suppression_tombstones (
            tombstone_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            identifier_hash CHAR(64) NOT NULL,
            identifier_type TEXT NOT NULL CHECK (identifier_type IN ('email', 'phone', 'pan', 'external_id')),
            reason TEXT NOT NULL,
            erased_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, identifier_hash, identifier_type)
        );

        CREATE TABLE global_suppressions (
            suppression_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            identifier_hash CHAR(64) NOT NULL,
            channel TEXT NOT NULL CHECK (channel IN ('all', 'email', 'whatsapp', 'phone', 'linkedin', 'lead_discovery')),
            source TEXT NOT NULL,
            suppressed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, identifier_hash, channel)
        );

        CREATE TABLE dpdp_notices (
            notice_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            version TEXT NOT NULL,
            language_code VARCHAR(10) NOT NULL,
            section_3c_ii_exempt BOOLEAN NOT NULL DEFAULT FALSE,
            notice_text_sha256 CHAR(64) NOT NULL,
            published_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE (tenant_id, version, language_code)
        );

        CREATE TABLE grievance_requests (
            grievance_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            principal_hash CHAR(64) NOT NULL,
            request_type TEXT NOT NULL CHECK (request_type IN ('access', 'correction', 'erasure', 'withdrawal', 'grievance')),
            status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_review', 'resolved', 'rejected')),
            submitted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            due_at TIMESTAMPTZ NOT NULL,
            resolved_at TIMESTAMPTZ
        );

        CREATE TABLE erasure_jobs (
            erasure_job_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            principal_hash CHAR(64) NOT NULL,
            status TEXT NOT NULL DEFAULT 'scheduled_notice' CHECK (status IN ('scheduled_notice', 'completed', 'cancelled')),
            notice_sent_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            execute_after TIMESTAMPTZ NOT NULL,
            completed_at TIMESTAMPTZ
        );

        -- Strict B2C minor/student partitioning isolated from B2B profiling graphs
        CREATE TABLE minor_student_records (
            record_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            institution_name TEXT NOT NULL,
            parental_consent_verified BOOLEAN NOT NULL DEFAULT FALSE,
            consent_receipt_hash CHAR(64),
            behavioral_tracking_blocked BOOLEAN NOT NULL DEFAULT TRUE CHECK (behavioral_tracking_blocked = TRUE),
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """
    )

    # 8. Monthly-Partitioned INSERT-Only Hash-Chained Security Audit Logs (ADR-0010)
    op.execute(
        """
        CREATE TABLE security_audit_logs (
            audit_id UUID NOT NULL DEFAULT gen_random_uuid(),
            tenant_id TEXT NOT NULL,
            actor_pseudonym CHAR(64) NOT NULL,
            action TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            resource_pseudonym CHAR(64) NOT NULL,
            outcome TEXT NOT NULL,
            metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            prev_hash CHAR(64) NOT NULL,
            row_hash CHAR(64) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (audit_id, created_at)
        ) PARTITION BY RANGE (created_at);

        CREATE TABLE security_audit_logs_default
            PARTITION OF security_audit_logs DEFAULT;

        CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'security_audit_logs is append-only; % is prohibited', TG_OP;
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER trg_security_audit_logs_immutable
            BEFORE UPDATE OR DELETE ON security_audit_logs
            FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_mutation();
        """
    )

    # Revoke mutating privileges from ckg_app if role exists
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ckg_app') THEN
                REVOKE UPDATE, DELETE, TRUNCATE ON security_audit_logs FROM ckg_app;
                GRANT SELECT, INSERT ON security_audit_logs TO ckg_app;
            END IF;
        END
        $$;
        """
    )

    # 9. Native Row-Level Security (FORCE ROW LEVEL SECURITY + SET LOCAL session vars)
    rls_tables = [
        "commercial_groups",
        "legal_entities",
        "tax_units",
        "sites_or_labs",
        "raw_episodes",
        "contacts",
        "assertions",
        "graph_edges",
        "scim_users",
        "scim_groups",
        "scim_territories",
        "suppression_tombstones",
        "global_suppressions",
        "dpdp_notices",
        "grievance_requests",
        "erasure_jobs",
        "minor_student_records",
        "security_audit_logs",
    ]

    for table in rls_tables:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY p_tenant_isolation_{table} ON {table}
                USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), ''))
                WITH CHECK (tenant_id = nullif(current_setting('app.current_tenant_id', true), ''));
            """
        )

    # Additional territory-scoped policy on sites_or_labs, contacts, assertions, graph_edges
    for terr_table in ("sites_or_labs", "contacts", "assertions", "graph_edges"):
        op.execute(
            f"""
            CREATE POLICY p_territory_scope_{terr_table} ON {terr_table}
                AS RESTRICTIVE
                USING (
                    coalesce(nullif(current_setting('app.bypass_territory_scope', true), ''), 'false') = 'true'
                    OR territory_id = 'unassigned'
                    OR territory_id = ANY (
                        string_to_array(coalesce(current_setting('app.current_territories', true), ''), ',')
                    )
                );
            """
        )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_security_audit_logs_immutable ON security_audit_logs;")
    op.execute("DROP FUNCTION IF EXISTS prevent_audit_log_mutation();")
    for table in [
        "security_audit_logs",
        "minor_student_records",
        "erasure_jobs",
        "grievance_requests",
        "dpdp_notices",
        "global_suppressions",
        "suppression_tombstones",
        "scim_territories",
        "scim_groups",
        "scim_users",
        "graph_edges",
        "assertions",
        "contacts",
        "raw_episodes",
        "sites_or_labs",
        "tax_units",
        "legal_entities",
        "commercial_groups",
    ]:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE;")
