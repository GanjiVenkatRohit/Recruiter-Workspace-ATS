import re

# Each group contains normalized equivalence aliases for a degree or academic discipline.
# Multi-word phrases and >=4-char tokens match by phrase/compact form; short tokens (<=3 chars)
# match strictly on word boundaries to avoid false positives (e.g., "be" in "Berkeley").
EDUCATION_EQUIVALENCE_GROUPS: tuple[frozenset[str], ...] = (
    # Undergraduate Engineering / Technology
    frozenset(
        {
            "btech",
            "bachelor of technology",
            "bachelor in technology",
            "bachelors of technology",
            "bachelors in technology",
        }
    ),
    frozenset(
        {
            "be",
            "bachelor of engineering",
            "bachelor in engineering",
            "bachelors of engineering",
        }
    ),
    # Undergraduate Science / Computer Applications / Commerce / Arts
    frozenset({"bsc", "bs", "bachelor of science", "bachelors of science"}),
    frozenset({"bca", "bachelor of computer applications", "bachelor of computer application"}),
    frozenset({"bcom", "bachelor of commerce"}),
    frozenset({"bachelor of arts"}),
    # Postgraduate Degrees
    frozenset(
        {
            "mtech",
            "master of technology",
            "master in technology",
            "masters of technology",
            "masters in technology",
        }
    ),
    frozenset({"master of engineering", "masters of engineering"}),
    frozenset({"msc", "ms", "master of science", "masters of science"}),
    frozenset({"mca", "master of computer applications", "master of computer application"}),
    frozenset({"mba", "master of business administration"}),
    frozenset({"phd", "doctor of philosophy", "doctorate"}),
    # Fields of Study
    frozenset(
        {
            "computer science",
            "computer science and engineering",
            "computer science engineering",
            "cse",
            "cs",
        }
    ),
    frozenset({"information technology", "it"}),
    frozenset({"software engineering", "se"}),
    frozenset({"electronics and communication", "ece"}),
)

BACHELOR_UMBRELLA_TERMS: frozenset[str] = frozenset(
    {
        "bachelor",
        "bachelors",
        "undergraduate",
        "btech",
        "bachelor of technology",
        "be",
        "bachelor of engineering",
        "bsc",
        "bs",
        "bachelor of science",
        "bca",
        "bachelor of computer applications",
        "bcom",
        "bachelor of commerce",
        "ba",
        "bachelor of arts",
        "bba",
        "bachelor of business administration",
    }
)

MASTER_UMBRELLA_TERMS: frozenset[str] = frozenset(
    {
        "master",
        "masters",
        "postgraduate",
        "mtech",
        "master of technology",
        "master of engineering",
        "msc",
        "ms",
        "master of science",
        "mca",
        "master of computer applications",
        "mba",
        "master of business administration",
    }
)

_TOKEN_CLEAN_RE = re.compile(r"[^a-z0-9\s]+")
_MULTI_DOT_ABBREV_RE = re.compile(r"\b(?:[a-z]\.\s*)+[a-z]{1,6}\b")
_SPACED_DEGREE_RE = re.compile(r"\b([bm])\s+(tech|sc|com|ed|ca|ba|e|s|a)\b")


def normalize_education_text(text: str) -> tuple[str, str]:
    """Return (space-normalized token text, compact spaceless text) for education matching."""
    lowered = text.lower().replace("&", " and ")
    # Collapse dotted abbreviations ("B.Tech", "B. Tech", "M.B.A.", "Ph.D.") -> "btech", "mba", "phd".
    collapsed_dots = _MULTI_DOT_ABBREV_RE.sub(
        lambda m: re.sub(r"[\s.]+", "", m.group(0)),
        lowered,
    )
    token_text = re.sub(r"\s+", " ", _TOKEN_CLEAN_RE.sub(" ", collapsed_dots)).strip()
    # Join common spaced degree pairs ("B Tech" -> "btech", "B E" -> "be", "M Sc" -> "msc").
    token_text = _SPACED_DEGREE_RE.sub(r"\1\2", token_text)
    compact_text = token_text.replace(" ", "")
    return token_text, compact_text


def _term_present_in_text(term: str, token_text: str, compact_text: str) -> bool:
    norm_term, compact_term = normalize_education_text(term)
    if not norm_term:
        return False

    if len(compact_term) <= 3:
        return bool(re.search(rf"\b{re.escape(norm_term)}\b", token_text))

    if re.search(rf"\b{re.escape(norm_term)}\b", token_text):
        return True

    return compact_term in compact_text


def _expand_keyword_equivalents(keyword: str) -> set[str]:
    norm_kw, compact_kw = normalize_education_text(keyword)
    if not norm_kw:
        return set()

    equivalents: set[str] = {norm_kw, compact_kw}

    if norm_kw in {"bachelor", "bachelors", "bachelor s", "undergraduate"}:
        equivalents.update(BACHELOR_UMBRELLA_TERMS)
        return equivalents

    if norm_kw in {"master", "masters", "master s", "postgraduate"}:
        equivalents.update(MASTER_UMBRELLA_TERMS)
        return equivalents

    for group in EDUCATION_EQUIVALENCE_GROUPS:
        normalized_group = {normalize_education_text(item)[0] for item in group}
        compact_group = {normalize_education_text(item)[1] for item in group}
        if norm_kw in normalized_group or compact_kw in compact_group:
            equivalents.update(group)

    return equivalents


def _compound_keyword_matches(
    keyword: str,
    candidate_token_text: str,
    candidate_compact_text: str,
) -> bool:
    """Handle compound requirements like 'Bachelor of Technology in Computer Science'."""
    kw_token, kw_compact = normalize_education_text(keyword)
    matched_groups: list[frozenset[str]] = [
        group
        for group in EDUCATION_EQUIVALENCE_GROUPS
        if any(_term_present_in_text(alias, kw_token, kw_compact) for alias in group)
    ]
    if not matched_groups:
        return False
    return all(
        any(_term_present_in_text(alias, candidate_token_text, candidate_compact_text) for alias in group)
        for group in matched_groups
    )


def match_education_keywords(
    required_keywords: list[str],
    candidate_education: list[dict],
) -> tuple[list[str], list[str]]:
    """Match configured education requirements against candidate degrees using equivalence groups."""
    combined_raw = " ".join(
        f"{item.get('degree') or ''} {item.get('institution') or ''}"
        for item in (candidate_education or [])
    ).strip()
    if not combined_raw:
        return [], list(required_keywords)

    token_text, compact_text = normalize_education_text(combined_raw)
    matched: list[str] = []
    missing: list[str] = []

    for keyword in required_keywords:
        equivalents = _expand_keyword_equivalents(keyword)
        if any(_term_present_in_text(variant, token_text, compact_text) for variant in equivalents):
            matched.append(keyword)
        elif _compound_keyword_matches(keyword, token_text, compact_text):
            matched.append(keyword)
        else:
            missing.append(keyword)

    return matched, missing
