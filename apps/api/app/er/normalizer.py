"""Indian statutory identifier normalizer (GSTIN, PAN, CIN/LLPIN, +91 E.164, legal suffixes)."""
from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass

# Official GSTN Base-36 checksum alphabet
_GSTIN_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_GSTIN_FORMAT_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
_PAN_FORMAT_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
_CIN_FORMAT_RE = re.compile(r"^([LU])([0-9]{5})([A-Z]{2})([0-9]{4})([A-Z]{3})([0-9]{6})$")
_LLPIN_FORMAT_RE = re.compile(r"^([A-Z]{3})-?([0-9]{4})$")
_EMAIL_FORMAT_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Active state & UT codes (01-38, incl. 26 & 38) + 97 (Other Territory) + 99 (Centre Jurisdiction)
GSTIN_STATE_NAMES: dict[str, str] = {
    "01": "Jammu and Kashmir",
    "02": "Himachal Pradesh",
    "03": "Punjab",
    "04": "Chandigarh",
    "05": "Uttarakhand",
    "06": "Haryana",
    "07": "Delhi",
    "08": "Rajasthan",
    "09": "Uttar Pradesh",
    "10": "Bihar",
    "11": "Sikkim",
    "12": "Arunachal Pradesh",
    "13": "Nagaland",
    "14": "Manipur",
    "15": "Mizoram",
    "16": "Tripura",
    "17": "Meghalaya",
    "18": "Assam",
    "19": "West Bengal",
    "20": "Jharkhand",
    "21": "Odisha",
    "22": "Chhattisgarh",
    "23": "Madhya Pradesh",
    "24": "Gujarat",
    "25": "Daman and Diu (Legacy pre-merger)",
    "26": "Dadra and Nagar Haveli and Daman and Diu",
    "27": "Maharashtra",
    "28": "Andhra Pradesh (Legacy pre-bifurcation)",
    "29": "Karnataka",
    "30": "Goa",
    "31": "Lakshadweep",
    "32": "Kerala",
    "33": "Tamil Nadu",
    "34": "Puducherry",
    "35": "Andaman and Nicobar Islands",
    "36": "Telangana",
    "37": "Andhra Pradesh",
    "38": "Ladakh",
    "97": "Other Territory",
    "99": "Centre Jurisdiction",
}

ACTIVE_GSTIN_STATE_CODES: frozenset[str] = frozenset(
    {f"{i:02d}" for i in range(1, 39)} | {"97", "99"}
)
LEGACY_GSTIN_STATE_CODES: dict[str, str] = {
    "25": "Legacy state code 25 (pre-merger Daman & Diu); successor code is 26.",
    "28": "Legacy state code 28 (pre-bifurcation Andhra Pradesh); successor codes are 37 (AP) / 36 (Telangana).",
}

PAN_ENTITY_TYPES: dict[str, str] = {
    "A": "Association of Persons",
    "B": "Body of Individuals",
    "C": "Company",
    "F": "Firm / LLP",
    "G": "Government",
    "H": "Hindu Undivided Family",
    "J": "Artificial Juridical Person",
    "L": "Local Authority",
    "P": "Individual",
    "T": "Trust",
}

CIN_OWNERSHIP_TYPES: dict[str, str] = {
    "PTC": "Private Limited Company",
    "PLC": "Public Limited Company",
    "OPC": "One Person Company",
    "LLP": "Limited Liability Partnership",
    "GOI": "Government of India Company",
    "SGC": "State Government Company",
    "NPL": "Section 8 Non-Profit Company",
    "FTC": "Subsidiary of Foreign Company",
    "ULT": "Unlimited Company",
    "GAT": "Guarantee and Association Company",
}

# Ordered longest/most-specific first so compound suffixes canonicalize cleanly.
_LEGAL_SUFFIX_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?:\(\s*opc\s*\)|one\s+person\s+company)\s+(?:private|pvt\.?|p\.?)\s+(?:limited|ltd\.?)\s*$"), "OPC_PRIVATE_LIMITED"),
    (re.compile(r"(?:private|pvt\.?|p\.?|\(\s*p\s*\))\s+(?:limited|ltd\.?)\s*$"), "PRIVATE_LIMITED"),
    (re.compile(r"(?:private|pvt\.?)\s+ltd\s*$"), "PRIVATE_LIMITED"),
    (re.compile(r"(?:public)\s+(?:limited|ltd\.?)\s*$"), "LIMITED"),
    (re.compile(r"(?:limited\s+liability\s+partnership|l\.?\s*l\.?\s*p\.?)\s*$"), "LLP"),
    (re.compile(r"(?:opc)\s*$"), "OPC"),
    (re.compile(r"(?:limited|ltd\.?)\s*$"), "LIMITED"),
    (re.compile(r"(?:company|co\.?)\s*$"), "COMPANY"),
    (re.compile(r"(?:incorporated|inc\.?)\s*$"), "INC"),
)

_HONORIFIC_PREFIX_RE = re.compile(r"^(?:m\s*/\s*s\.?|messrs\.?)\s+", re.IGNORECASE)
_PUNCT_NOISE_RE = re.compile(r"[,;:'\"`]+")
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class PANResult:
    raw: str
    pan: str | None
    is_valid: bool
    entity_type: str | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class GSTINResult:
    raw: str
    gstin: str | None
    is_valid: bool
    checksum_valid: bool
    expected_check_digit: str | None = None
    state_code: str | None = None
    state_name: str | None = None
    pan: str | None = None
    entity_type: str | None = None
    registration_number: str | None = None
    legacy_state_warning: bool = False
    warnings: tuple[str, ...] = ()
    error: str | None = None


@dataclass(frozen=True, slots=True)
class CINResult:
    raw: str
    cin: str | None
    is_valid: bool
    identifier_kind: str | None = None  # "CIN" | "LLPIN"
    listing_status: str | None = None  # "listed" | "unlisted"
    nic_code: str | None = None
    roc_state_code: str | None = None
    incorporation_year: int | None = None
    company_class_code: str | None = None
    company_class: str | None = None
    registration_number: str | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class PhoneResult:
    raw: str
    e164: str | None
    is_valid: bool
    line_type: str | None = None  # "mobile" | "landline"
    error: str | None = None


@dataclass(frozen=True, slots=True)
class NormalizedCompanyName:
    raw: str
    core_name: str
    legal_form: str | None
    canonical_display: str
    tokens: tuple[str, ...]


def compute_gstin_check_digit(gstin_prefix14: str) -> str:
    """Compute official GSTN Mod-36 check digit over the first 14 alphanumeric characters."""
    if len(gstin_prefix14) != 14:
        raise ValueError("Expected exactly 14 characters to compute GSTIN check digit.")
    total = 0
    for idx, ch in enumerate(gstin_prefix14.upper()):
        code_point = _GSTIN_ALPHABET.find(ch)
        if code_point < 0:
            raise ValueError(f"Invalid GSTIN character '{ch}' at position {idx + 1}.")
        factor = 2 if idx % 2 == 1 else 1
        product = code_point * factor
        total += (product // 36) + (product % 36)
    remainder = total % 36
    return _GSTIN_ALPHABET[(36 - remainder) % 36]


def validate_pan(raw: str | None) -> PANResult:
    """Validate and parse a 10-character Indian Permanent Account Number (PAN)."""
    if not raw or not str(raw).strip():
        return PANResult(raw=raw or "", pan=None, is_valid=False, error="Empty PAN.")
    cleaned = re.sub(r"[\s-]+", "", str(raw)).upper()
    if not _PAN_FORMAT_RE.match(cleaned):
        return PANResult(raw=str(raw), pan=None, is_valid=False, error=f"Invalid PAN format: '{cleaned}'.")
    return PANResult(
        raw=str(raw),
        pan=cleaned,
        is_valid=True,
        entity_type=PAN_ENTITY_TYPES.get(cleaned[3]),
    )


def validate_gstin(raw: str | None, *, verify_checksum: bool = True) -> GSTINResult:
    """Validate and parse a 15-character GSTIN, extracting state code, legacy warnings, and PAN."""
    if not raw or not str(raw).strip():
        return GSTINResult(raw=raw or "", gstin=None, is_valid=False, checksum_valid=False, error="Empty GSTIN.")

    cleaned = re.sub(r"[\s-]+", "", str(raw)).upper()
    if not _GSTIN_FORMAT_RE.match(cleaned):
        return GSTINResult(
            raw=str(raw),
            gstin=None,
            is_valid=False,
            checksum_valid=False,
            error=f"Invalid GSTIN format: '{cleaned}'.",
        )

    state_code = cleaned[:2]
    warnings: list[str] = []
    legacy_warning = False

    if state_code in LEGACY_GSTIN_STATE_CODES:
        legacy_warning = True
        warnings.append(LEGACY_GSTIN_STATE_CODES[state_code])
    elif state_code not in ACTIVE_GSTIN_STATE_CODES:
        return GSTINResult(
            raw=str(raw),
            gstin=None,
            is_valid=False,
            checksum_valid=False,
            state_code=state_code,
            error=f"Unsupported GSTIN state code: '{state_code}'.",
        )

    expected = compute_gstin_check_digit(cleaned[:14])
    checksum_ok = cleaned[14] == expected
    if not checksum_ok:
        if verify_checksum:
            return GSTINResult(
                raw=str(raw),
                gstin=None,
                is_valid=False,
                checksum_valid=False,
                expected_check_digit=expected,
                state_code=state_code,
                state_name=GSTIN_STATE_NAMES.get(state_code),
                legacy_state_warning=legacy_warning,
                warnings=tuple(warnings),
                error=f"GSTIN checksum mismatch: got '{cleaned[14]}', expected '{expected}'.",
            )
        warnings.append(
            f"Checksum mismatch bypassed (got '{cleaned[14]}', expected '{expected}'); synthetic/legacy mode."
        )

    pan = cleaned[2:12]
    return GSTINResult(
        raw=str(raw),
        gstin=cleaned,
        is_valid=True,
        checksum_valid=checksum_ok,
        expected_check_digit=expected,
        state_code=state_code,
        state_name=GSTIN_STATE_NAMES.get(state_code),
        pan=pan,
        entity_type=PAN_ENTITY_TYPES.get(pan[3]),
        registration_number=cleaned[12],
        legacy_state_warning=legacy_warning,
        warnings=tuple(warnings),
    )


def extract_pan_from_gstin(raw: str | None, *, verify_checksum: bool = True) -> str | None:
    """Return the embedded 10-char PAN from a valid GSTIN, or None if invalid."""
    res = validate_gstin(raw, verify_checksum=verify_checksum)
    return res.pan if res.is_valid else None


def parse_cin(raw: str | None) -> CINResult:
    """Parse a 21-character Indian MCA CIN (or 7-char LLPIN)."""
    if not raw or not str(raw).strip():
        return CINResult(raw=raw or "", cin=None, is_valid=False, error="Empty CIN/LLPIN.")

    cleaned = re.sub(r"\s+", "", str(raw)).upper()
    cin_match = _CIN_FORMAT_RE.match(cleaned)
    if cin_match:
        listing, nic, state, year_str, cls_code, reg_no = cin_match.groups()
        year = int(year_str)
        if year < 1850 or year > 2100:
            return CINResult(
                raw=str(raw),
                cin=None,
                is_valid=False,
                error=f"Implausible CIN incorporation year: {year}.",
            )
        return CINResult(
            raw=str(raw),
            cin=cleaned,
            is_valid=True,
            identifier_kind="CIN",
            listing_status="listed" if listing == "L" else "unlisted",
            nic_code=nic,
            roc_state_code=state,
            incorporation_year=year,
            company_class_code=cls_code,
            company_class=CIN_OWNERSHIP_TYPES.get(cls_code, "Other"),
            registration_number=reg_no,
        )

    llp_match = _LLPIN_FORMAT_RE.match(cleaned)
    if llp_match:
        alpha, digits = llp_match.groups()
        return CINResult(
            raw=str(raw),
            cin=f"{alpha}-{digits}",
            is_valid=True,
            identifier_kind="LLPIN",
            company_class_code="LLP",
            company_class=CIN_OWNERSHIP_TYPES["LLP"],
            registration_number=digits,
        )

    return CINResult(raw=str(raw), cin=None, is_valid=False, error=f"Invalid CIN/LLPIN format: '{cleaned}'.")


def normalize_indian_phone(raw: str | None) -> PhoneResult:
    """Normalize Indian mobile/landline numbers into +91 E.164 format."""
    if not raw or not str(raw).strip():
        return PhoneResult(raw=raw or "", e164=None, is_valid=False, error="Empty phone number.")

    digits = re.sub(r"\D+", "", str(raw))
    if digits.startswith("0091") and len(digits) == 14:
        national = digits[4:]
    elif digits.startswith("91") and len(digits) == 12:
        national = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        national = digits[1:]
    elif len(digits) == 10:
        national = digits
    else:
        return PhoneResult(
            raw=str(raw),
            e164=None,
            is_valid=False,
            error=f"Invalid Indian phone length ({len(digits)} digits).",
        )

    if len(set(national)) == 1:
        return PhoneResult(
            raw=str(raw),
            e164=None,
            is_valid=False,
            error="Placeholder repeated-digit phone number rejected.",
        )

    if national[0] in "6789":
        return PhoneResult(raw=str(raw), e164=f"+91{national}", is_valid=True, line_type="mobile")
    if national[0] in "12345":
        return PhoneResult(raw=str(raw), e164=f"+91{national}", is_valid=True, line_type="landline")
    return PhoneResult(
        raw=str(raw),
        e164=None,
        is_valid=False,
        error=f"Unrecognized Indian phone prefix '{national[0]}'.",
    )


def canonicalize_company_name(raw: str | None) -> NormalizedCompanyName:
    """Normalize Indian company names and separate canonical legal suffixes from the core brand."""
    original = (raw or "").strip()
    if not original:
        return NormalizedCompanyName(
            raw="",
            core_name="",
            legal_form=None,
            canonical_display="",
            tokens=(),
        )

    cleaned = _HONORIFIC_PREFIX_RE.sub("", original.lower())
    cleaned = cleaned.replace("&", " and ")
    cleaned = _PUNCT_NOISE_RE.sub(" ", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()

    legal_form: str | None = None
    core = cleaned
    for pattern, form in _LEGAL_SUFFIX_RULES:
        match = pattern.search(core)
        if match:
            candidate = core[: match.start()].rstrip(" .,-/")
            if candidate:
                legal_form = form
                core = candidate
                break

    core = re.sub(r"[.\-/]+", " ", core)
    core = _WHITESPACE_RE.sub(" ", core).strip()
    tokens = tuple(t for t in core.split(" ") if t)

    suffix_display = {
        "PRIVATE_LIMITED": "Pvt. Ltd.",
        "OPC_PRIVATE_LIMITED": "(OPC) Pvt. Ltd.",
        "LIMITED": "Ltd.",
        "LLP": "LLP",
        "OPC": "OPC",
        "COMPANY": "Co.",
        "INC": "Inc.",
    }.get(legal_form or "", "")

    canonical_display = " ".join(t.title() for t in tokens)
    if suffix_display:
        canonical_display = f"{canonical_display} {suffix_display}".strip()

    return NormalizedCompanyName(
        raw=original,
        core_name=core,
        legal_form=legal_form,
        canonical_display=canonical_display,
        tokens=tokens,
    )


def normalize_email(raw: str | None) -> str | None:
    """Lowercase and validate basic email syntax; return None when invalid."""
    if not raw:
        return None
    cleaned = str(raw).strip().lower()
    if not _EMAIL_FORMAT_RE.match(cleaned):
        return None
    return cleaned


def extract_email_domain(raw_email: str | None) -> str | None:
    """Extract normalized domain from a valid email or bare domain string."""
    if not raw_email:
        return None
    cleaned = str(raw_email).strip().lower().rstrip(".")
    if "@" in cleaned:
        email = normalize_email(cleaned)
        return email.split("@", 1)[1] if email else None
    if "." in cleaned and " " not in cleaned and "/" not in cleaned:
        return cleaned
    return None


_INDIAN_PIN_RE = re.compile(r"\b([1-9][0-9]{5})\b")
_ADDR_NOISE_RE = re.compile(
    r"\b(?:plot|no|unit|phase|ph|sector|sec|midc|gidc|sipcot|industrial|ind|estate|area|park|road|rd|street|st|lane|near|opp)\b\.?",
    re.IGNORECASE,
)
_CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")


def normalize_indian_pin(raw: str | None) -> str | None:
    """Extract and validate a strict 6-digit Indian PIN code (first digit 1-9)."""
    if not raw:
        return None
    cleaned = re.sub(r"\s+", "", str(raw))
    if re.fullmatch(r"[1-9][0-9]{5}", cleaned):
        return cleaned
    match = _INDIAN_PIN_RE.search(str(raw))
    return match.group(1) if match else None


def normalize_address(
    street: str | None,
    city: str | None = None,
    pin_code: str | None = None,
) -> str:
    """Normalize an Indian industrial postal address for resilient street+PIN matching."""
    parts = [p for p in (street or "", city or "") if p and p.strip()]
    joined = " ".join(parts).lower()
    joined = _ADDR_NOISE_RE.sub(" ", joined)
    joined = re.sub(r"[^a-z0-9\s]+", " ", joined)
    pin = normalize_indian_pin(pin_code) or normalize_indian_pin(street)
    tokens = sorted({t for t in _WHITESPACE_RE.sub(" ", joined).strip().split(" ") if t and t != pin})
    core = " ".join(tokens)
    if pin:
        return f"{core}|{pin}" if core else pin
    return core


def normalize_ip(raw: str | None) -> str | None:
    """Canonicalize IPv4/IPv6 (unwrapping IPv4-mapped IPv6) via stdlib ipaddress."""
    if not raw or not str(raw).strip():
        return None
    try:
        addr = ipaddress.ip_address(str(raw).strip())
        if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
            return str(addr.ipv4_mapped)
        return str(addr)
    except ValueError:
        return None


def is_private_or_nat_ip(raw: str | None) -> bool:
    """Return True when IP falls in RFC1918 private, loopback, link-local, or CGNAT space."""
    norm = normalize_ip(raw)
    if not norm:
        return False
    addr = ipaddress.ip_address(norm)
    if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_multicast:
        return True
    return isinstance(addr, ipaddress.IPv4Address) and addr in _CGNAT_NET
