"""Smart blocking, supernode hub isolation, and non-identifying shared-email blacklist (EC-7)."""
from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

from app.er.normalizer import (
    canonicalize_company_name,
    extract_email_domain,
    normalize_email,
    normalize_indian_phone,
    parse_cin,
    validate_gstin,
    validate_pan,
)

GENERIC_WEBMAIL_DOMAINS: frozenset[str] = frozenset(
    {
        "gmail.com",
        "googlemail.com",
        "yahoo.com",
        "yahoo.co.in",
        "ymail.com",
        "outlook.com",
        "hotmail.com",
        "live.com",
        "msn.com",
        "icloud.com",
        "me.com",
        "rediffmail.com",
        "proton.me",
        "protonmail.com",
        "aol.com",
        "gmx.com",
    }
)

ROLE_LOCAL_PARTS: frozenset[str] = frozenset(
    {
        "sales",
        "info",
        "accounts",
        "account",
        "billing",
        "purchase",
        "procurement",
        "support",
        "helpdesk",
        "admin",
        "contact",
        "enquiry",
        "inquiry",
        "office",
        "noreply",
        "no-reply",
        "finance",
        "hr",
        "orders",
        "order",
        "hello",
        "team",
    }
)

DEFAULT_NATIONAL_DISTRIBUTOR_DOMAINS: frozenset[str] = frozenset(
    {
        "element14.com",
        "digikey.com",
        "mouser.com",
        "robu.in",
        "rs-online.com",
        "indiamart.com",
        "tradeindia.com",
    }
)

# Autonomous academic/research labs commonly share institutional domains (ADR-0007 / TRD §1.2)
ACADEMIC_DOMAIN_SUFFIXES: tuple[str, ...] = (
    ".ac.in",
    ".edu.in",
    ".edu",
    ".ac.uk",
    ".res.in",
    ".ernet.in",
)
_ROLE_LOCAL_SPLIT_RE = re.compile(r"[+._-]+")


@dataclass(frozen=True, slots=True)
class EntityRecord:
    """Normalized candidate entity shard entering blocking, matching, and resolution."""

    xref_id: str
    tenant_id: str
    source_system: str
    source_record_id: str
    episode_id: str
    name: str
    pan: str | None = None
    gstin: str | None = None
    cin: str | None = None
    email: str | None = None
    domain: str | None = None
    phone: str | None = None
    city: str | None = None
    state_code: str | None = None
    payment_terms: str | None = None
    epistemic_tier: str = "OBSERVED_FACT"
    recorded_at: str = ""
    extra_fields: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class SupernodeNotice:
    block_key: str
    block_size: int
    reason: str


@dataclass(frozen=True, slots=True)
class BlockingResult:
    candidate_pairs: tuple[tuple[str, str], ...]
    naive_comparisons: int
    candidate_count: int
    comparisons_avoided: int
    isolated_supernodes: tuple[SupernodeNotice, ...]


class SharedEmailBlacklist:
    """Tracks generic webmail, role addresses, hub distributors, and dynamically blacklisted emails."""

    def __init__(
        self,
        *,
        webmail_domains: frozenset[str] = GENERIC_WEBMAIL_DOMAINS,
        distributor_domains: frozenset[str] = DEFAULT_NATIONAL_DISTRIBUTOR_DOMAINS,
        role_local_parts: frozenset[str] = ROLE_LOCAL_PARTS,
        initial_emails: Sequence[str] = (),
    ) -> None:
        self.webmail_domains = set(d.lower() for d in webmail_domains)
        self.distributor_domains = set(d.lower() for d in distributor_domains)
        self.role_local_parts = set(p.lower() for p in role_local_parts)
        self._explicit_emails: set[str] = set()
        for email in initial_emails:
            self.add_email(email)

    def add_email(self, raw_email: str) -> None:
        norm = normalize_email(raw_email)
        if norm:
            self._explicit_emails.add(norm)

    def add_hub_domain(self, domain: str) -> None:
        cleaned = extract_email_domain(domain)
        if cleaned:
            self.distributor_domains.add(cleaned)

    def is_generic_webmail(self, email_or_domain: str | None) -> bool:
        dom = extract_email_domain(email_or_domain)
        return dom in self.webmail_domains if dom else False

    def is_academic_domain(self, email_or_domain: str | None) -> bool:
        dom = extract_email_domain(email_or_domain)
        if not dom:
            return False
        return any(dom.endswith(suffix) and len(dom) > len(suffix) for suffix in ACADEMIC_DOMAIN_SUFFIXES)

    def is_hub_domain(self, email_or_domain: str | None) -> bool:
        dom = extract_email_domain(email_or_domain)
        if not dom:
            return False
        return (
            dom in self.webmail_domains
            or dom in self.distributor_domains
            or self.is_academic_domain(dom)
        )

    def is_non_identifying_email(self, raw_email: str | None) -> tuple[bool, str | None]:
        norm = normalize_email(raw_email)
        if not norm:
            return False, None
        if norm in self._explicit_emails:
            return True, "explicitly_blacklisted"
        local, dom = norm.split("@", 1)
        if dom in self.webmail_domains:
            return True, "generic_webmail_domain"
        if dom in self.distributor_domains:
            return True, "national_distributor_hub"
        if self.is_academic_domain(dom):
            return True, "shared_academic_domain"
        base_local = _ROLE_LOCAL_SPLIT_RE.split(local, maxsplit=1)[0]
        if base_local in self.role_local_parts:
            return True, "role_based_shared_email"
        return False, None

    @property
    def explicit_emails(self) -> frozenset[str]:
        return frozenset(self._explicit_emails)


def _name_trigrams(core_name: str, *, limit: int = 8) -> tuple[str, ...]:
    compact = core_name.replace(" ", "")
    if len(compact) < 3:
        return (compact,) if compact else ()
    grams = sorted({compact[i : i + 3] for i in range(len(compact) - 2)})
    return tuple(grams[:limit])


def build_blocking_keys(
    record: EntityRecord,
    *,
    blacklist: SharedEmailBlacklist | None = None,
    verify_gstin_checksum: bool = True,
) -> tuple[str, ...]:
    """Compute typed deterministic & trigram blocking keys, excluding supernode hubs."""
    bl = blacklist or SharedEmailBlacklist()
    keys: set[str] = set()

    if record.cin:
        cin_res = parse_cin(record.cin)
        if cin_res.is_valid and cin_res.cin:
            keys.add(f"cin:{cin_res.cin}")

    if record.gstin:
        gst_res = validate_gstin(record.gstin, verify_checksum=verify_gstin_checksum)
        if gst_res.is_valid and gst_res.gstin:
            keys.add(f"gstin:{gst_res.gstin}")
            if gst_res.pan:
                keys.add(f"pan:{gst_res.pan}")

    if record.pan:
        pan_res = validate_pan(record.pan)
        if pan_res.is_valid and pan_res.pan:
            keys.add(f"pan:{pan_res.pan}")

    dom = extract_email_domain(record.domain) or extract_email_domain(record.email)
    if dom and not bl.is_hub_domain(dom):
        keys.add(f"domain:{dom}")

    if record.email:
        blocked, _ = bl.is_non_identifying_email(record.email)
        if not blocked:
            norm_em = normalize_email(record.email)
            if norm_em:
                keys.add(f"email:{norm_em}")

    if record.phone:
        phone_res = normalize_indian_phone(record.phone)
        if phone_res.is_valid and phone_res.e164:
            keys.add(f"phone:{phone_res.e164}")

    norm_name = canonicalize_company_name(record.name)
    if norm_name.tokens:
        first_tok = norm_name.tokens[0]
        if len(first_tok) >= 3:
            keys.add(f"prefix:{first_tok[:4]}")
        for gram in _name_trigrams(norm_name.core_name):
            keys.add(f"tri:{gram}")

    return tuple(sorted(keys))


def generate_candidate_pairs(
    records: Sequence[EntityRecord],
    *,
    blacklist: SharedEmailBlacklist | None = None,
    max_block_size: int = 50,
    verify_gstin_checksum: bool = True,
) -> BlockingResult:
    """Generate deduplicated candidate xref pairs via smart blocking with supernode isolation."""
    bl = blacklist or SharedEmailBlacklist()
    n = len(records)
    naive = n * (n - 1) // 2

    blocks: dict[str, list[EntityRecord]] = defaultdict(list)
    isolated: list[SupernodeNotice] = []
    seen_isolated_keys: set[str] = set()

    for rec in records:
        dom = extract_email_domain(rec.domain) or extract_email_domain(rec.email)
        if dom and bl.is_hub_domain(dom):
            key = f"domain:{dom}"
            if key not in seen_isolated_keys:
                reason = "generic_webmail_domain" if bl.is_generic_webmail(dom) else "national_distributor_hub"
                isolated.append(SupernodeNotice(block_key=key, block_size=1, reason=reason))
                seen_isolated_keys.add(key)

        for bkey in build_blocking_keys(
            rec,
            blacklist=bl,
            verify_gstin_checksum=verify_gstin_checksum,
        ):
            blocks[bkey].append(rec)

    pair_set: set[tuple[str, str]] = set()
    for bkey, members in sorted(blocks.items()):
        if len(members) < 2:
            continue
        if len(members) > max_block_size:
            isolated.append(
                SupernodeNotice(
                    block_key=bkey,
                    block_size=len(members),
                    reason=f"block_size_exceeds_cap({max_block_size})",
                )
            )
            continue
        # Only pair records within the same tenant to preserve strict tenant isolation.
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                left, right = members[i], members[j]
                if left.tenant_id != right.tenant_id:
                    continue
                if left.xref_id == right.xref_id:
                    continue
                a, b = sorted((left.xref_id, right.xref_id))
                pair_set.add((a, b))

    ordered_pairs = tuple(sorted(pair_set))
    return BlockingResult(
        candidate_pairs=ordered_pairs,
        naive_comparisons=naive,
        candidate_count=len(ordered_pairs),
        comparisons_avoided=max(0, naive - len(ordered_pairs)),
        isolated_supernodes=tuple(isolated),
    )
