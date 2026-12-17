import re

# Mapping of lowercase aliases to canonical skill display names.
SKILL_ALIASES: dict[str, str] = {
    "python": "Python",
    "python3": "Python",
    "fastapi": "FastAPI",
    "fast api": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "sqlalchemy": "SQLAlchemy",
    "alembic": "Alembic",
    "pydantic": "Pydantic",
    "pytest": "Pytest",
    "javascript": "JavaScript",
    "java script": "JavaScript",
    "js": "JavaScript",
    "typescript": "TypeScript",
    "type script": "TypeScript",
    "ts": "TypeScript",
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "react js": "React",
    "react-js": "React",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "next js": "Next.js",
    "vue": "Vue.js",
    "vue.js": "Vue.js",
    "vuejs": "Vue.js",
    "vue js": "Vue.js",
    "angular": "Angular",
    "angularjs": "Angular",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "node js": "Node.js",
    "express": "Express.js",
    "express.js": "Express.js",
    "expressjs": "Express.js",
    "express js": "Express.js",
    "html": "HTML",
    "html5": "HTML",
    "html 5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "css 3": "CSS",
    "tailwind": "Tailwind CSS",
    "tailwind css": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "postgresql": "PostgreSQL",
    "postgre sql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "my sql": "MySQL",
    "sqlite": "SQLite",
    "mongodb": "MongoDB",
    "mongo db": "MongoDB",
    "redis": "Redis",
    "sql": "SQL",
    "graphql": "GraphQL",
    "graph ql": "GraphQL",
    "rest api": "REST API",
    "rest apis": "REST API",
    "restful": "REST API",
    "restful api": "REST API",
    "restful apis": "REST API",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "aws": "AWS",
    "amazon web services": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "google cloud": "GCP",
    "git": "Git",
    "github": "GitHub",
    "ci/cd": "CI/CD",
    "ci cd": "CI/CD",
    "cicd": "CI/CD",
    "linux": "Linux",
    "java": "Java",
    "spring boot": "Spring Boot",
    "springboot": "Spring Boot",
    "c++": "C++",
    "c#": "C#",
    ".net": ".NET",
    "dotnet": ".NET",
    "dot net": ".NET",
    "golang": "Go",
    "rust": "Rust",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scikit-learn": "Scikit-learn",
    "scikit learn": "Scikit-learn",
    "sklearn": "Scikit-learn",
    "power bi": "Power BI",
    "powerbi": "Power BI",
    "tableau": "Tableau",
    "excel": "Excel",
    "ms excel": "Excel",
    "figma": "Figma",
    "jira": "Jira",
    "agile": "Agile",
    "scrum": "Scrum",
}


def _compact_skill_token(value: str) -> str:
    """Collapse spaces, hyphens, slashes, underscores, and mid-word dots (keeps +, #, leading .)."""
    lowered = value.strip().lower()
    return re.sub(r"[\s\-_/]+|(?<=[a-z0-9])\.", "", lowered)


_COMPACT_SKILL_ALIASES: dict[str, str] = {
    _compact_skill_token(alias): canonical.lower()
    for alias, canonical in SKILL_ALIASES.items()
}

def _build_skill_pattern(alias: str) -> re.Pattern[str]:
    # Prevent ".js" / ".ts" suffixes (e.g., React.js, Next.js) from matching standalone "js"/"ts".
    left_boundary = r"(?<![A-Za-z0-9_.])" if alias in {"js", "ts"} else r"(?<![A-Za-z0-9_])"
    return re.compile(rf"{left_boundary}{re.escape(alias)}(?![A-Za-z0-9_])", re.IGNORECASE)


_COMPILED_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (_build_skill_pattern(alias), canonical)
    for alias, canonical in sorted(SKILL_ALIASES.items(), key=lambda item: len(item[0]), reverse=True)
]


def normalize_skill_key(skill: str) -> str:
    """Normalize a skill into a canonical comparison key (case-, space-, and dot-insensitive)."""
    cleaned = re.sub(r"\s+", " ", skill).strip().lower()
    if not cleaned:
        return ""

    canonical = SKILL_ALIASES.get(cleaned)
    if canonical:
        return canonical.lower()

    compact = _compact_skill_token(cleaned)
    compact_canonical = _COMPACT_SKILL_ALIASES.get(compact)
    if compact_canonical:
        return compact_canonical

    return compact


def extract_skills(text: str) -> list[str]:
    """Match canonical skills from text using deterministic boundary-aware rules."""
    if not text:
        return []
    found: list[str] = []
    seen: set[str] = set()
    for pattern, canonical in _COMPILED_PATTERNS:
        if canonical not in seen and pattern.search(text):
            seen.add(canonical)
            found.append(canonical)
    return found
