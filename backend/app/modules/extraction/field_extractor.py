import re
from datetime import datetime, timezone

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4,5}")
URL_RE = re.compile(r"https?://|www\.|linkedin\.com|github\.com", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")

MONTH_MAP: dict[str, int] = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}

DATE_TOKEN = (
    r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{4}"
    r"|\d{1,2}/\d{4}"
    r"|\b(?:19|20)\d{2}\b)"
)
END_TOKEN = rf"(?:{DATE_TOKEN}|present|current|now|till\s+date)"
DATE_RANGE_RE = re.compile(
    rf"({DATE_TOKEN})\s*(?:-|–|—|to)\s*({END_TOKEN})",
    re.IGNORECASE,
)

DEGREE_RE = re.compile(
    r"\b(?:B\.?\s?Tech|B\.?\s?E\.?|B\.?\s?Sc|B\.?\s?A\.?|B\.?\s?Com|BCA|M\.?\s?Tech|"
    r"M\.?\s?E\.?|M\.?\s?Sc|MBA|MCA|Ph\.?\s?D|Bachelor(?:'s)?|Master(?:'s)?|Diploma)\b",
    re.IGNORECASE,
)

SECTION_HEADERS: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "professional summary", "profile", "objective", "about me"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tech stack"),
    "experience": (
        "experience",
        "work experience",
        "employment",
        "employment history",
        "professional experience",
        "work history",
    ),
    "education": ("education", "academic background", "academics", "qualifications"),
    "projects": ("projects", "personal projects", "academic projects", "key projects"),
    "certifications": ("certifications", "licenses", "awards", "achievements"),
}

NON_NAME_WORDS = {
    "resume",
    "curriculum",
    "vitae",
    "cv",
    "profile",
    "summary",
    "contact",
    "email",
    "phone",
    "address",
    "portfolio",
}


def extract_email(text: str) -> str | None:
    match = EMAIL_RE.search(text)
    return match.group(0).lower() if match else None


def extract_phone(text: str) -> str | None:
    for match in PHONE_RE.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        # Skip 4-8 digit numeric fragments (likely years or postal codes).
        if 10 <= len(digits) <= 15:
            return re.sub(r"\s+", " ", candidate)
    return None


def extract_full_name(lines: list[str]) -> str | None:
    for raw_line in lines[:8]:
        line = re.sub(r"\s+", " ", raw_line).strip(" |-•·")
        if not line or len(line) > 60:
            continue
        if "@" in line or URL_RE.search(line) or any(ch.isdigit() for ch in line):
            continue
        lowered_tokens = {tok.strip(".,:").lower() for tok in line.split()}
        if lowered_tokens & NON_NAME_WORDS:
            continue
        if any(line.lower().startswith(h) for headers in SECTION_HEADERS.values() for h in headers):
            continue
        words = [w for w in line.split() if w.replace(".", "").replace("-", "").isalpha()]
        if 2 <= len(words) <= 4 and len(words) == len(line.split()):
            return line
    return None


def split_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"

    for raw_line in lines:
        cleaned = raw_line.strip()
        if not cleaned:
            continue
        normalized_heading = re.sub(r"[:\-–—_]+$", "", cleaned).strip().lower()
        matched_section: str | None = None
        if len(normalized_heading) <= 40:
            for section_key, aliases in SECTION_HEADERS.items():
                if normalized_heading in aliases:
                    matched_section = section_key
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(cleaned)

    return sections


def _parse_year_month(token: str, is_end: bool = False) -> tuple[int, int] | None:
    cleaned = token.strip().lower().replace(".", "")
    if cleaned in {"present", "current", "now", "till date"}:
        now = datetime.now(timezone.utc)
        return now.year, now.month

    slash_match = re.match(r"^(\d{1,2})/((?:19|20)\d{2})$", cleaned)
    if slash_match:
        month = max(1, min(12, int(slash_match.group(1))))
        return int(slash_match.group(2)), month

    parts = cleaned.split()
    if len(parts) == 2 and parts[0] in MONTH_MAP and parts[1].isdigit():
        return int(parts[1]), MONTH_MAP[parts[0]]

    if len(parts) == 1 and re.match(r"^(?:19|20)\d{2}$", parts[0]):
        return int(parts[0]), 12 if is_end else 1

    return None


def _compute_total_experience_years(intervals: list[tuple[int, int]]) -> float | None:
    if not intervals:
        return None
    sorted_intervals = sorted(intervals)
    merged: list[list[int]] = [[sorted_intervals[0][0], sorted_intervals[0][1]]]
    for start, end in sorted_intervals[1:]:
        if start <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])

    total_months = sum(max(1, end - start + 1) for start, end in merged)
    return round(total_months / 12.0, 1)


def extract_education(section_lines: list[str]) -> list[dict]:
    entries: list[dict] = []
    for idx, line in enumerate(section_lines):
        if not DEGREE_RE.search(line):
            continue
        year_match = YEAR_RE.search(line)
        institution: str | None = None
        if " - " in line or " | " in line or ", " in line:
            parts = re.split(r"\s*(?:\|| - |, )\s*", line, maxsplit=1)
            degree_part = parts[0].strip()
            if len(parts) > 1:
                institution = YEAR_RE.sub("", parts[1]).strip(" ,-|") or None
        else:
            degree_part = YEAR_RE.sub("", line).strip(" ,-|")
            if idx + 1 < len(section_lines) and not DEGREE_RE.search(section_lines[idx + 1]):
                next_line = section_lines[idx + 1]
                if not year_match:
                    year_match = YEAR_RE.search(next_line)
                institution = YEAR_RE.sub("", next_line).strip(" ,-|") or None

        entries.append(
            {
                "degree": degree_part or line,
                "institution": institution,
                "graduation_year": int(year_match.group(1)) if year_match else None,
            }
        )
    return entries


def extract_experience(section_lines: list[str]) -> tuple[list[dict], float | None]:
    entries: list[dict] = []
    intervals: list[tuple[int, int]] = []
    current: dict | None = None
    bullets: list[str] = []

    def flush_current() -> None:
        if current is not None:
            current["description"] = " ".join(bullets).strip() or None
            entries.append(current)

    for line in section_lines:
        date_match = DATE_RANGE_RE.search(line)
        if date_match:
            flush_current()
            bullets = []

            start_raw = date_match.group(1).strip()
            end_raw = date_match.group(2).strip()
            start_ym = _parse_year_month(start_raw, is_end=False)
            end_ym = _parse_year_month(end_raw, is_end=True)
            if start_ym and end_ym:
                start_m = start_ym[0] * 12 + start_ym[1]
                end_m = end_ym[0] * 12 + end_ym[1]
                if end_m >= start_m:
                    intervals.append((start_m, end_m))

            title_part = DATE_RANGE_RE.sub("", line)
            title_part = re.sub(r"\(\s*\)|\[\s*\]", "", title_part).strip(" |-•·,")
            designation: str | None = title_part or None
            company: str | None = None
            for sep in (" at ", " @ ", " | ", " - "):
                if sep in title_part:
                    left, right = title_part.split(sep, 1)
                    designation = left.strip() or None
                    company = right.strip() or None
                    break

            current = {
                "designation": designation,
                "company": company,
                "start_date": start_raw,
                "end_date": end_raw,
                "description": None,
            }
        elif current is not None:
            cleaned_bullet = line.lstrip("•-*· ").strip()
            if cleaned_bullet:
                bullets.append(cleaned_bullet)

    flush_current()
    return entries, _compute_total_experience_years(intervals)


def extract_projects(section_lines: list[str]) -> list[dict]:
    projects: list[dict] = []
    for line in section_lines:
        cleaned = line.lstrip("•-*· ").strip()
        if not cleaned:
            continue
        if ":" in cleaned or " - " in cleaned or " | " in cleaned:
            parts = re.split(r"\s*(?::| - | \| )\s*", cleaned, maxsplit=1)
            name = parts[0].strip()
            desc = parts[1].strip() if len(parts) > 1 else None
            if name and len(name) <= 100:
                projects.append({"name": name, "description": desc})
                continue
        if projects and len(cleaned) > 40:
            prev_desc = projects[-1].get("description")
            projects[-1]["description"] = f"{prev_desc} {cleaned}".strip() if prev_desc else cleaned
        elif len(cleaned) <= 80:
            projects.append({"name": cleaned, "description": None})
    return projects
