"""
Family 5 — Behavioral Availability Scorer
Uses 23 Redrob platform-verified signals to assess candidate availability & engagement.

Output: dict with keys:
  - activity_score               (0.0–1.0) — recency of platform activity
  - response_reliability         (0.0–1.0) — recruiter response behaviour
  - interview_reliability        (0.0–1.0) — interview completion rate
  - platform_engagement          (0.0–1.0) — verification & openness
  - github_activity_score_norm   (0.0–1.0) — normalised GitHub activity
  - assessment_avg_score_norm    (0.0–1.0) — mean skill assessment score
  - profile_completeness_norm    (0.0–1.0) — profile completeness
  - verified_contact_score       (0.0–1.0) — verified email + phone
  - open_to_work_flag            (0 or 1)
  - behavioral_multiplier        (0.0–1.0, composite)
"""

from typing import Dict, Any
from datetime import datetime, timedelta


class BehavioralScorer:
    """Scores candidates based on Redrob platform behavioral signals."""

    def __init__(self, reference_date: datetime = None):
        """
        Args:
            reference_date: Date to compute recency from.
                            Defaults to now.
        """
        self.reference_date = reference_date or datetime.now()

    # ── individual signals ────────────────────────────────────────────────────

    def activity_score(self, last_active_date: str) -> float:
        """Score based on days since last_active_date.

        <7 days = 1.0, <30 = 0.8, <90 = 0.5, <180 = 0.3, >180 = 0.1
        """
        if not last_active_date:
            return 0.1

        try:
            # Handle various date formats
            for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ",
                        "%d-%m-%Y", "%m/%d/%Y"):
                try:
                    last_active = datetime.strptime(str(last_active_date).strip(), fmt)
                    break
                except ValueError:
                    continue
            else:
                return 0.1  # Unparseable date

            days = (self.reference_date - last_active).days
            if days < 0:
                days = 0  # Future date treated as very active

            if days < 7:
                return 1.0
            elif days < 30:
                return 0.8
            elif days < 90:
                return 0.5
            elif days < 180:
                return 0.3
            else:
                return 0.1
        except Exception:
            return 0.1

    @staticmethod
    def response_reliability(
        recruiter_response_rate: float,
        avg_response_time_hours: float,
    ) -> float:
        """Score combining response rate and response speed.

        Formula: response_rate × (1 - normalised_response_time)
        """
        rate = max(0.0, min(1.0, recruiter_response_rate or 0.0))

        # Normalise response time: 0h = perfect, 72h+ = terrible
        time_hours = max(0.0, avg_response_time_hours or 0.0)
        time_penalty = min(1.0, time_hours / 72.0)
        time_score = 1.0 - time_penalty

        return round(rate * time_score, 4)

    @staticmethod
    def interview_reliability(interview_completion_rate: float) -> float:
        """Direct pass-through — already 0-1."""
        return round(max(0.0, min(1.0, interview_completion_rate or 0.0)), 4)

    @staticmethod
    def platform_engagement(
        open_to_work: bool,
        verified_email: bool,
        verified_phone: bool,
        linkedin_connected: bool,
    ) -> float:
        """Combined platform engagement score.

        Each signal contributes equally (0.25 each).
        """
        score = 0.0
        if open_to_work:
            score += 0.25
        if verified_email:
            score += 0.25
        if verified_phone:
            score += 0.25
        if linkedin_connected:
            score += 0.25
        return round(score, 4)

    @staticmethod
    def github_activity(github_score: float) -> float:
        """Normalised GitHub activity score. Skip if -1 (not connected)."""
        if github_score is None or github_score < 0:
            return 0.0  # Not connected / no data
        return round(min(1.0, github_score / 100.0), 4)

    @staticmethod
    def assessment_quality(skill_assessment_scores: Dict[str, float]) -> float:
        """Mean of all skill assessment scores — highest-trust signal."""
        if not skill_assessment_scores:
            return 0.0

        valid_scores = [
            float(v) for v in skill_assessment_scores.values()
            if v is not None and float(v) >= 0
        ]
        if not valid_scores:
            return 0.0

        mean_score = sum(valid_scores) / len(valid_scores)
        return round(min(1.0, mean_score / 100.0), 4)

    @staticmethod
    def profile_completeness(completeness: float) -> float:
        """Normalised profile completeness score."""
        if completeness is None or completeness < 0:
            return 0.0
        return round(min(1.0, completeness / 100.0), 4)

    @staticmethod
    def verified_contact(verified_email: bool, verified_phone: bool) -> float:
        """Combined verified contact score."""
        score = 0.0
        if verified_email:
            score += 0.5
        if verified_phone:
            score += 0.5
        return score

    # ── composite scorer ──────────────────────────────────────────────────────

    def score_candidate(self, candidate: Dict[str, Any]) -> Dict[str, float]:
        """Compute all behavioral features for a single candidate.

        Args:
            candidate: full candidate dict with redrob_signals

        Returns:
            dict of feature_name → value
        """
        signals = candidate.get("redrob_signals", {})

        # Extract signals with safe defaults
        last_active = signals.get("last_active_date", "")
        response_rate = float(signals.get("recruiter_response_rate", 0) or 0)
        avg_resp_time = float(signals.get("avg_response_time_hours", 72) or 72)
        interview_rate = float(signals.get("interview_completion_rate", 0) or 0)
        open_to_work = bool(signals.get("open_to_work_flag", False))
        v_email = bool(signals.get("verified_email", False))
        v_phone = bool(signals.get("verified_phone", False))
        linkedin = bool(signals.get("linkedin_connected", False))
        github_score_raw = signals.get("github_activity_score", -1)
        if github_score_raw is None:
            github_score_raw = -1
        github_score_raw = float(github_score_raw)
        assessments = signals.get("skill_assessment_scores", {})
        completeness_raw = float(signals.get("profile_completeness", 0) or 0)

        # Compute individual scores
        act = self.activity_score(last_active)
        resp = self.response_reliability(response_rate, avg_resp_time)
        interview = self.interview_reliability(interview_rate)
        engagement = self.platform_engagement(open_to_work, v_email, v_phone, linkedin)
        github = self.github_activity(github_score_raw)
        assessment = self.assessment_quality(assessments)
        completeness = self.profile_completeness(completeness_raw)
        verified = self.verified_contact(v_email, v_phone)

        # Composite behavioral multiplier
        behavioral = (
            0.25 * act
            + 0.20 * resp
            + 0.15 * interview
            + 0.15 * assessment
            + 0.10 * engagement
            + 0.10 * github
            + 0.05 * completeness
        )

        return {
            "days_since_active_norm": round(act, 4),
            "recruiter_response_rate": round(resp, 4),
            "interview_completion_rate": round(interview, 4),
            "platform_engagement": round(engagement, 4),
            "github_activity_score_norm": round(github, 4),
            "assessment_avg_score_norm": round(assessment, 4),
            "profile_completeness_norm": round(completeness, 4),
            "verified_contact_score": round(verified, 4),
            "open_to_work_flag": 1 if open_to_work else 0,
            "behavioral_multiplier": round(behavioral, 6),
        }
