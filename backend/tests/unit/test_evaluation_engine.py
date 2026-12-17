from app.modules.evaluation.engine import evaluate_candidate_against_rules
from app.modules.evaluation.models import CriterionStatus, EvaluationCategory


def test_deterministic_shortlist_and_skill_alias_matching() -> None:
    kwargs = dict(
        candidate_skills=["reactjs", "Python", "postgres", "Docker"],
        candidate_experience_years=3.0,
        candidate_education=[{"degree": "B.Tech Computer Science", "institution": "NIT"}],
        candidate_location="Bengaluru",
        min_experience_years=2.0,
        mandatory_skills=["Python", "React"],
        preferred_skills=[
            {"skill": "PostgreSQL", "weight": 2.0},
            {"skill": "Kubernetes", "weight": 1.0},
        ],
        required_education_keywords=["B.Tech", "Computer Science"],
        preferred_locations=["Bengaluru", "Remote"],
        shortlist_score_threshold=70.0,
    )
    outcome1 = evaluate_candidate_against_rules(**kwargs)
    outcome2 = evaluate_candidate_against_rules(**kwargs)

    # Identical inputs must yield identical deterministic results.
    assert outcome1 == outcome2
    assert outcome1.category == EvaluationCategory.SHORTLISTED
    assert outcome1.preferred_skills_score == 66.7
    assert outcome1.overall_score == 86.7


def test_missing_information_yields_needs_review() -> None:
    outcome = evaluate_candidate_against_rules(
        candidate_skills=["Python"],
        candidate_experience_years=None,
        candidate_education=[],
        candidate_location=None,
        min_experience_years=2.0,
        mandatory_skills=["Python"],
        preferred_skills=[],
        required_education_keywords=["Bachelor"],
        preferred_locations=[],
        shortlist_score_threshold=60.0,
    )
    assert outcome.category == EvaluationCategory.NEEDS_REVIEW
    statuses = {d.criterion_key: d.status for d in outcome.details}
    assert statuses["mandatory_skills"] == CriterionStatus.MATCHED
    assert statuses["min_experience"] == CriterionStatus.MISSING_INFO
    assert statuses["education"] == CriterionStatus.MISSING_INFO


def test_failed_mandatory_criterion_yields_not_matched() -> None:
    outcome = evaluate_candidate_against_rules(
        candidate_skills=["Python"],
        candidate_experience_years=1.0,
        candidate_education=[{"degree": "B.Tech"}],
        candidate_location="Pune",
        min_experience_years=3.0,
        mandatory_skills=["Python", "FastAPI"],
        preferred_skills=[{"skill": "Docker", "weight": 1.0}],
        required_education_keywords=[],
        preferred_locations=[],
        shortlist_score_threshold=50.0,
    )
    assert outcome.category == EvaluationCategory.NOT_MATCHED


def test_education_degree_variants_match_equivalently() -> None:
    btech_variants = [
        "Btech",
        "B.tech",
        "B. Tech",
        "B Tech",
        "B.Tech",
        "Bachelor of Technology",
        "Bachelor of Technology in Computer Science",
    ]
    for candidate_degree in btech_variants:
        for rule_kw in ("B.Tech", "Btech", "Bachelor of Technology"):
            outcome = evaluate_candidate_against_rules(
                candidate_skills=[],
                candidate_experience_years=None,
                candidate_education=[{"degree": candidate_degree, "institution": "State University"}],
                candidate_location=None,
                min_experience_years=None,
                mandatory_skills=[],
                preferred_skills=[],
                required_education_keywords=[rule_kw],
                preferred_locations=[],
                shortlist_score_threshold=60.0,
            )
            assert outcome.details[0].status == CriterionStatus.MATCHED, (
                f"Expected '{candidate_degree}' to satisfy rule '{rule_kw}'"
            )

    # Compound rule ("Bachelor of Technology in Computer Science") matches "B.Tech - CSE"
    compound_match = evaluate_candidate_against_rules(
        candidate_skills=[],
        candidate_experience_years=None,
        candidate_education=[{"degree": "B.Tech - CSE", "institution": "NIT"}],
        candidate_location=None,
        min_experience_years=None,
        mandatory_skills=[],
        preferred_skills=[],
        required_education_keywords=["Bachelor of Technology in Computer Science"],
        preferred_locations=[],
        shortlist_score_threshold=60.0,
    )
    assert compound_match.details[0].status == CriterionStatus.MATCHED

    # Negative check: unrelated degree or "Berkeley" must not falsely match "B.E." or "B.Tech"
    negative = evaluate_candidate_against_rules(
        candidate_skills=[],
        candidate_experience_years=None,
        candidate_education=[{"degree": "M.Com", "institution": "UC Berkeley"}],
        candidate_location=None,
        min_experience_years=None,
        mandatory_skills=[],
        preferred_skills=[],
        required_education_keywords=["B.E.", "B.Tech"],
        preferred_locations=[],
        shortlist_score_threshold=60.0,
    )
    assert negative.details[0].status == CriterionStatus.NOT_MATCHED


def test_skill_variants_with_spaces_dots_and_case_match() -> None:
    outcome = evaluate_candidate_against_rules(
        candidate_skills=["ReactJS", "Node JS", "Fast API", "Postgre SQL", "SpringBoot", "Micro-Services"],
        candidate_experience_years=3.0,
        candidate_education=[{"degree": "Btech"}],
        candidate_location=None,
        min_experience_years=2.0,
        mandatory_skills=["React", "Node.js", "FastAPI", "PostgreSQL", "Spring Boot", "Microservices"],
        preferred_skills=[{"skill": "React.js", "weight": 2.0}, {"skill": "React JS", "weight": 1.0}],
        required_education_keywords=["B.Tech"],
        preferred_locations=[],
        shortlist_score_threshold=80.0,
    )
    assert outcome.category == EvaluationCategory.SHORTLISTED
    assert outcome.preferred_skills_score == 100.0
    assert outcome.overall_score == 100.0
