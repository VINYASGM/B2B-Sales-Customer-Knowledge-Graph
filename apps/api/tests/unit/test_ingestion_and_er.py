"""Unit tests for P2 ingestion, Indian statutory normalizer, reversible ER, and Procrastinate workers.

Compatible with both `uv run pytest tests/unit/test_ingestion_and_er.py` and stdlib `python -m unittest`.
Mocks are used strictly at external integration boundaries (DB AsyncSession, P1 hooks, optional packages).
"""
from __future__ import annotations

import json
import sys
import tempfile
import types
import unittest
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

API_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = API_ROOT.parents[1]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.er import (
    CONTESTED_BANNER_TEXT,
    EntityMatcher,
    EntityRecord,
    OptionalDependencyError,
    ResolutionRegistry,
    SegregationOfDutiesError,
    SharedEmailBlacklist,
    build_blocking_keys,
    canonicalize_company_name,
    compute_gstin_check_digit,
    extract_email_domain,
    extract_pan_from_gstin,
    generate_candidate_pairs,
    generate_candidate_pairs_duckdb,
    link_records_with_splink,
    normalize_email,
    normalize_indian_phone,
    parse_cin,
    resolve_survivorship,
    validate_gstin,
    validate_pan,
)
from app.ingestion import (
    AirgappedViolationError,
    BaseConnector,
    ConnectorHealth,
    GhostErasureGuard,
    IngestionPipeline,
    IngestionValidationError,
    InMemoryEpisodeStore,
    PostgresEpisodeRepository,
    RawEpisode,
    TallyPrimeConnector,
    build_default_replay_connectors,
    canonical_payload_hash,
    parse_shadow_content,
    parse_shadow_file,
    resolve_airgapped_mode,
)
from app.workers import (
    TASK_CASCADE_UNMERGE_INVALIDATION,
    TASK_INGEST_EPISODE_BATCH,
    TASK_RUN_ENTITY_RESOLUTION,
    build_procrastinate_app,
    cascade_unmerge_invalidation,
    defer_job_in_session,
    enqueue_cascade_unmerge_invalidation,
    enqueue_entity_resolution,
    enqueue_ingest_episode_batch,
    ingest_episode_batch,
    run_entity_resolution,
)


class _StubSuppressionChecker:
    """Test double matching P1's UnifiedSuppressionStore protocol."""

    def __init__(self, tombstoned: set[tuple[str, str, str]] | None = None) -> None:
        self._tombstoned = {(t, i.strip().lower(), ty) for t, i, ty in (tombstoned or set())}

    def is_tombstoned(self, *, tenant_id: str, identifier: str, identifier_type: str) -> bool:
        return (tenant_id, identifier.strip().lower(), identifier_type) in self._tombstoned

    def is_suppressed(
        self,
        *,
        tenant_id: str,
        identifier: str,
        identifier_type: str,
        channel: str = "email",
    ) -> bool:
        del channel
        return self.is_tombstoned(
            tenant_id=tenant_id, identifier=identifier, identifier_type=identifier_type
        )


def _make_gstin(prefix14: str) -> str:
    return prefix14 + compute_gstin_check_digit(prefix14)


def _make_record(
    xref_id: str,
    name: str,
    *,
    tenant_id: str = "tenant-in-01",
    source_system: str = "hubspot",
    pan: str | None = None,
    gstin: str | None = None,
    cin: str | None = None,
    email: str | None = None,
    domain: str | None = None,
    phone: str | None = None,
    city: str | None = None,
    payment_terms: str | None = None,
    recorded_at: str = "2026-12-10T10:00:00Z",
    epistemic_tier: str = "OBSERVED_FACT",
) -> EntityRecord:
    return EntityRecord(
        xref_id=xref_id,
        tenant_id=tenant_id,
        source_system=source_system,
        source_record_id=f"src-{xref_id}",
        episode_id=f"ep-{xref_id}",
        name=name,
        pan=pan,
        gstin=gstin,
        cin=cin,
        email=email,
        domain=domain,
        phone=phone,
        city=city,
        payment_terms=payment_terms,
        recorded_at=recorded_at,
        epistemic_tier=epistemic_tier,
    )


class TestIngestion(unittest.TestCase):
    def test_raw_episode_is_immutable_and_hash_is_order_independent(self) -> None:
        p1 = {"b": 2, "a": {"y": 1, "x": 0}}
        p2 = {"a": {"x": 0, "y": 1}, "b": 2}
        e1 = RawEpisode.create(
            tenant_id="tenant-1",
            source_system="Tally_Prime",
            source_record_id="INV-1",
            raw_payload=p1,
        )
        e2 = RawEpisode.create(
            tenant_id="tenant-1",
            source_system="tally_prime",
            source_record_id="INV-1",
            raw_payload=p2,
        )
        self.assertEqual(e1.payload_hash, e2.payload_hash)
        self.assertEqual(e1.idempotency_key, e2.idempotency_key)
        self.assertEqual(len(e1.payload_hash), 64)

        # Mutating caller dict must not mutate stored episode snapshot
        p1["b"] = 999
        self.assertEqual(e1.raw_payload["b"], 2)

        # Regression (#5): nested dicts and lists must be deeply immutable at runtime
        ep_nested = RawEpisode.create(
            tenant_id="tenant-1",
            source_system="tally_prime",
            source_record_id="INV-NESTED",
            raw_payload={"meta": {"tags": ["a", "b"]}, "items": [1, 2]},
        )
        with self.assertRaises(TypeError):
            ep_nested.raw_payload["meta"] = {}  # type: ignore[index]
        with self.assertRaises(TypeError):
            ep_nested.raw_payload["meta"]["new"] = 1
        with self.assertRaises(AttributeError):
            ep_nested.raw_payload["items"].append(3)
        with self.assertRaises(TypeError):
            ep_nested.connector_metadata["tampered"] = True  # type: ignore[index]
        # Verify JSON serialization via to_db_params still succeeds on frozen structures
        round_tripped = json.loads(ep_nested.to_db_params()["raw_payload"])
        self.assertEqual(round_tripped, {"meta": {"tags": ["a", "b"]}, "items": [1, 2]})

        with self.assertRaises(FrozenInstanceError):
            e1.source_record_id = "MUTATED"  # type: ignore[misc]

        db_params = e1.to_db_params()
        self.assertEqual(
            set(db_params.keys()),
            {
                "episode_id",
                "tenant_id",
                "source_system",
                "source_record_id",
                "ingested_at",
                "raw_payload",
                "payload_hash",
                "connector_metadata",
            },
        )

    def test_base_connector_enforces_airgapped_mode_and_live_gate(self) -> None:
        conn = TallyPrimeConnector(mode="live", airgapped_mode=True, allow_live_http=True)
        with self.assertRaises(AirgappedViolationError):
            conn.fetch_raw_records()

        conn_replay = TallyPrimeConnector(mode="replay", airgapped_mode=False, allow_live_http=False)
        with self.assertRaises(AirgappedViolationError):
            conn_replay.assert_network_allowed("https://example.com/api")

        conn_live_unconfigured = TallyPrimeConnector(
            mode="live", airgapped_mode=False, allow_live_http=True
        )
        with self.assertRaises(NotImplementedError):
            conn_live_unconfigured.fetch_raw_records()

        # Default fails closed to True when P1 config is absent and env var unset
        with patch.dict("os.environ", {}, clear=True):
            self.assertTrue(resolve_airgapped_mode())
        with patch.dict("os.environ", {"AIRGAPPED_MODE": "false"}, clear=False):
            self.assertFalse(resolve_airgapped_mode())

    def test_all_required_replay_connectors_load_with_zero_network(self) -> None:
        connectors = build_default_replay_connectors()
        expected = {
            "tally_prime",
            "hubspot",
            "zoho_crm",
            "zendesk",
            "probe42",
            "tofler",
            "gstn",
            "gem",
        }
        self.assertEqual(set(connectors.keys()), expected)

        pipeline = IngestionPipeline()
        now = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)
        for name, conn in connectors.items():
            self.assertIsInstance(conn, BaseConnector)
            res = pipeline.ingest_connector(connector=conn, tenant_id="tenant-in-01", now=now)
            self.assertEqual(res.source_system, name)
            self.assertGreaterEqual(len(res.accepted), 1)
            self.assertFalse(res.batch_quarantined)
            self.assertFalse(res.connector_health.is_stale(now=now))

            # Replay exact same batch -> strictly idempotent (zero new accepted)
            replay_res = pipeline.ingest_connector(connector=conn, tenant_id="tenant-in-01", now=now)
            self.assertEqual(len(replay_res.accepted), 0)
            self.assertEqual(replay_res.duplicates_skipped, len(res.accepted))

    def test_connector_since_filter_and_staleness_metadata(self) -> None:
        conn = TallyPrimeConnector()
        self.assertTrue(conn.health().is_stale())
        self.assertIsNone(conn.health().age_hours())

        cutoff = datetime(2026, 12, 11, 0, 0, tzinfo=timezone.utc)
        recent = conn.fetch_raw_records(since=cutoff)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["voucher_number"], "TP-2026-002")

        sync_at = datetime(2026, 12, 20, 0, 0, tzinfo=timezone.utc)
        health = conn.record_sync_result(record_count=1, synced_at=sync_at)
        self.assertFalse(health.is_stale(now=sync_at + timedelta(hours=12)))
        self.assertTrue(health.is_stale(now=sync_at + timedelta(hours=25)))
        self.assertAlmostEqual(health.age_hours(now=sync_at + timedelta(hours=6)) or 0.0, 6.0)

    def test_shadow_parser_csv_json_ndjson_bom_and_malformed_lines(self) -> None:
        csv_text = (
            "\ufeffinvoice_no,party_name,gstin,amount\n"
            "INV-1,Acme Pvt Ltd,27AABCB4821K1ZQ,1000\n"
            ",,,\n"
            "INV-1,Acme Pvt Ltd,27AABCB4821K1ZQ,1000\n"
            "INV-2,  Beta LLP ,  ,500\n"
        )
        parsed_csv = parse_shadow_content(
            csv_text, fmt="csv", tenant_id="t1", source_system="tally_prime"
        )
        self.assertEqual(len(parsed_csv.episodes), 2)
        self.assertEqual(parsed_csv.duplicate_count, 1)
        self.assertIsNone(parsed_csv.episodes[1].raw_payload["gstin"])
        self.assertEqual(len(parsed_csv.parse_errors), 0)

        ndjson_text = (
            '{"id":"1","name":"One"}\n'
            "{bad json\n"
            '["not-an-object"]\n'
            '{"id":"2","name":"Two"}\n'
        )
        parsed_nd = parse_shadow_content(
            ndjson_text, fmt="ndjson", tenant_id="t1", source_system="hubspot"
        )
        self.assertEqual(len(parsed_nd.episodes), 2)
        self.assertEqual(len(parsed_nd.parse_errors), 2)

        json_wrapped = json.dumps({"records": [{"id": "j1", "name": "Wrapped"}]})
        parsed_json = parse_shadow_content(
            json_wrapped, fmt="json", tenant_id="t1", source_system="zoho_crm"
        )
        self.assertEqual(len(parsed_json.episodes), 1)
        self.assertEqual(parsed_json.episodes[0].source_record_id, "j1")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "export.ndjson"
            path.write_text('{"id":"f1","name":"FromFile"}\n', encoding="utf-8")
            from_file = parse_shadow_file(path, tenant_id="t1", source_system="hubspot")
            self.assertEqual(len(from_file.episodes), 1)
            self.assertEqual(from_file.episodes[0].connector_metadata["source_file"], "export.ndjson")

        with self.assertRaises(IngestionValidationError):
            parse_shadow_content(
                '{"id":"1","big":"' + ("x" * 100) + '"}',
                fmt="json",
                tenant_id="t1",
                source_system="hubspot",
                max_records=0,
            )

        oversized = parse_shadow_content(
            '{"id":"1","big":"' + ("x" * 200) + '"}',
            fmt="json",
            tenant_id="t1",
            source_system="hubspot",
            max_record_bytes=50,
        )
        self.assertEqual(len(oversized.episodes), 0)
        self.assertEqual(len(oversized.parse_errors), 1)

        # Regression (#8): non-standard JSON constants (NaN/Infinity) must be rejected for Postgres JSONB
        bad_nan = parse_shadow_content(
            '{"id":"n1","amount":NaN}',
            fmt="json",
            tenant_id="t1",
            source_system="hubspot",
        )
        self.assertEqual(len(bad_nan.episodes), 0)
        self.assertEqual(len(bad_nan.parse_errors), 1)
        bad_inf = parse_shadow_content(
            '{"id":"n2","amount":Infinity}\n{"id":"n3","amount":12}\n',
            fmt="ndjson",
            tenant_id="t1",
            source_system="hubspot",
        )
        self.assertEqual([ep.source_record_id for ep in bad_inf.episodes], ["n3"])
        self.assertEqual(len(bad_inf.parse_errors), 1)

        # Regression (#8): extra unheadered CSV columns produce ParseError instead of silent drop
        bad_csv = parse_shadow_content(
            "id,name\n1,Acme,EXTRA_COL\n2,Beta\n",
            fmt="csv",
            tenant_id="t1",
            source_system="hubspot",
        )
        self.assertEqual([ep.source_record_id for ep in bad_csv.episodes], ["2"])
        self.assertEqual(len(bad_csv.parse_errors), 1)
        self.assertIn("extra unheadered", bad_csv.parse_errors[0].reason.lower())

    def test_ghost_erasure_batch_and_record_quarantine(self) -> None:
        guard = GhostErasureGuard(min_baseline_records=5, batch_drop_threshold=0.40)
        store = InMemoryEpisodeStore()
        pipe = IngestionPipeline(store=store, ghost_guard=guard)

        seed_rows = [
            RawEpisode.create(
                tenant_id="t1",
                source_system="hubspot",
                source_record_id=f"c-{i}",
                raw_payload={
                    "name": f"Corp {i}",
                    "gstin": _make_gstin(f"27AABCB482{i}K1Z"),
                    "email": f"ops{i}@corp{i}.in",
                    "city": "Pune",
                },
            )
            for i in range(6)
        ]
        seed_res = pipe.ingest_episodes(tenant_id="t1", source_system="hubspot", episodes=seed_rows)
        self.assertEqual(len(seed_res.accepted), 6)
        self.assertFalse(seed_res.batch_quarantined)

        # Sudden bulk nullification across incoming sync batch -> entire batch quarantined
        wiped_batch = [
            RawEpisode.create(
                tenant_id="t1",
                source_system="hubspot",
                source_record_id=f"new-{i}",
                raw_payload={"name": f"Corp {i}", "gstin": None, "email": "N/A", "city": "  "},
            )
            for i in range(4)
        ]
        quar_res = pipe.ingest_episodes(tenant_id="t1", source_system="hubspot", episodes=wiped_batch)
        self.assertTrue(quar_res.batch_quarantined)
        self.assertEqual(len(quar_res.accepted), 0)
        self.assertEqual(quar_res.quarantined[0].scope, "batch")
        self.assertEqual(quar_res.quarantined[0].severity, "critical")
        self.assertEqual(len(store), 6)  # Existing baseline preserved untouched

        # Single-record destructive wipe on existing source_record_id -> record quarantined
        single_wipe = RawEpisode.create(
            tenant_id="t1",
            source_system="hubspot",
            source_record_id="c-0",
            raw_payload={"name": "Corp 0", "gstin": "", "email": None, "city": "-"},
        )
        single_ok = RawEpisode.create(
            tenant_id="t1",
            source_system="hubspot",
            source_record_id="c-100",
            raw_payload={"name": "Fresh Corp", "gstin": _make_gstin("29AADCA7192M1Z"), "email": "hi@fresh.in", "city": "Bengaluru"},
        )
        mixed_res = pipe.ingest_episodes(
            tenant_id="t1", source_system="hubspot", episodes=[single_wipe, single_ok]
        )
        self.assertFalse(mixed_res.batch_quarantined)
        self.assertEqual([ep.source_record_id for ep in mixed_res.accepted], ["c-100"])
        self.assertEqual(len(mixed_res.quarantined), 1)
        self.assertEqual(mixed_res.quarantined[0].scope, "record")

        # Override requires non-empty reason
        with self.assertRaises(ValueError):
            pipe.ingest_episodes(
                tenant_id="t1",
                source_system="hubspot",
                episodes=wiped_batch,
                allow_bulk_null_override=True,
                override_reason="  ",
            )
        override_res = pipe.ingest_episodes(
            tenant_id="t1",
            source_system="hubspot",
            episodes=wiped_batch,
            allow_bulk_null_override=True,
            override_reason="Confirmed schema deprecation ticket #REV-102",
        )
        self.assertEqual(len(override_res.accepted), 4)

    def test_ghost_erasure_blocks_slow_baseline_poisoning_and_small_all_null_batch(self) -> None:
        # Regression (#9): high-water mark catches gradual nullification drift across batches
        guard = GhostErasureGuard(min_baseline_records=5, min_batch_records=3, batch_drop_threshold=0.40)
        seed = [
            RawEpisode.create(
                tenant_id="t1",
                source_system="hubspot",
                source_record_id=f"s-{i}",
                raw_payload={"name": f"Co {i}", "gstin": _make_gstin(f"27AABCB482{i}K1Z"), "email": f"a{i}@co{i}.in"},
            )
            for i in range(6)
        ]
        guard.evaluate_batch(tenant_id="t1", source_system="hubspot", episodes=seed)

        # Small 2-record batch where a previously 100%-populated field is 100% wiped must quarantine
        two_wiped = [
            RawEpisode.create(
                tenant_id="t1",
                source_system="hubspot",
                source_record_id=f"nw-{i}",
                raw_payload={"name": f"New {i}", "gstin": None, "email": None},
            )
            for i in range(2)
        ]
        small_res = guard.evaluate_batch(tenant_id="t1", source_system="hubspot", episodes=two_wiped)
        self.assertTrue(small_res.batch_quarantined)

        # Repeated 33% drops lower rolling rate, then a 50% fill batch trips against peak=1.0
        for step in range(3):
            drift_batch = [
                RawEpisode.create(
                    tenant_id="t1",
                    source_system="hubspot",
                    source_record_id=f"d-{step}-{i}",
                    raw_payload={
                        "name": f"Drift {i}",
                        "gstin": None if i < 2 else _make_gstin(f"27AABCB482{i}K1Z"),
                        "email": f"d{i}@co.in",
                    },
                )
                for i in range(6)
            ]
            guard.evaluate_batch(tenant_id="t1", source_system="hubspot", episodes=drift_batch)
        self.assertEqual(guard.get_baseline("t1", "hubspot").peak_non_null_rate["gstin"], 1.0)

        half_batch = [
            RawEpisode.create(
                tenant_id="t1",
                source_system="hubspot",
                source_record_id=f"h-{i}",
                raw_payload={
                    "name": f"Half {i}",
                    "gstin": None if i < 3 else _make_gstin(f"27AABCB482{i}K1Z"),
                    "email": f"h{i}@co.in",
                },
            )
            for i in range(6)
        ]
        drift_res = guard.evaluate_batch(tenant_id="t1", source_system="hubspot", episodes=half_batch)
        self.assertTrue(drift_res.batch_quarantined)

    def test_tombstone_blocks_reingestion_of_erased_contact(self) -> None:
        checker = _StubSuppressionChecker(
            tombstoned={
                ("t1", "erased@example.in", "email"),
                ("t1", "AABCP1234F", "pan"),
            }
        )
        pipe = IngestionPipeline(suppression_checker=checker)
        ep_blocked = RawEpisode.create(
            tenant_id="t1",
            source_system="hubspot",
            source_record_id="ct-1",
            raw_payload={"name": "Erased Lead", "email": "ERASED@example.in"},
        )
        # Regression (#1): nested dict / array email bypass must be blocked
        ep_nested_blocked = RawEpisode.create(
            tenant_id="t1",
            source_system="hubspot",
            source_record_id="ct-nested",
            raw_payload={
                "name": "Nested Corp",
                "contact": {"email": "erased@example.in"},
                "emails": ["other@corp.in", "ERASED@example.in"],
            },
        )
        # Regression (#1): GSTIN-only record carrying a tombstoned embedded PAN must be blocked
        ep_gstin_pan_blocked = RawEpisode.create(
            tenant_id="t1",
            source_system="tally_prime",
            source_record_id="tp-pan",
            raw_payload={"name": "Prop Firm", "gstin": _make_gstin("27AABCP1234F1Z")},
        )
        ep_unexpected_key_blocked = RawEpisode.create(
            tenant_id="t1",
            source_system="zendesk",
            source_record_id="zd-1",
            raw_payload={"notes": "Follow up with erased@example.in tomorrow"},
        )
        ep_allowed = RawEpisode.create(
            tenant_id="t1",
            source_system="hubspot",
            source_record_id="ct-2",
            raw_payload={"name": "Active Lead", "email": "active@example.in"},
        )
        res_hs = pipe.ingest_episodes(
            tenant_id="t1",
            source_system="hubspot",
            episodes=[ep_blocked, ep_nested_blocked, ep_allowed],
        )
        self.assertEqual(res_hs.suppressed_blocked, 2)
        self.assertEqual(len(res_hs.accepted), 1)
        self.assertEqual(res_hs.accepted[0].source_record_id, "ct-2")

        res_tp = pipe.ingest_episodes(
            tenant_id="t1",
            source_system="tally_prime",
            episodes=[ep_gstin_pan_blocked],
        )
        self.assertEqual(res_tp.suppressed_blocked, 1)
        self.assertEqual(len(res_tp.accepted), 0)

        res_zd = pipe.ingest_episodes(
            tenant_id="t1",
            source_system="zendesk",
            episodes=[ep_unexpected_key_blocked],
        )
        self.assertEqual(res_zd.suppressed_blocked, 1)
        self.assertEqual(len(res_zd.accepted), 0)


class TestIndianStatutoryNormalizer(unittest.TestCase):
    def test_gstin_mod36_checksum_active_and_legacy_state_codes(self) -> None:
        mh = _make_gstin("27AABCB4821K1Z")
        ka = _make_gstin("29AABCB4821K1Z")
        dnh_dd = _make_gstin("26AABCV9912P1Z")
        ladakh = _make_gstin("38AABCV9912P1Z")
        other_terr = _make_gstin("97AABCV9912P1Z")
        centre = _make_gstin("99AABCV9912P1Z")

        r_mh = validate_gstin(mh)
        r_ka = validate_gstin(ka)
        self.assertTrue(r_mh.is_valid and r_mh.checksum_valid and not r_mh.legacy_state_warning)
        self.assertTrue(r_ka.is_valid and r_ka.checksum_valid and not r_ka.legacy_state_warning)
        self.assertEqual(r_mh.pan, r_ka.pan)
        self.assertEqual(r_mh.pan, "AABCB4821K")
        self.assertEqual(r_mh.entity_type, "Company")

        for gst, expected_code in ((dnh_dd, "26"), (ladakh, "38"), (other_terr, "97"), (centre, "99")):
            parsed = validate_gstin(gst)
            self.assertTrue(parsed.is_valid, f"Expected valid GSTIN for code {expected_code}")
            self.assertEqual(parsed.state_code, expected_code)
            self.assertFalse(parsed.legacy_state_warning)

        # Legacy codes 25 & 28 accepted with warning
        leg_25 = validate_gstin(_make_gstin("25AABCB4821K1Z"))
        leg_28 = validate_gstin("28AADCA7192M1Z5")  # Also passes Mod-36
        self.assertTrue(leg_25.is_valid and leg_25.legacy_state_warning)
        self.assertTrue(leg_28.is_valid and leg_28.checksum_valid and leg_28.legacy_state_warning)
        self.assertTrue(any("37" in w for w in leg_28.warnings))

        # Bad checksum rejected strictly by default
        bad_chk = mh[:-1] + ("0" if mh[-1] != "0" else "1")
        self.assertFalse(validate_gstin(bad_chk).is_valid)
        self.assertIsNone(extract_pan_from_gstin(bad_chk))
        bypassed = validate_gstin(bad_chk, verify_checksum=False)
        self.assertTrue(bypassed.is_valid)
        self.assertFalse(bypassed.checksum_valid)
        self.assertGreaterEqual(len(bypassed.warnings), 1)

        # Unsupported state codes rejected
        for invalid_code in ("00", "39", "98"):
            res = validate_gstin(_make_gstin(f"{invalid_code}AABCB4821K1Z"))
            self.assertFalse(res.is_valid)

    def test_p4_gold_fixture_structural_pan_compatibility_readonly(self) -> None:
        fixture_path = REPO_ROOT / "evals" / "fixtures" / "indian_b2b_gold.json"
        if not fixture_path.exists():
            self.skipTest("P4 gold fixture not present.")
        data = json.loads(fixture_path.read_text(encoding="utf-8"))
        for case in data["statutory_cases"]:
            l_res = validate_gstin(case["left_gstin"], verify_checksum=False)
            r_res = validate_gstin(case["right_gstin"], verify_checksum=False)
            self.assertTrue(l_res.is_valid and r_res.is_valid)
            self.assertEqual(l_res.pan, case["expected_pan"])
            self.assertEqual(r_res.pan, case["expected_pan"])
            self.assertEqual(l_res.legacy_state_warning or r_res.legacy_state_warning, case["expected_legacy_warning"])

    def test_pan_cin_llpin_phone_and_legal_suffix_normalization(self) -> None:
        self.assertTrue(validate_pan("aabcb4821k").is_valid)
        self.assertEqual(validate_pan("AABFP4821K").entity_type, "Firm / LLP")
        self.assertFalse(validate_pan("BADPAN123").is_valid)

        cin = parse_cin("U29299PN2015PTC156789")
        self.assertTrue(cin.is_valid)
        self.assertEqual(cin.identifier_kind, "CIN")
        self.assertEqual(cin.listing_status, "unlisted")
        self.assertEqual(cin.roc_state_code, "PN")
        self.assertEqual(cin.incorporation_year, 2015)
        self.assertEqual(cin.company_class_code, "PTC")

        llp = parse_cin("AAB-1234")
        self.assertTrue(llp.is_valid and llp.identifier_kind == "LLPIN" and llp.cin == "AAB-1234")
        self.assertFalse(parse_cin("U29299PN1700PTC156789").is_valid)

        self.assertEqual(normalize_indian_phone("+91-98450-12345").e164, "+919845012345")
        self.assertEqual(normalize_indian_phone("0091 98450 12345").e164, "+919845012345")
        self.assertEqual(normalize_indian_phone("09845012345").e164, "+919845012345")
        self.assertEqual(normalize_indian_phone("9845012345").line_type, "mobile")
        self.assertEqual(normalize_indian_phone("020-6612-3456").e164, "+912066123456")
        self.assertEqual(normalize_indian_phone("020-6612-3456").line_type, "landline")
        self.assertFalse(normalize_indian_phone("9999999999").is_valid)
        self.assertFalse(normalize_indian_phone("12345").is_valid)

        variants = [
            "M/s. Bajaj Precision Robotics Pvt. Ltd.",
            "Bajaj Precision Robotics Private Limited",
            "BAJAJ PRECISION ROBOTICS P. LTD",
            "Bajaj Precision Robotics (P) Ltd.",
        ]
        normalized = [canonicalize_company_name(v) for v in variants]
        self.assertEqual({n.core_name for n in normalized}, {"bajaj precision robotics"})
        self.assertEqual({n.legal_form for n in normalized}, {"PRIVATE_LIMITED"})

        self.assertEqual(canonicalize_company_name("Vardhman Drives & Controls LLP").core_name, "vardhman drives and controls")
        self.assertEqual(canonicalize_company_name("Vardhman Drives & Controls LLP").legal_form, "LLP")
        self.assertEqual(canonicalize_company_name("Nova Labs (OPC) Pvt Ltd").legal_form, "OPC_PRIVATE_LIMITED")
        self.assertEqual(canonicalize_company_name("Tata Motors Limited").core_name, "tata motors")

        self.assertEqual(normalize_email("  Sales@ACME.IN "), "sales@acme.in")
        self.assertEqual(extract_email_domain("ops@acme.co.in."), "acme.co.in")


class TestBlockingMatchingAndResolution(unittest.TestCase):
    def test_smart_blocking_reduces_comparisons_and_isolates_supernodes(self) -> None:
        # 60 distinct companies sharing gmail.com + 1 matching PAN pair
        records = [
            _make_record(
                f"g-{i}",
                f"Unique Vendor {i:03d} Industries",
                email=f"owner{i}@gmail.com",
                domain="gmail.com",
            )
            for i in range(60)
        ]
        records.append(_make_record("d1", "Hub Buyer One", email="orders@element14.com", domain="element14.com"))
        records.append(_make_record("p1", "Alpha Robotics Pvt Ltd", gstin=_make_gstin("27AABCA1111A1Z")))
        records.append(_make_record("p2", "Alpha Robotics Private Limited", gstin=_make_gstin("29AABCA1111A1Z")))
        records.append(_make_record("t2", "Alpha Robotics Pvt Ltd", tenant_id="other-tenant", pan="AABCA1111A"))

        res = generate_candidate_pairs(records, max_block_size=25)
        self.assertIn(("p1", "p2"), res.candidate_pairs)
        self.assertNotIn(("p1", "t2"), res.candidate_pairs)  # Tenant isolation
        self.assertGreater(res.comparisons_avoided, 0)
        self.assertTrue(any("gmail.com" in s.block_key for s in res.isolated_supernodes))
        self.assertTrue(any("element14.com" in s.block_key for s in res.isolated_supernodes))
        self.assertTrue(any("block_size_exceeds_cap" in s.reason for s in res.isolated_supernodes))

    def test_generic_webmail_and_shared_role_email_never_auto_merge(self) -> None:
        matcher = EntityMatcher()
        left = _make_record(
            "v1",
            "Vardhman Industrial Drives",
            source_system="hubspot",
            email="sales.india@gmail.com",
            domain="gmail.com",
        )
        right = _make_record(
            "v2",
            "Vardhman Drives & Controls",
            source_system="zoho_crm",
            email="sales.india@gmail.com",
            domain="vardhmandrives.co.in",
        )
        score = matcher.score_pair(left, right)
        self.assertNotEqual(score.decision, "AUTO_MERGE")
        self.assertIsNotNone(score.shared_email_blocked)
        self.assertIn("auto_merge_blocked_by_shared_email_guard", score.reasons)

        bl = SharedEmailBlacklist()
        self.assertEqual(bl.is_non_identifying_email("billing@acme.in"), (True, "role_based_shared_email"))
        # Regression (#6): underscore & hyphen separated role emails must be flagged
        self.assertEqual(bl.is_non_identifying_email("sales_india@acme.in"), (True, "role_based_shared_email"))
        self.assertEqual(bl.is_non_identifying_email("info-blr@acme.in"), (True, "role_based_shared_email"))
        self.assertEqual(bl.is_non_identifying_email("sales.india@acme.in"), (True, "role_based_shared_email"))
        self.assertFalse(any(k.startswith("domain:gmail.com") for k in build_blocking_keys(left, blacklist=bl)))

        # Regression (#2): autonomous academic labs sharing @iitb.ac.in must NEVER auto-merge
        lab_a = _make_record(
            "lab-1",
            "Robotics Research Lab IIT Bombay",
            domain="iitb.ac.in",
            email="robotics@iitb.ac.in",
            city="Mumbai",
        )
        lab_b = _make_record(
            "lab-2",
            "Chemical Engineering Lab IIT Bombay",
            domain="iitb.ac.in",
            email="chemeng@iitb.ac.in",
            city="Mumbai",
        )
        self.assertTrue(bl.is_academic_domain("iitb.ac.in"))
        self.assertEqual(bl.is_non_identifying_email("robotics@iitb.ac.in"), (True, "shared_academic_domain"))
        lab_score = matcher.score_pair(lab_a, lab_b)
        self.assertNotEqual(lab_score.decision, "AUTO_MERGE")
        self.assertFalse(any(k.startswith("domain:iitb.ac.in") for k in build_blocking_keys(lab_a, blacklist=bl)))

    def test_deterministic_pan_merge_and_conflicting_id_guard(self) -> None:
        matcher = EntityMatcher()
        l_rec = _make_record(
            "b1",
            "Bajaj Precision Robotics Pvt. Ltd.",
            source_system="tally_prime",
            gstin=_make_gstin("27AABCB4821K1Z"),
            city="Pune",
        )
        r_rec = _make_record(
            "b2",
            "Bajaj Precision Robotics Private Limited",
            source_system="gstn",
            gstin=_make_gstin("29AABCB4821K1Z"),
            city="Bengaluru",
        )
        s_ok = matcher.score_pair(l_rec, r_rec)
        self.assertEqual(s_ok.decision, "AUTO_MERGE")
        self.assertGreaterEqual(s_ok.probability, 0.90)

        # Conflicting PAN must NEVER auto-merge even with identical company name
        conflict_r = _make_record(
            "b3",
            "Bajaj Precision Robotics Private Limited",
            pan="AADCA7192M",
            city="Pune",
        )
        s_conflict = matcher.score_pair(l_rec, conflict_r)
        self.assertNotEqual(s_conflict.decision, "AUTO_MERGE")
        self.assertEqual(s_conflict.decision, "POSSIBLE_MATCH")
        self.assertIn("legal_id_conflict_requires_review", s_conflict.reasons)

        # Cross-tenant never matches
        other_t = _make_record("b4", l_rec.name, tenant_id="tenant-2", pan="AABCB4821K")
        self.assertEqual(matcher.score_pair(l_rec, other_t).decision, "NO_MATCH")

    def test_optional_duckdb_and_splink_fail_loudly_when_not_installed(self) -> None:
        rec = _make_record("x1", "Acme Pvt Ltd", pan="AABCB4821K")
        try:
            import duckdb  # noqa: F401

            pairs = generate_candidate_pairs_duckdb([rec])
            self.assertEqual(pairs, [])
        except ImportError:
            with self.assertRaises(OptionalDependencyError):
                generate_candidate_pairs_duckdb([rec])

        try:
            import splink  # noqa: F401
        except ImportError:
            with self.assertRaises(OptionalDependencyError):
                link_records_with_splink([rec])

    def test_survivorship_contested_banner_reversible_merge_split_and_sod(self) -> None:
        left = _make_record(
            "e1",
            "Bajaj Precision Pvt Ltd",
            source_system="hubspot",
            email="shared@distributor-hub.in",
            payment_terms="Net 45",
            recorded_at="2026-08-14T00:00:00Z",
        )
        right = _make_record(
            "e2",
            "Bajaj Precision Robotics Pvt. Ltd.",
            source_system="tally_prime",
            email="shared@distributor-hub.in",
            payment_terms="Net 60",
            gstin=_make_gstin("27AABCB4821K1Z"),
            recorded_at="2026-12-10T00:00:00Z",
        )
        canon, sources, conflicts = resolve_survivorship([left, right])
        self.assertEqual(canon["payment_terms"], "Net 60")
        self.assertEqual(sources["payment_terms"], "tally_prime")
        self.assertTrue(any(c.field_name == "payment_terms" and c.losing_value == "Net 45" for c in conflicts))

        bl = SharedEmailBlacklist()
        reg = ResolutionRegistry(blacklist=bl)
        c1 = reg.register_record(left)
        c2 = reg.register_record(right)

        score = EntityMatcher(blacklist=bl).score_pair(left, right)
        pm = reg.enqueue_possible_match(score, mark_contested=True)
        self.assertEqual(c1.contested_banner, CONTESTED_BANNER_TEXT)
        self.assertEqual(c2.contested_banner, CONTESTED_BANNER_TEXT)
        self.assertEqual(len(reg.list_pending_matches(tenant_id="tenant-in-01")), 1)

        updated_pm, merge_inv = reg.adjudicate_match(pm.match_id, decision="merged", actor_id="steward-meera")
        self.assertEqual(updated_pm.status, "merged")
        self.assertIsNotNone(merge_inv)
        assert merge_inv is not None
        self.assertEqual(merge_inv.new_resolution_version, 2)
        self.assertFalse(c1.contested_review)
        self.assertEqual(len(reg.clusters), 1)

        # Segregation of duties: rep cannot execute parent cluster split
        with self.assertRaises(SegregationOfDutiesError):
            reg.split_last_merge(c1.cluster_id, actor_id="rep-rohan", actor_role="rep")

        # Steward reverses merge -> version bumps to 3, both clusters restored, shared email blacklisted
        restored_l, restored_r, split_inv = reg.split_last_merge(
            c1.cluster_id, actor_id="steward-meera", actor_role="steward"
        )
        self.assertEqual(restored_l.resolution_version, 3)
        self.assertEqual(restored_r.resolution_version, 3)
        self.assertEqual(split_inv.old_resolution_version, 2)
        self.assertEqual(split_inv.new_resolution_version, 3)
        self.assertIn("shared@distributor-hub.in", split_inv.blacklisted_shared_emails)
        self.assertEqual(
            bl.is_non_identifying_email("shared@distributor-hub.in"),
            (True, "explicitly_blacklisted"),
        )
        self.assertEqual(reg.xref_to_cluster["e1"], restored_l.cluster_id)
        self.assertEqual(reg.xref_to_cluster["e2"], restored_r.cluster_id)

    def test_adjudicate_after_prior_merge_nested_split_and_contested_flag(self) -> None:
        r1 = _make_record("x1", "Apex Co", email="a@apex-one.in")
        r2 = _make_record("x2", "Beta Co", email="b@beta-two.in")
        r3 = _make_record("x3", "Gamma Co", email="c@gamma-three.in")
        matcher = EntityMatcher()

        # Regression (#3): adjudicating pm2 after pm1 merged c1+c2 must NOT raise KeyError
        reg = ResolutionRegistry()
        reg.register_record(r1)
        reg.register_record(r2)
        reg.register_record(r3)
        pm1 = reg.enqueue_possible_match(matcher.score_pair(r1, r2), mark_contested=True)
        pm2 = reg.enqueue_possible_match(matcher.score_pair(r2, r3), mark_contested=True)
        reg.adjudicate_match(pm1.match_id, decision="merged", actor_id="steward")
        updated_pm2, ev2 = reg.adjudicate_match(pm2.match_id, decision="merged", actor_id="steward")
        self.assertEqual(updated_pm2.status, "merged")
        self.assertIsNotNone(ev2)
        self.assertEqual(len(reg.clusters), 1)
        self.assertEqual(len(next(iter(reg.clusters.values())).member_xrefs), 3)

        # Regression (#4): splitting A+(B+C) must preserve B's nested merge_history so B splits into B and C
        reg2 = ResolutionRegistry()
        ca = reg2.register_record(r1)
        cb = reg2.register_record(r2)
        cc = reg2.register_record(r3)
        reg2.merge_clusters(cb.cluster_id, cc.cluster_id, actor_id="steward")
        reg2.merge_clusters(ca.cluster_id, cb.cluster_id, actor_id="steward")
        la, rb, _ = reg2.split_last_merge(ca.cluster_id, actor_id="steward", actor_role="steward")
        self.assertEqual([x.xref_id for x in la.member_xrefs], ["x1"])
        self.assertEqual([x.xref_id for x in rb.member_xrefs], ["x2", "x3"])
        self.assertEqual(len(rb.merge_history), 1)
        rb_left, rc_right, _ = reg2.split_last_merge(rb.cluster_id, actor_id="steward", actor_role="steward")
        self.assertEqual([x.xref_id for x in rb_left.member_xrefs], ["x2"])
        self.assertEqual([x.xref_id for x in rc_right.member_xrefs], ["x3"])

        # Regression (#7): rejecting one pending match must NOT clear contested_review while another is pending
        reg3 = ResolutionRegistry()
        d1 = reg3.register_record(r1)
        reg3.register_record(r2)
        reg3.register_record(r3)
        pma = reg3.enqueue_possible_match(matcher.score_pair(r1, r2), mark_contested=True)
        pmb = reg3.enqueue_possible_match(matcher.score_pair(r1, r3), mark_contested=True)
        reg3.adjudicate_match(pma.match_id, decision="rejected", actor_id="steward")
        self.assertTrue(d1.contested_review)
        reg3.adjudicate_match(pmb.match_id, decision="rejected", actor_id="steward")
        self.assertFalse(d1.contested_review)


class TestWorkersAndTransactionalEnqueue(unittest.IsolatedAsyncioTestCase):
    async def test_task_handlers_execute_end_to_end(self) -> None:
        ingest_out = await ingest_episode_batch(
            tenant_id="tenant-in-01",
            source_system="tally_prime",
            batch_id="batch-001",
            records=[{"voucher_number": "TP-1", "name": "Acme Pvt Ltd"}],
        )
        self.assertEqual(ingest_out["accepted_count"], 1)
        self.assertFalse(ingest_out["batch_quarantined"])

        er_out = await run_entity_resolution(
            tenant_id="tenant-in-01",
            run_id="er-001",
            records=[
                {
                    "xref_id": "x1",
                    "source_system": "tally_prime",
                    "source_record_id": "1",
                    "episode_id": "e1",
                    "name": "Bajaj Precision Pvt Ltd",
                    "gstin": _make_gstin("27AABCB4821K1Z"),
                },
                {
                    "xref_id": "x2",
                    "source_system": "hubspot",
                    "source_record_id": "2",
                    "episode_id": "e2",
                    "name": "Bajaj Precision Private Limited",
                    "gstin": _make_gstin("29AABCB4821K1Z"),
                },
            ],
        )
        self.assertEqual(er_out["auto_merged_count"], 1)
        self.assertEqual(len(er_out["invalidation_event_ids"]), 1)

        with self.assertRaises(ValueError):
            await cascade_unmerge_invalidation(
                tenant_id="tenant-in-01",
                cluster_ids=["c1"],
                old_resolution_version=3,
                new_resolution_version=3,
                reason="bad-version",
            )

        captured: list[dict[str, object]] = []

        async def _fake_invalidator(payload: dict[str, object]) -> int:
            captured.append(payload)
            return 4

        inv_out = await cascade_unmerge_invalidation(
            tenant_id="tenant-in-01",
            cluster_ids=["c1", "c2"],
            old_resolution_version=2,
            new_resolution_version=3,
            reason="steward_unmerge",
            invalidator=_fake_invalidator,
        )
        self.assertEqual(inv_out["invalidated_artifact_count"], 4)
        self.assertEqual(len(captured), 1)

        # Regression (#7): two-pass run_entity_resolution deduplicates possible matches against merged clusters
        reg_two_pass = ResolutionRegistry()
        er_two = await run_entity_resolution(
            tenant_id="tenant-in-01",
            run_id="er-two-pass",
            registry=reg_two_pass,
            records=[
                {"xref_id": "x1", "source_system": "hubspot", "source_record_id": "1", "episode_id": "e1", "name": "Apex Co", "email": "sales.india@gmail.com", "domain": "gmail.com"},
                {"xref_id": "x2", "source_system": "hubspot", "source_record_id": "2", "episode_id": "e2", "name": "Apex Co", "pan": "AABCA1111A", "email": "sales.india@gmail.com", "domain": "gmail.com"},
                {"xref_id": "x3", "source_system": "hubspot", "source_record_id": "3", "episode_id": "e3", "name": "Apex Co", "pan": "AABCA1111A", "email": "sales.india@gmail.com", "domain": "gmail.com"},
            ],
        )
        self.assertEqual(er_two["auto_merged_count"], 1)
        self.assertEqual(er_two["possible_match_count"], 1)
        for pm in reg_two_pass.possible_matches.values():
            self.assertIn(pm.left_cluster_id, reg_two_pass.clusters)
            self.assertIn(pm.right_cluster_id, reg_two_pass.clusters)
            self.assertTrue(reg_two_pass.clusters[pm.left_cluster_id].contested_review)
            self.assertTrue(reg_two_pass.clusters[pm.right_cluster_id].contested_review)

    async def test_enqueue_uses_sql_defer_without_commit_or_close(self) -> None:
        mock_result = unittest.mock.MagicMock()
        mock_result.scalar_one.return_value = 42

        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        # Stub sqlalchemy.text solely inside this unit test (no fake library in production code)
        fake_sa = types.ModuleType("sqlalchemy")
        fake_sa.text = lambda sql: sql  # type: ignore[attr-defined]

        with patch.dict(sys.modules, {"sqlalchemy": fake_sa}):
            job_id = await enqueue_ingest_episode_batch(
                mock_session,
                tenant_id="tenant-in-01",
                source_system="Tally_Prime",
                batch_id="b-99",
                records=[{"id": "1", "b": 2, "a": 1}],
            )
            self.assertEqual(job_id, 42)
            set_path_call, defer_call = mock_session.execute.call_args_list[-2:]
            self.assertIn(
                "set_config('search_path', 'procrastinate, public', true)",
                str(set_path_call.args[0]),
            )
            sql_arg, params = defer_call.args
            sql_text = str(sql_arg)
            self.assertIn("procrastinate.procrastinate_defer_jobs_v2", sql_text)
            self.assertIn("procrastinate.procrastinate_job_to_defer_v2", sql_text)
            self.assertIn("procrastinate.procrastinate_lock_mode", sql_text)
            self.assertIn("unnest(", sql_text)
            self.assertEqual(params["task_name"], TASK_INGEST_EPISODE_BATCH)
            self.assertEqual(params["queue_name"], "ingestion")
            self.assertEqual(params["priority"], 0)
            self.assertIsNone(params["lock"])
            self.assertEqual(params["queueing_lock"], "ingest:tenant-in-01:tally_prime:b-99")
            # Canonical sorted JSON
            self.assertIn('"a":1,"b":2', params["args"])
            mock_session.commit.assert_not_called()
            mock_session.close.assert_not_called()

            await enqueue_entity_resolution(
                mock_session,
                tenant_id="tenant-in-01",
                run_id="r-1",
                records=[],
            )
            self.assertEqual(mock_session.execute.call_args.args[1]["task_name"], TASK_RUN_ENTITY_RESOLUTION)

            reg = ResolutionRegistry()
            c1 = reg.register_record(_make_record("a1", "Alpha Pvt Ltd"))
            c2 = reg.register_record(_make_record("a2", "Beta Pvt Ltd"))
            _, merge_ev = reg.merge_clusters(c1.cluster_id, c2.cluster_id, actor_id="steward")
            await enqueue_cascade_unmerge_invalidation(mock_session, event=merge_ev)
            self.assertEqual(
                mock_session.execute.call_args.args[1]["task_name"],
                TASK_CASCADE_UNMERGE_INVALIDATION,
            )

        # CRITICAL ADR-0010 invariant: enqueue must NEVER commit or close the caller's session
        mock_session.commit.assert_not_awaited()
        mock_session.close.assert_not_awaited()

    async def test_enqueue_delegates_to_p1_defer_procrastinate_job_when_available(self) -> None:
        mock_p1_defer = AsyncMock(return_value=77)
        fake_db_mod = types.ModuleType("app.core.db")
        fake_db_mod.defer_procrastinate_job = mock_p1_defer  # type: ignore[attr-defined]
        fake_core_pkg = types.ModuleType("app.core")

        mock_session = AsyncMock()
        with patch.dict(sys.modules, {"app.core": fake_core_pkg, "app.core.db": fake_db_mod}):
            job_id = await defer_job_in_session(
                mock_session,
                TASK_INGEST_EPISODE_BATCH,
                {"tenant_id": "t1"},
                queue="ingestion",
                queueing_lock="lk-1",
            )
        self.assertEqual(job_id, 77)
        mock_p1_defer.assert_awaited_once()
        mock_session.commit.assert_not_awaited()
        mock_session.close.assert_not_awaited()

        with self.assertRaises(ValueError):
            await defer_job_in_session(None, TASK_INGEST_EPISODE_BATCH, {})
        with self.assertRaises(ValueError):
            await defer_job_in_session(mock_session, "unknown.task", {})

    async def test_postgres_episode_repository_uses_on_conflict_without_commit(self) -> None:
        repo = PostgresEpisodeRepository()
        ep = RawEpisode.create(
            tenant_id="t1",
            source_system="tally_prime",
            source_record_id="INV-1",
            raw_payload={"amount": 100},
        )
        mock_result = unittest.mock.MagicMock()
        mock_result.scalar_one_or_none.return_value = ep.episode_id
        mock_session = AsyncMock()
        mock_session.execute.return_value = mock_result

        fake_sa = types.ModuleType("sqlalchemy")
        fake_sa.text = lambda sql: sql  # type: ignore[attr-defined]
        with patch.dict(sys.modules, {"sqlalchemy": fake_sa}):
            inserted = await repo.insert_if_absent(mock_session, ep)

        self.assertTrue(inserted)
        sql_arg, _ = mock_session.execute.call_args.args
        self.assertIn("ON CONFLICT (tenant_id, source_system, source_record_id, payload_hash) DO NOTHING", sql_arg)
        mock_session.commit.assert_not_awaited()
        mock_session.close.assert_not_awaited()

    def test_build_procrastinate_app_fails_loudly_without_procrastinate(self) -> None:
        # Regression (#11): reject non-isolated schema overrides before importing procrastinate
        with self.assertRaises(ValueError):
            build_procrastinate_app(connector=object(), schema="public")
        bad_conn = types.SimpleNamespace(schema="public")
        with self.assertRaises(ValueError):
            build_procrastinate_app(connector=bad_conn)

        try:
            import procrastinate  # noqa: F401
        except ImportError:
            with self.assertRaises(ImportError):
                build_procrastinate_app(connector=object())


if __name__ == "__main__":
    unittest.main()
