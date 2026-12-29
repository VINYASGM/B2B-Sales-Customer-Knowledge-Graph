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
    (re.compile(r"(?:\(\s*opc\s*\)|one\s+person\s+company|\bopc)\s+(?:private|pvt\.?|p\.?|\(\s*p\s*\))\s+(?:limited|ltd\.?)\s*$"), "OPC_PRIVATE_LIMITED"),
    (re.compile(r"(?:private|pvt\.?|p\.?|\(\s*p\s*\))\s+(?:limited|ltd\.?)\s*$"), "PRIVATE_LIMITED"),
    (re.compile(r"(?:private|pvt\.?)\s+ltd\s*$"), "PRIVATE_LIMITED"),
    (re.compile(r"(?:public)\s+(?:limited|ltd\.?)\s*$"), "LIMITED"),
    (re.compile(r"(?:limited\s+liability\s+partnership|l\.?\s*l\.?\s*p\.?)\s*$"), "LLP"),
    (re.compile(r"(?:opc)\s*$"), "OPC"),
    (re.compile(r"(?:limited|ltd\.?)\s*$"), "LIMITED"),
    (re.compile(r"(?:company|co\.?)\s*$"), "COMPANY"),
    (re.compile(r"(?:incorporated|inc\.?)\s*$"), "INC"),
)

# Declarative B2B abbreviation and airport/city-code expansion table.
_ABBREVIATION_MAP: dict[str, str] = {
    "engg": "engineering",
    "eng": "engineering",
    "mfg": "manufacturing",
    "tech": "technologies",
    "ind": "industries",
    "inds": "industries",
    "auto": "automotive",
    "elec": "electricals",
    "sys": "systems",
    "ent": "enterprises",
    "sol": "solutions",
    "soln": "solutions",
    "solns": "solutions",
    "blr": "bengaluru",
    "bom": "mumbai",
    "pnq": "pune",
    "hyd": "hyderabad",
    "maa": "chennai",
}

# Token-level Indian transliteration aliases applied before phonetic digraph folding.
_INDIAN_TOKEN_ALIASES: dict[str, str] = {
    "laxmi": "lakshmi",
    "bishnu": "vishnu",
    "shree": "shri",
    "sree": "shri",
    "sri": "shri",
    "bharath": "bharat",
}

# Ordered phonetic folding passes (digraphs/vowels before double-letter collapse).
_PHONETIC_RULES: tuple[tuple[str, str], ...] = (
    ("ph", "f"),
    ("sh", "s"),
    ("bh", "b"),
    ("dh", "d"),
    ("gh", "g"),
    ("kh", "k"),
    ("th", "t"),
    ("x", "ks"),
    ("w", "v"),
    ("ee", "i"),
    ("oo", "u"),
    ("aa", "a"),
)

GENERIC_COMPANY_TOKENS: frozenset[str] = frozenset(
    {
        "sri",
        "shri",
        "shree",
        "sree",
        "m",
        "s",
        "and",
        "of",
        "the",
        "india",
        "engineering",
        "manufacturing",
        "technologies",
        "technology",
        "industries",
        "industry",
        "automotive",
        "electricals",
        "electrical",
        "electronics",
        "systems",
        "enterprises",
        "solutions",
        "works",
        "motors",
        "controls",
        "drives",
        "robotics",
        "precision",
        "metal",
        "metals",
        "plastics",
        "services",
        "trading",
        "traders",
        "suppliers",
        "exports",
        "imports",
        "group",
        "global",
        "national",
        "corporation",
        "corp",
        "company",
        "labs",
        "lab",
        "components",
        "hydraulics",
        "machinery",
        "tools",
        "toolings",
        "bengaluru",
        "mumbai",
        "pune",
        "hyderabad",
        "chennai",
        "delhi",
        "noida",
        "ahmedabad",
        "plant",
        "unit",
        "branch",
        "division",
        "div",
    }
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
    raw_tokens = (t for t in core.split(" ") if t)
    tokens = tuple(_ABBREVIATION_MAP.get(t, t) for t in raw_tokens)
    core = " ".join(tokens)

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


def _fold_phonetic_token(token: str) -> str:
    word = _INDIAN_TOKEN_ALIASES.get(token, token)
    for src, dst in _PHONETIC_RULES:
        word = word.replace(src, dst)
    word = re.sub(r"([a-z])\1+", r"\1", word)
    return word


def transliterate_indian_name(raw: str | None) -> str:
    """Fold Indian transliteration variants and B2B abbreviations into a deterministic string."""
    norm = canonicalize_company_name(raw)
    if not norm.tokens:
        return ""
    return " ".join(_fold_phonetic_token(tok) for tok in norm.tokens)


def phonetic_company_key(raw: str | None) -> str:
    """Return hyphen-joined phonetic key suitable for ER blocking and similarity comparison."""
    folded = transliterate_indian_name(raw)
    return "-".join(folded.split()) if folded else ""


def core_brand_tokens(raw: str | None) -> frozenset[str]:
    """Return phonetic non-generic core brand tokens to guard against false phonetic merges."""
    norm = canonicalize_company_name(raw)
    brands = {
        _fold_phonetic_token(tok)
        for tok in norm.tokens
        if tok not in GENERIC_COMPANY_TOKENS and len(tok) >= 2
    }
    return frozenset(brands)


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
_EXACT_6DIGIT_RE = re.compile(r"^[0-9]{6}$")
_ADDR_NOISE_RE = re.compile(
    r"\b(?:plot|no|unit|phase|ph|sector|sec|midc|gidc|sipcot|industrial|ind|estate|area|park|road|rd|street|st|lane|near|opp)\b\.?",
    re.IGNORECASE,
)
_CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")

PIN_PREFIX2_REGIONS: dict[str, tuple[str, str, str]] = {
    "11": ("Delhi Region", "Delhi", "07"),
    "12": ("Haryana Region", "Haryana", "06"),
    "14": ("Punjab Region", "Punjab", "03"),
    "20": ("Western UP / NCR Region", "Uttar Pradesh", "09"),
    "22": ("Lucknow Region", "Uttar Pradesh", "09"),
    "30": ("Jaipur Region", "Rajasthan", "08"),
    "36": ("Saurashtra Region", "Gujarat", "24"),
    "38": ("Ahmedabad Region", "Gujarat", "24"),
    "39": ("Vadodara / South Gujarat Region", "Gujarat", "24"),
    "40": ("Mumbai Region", "Maharashtra", "27"),
    "41": ("Pune Region", "Maharashtra", "27"),
    "42": ("Nashik Region", "Maharashtra", "27"),
    "43": ("Aurangabad Region", "Maharashtra", "27"),
    "44": ("Nagpur Region", "Maharashtra", "27"),
    "45": ("Indore Region", "Madhya Pradesh", "23"),
    "46": ("Bhopal Region", "Madhya Pradesh", "23"),
    "50": ("Hyderabad Region", "Telangana", "36"),
    "53": ("Visakhapatnam Region", "Andhra Pradesh", "37"),
    "56": ("Bengaluru Region", "Karnataka", "29"),
    "60": ("Chennai Region", "Tamil Nadu", "33"),
    "63": ("Salem / Hosur Region", "Tamil Nadu", "33"),
    "64": ("Coimbatore Region", "Tamil Nadu", "33"),
    "68": ("Kochi Region", "Kerala", "32"),
    "70": ("Kolkata Region", "West Bengal", "19"),
    "83": ("Jamshedpur / Ranchi Region", "Jharkhand", "20"),
}

# Prefix-3 sorting district mapping: (district, state, state_code, city_aliases)
PIN_PREFIX3_DISTRICTS: dict[str, tuple[str, str, str, tuple[str, ...]]] = {
    "110": ("New Delhi", "Delhi", "07", ("delhi", "new delhi")),
    "121": ("Faridabad", "Haryana", "06", ("faridabad",)),
    "122": ("Gurugram", "Haryana", "06", ("gurugram", "gurgaon")),
    "201": ("Gautam Buddha Nagar", "Uttar Pradesh", "09", ("noida", "greater noida", "ghaziabad")),
    "226": ("Lucknow", "Uttar Pradesh", "09", ("lucknow",)),
    "302": ("Jaipur", "Rajasthan", "08", ("jaipur",)),
    "360": ("Rajkot", "Gujarat", "24", ("rajkot",)),
    "380": ("Ahmedabad", "Gujarat", "24", ("ahmedabad",)),
    "390": ("Vadodara", "Gujarat", "24", ("vadodara", "baroda")),
    "395": ("Surat", "Gujarat", "24", ("surat",)),
    "400": ("Mumbai", "Maharashtra", "27", ("mumbai", "bombay", "navi mumbai", "thane")),
    "411": ("Pune", "Maharashtra", "27", ("pune", "pimpri", "chinchwad", "bhosari", "poona")),
    "422": ("Nashik", "Maharashtra", "27", ("nashik", "nasik")),
    "431": ("Chhatrapati Sambhajinagar", "Maharashtra", "27", ("aurangabad", "chhatrapati sambhajinagar")),
    "440": ("Nagpur", "Maharashtra", "27", ("nagpur",)),
    "452": ("Indore", "Madhya Pradesh", "23", ("indore",)),
    "462": ("Bhopal", "Madhya Pradesh", "23", ("bhopal",)),
    "500": ("Hyderabad", "Telangana", "36", ("hyderabad", "secunderabad")),
    "530": ("Visakhapatnam", "Andhra Pradesh", "37", ("visakhapatnam", "vizag")),
    "560": ("Bengaluru Urban", "Karnataka", "29", ("bengaluru", "bangalore", "peenya", "electronic city")),
    "600": ("Chennai", "Tamil Nadu", "33", ("chennai", "madras", "ambattur", "guindy")),
    "635": ("Krishnagiri", "Tamil Nadu", "33", ("hosur", "krishnagiri")),
    "641": ("Coimbatore", "Tamil Nadu", "33", ("coimbatore",)),
    "682": ("Ernakulam", "Kerala", "32", ("kochi", "cochin", "ernakulam")),
    "700": ("Kolkata", "West Bengal", "19", ("kolkata", "calcutta")),
    "831": ("East Singhbhum", "Jharkhand", "20", ("jamshedpur",)),
}


@dataclass(frozen=True, slots=True)
class PinLocationResult:
    raw: str
    pin_code: str | None
    original_pin: str | None
    district: str | None
    state: str | None
    state_code: str | None
    postal_region: str | None
    prefix3: str | None
    prefix2: str | None
    repaired_from_typo: bool = False
    confidence_penalty: float = 0.0
    warning: str | None = None


def _hamming_distance(a: str, b: str) -> int:
    if len(a) != len(b):
        return max(len(a), len(b))
    return sum(1 for ca, cb in zip(a, b, strict=True) if ca != cb)


def _city_matches_entry(city_hint: str, entry: tuple[str, str, str, tuple[str, ...]]) -> bool:
    norm_city = city_hint.strip().lower()
    if not norm_city:
        return False
    district, _, _, aliases = entry
    return norm_city in district.lower() or any(norm_city == a or a in norm_city for a in aliases)


def _build_pin_result(
    raw: str,
    pin_code: str,
    *,
    original_pin: str,
    repaired_from_typo: bool = False,
    confidence_penalty: float = 0.0,
    warning: str | None = None,
) -> PinLocationResult:
    p3 = pin_code[:3]
    p2 = pin_code[:2]
    dist_entry = PIN_PREFIX3_DISTRICTS.get(p3)
    reg_entry = PIN_PREFIX2_REGIONS.get(p2)
    return PinLocationResult(
        raw=raw,
        pin_code=pin_code,
        original_pin=original_pin,
        district=dist_entry[0] if dist_entry else None,
        state=dist_entry[1] if dist_entry else (reg_entry[1] if reg_entry else None),
        state_code=dist_entry[2] if dist_entry else (reg_entry[2] if reg_entry else None),
        postal_region=reg_entry[0] if reg_entry else None,
        prefix3=p3,
        prefix2=p2,
        repaired_from_typo=repaired_from_typo,
        confidence_penalty=confidence_penalty,
        warning=warning,
    )


def resolve_indian_pin_location(
    raw_pin: str | None,
    *,
    city_hint: str | None = None,
    known_pins: tuple[str, ...] | list[str] | set[str] = (),
) -> PinLocationResult:
    """Resolve an Indian 6-digit PIN to District/State/Postal Region with 1-digit typo repair."""
    raw_str = "" if raw_pin is None else str(raw_pin).strip()
    digits = re.sub(r"[\s-]+", "", raw_str)

    if not _EXACT_6DIGIT_RE.match(digits) or digits[0] in {"0", "9"}:
        return PinLocationResult(
            raw=raw_str,
            pin_code=None,
            original_pin=digits or None,
            district=None,
            state=None,
            state_code=None,
            postal_region=None,
            prefix3=None,
            prefix2=None,
            confidence_penalty=1.0,
            warning=f"Invalid Indian PIN '{raw_str}': expected 6 digits starting with 1-8.",
        )

    valid_known = sorted(
        {
            k_clean
            for k in known_pins
            if (k_clean := re.sub(r"[\s-]+", "", str(k)))
            and _EXACT_6DIGIT_RE.match(k_clean)
            and k_clean[0] not in {"0", "9"}
        }
    )

    if digits in valid_known:
        return _build_pin_result(raw_str, digits, original_pin=digits)

    # 1. Exact 1-digit typo repair against known canonical PINs
    one_diff_known = [k for k in valid_known if _hamming_distance(digits, k) == 1]
    if len(one_diff_known) == 1:
        repaired = one_diff_known[0]
        return _build_pin_result(
            raw_str,
            repaired,
            original_pin=digits,
            repaired_from_typo=True,
            confidence_penalty=0.20,
            warning=f"PIN '{digits}' repaired from 1-digit typo to known PIN '{repaired}'.",
        )
    if valid_known and not one_diff_known and digits[:3] not in PIN_PREFIX3_DISTRICTS:
        return PinLocationResult(
            raw=raw_str,
            pin_code=None,
            original_pin=digits,
            district=None,
            state=None,
            state_code=None,
            postal_region=None,
            prefix3=digits[:3],
            prefix2=digits[:2],
            confidence_penalty=1.0,
            warning=f"PIN '{digits}' conflicts with known PINs by >= 2 digits; failing closed.",
        )

    p3 = digits[:3]
    dist_entry = PIN_PREFIX3_DISTRICTS.get(p3)
    if city_hint and city_hint.strip():
        city_matches = [
            pref for pref, entry in PIN_PREFIX3_DISTRICTS.items() if _city_matches_entry(city_hint, entry)
        ]
        if dist_entry and (not city_matches or p3 in city_matches):
            return _build_pin_result(raw_str, digits, original_pin=digits)
        if city_matches:
            one_diff_prefixes = [pref for pref in city_matches if _hamming_distance(p3, pref) == 1]
            if len(one_diff_prefixes) == 1:
                repaired = one_diff_prefixes[0] + digits[3:]
                return _build_pin_result(
                    raw_str,
                    repaired,
                    original_pin=digits,
                    repaired_from_typo=True,
                    confidence_penalty=0.20,
                    warning=(
                        f"PIN prefix '{p3}' repaired from 1-digit typo to '{one_diff_prefixes[0]}' "
                        f"for city '{city_hint.strip()}'."
                    ),
                )
            return PinLocationResult(
                raw=raw_str,
                pin_code=None,
                original_pin=digits,
                district=None,
                state=None,
                state_code=None,
                postal_region=None,
                prefix3=p3,
                prefix2=digits[:2],
                confidence_penalty=1.0,
                warning=(
                    f"PIN '{digits}' conflicts with city '{city_hint.strip()}' by >= 2 prefix digits; "
                    "failing closed."
                ),
            )

    if dist_entry:
        return _build_pin_result(raw_str, digits, original_pin=digits)

    if digits[:2] in PIN_PREFIX2_REGIONS:
        return _build_pin_result(
            raw_str,
            digits,
            original_pin=digits,
            confidence_penalty=0.10,
            warning=f"District unknown for PIN prefix '{p3}'; resolved postal region only.",
        )

    return PinLocationResult(
        raw=raw_str,
        pin_code=None,
        original_pin=digits,
        district=None,
        state=None,
        state_code=None,
        postal_region=None,
        prefix3=p3,
        prefix2=digits[:2],
        confidence_penalty=1.0,
        warning=f"Unknown Indian postal prefix '{p3}'; failing closed.",
    )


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
