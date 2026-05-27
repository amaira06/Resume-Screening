# screening.py
# ============================================================
# AI Scoring Engine for Resume Screening
# Implements skill-matching + experience scoring
# ============================================================

from config import SHORTLIST_CUTOFF, SKILL_WEIGHT, EXP_WEIGHT


def calculate_ai_score(
    candidate_skills: list[str],
    job_skills: list[str],
    candidate_experience: int,
    min_experience: int,
) -> tuple[float, bool, str]:
    """
    Calculate an AI screening score for a candidate against a job.

    Algorithm:
      - Skill Match Score  (60%): matched_skills / total_required_skills × 60
      - Experience Score   (40%): based on how well experience meets the minimum

    Returns:
        (score, shortlisted, feedback)
    """
    # ── Skill Matching ────────────────────────────────────────
    candidate_set = {s.strip().lower() for s in candidate_skills}
    required_set  = {s.strip().lower() for s in job_skills}

    if required_set:
        matched_skills = candidate_set & required_set
        skill_ratio    = len(matched_skills) / len(required_set)
        skill_score    = skill_ratio * (SKILL_WEIGHT * 100)
    else:
        matched_skills = set()
        skill_score    = SKILL_WEIGHT * 100          # full credit if no skills listed

    # ── Experience Scoring ────────────────────────────────────
    if min_experience == 0:
        exp_score = EXP_WEIGHT * 100                 # full credit when no min required
    elif candidate_experience >= min_experience:
        # Bonus for extra experience (capped at 1.2×)
        ratio     = min(candidate_experience / min_experience, 1.2)
        exp_score = ratio * (EXP_WEIGHT * 100)
    else:
        # Partial credit (proportional)
        ratio     = candidate_experience / min_experience
        exp_score = ratio * (EXP_WEIGHT * 100) * 0.5

    total_score = round(min(skill_score + exp_score, 100.0), 2)
    shortlisted = total_score >= SHORTLIST_CUTOFF

    # ── Feedback Generation ───────────────────────────────────
    missing_skills = required_set - candidate_set
    extra_skills   = candidate_set - required_set

    feedback_parts = []

    if total_score >= 90:
        feedback_parts.append("Exceptional match! Highly recommended for interview.")
    elif total_score >= 80:
        feedback_parts.append("Strong match. Meets most requirements well.")
    elif total_score >= 70:
        feedback_parts.append("Good match. Qualifies for the role.")
    elif total_score >= 50:
        feedback_parts.append("Partial match. May suit a junior or similar role.")
    else:
        feedback_parts.append("Does not meet requirements at this time.")

    if matched_skills:
        feedback_parts.append(
            f"Matched skills: {', '.join(sorted(matched_skills))}."
        )
    if missing_skills:
        feedback_parts.append(
            f"Missing skills: {', '.join(sorted(missing_skills))}."
        )
    if candidate_experience < min_experience:
        gap = min_experience - candidate_experience
        feedback_parts.append(
            f"Experience gap: {gap} yr(s) below the minimum requirement."
        )
    elif candidate_experience > min_experience + 1:
        feedback_parts.append(
            f"Candidate brings {candidate_experience - min_experience} yr(s) of extra experience."
        )

    feedback = " ".join(feedback_parts)
    return total_score, shortlisted, feedback


def rank_candidates(candidates_data: list[dict]) -> list[dict]:
    """
    Sort a list of candidate result dicts by score descending.
    Each dict should have at least a 'score' key.
    """
    return sorted(candidates_data, key=lambda x: x.get("score", 0), reverse=True)
