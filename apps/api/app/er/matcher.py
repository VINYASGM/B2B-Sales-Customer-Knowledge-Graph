"""Hybrid deterministic + Fellegi-Sunter + rapidfuzz linkage scorer & real DuckDB/Splink hooks."""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from app.er.blocking import (
    EntityRecord,
    SharedEmailBlacklist,
    SharedIpRegistry,
    generate_candidate_pairs,
)
from app.er.normalizer import (
    canonicalize_company_name,
    core_brand_tokens,
    extract_email_domain,
    normalize_address,
    normalize_email,
    normalize_indian_phone,
    normalize_indian_pin,
    normalize_ip,
    parse_cin,
    phonetic_company_key,
    resolve_indian_pin_location,
    validate_gstin,
    validate_pan,
)

MatchDecision = Literal["AUTO_MERGE", "POSSIBLE_MATCH", "NO_MATCH"]


class OptionalDependencyError(ImportError):
    """Raised when an optional heavy runtime (duckdb / splink) is invoked without being installed."""


@dataclass(frozen=True, slots=True)
class FeatureContribution:
    field_name: str
    status: Literal["match", "partial", "mismatch", "missing", "blocked"]
    log_odds_weight: float
    detail: str


@dataclass(frozen=True, slots=True)
class MatchScore:
    left_xref_id: str
    right_xref_id: str
    probability: float
    log_odds: float
    decision: MatchDecision
    reasons: tuple[str, ...]
    warnings: tuple[str, ...]
    shared_email_blocked: str | None
    features: tuple[FeatureContribution, ...]
    shared_ip_blocked: str | None = None
    weak_signal_only: bool = False


def _tokens_fuzzy_match(tok_a: str, tok_b: str) -> bool:
    if tok_a == tok_b:
        return True
    from rapidfuzz import fuzz

    return fuzz.ratio(tok_a, tok_b) >= 88.0


def _has_conflicting_brand_tokens(brand_l: frozenset[str], brand_r: frozenset[str]) -> bool:
    """Return True when both records carry distinct non-typo core brand tokens."""
    if not brand_l or not brand_r:
        return False
    if not (brand_l & brand_r):
        return True
    only_l = brand_l - brand_r
    only_r = brand_r - brand_l
    if not only_l or not only_r:
        return False
    # If every leftover token on left fuzzy-matches one on right, allow minor spelling drift.
    unmatched_l = [a for a in only_l if not any(_tokens_fuzzy_match(a, b) for b in only_r)]
    unmatched_r = [b for b in only_r if not any(_tokens_fuzzy_match(a, b) for a in only_l)]
    return bool(unmatched_l and unmatched_r)


def _name_similarity(left_core: str, right_core: str) -> float:
    """Return [0.0, 1.0] similarity using rapidfuzz (with clear ImportError if missing)."""
    if not left_core or not right_core:
        return 0.0
    if left_core == right_core:
        return 1.0
    from rapidfuzz import fuzz
    from rapidfuzz.distance import JaroWinkler

    token_sort = fuzz.token_sort_ratio(left_core, right_core) / 100.0
    w_ratio = fuzz.WRatio(left_core, right_core) / 100.0
    jw = JaroWinkler.normalized_similarity(left_core, right_core)
    return max(token_sort, (0.5 * token_sort + 0.5 * w_ratio), 0.9 * jw)


def _fs_weight(m_prob: float, u_prob: float) -> float:
    """Compute Fellegi-Sunter base-e agreement log-likelihood ratio."""
    return math.log(m_prob / u_prob)


def _fs_disagree_weight(m_prob: float, u_prob: float) -> float:
    """Compute Fellegi-Sunter base-e disagreement log-likelihood ratio."""
    return math.log((1.0 - m_prob) / (1.0 - u_prob))


def _sigmoid(log_odds: float) -> float:
    if log_odds >= 35.0:
        return 1.0
    if log_odds <= -35.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-log_odds))


def _effective_pan(record: EntityRecord, *, verify_gstin_checksum: bool) -> tuple[str | None, list[str]]:
    warnings: list[str] = []
    if record.gstin:
        gst = validate_gstin(record.gstin, verify_checksum=verify_gstin_checksum)
        if gst.is_valid:
            warnings.extend(gst.warnings)
            if gst.pan:
                return gst.pan, warnings
    if record.pan:
        pan = validate_pan(record.pan)
        if pan.is_valid and pan.pan:
            return pan.pan, warnings
    return None, warnings


class EntityMatcher:
    """Deterministic anchor + Fellegi-Sunter probabilistic + rapidfuzz linkage engine."""

    def __init__(
        self,
        *,
        blacklist: SharedEmailBlacklist | None = None,
        shared_ip_registry: SharedIpRegistry | None = None,
        prior_match_prob: float = 0.05,
        auto_merge_threshold: float = 0.90,
        possible_match_threshold: float = 0.55,
        verify_gstin_checksum: bool = True,
    ) -> None:
        self.blacklist = blacklist or SharedEmailBlacklist()
        self.shared_ip_registry = shared_ip_registry or SharedIpRegistry()
        self.prior_log_odds = math.log(prior_match_prob / (1.0 - prior_match_prob))
        self.auto_merge_threshold = auto_merge_threshold
        self.possible_match_threshold = possible_match_threshold
        self.verify_gstin_checksum = verify_gstin_checksum

    def score_pair(self, left: EntityRecord, right: EntityRecord) -> MatchScore:
        if left.tenant_id != right.tenant_id:
            return MatchScore(
                left_xref_id=left.xref_id,
                right_xref_id=right.xref_id,
                probability=0.0,
                log_odds=-35.0,
                decision="NO_MATCH",
                reasons=("cross_tenant_blocked",),
                warnings=(),
                shared_email_blocked=None,
                features=(),
            )

        log_odds = self.prior_log_odds
        features: list[FeatureContribution] = []
        reasons: list[str] = []
        warnings: list[str] = []
        deterministic_anchor = False
        hard_conflict = False
        shared_email_blocked: str | None = None
        shared_ip_blocked: str | None = None
        weak_signal_only = False

        # 1. CIN / LLPIN (statutory corporate anchor)
        cin_l = parse_cin(left.cin) if left.cin else None
        cin_r = parse_cin(right.cin) if right.cin else None
        if cin_l and cin_l.is_valid and cin_r and cin_r.is_valid:
            if cin_l.cin == cin_r.cin:
                w = _fs_weight(0.96, 0.0001)
                log_odds += w
                deterministic_anchor = True
                reasons.append(f"exact_cin:{cin_l.cin}")
                features.append(FeatureContribution("cin", "match", round(w, 3), str(cin_l.cin)))
            else:
                w = _fs_disagree_weight(0.96, 0.0001)
                log_odds += w
                hard_conflict = True
                reasons.append("cin_mismatch")
                features.append(FeatureContribution("cin", "mismatch", round(w, 3), f"{cin_l.cin} != {cin_r.cin}"))

        # 2. PAN (direct or extracted from multi-state GSTINs)
        pan_l, warn_l = _effective_pan(left, verify_gstin_checksum=self.verify_gstin_checksum)
        pan_r, warn_r = _effective_pan(right, verify_gstin_checksum=self.verify_gstin_checksum)
        warnings.extend(warn_l)
        warnings.extend(warn_r)
        if pan_l and pan_r:
            if pan_l == pan_r:
                w = _fs_weight(0.95, 0.0002)
                log_odds += w
                deterministic_anchor = True
                reasons.append(f"exact_pan:{pan_l}")
                features.append(FeatureContribution("pan", "match", round(w, 3), pan_l))
            else:
                w = _fs_disagree_weight(0.95, 0.0002)
                log_odds += w
                hard_conflict = True
                reasons.append("pan_mismatch")
                features.append(FeatureContribution("pan", "mismatch", round(w, 3), f"{pan_l} != {pan_r}"))

        # 3. Corporate email domain (generic webmail, distributors, and role-based emails never add domain weight)
        em_l = normalize_email(left.email)
        em_r = normalize_email(right.email)
        blocked_em_l, _ = self.blacklist.is_non_identifying_email(em_l) if em_l else (False, None)
        blocked_em_r, _ = self.blacklist.is_non_identifying_email(em_r) if em_r else (False, None)
        dom_l = extract_email_domain(left.domain) or (None if blocked_em_l else extract_email_domain(em_l))
        dom_r = extract_email_domain(right.domain) or (None if blocked_em_r else extract_email_domain(em_r))
        if dom_l and dom_r and dom_l == dom_r:
            if self.blacklist.is_hub_domain(dom_l):
                shared_email_blocked = dom_l
                warnings.append(f"hub_domain_ignored:{dom_l}")
                features.append(FeatureContribution("domain", "blocked", 0.0, f"hub:{dom_l}"))
            else:
                w = _fs_weight(0.85, 0.005)
                log_odds += w
                reasons.append(f"corporate_domain:{dom_l}")
                features.append(FeatureContribution("domain", "match", round(w, 3), dom_l))

        # 4. Email address (shared/generic/blacklisted emails strictly blocked from auto-merge)
        if em_l and em_r and em_l == em_r:
            blocked, block_reason = self.blacklist.is_non_identifying_email(em_l)
            if blocked:
                shared_email_blocked = em_l
                warnings.append(f"shared_email_blocked:{block_reason}:{em_l}")
                features.append(FeatureContribution("email", "blocked", 0.0, f"{block_reason}:{em_l}"))
            else:
                w = _fs_weight(0.80, 0.002)
                log_odds += w
                reasons.append(f"exact_email:{em_l}")
                features.append(FeatureContribution("email", "match", round(w, 3), em_l))

        # 5. Phone (+91 E.164)
        ph_l = normalize_indian_phone(left.phone) if left.phone else None
        ph_r = normalize_indian_phone(right.phone) if right.phone else None
        if ph_l and ph_l.is_valid and ph_r and ph_r.is_valid and ph_l.e164 == ph_r.e164:
            w = _fs_weight(0.70, 0.005)
            log_odds += w
            reasons.append(f"exact_phone:{ph_l.e164}")
            features.append(FeatureContribution("phone", "match", round(w, 3), str(ph_l.e164)))

        # 6. Canonical company name similarity via rapidfuzz + guarded Indian phonetic match
        name_l = canonicalize_company_name(left.name)
        name_r = canonicalize_company_name(right.name)
        sim = _name_similarity(name_l.core_name, name_r.core_name)
        ph_l = phonetic_company_key(left.name)
        ph_r = phonetic_company_key(right.name)
        brand_l = core_brand_tokens(left.name)
        brand_r = core_brand_tokens(right.name)
        brands_conflict = _has_conflicting_brand_tokens(brand_l, brand_r)
        phonetic_match = bool(ph_l and ph_r and ph_l == ph_r and not brands_conflict)

        if phonetic_match:
            w = _fs_weight(0.84, 0.01)
            log_odds += w
            reasons.append(f"phonetic_name_match:{ph_l}")
            features.append(FeatureContribution("phonetic_name", "match", round(w, 3), ph_l))
            if sim >= 0.78:
                features.append(FeatureContribution("name", "match", 0.0, f"sim={sim:.3f}"))
        elif sim >= 0.94 and not brands_conflict:
            w = _fs_weight(0.82, 0.01)
            log_odds += w
            reasons.append(f"name_exact_or_near:{sim:.2f}")
            features.append(FeatureContribution("name", "match", round(w, 3), f"sim={sim:.3f}"))
        elif brands_conflict:
            # Distinct non-generic core brands sharing prefix/descriptors (e.g. Sri Ganesh vs Sri Balaji)
            w = _fs_disagree_weight(0.85, 0.05)
            log_odds += w
            features.append(
                FeatureContribution(
                    "name",
                    "mismatch",
                    round(w, 3),
                    f"brand_mismatch:{sorted(brand_l)}!={sorted(brand_r)}",
                )
            )
        elif sim >= 0.78:
            w = _fs_weight(0.55, 0.08)
            log_odds += w
            reasons.append(f"name_fuzzy:{sim:.2f}")
            features.append(FeatureContribution("name", "partial", round(w, 3), f"sim={sim:.3f}"))
        elif name_l.core_name and name_r.core_name:
            w = _fs_disagree_weight(0.75, 0.05)
            log_odds += w
            features.append(FeatureContribution("name", "mismatch", round(w, 3), f"sim={sim:.3f}"))

        # 7. City boost (weak corroborating signal)
        if left.city and right.city and left.city.strip().lower() == right.city.strip().lower():
            w = _fs_weight(0.55, 0.12)
            log_odds += w
            features.append(FeatureContribution("city", "match", round(w, 3), left.city.strip()))

        # 8. Multiple Shipping Addresses / Indian 6-digit PIN codes & resilient district corroboration
        addr_l = {normalize_address(a, left.city) for a in left.shipping_addresses if a and a.strip()}
        addr_r = {normalize_address(a, right.city) for a in right.shipping_addresses if a and a.strip()}
        street_pin_match = next((a for a in (addr_l & addr_r) if "|" in a), None)
        pin_res_l = [resolve_indian_pin_location(p, city_hint=left.city, known_pins=right.pin_codes) for p in left.pin_codes]
        pin_res_r = [resolve_indian_pin_location(p, city_hint=right.city, known_pins=left.pin_codes) for p in right.pin_codes]
        for pr in (*pin_res_l, *pin_res_r):
            if pr.repaired_from_typo and pr.warning:
                warnings.append(pr.warning)
        pin_l = {pr.pin_code for pr in pin_res_l if pr.pin_code} | {normalize_indian_pin(p) for p in left.pin_codes}
        pin_r = {pr.pin_code for pr in pin_res_r if pr.pin_code} | {normalize_indian_pin(p) for p in right.pin_codes}
        pin_l.discard(None)
        pin_r.discard(None)
        shared_pins = sorted(p for p in (pin_l & pin_r) if p)
        dist_l = {pr.district for pr in pin_res_l if pr.district}
        dist_r = {pr.district for pr in pin_res_r if pr.district}
        shared_districts = sorted(dist_l & dist_r)
        if street_pin_match:
            w = _fs_weight(0.65, 0.01)
            log_odds += w
            reasons.append(f"exact_shipping_address:{street_pin_match}")
            features.append(FeatureContribution("shipping_address", "match", round(w, 3), street_pin_match))
        elif shared_pins:
            # PIN-only match is weak (handles multi-tenant MIDC/GIDC industrial estates)
            w = _fs_weight(0.40, 0.10)
            log_odds += w
            weak_signal_only = True
            reasons.append(f"pin_only_match:{shared_pins[0]}")
            features.append(FeatureContribution("pin_code", "partial", round(w, 3), f"pin_only:{shared_pins[0]}"))
        elif shared_districts:
            w = _fs_weight(0.32, 0.15)
            log_odds += w
            weak_signal_only = True
            reasons.append(f"postal_district_match:{shared_districts[0]}")
            features.append(
                FeatureContribution("postal_district", "partial", round(w, 3), f"district:{shared_districts[0]}")
            )

        # 9. Shared IP / NAT Supernode guard
        ips_l = {normalize_ip(ip) for ip in left.ip_addresses}
        ips_r = {normalize_ip(ip) for ip in right.ip_addresses}
        ips_l.discard(None)
        ips_r.discard(None)
        common_ips = sorted(ip for ip in (ips_l & ips_r) if ip)
        if common_ips:
            blocked_ip = next(
                (ip for ip in common_ips if self.shared_ip_registry.is_shared_ip(ip)[0]),
                None,
            )
            if blocked_ip is not None:
                shared_ip_blocked = blocked_ip
                warnings.append(f"shared_ip_supernode_ignored:{blocked_ip}")
                features.append(
                    FeatureContribution("ip_address", "blocked", 0.0, f"shared_ip_supernode:{blocked_ip}")
                )
            else:
                w = _fs_weight(0.35, 0.08)
                log_odds += w
                weak_signal_only = True
                reasons.append(f"weak_ip_match:{common_ips[0]}")
                features.append(
                    FeatureContribution("ip_address", "partial", round(w, 3), f"weak_ip:{common_ips[0]}")
                )

        # 10. Device ID (weak signal unless corroborated by statutory/corporate anchor)
        devs_l = {d.strip().lower() for d in left.device_ids if d and d.strip()}
        devs_r = {d.strip().lower() for d in right.device_ids if d and d.strip()}
        common_devs = sorted(devs_l & devs_r)
        if common_devs:
            w = _fs_weight(0.42, 0.06)
            log_odds += w
            weak_signal_only = True
            reasons.append(f"weak_device_match:{common_devs[0]}")
            features.append(
                FeatureContribution("device_id", "partial", round(w, 3), f"device:{common_devs[0]}")
            )

        prob = round(_sigmoid(log_odds), 4)

        # Decision gating: never auto-merge on blocked emails, shared IPs, PIN-only, or weak signals alone
        has_strong_business_anchor = deterministic_anchor or any(
            f.field_name in {"domain", "email"} and f.status == "match" for f in features
        )
        has_email_name_anchor = (
            any(f.field_name == "email" and f.status == "match" for f in features)
            and sim >= 0.78
        )
        has_non_blocked_anchor = has_strong_business_anchor or has_email_name_anchor or any(
            f.field_name == "phone" and f.status == "match" for f in features
        )
        only_weak_signals = (
            weak_signal_only and not has_strong_business_anchor and not has_email_name_anchor
        )
        has_phone_match = any(f.field_name == "phone" and f.status == "match" for f in features)
        if hard_conflict:
            decision: MatchDecision = (
                "POSSIBLE_MATCH" if ((sim >= 0.80 or phonetic_match) and not brands_conflict or shared_email_blocked) else "NO_MATCH"
            )
            reasons.append("legal_id_conflict_requires_review")
        elif shared_email_blocked and not has_non_blocked_anchor:
            decision = "POSSIBLE_MATCH" if (sim >= 0.65 and not brands_conflict) else "NO_MATCH"
            reasons.append("auto_merge_blocked_by_shared_email_guard")
        elif shared_ip_blocked and not has_non_blocked_anchor:
            decision = "POSSIBLE_MATCH" if (sim >= 0.78 and not brands_conflict) else "NO_MATCH"
            reasons.append("auto_merge_blocked_by_shared_ip_guard")
        elif brands_conflict and not deterministic_anchor and not has_strong_business_anchor:
            decision = "NO_MATCH"
            reasons.append("core_brand_tokens_differ")
        elif only_weak_signals:
            if prob >= self.auto_merge_threshold or prob >= self.possible_match_threshold:
                decision = "POSSIBLE_MATCH"
                reasons.append("capped_possible_match_weak_signal_only")
            else:
                decision = "NO_MATCH"
        elif has_phone_match and not has_strong_business_anchor and not has_email_name_anchor:
            decision = "POSSIBLE_MATCH" if prob >= self.possible_match_threshold else "NO_MATCH"
            reasons.append("capped_possible_match_phone_only_without_statutory_anchor")
        elif deterministic_anchor or prob >= self.auto_merge_threshold:
            decision = "AUTO_MERGE"
        elif prob >= self.possible_match_threshold:
            decision = "POSSIBLE_MATCH"
        else:
            decision = "NO_MATCH"

        return MatchScore(
            left_xref_id=left.xref_id,
            right_xref_id=right.xref_id,
            probability=prob,
            log_odds=round(log_odds, 4),
            decision=decision,
            reasons=tuple(dict.fromkeys(reasons)),
            warnings=tuple(dict.fromkeys(warnings)),
            shared_email_blocked=shared_email_blocked,
            features=tuple(features),
            shared_ip_blocked=shared_ip_blocked,
            weak_signal_only=only_weak_signals,
        )

    def match_records(
        self,
        records: Sequence[EntityRecord],
        *,
        max_block_size: int = 50,
    ) -> tuple[list[MatchScore], Any]:
        """Run smart blocking + supernode isolation followed by hybrid pairwise scoring."""
        active_ip_reg = SharedIpRegistry.from_records(
            records,
            known_nat_ips=tuple(self.shared_ip_registry._explicit_shared),
            min_distinct_orgs=self.shared_ip_registry.min_distinct_orgs,
        )
        prev_reg = self.shared_ip_registry
        self.shared_ip_registry = active_ip_reg
        try:
            blocking = generate_candidate_pairs(
                records,
                blacklist=self.blacklist,
                shared_ip_registry=active_ip_reg,
                max_block_size=max_block_size,
                verify_gstin_checksum=self.verify_gstin_checksum,
            )
            by_id = {r.xref_id: r for r in records}
            scores = [
                self.score_pair(by_id[left_id], by_id[right_id])
                for left_id, right_id in blocking.candidate_pairs
            ]
            return scores, blocking
        finally:
            self.shared_ip_registry = prev_reg


def generate_candidate_pairs_duckdb(
    records: Sequence[EntityRecord],
    *,
    blacklist: SharedEmailBlacklist | None = None,
    verify_gstin_checksum: bool = True,
) -> list[tuple[str, str]]:
    """Run in-process DuckDB SQL blocking join over normalized entity identifiers.

    Requires the real `duckdb` package (never falls back silently to a fake DuckDB object).
    """
    try:
        import duckdb  # type: ignore[import-not-found]
    except ImportError as exc:
        raise OptionalDependencyError(
            "duckdb is not installed; install dependencies via `uv sync` in apps/api to run DuckDB SQL blocking."
        ) from exc

    bl = blacklist or SharedEmailBlacklist()
    rows: list[tuple[str, str, str | None, str | None, str | None]] = []
    for rec in records:
        pan, _ = _effective_pan(rec, verify_gstin_checksum=verify_gstin_checksum)
        cin_res = parse_cin(rec.cin) if rec.cin else None
        dom = extract_email_domain(rec.domain) or extract_email_domain(rec.email)
        safe_dom = dom if (dom and not bl.is_hub_domain(dom)) else None
        rows.append((rec.xref_id, rec.tenant_id, pan, cin_res.cin if (cin_res and cin_res.is_valid) else None, safe_dom))

    con = duckdb.connect(database=":memory:")
    try:
        con.execute(
            "CREATE TABLE entities (xref_id VARCHAR, tenant_id VARCHAR, pan VARCHAR, cin VARCHAR, domain VARCHAR)"
        )
        if rows:
            con.executemany("INSERT INTO entities VALUES (?, ?, ?, ?, ?)", rows)
        result = con.execute(
            """
            SELECT DISTINCT a.xref_id, b.xref_id
            FROM entities a
            JOIN entities b
              ON a.tenant_id = b.tenant_id
             AND a.xref_id < b.xref_id
             AND (
                 (a.pan IS NOT NULL AND a.pan = b.pan)
                 OR (a.cin IS NOT NULL AND a.cin = b.cin)
                 OR (a.domain IS NOT NULL AND a.domain = b.domain)
             )
            ORDER BY a.xref_id, b.xref_id
            """
        ).fetchall()
        return [(str(r[0]), str(r[1])) for r in result]
    finally:
        con.close()


def link_records_with_splink(
    records: Sequence[EntityRecord],
    *,
    match_probability_threshold: float = 0.55,
    estimate_parameters: bool = True,
    max_pairs_for_u_estimation: int = 1_000_000,
) -> list[dict[str, Any]]:
    """Run real Splink (DuckDB backend) Fellegi-Sunter linkage when `splink` is installed.

    Estimates u-probabilities (random sampling) and m-probabilities (EM) before predict()
    so Splink 4 does not fail on uninitialized comparison parameters.
    Raises OptionalDependencyError when `splink` or `duckdb` is unavailable — never mocks Splink.
    """
    try:
        import pandas as pd  # type: ignore[import-not-found]
        import splink.comparison_library as cl  # type: ignore[import-not-found]
        from splink import DuckDBAPI, Linker, SettingsCreator, block_on  # type: ignore[import-not-found]
    except ImportError as exc:
        raise OptionalDependencyError(
            "splink is not installed; install `splink` + `duckdb` to execute Splink Fellegi-Sunter linkage."
        ) from exc

    frame = pd.DataFrame(
        [
            {
                "unique_id": r.xref_id,
                "tenant_id": r.tenant_id,
                "core_name": canonicalize_company_name(r.name).core_name,
                "pan": r.pan,
                "cin": r.cin,
                "city": (r.city or "").strip().lower() or None,
            }
            for r in records
        ]
    )
    settings = SettingsCreator(
        link_type="dedupe_only",
        blocking_rules_to_generate_predictions=[
            block_on("tenant_id", "pan"),
            block_on("tenant_id", "cin"),
            block_on("tenant_id", "city"),
        ],
        comparisons=[
            cl.ExactMatch("pan"),
            cl.ExactMatch("cin"),
            cl.JaroWinklerAtThresholds("core_name", [0.92, 0.80]),
            cl.ExactMatch("city"),
        ],
    )
    linker = Linker(frame, settings, db_api=DuckDBAPI())
    if estimate_parameters:
        linker.training.estimate_u_using_random_sampling(max_pairs=max_pairs_for_u_estimation)
        if len(frame) >= 20:
            linker.training.estimate_parameters_using_expectation_maximisation(
                block_on("tenant_id", "city")
            )
    predictions = linker.predict(threshold_match_probability=match_probability_threshold)
    return predictions.as_pandas_dataframe().to_dict(orient="records")
