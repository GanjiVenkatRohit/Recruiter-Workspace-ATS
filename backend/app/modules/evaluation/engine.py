from dataclasses import dataclass

from app.modules.evaluation.education_matcher import match_education_keywords
from app.modules.evaluation.models import CriterionStatus, EvaluationCategory
from app.modules.extraction.skills_dict import normalize_skill_key


def normalize_skill_token(skill: str) -> str:
    """Normalize a skill string using canonical alias and compact matching rules."""
    return normalize_skill_key(skill)


@dataclass(frozen=True)
class CriterionOutcome:
    """Single evaluated criterion output."""

    criterion_key: str
    criterion_label: str
    is_mandatory: bool
    status: CriterionStatus
    score: float
    max_score: float
    explanation: str


@dataclass(frozen=True)
class EvaluationOutcome:
    """Complete deterministic evaluation result before DB persistence."""

    overall_score: float
    preferred_skills_score: float
    category: EvaluationCategory
    summary_reason: str
    details: list[CriterionOutcome]


def evaluate_candidate_against_rules(
    *,
    candidate_skills: list[str],
    candidate_experience_years: float | None,
    candidate_education: list[dict],
    candidate_location: str | None,
    min_experience_years: float | None,
    mandatory_skills: list[str],
    preferred_skills: list[dict],
    required_education_keywords: list[str],
    preferred_locations: list[str],
    shortlist_score_threshold: float,
) -> EvaluationOutcome:
    """Deterministically evaluate a candidate profile against job rules."""
    details: list[CriterionOutcome] = []
    normalized_candidate_skills = {
        normalize_skill_token(skill) for skill in (candidate_skills or []) if skill.strip()
    }

    # 1. Mandatory Skills
    if mandatory_skills:
        if not normalized_candidate_skills:
            details.append(
                CriterionOutcome(
                    criterion_key="mandatory_skills",
                    criterion_label="Mandatory Skills",
                    is_mandatory=True,
                    status=CriterionStatus.MISSING_INFO,
                    score=0.0,
                    max_score=100.0,
                    explanation="Candidate skills list is empty; verification required.",
                )
            )
        else:
            matched = [s for s in mandatory_skills if normalize_skill_token(s) in normalized_candidate_skills]
            missing = [s for s in mandatory_skills if normalize_skill_token(s) not in normalized_candidate_skills]
            ratio = len(matched) / len(mandatory_skills)
            if not missing:
                details.append(
                    CriterionOutcome(
                        criterion_key="mandatory_skills",
                        criterion_label="Mandatory Skills",
                        is_mandatory=True,
                        status=CriterionStatus.MATCHED,
                        score=100.0,
                        max_score=100.0,
                        explanation=f"Matched all mandatory skills: {', '.join(matched)}.",
                    )
                )
            else:
                details.append(
                    CriterionOutcome(
                        criterion_key="mandatory_skills",
                        criterion_label="Mandatory Skills",
                        is_mandatory=True,
                        status=CriterionStatus.NOT_MATCHED,
                        score=round(ratio * 100.0, 1),
                        max_score=100.0,
                        explanation=f"Missing mandatory skills: {', '.join(missing)}.",
                    )
                )

    # 2. Minimum Experience
    if min_experience_years is not None:
        if candidate_experience_years is None:
            details.append(
                CriterionOutcome(
                    criterion_key="min_experience",
                    criterion_label="Minimum Experience",
                    is_mandatory=True,
                    status=CriterionStatus.MISSING_INFO,
                    score=0.0,
                    max_score=100.0,
                    explanation=f"Total experience not provided (requires {min_experience_years}+ yrs).",
                )
            )
        elif candidate_experience_years >= min_experience_years:
            details.append(
                CriterionOutcome(
                    criterion_key="min_experience",
                    criterion_label="Minimum Experience",
                    is_mandatory=True,
                    status=CriterionStatus.MATCHED,
                    score=100.0,
                    max_score=100.0,
                    explanation=(
                        f"Candidate has {candidate_experience_years} yrs "
                        f"(meets minimum {min_experience_years} yrs)."
                    ),
                )
            )
        else:
            ratio = max(0.0, candidate_experience_years / min_experience_years) if min_experience_years > 0 else 0.0
            details.append(
                CriterionOutcome(
                    criterion_key="min_experience",
                    criterion_label="Minimum Experience",
                    is_mandatory=True,
                    status=CriterionStatus.NOT_MATCHED,
                    score=round(ratio * 100.0, 1),
                    max_score=100.0,
                    explanation=(
                        f"Candidate has {candidate_experience_years} yrs, "
                        f"below minimum {min_experience_years} yrs."
                    ),
                )
            )

    # 3. Education Keywords (Mandatory when configured)
    if required_education_keywords:
        has_education_content = any(
            (item.get("degree") or "").strip() or (item.get("institution") or "").strip()
            for item in (candidate_education or [])
        )
        if not has_education_content:
            details.append(
                CriterionOutcome(
                    criterion_key="education",
                    criterion_label="Education Requirements",
                    is_mandatory=True,
                    status=CriterionStatus.MISSING_INFO,
                    score=0.0,
                    max_score=100.0,
                    explanation="Education history is empty; verification required.",
                )
            )
        else:
            matched_kw, missing_kw = match_education_keywords(
                required_education_keywords,
                candidate_education,
            )
            if matched_kw:
                details.append(
                    CriterionOutcome(
                        criterion_key="education",
                        criterion_label="Education Requirements",
                        is_mandatory=True,
                        status=CriterionStatus.MATCHED,
                        score=100.0,
                        max_score=100.0,
                        explanation=f"Matched education requirement(s): {', '.join(matched_kw)}.",
                    )
                )
            else:
                details.append(
                    CriterionOutcome(
                        criterion_key="education",
                        criterion_label="Education Requirements",
                        is_mandatory=True,
                        status=CriterionStatus.NOT_MATCHED,
                        score=0.0,
                        max_score=100.0,
                        explanation=(
                            "Education did not match required keywords: "
                            f"{', '.join(missing_kw)}."
                        ),
                    )
                )

    # 4. Preferred Locations (Informational / Soft criterion unless configured)
    if preferred_locations:
        loc = (candidate_location or "").strip().lower()
        if not loc:
            details.append(
                CriterionOutcome(
                    criterion_key="location",
                    criterion_label="Preferred Location",
                    is_mandatory=False,
                    status=CriterionStatus.MISSING_INFO,
                    score=0.0,
                    max_score=100.0,
                    explanation=f"Candidate location not specified (preferred: {', '.join(preferred_locations)}).",
                )
            )
        elif any(pref.lower() in loc or loc in pref.lower() for pref in preferred_locations) or "remote" in [
            p.lower() for p in preferred_locations
        ]:
            details.append(
                CriterionOutcome(
                    criterion_key="location",
                    criterion_label="Preferred Location",
                    is_mandatory=False,
                    status=CriterionStatus.MATCHED,
                    score=100.0,
                    max_score=100.0,
                    explanation=f"Location '{candidate_location}' matches preferred locations.",
                )
            )
        else:
            details.append(
                CriterionOutcome(
                    criterion_key="location",
                    criterion_label="Preferred Location",
                    is_mandatory=False,
                    status=CriterionStatus.NOT_MATCHED,
                    score=0.0,
                    max_score=100.0,
                    explanation=(
                        f"Location '{candidate_location}' differs from preferred: "
                        f"{', '.join(preferred_locations)}."
                    ),
                )
            )

    # 5. Preferred Skills (Weighted Score)
    preferred_skills_score = 100.0
    if preferred_skills:
        total_weight = sum(float(item["weight"]) for item in preferred_skills)
        matched_weight = 0.0
        matched_pref: list[str] = []
        missing_pref: list[str] = []

        for item in preferred_skills:
            skill_name = item["skill"]
            weight = float(item["weight"])
            if normalize_skill_token(skill_name) in normalized_candidate_skills:
                matched_weight += weight
                matched_pref.append(skill_name)
            else:
                missing_pref.append(skill_name)

        preferred_skills_score = round((matched_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0
        pref_status = (
            CriterionStatus.MATCHED
            if matched_pref
            else (CriterionStatus.MISSING_INFO if not normalized_candidate_skills else CriterionStatus.NOT_MATCHED)
        )
        details.append(
            CriterionOutcome(
                criterion_key="preferred_skills",
                criterion_label="Preferred Skills (Weighted)",
                is_mandatory=False,
                status=pref_status,
                score=preferred_skills_score,
                max_score=100.0,
                explanation=(
                    f"Matched: {', '.join(matched_pref) or 'None'}. "
                    f"Unmatched: {', '.join(missing_pref) or 'None'}."
                ),
            )
        )

    # Overall Score Calculation
    mandatory_details = [d for d in details if d.is_mandatory]
    if not details:
        overall_score = 0.0
        category = EvaluationCategory.NEEDS_REVIEW
        summary_reason = "No evaluation criteria configured for this job yet."
        return EvaluationOutcome(
            overall_score=overall_score,
            preferred_skills_score=0.0,
            category=category,
            summary_reason=summary_reason,
            details=details,
        )

    mandatory_avg = (
        sum(d.score for d in mandatory_details) / len(mandatory_details)
        if mandatory_details
        else 100.0
    )
    if mandatory_details and preferred_skills:
        overall_score = round(0.6 * mandatory_avg + 0.4 * preferred_skills_score, 1)
    elif preferred_skills:
        overall_score = preferred_skills_score
    else:
        overall_score = round(mandatory_avg, 1)

    has_mandatory_fail = any(d.status == CriterionStatus.NOT_MATCHED for d in mandatory_details)
    has_missing_info = any(d.status == CriterionStatus.MISSING_INFO for d in details)

    if has_mandatory_fail:
        category = EvaluationCategory.NOT_MATCHED
        failed_labels = [d.criterion_label for d in mandatory_details if d.status == CriterionStatus.NOT_MATCHED]
        summary_reason = f"Did not meet mandatory criteria: {', '.join(failed_labels)}."
    elif has_missing_info:
        category = EvaluationCategory.NEEDS_REVIEW
        missing_labels = [d.criterion_label for d in details if d.status == CriterionStatus.MISSING_INFO]
        summary_reason = f"Missing or uncertain information for: {', '.join(missing_labels)}."
    elif overall_score >= shortlist_score_threshold:
        category = EvaluationCategory.SHORTLISTED
        summary_reason = (
            f"All mandatory requirements met and overall score {overall_score} "
            f"meets threshold ({shortlist_score_threshold})."
        )
    else:
        category = EvaluationCategory.NEEDS_REVIEW
        summary_reason = (
            f"Mandatory criteria met, but overall score {overall_score} "
            f"is below shortlist threshold ({shortlist_score_threshold})."
        )

    return EvaluationOutcome(
        overall_score=overall_score,
        preferred_skills_score=preferred_skills_score if preferred_skills else 0.0,
        category=category,
        summary_reason=summary_reason,
        details=details,
    )
