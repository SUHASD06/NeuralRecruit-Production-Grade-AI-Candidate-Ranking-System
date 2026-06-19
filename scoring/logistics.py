"""
Family 4 — Logistics Fit Scorer
Location, notice period, and compensation fit.

Output: dict with keys:
  - location_fit_score     (0.0–1.0)
  - notice_period_score    (0.0–1.0)
  - comp_fit_score         (0.0–1.0)
  - willing_to_relocate    (0 or 1)
  - logistics_fit_score    (0.0–1.0, composite)
"""

from typing import Dict, Any


# ── location tiers ────────────────────────────────────────────────────────────

TIER_1_CITIES = {
    "pune", "noida",
}

TIER_2_CITIES = {
    "hyderabad", "mumbai", "delhi", "delhi ncr", "new delhi",
    "bangalore", "bengaluru", "gurgaon", "gurugram",
}

TIER_3_INDIA_MARKERS = {
    "india", "chennai", "kolkata", "ahmedabad", "jaipur",
    "lucknow", "chandigarh", "indore", "bhopal", "kochi",
    "trivandrum", "coimbatore", "vizag", "visakhapatnam",
    "nagpur", "surat", "vadodara", "mysore", "mysuru",
    "mangalore", "mangaluru", "patna", "ranchi",
}


class LogisticsScorer:
    """Scores candidates on logistical fit — location, notice period, compensation."""

    def __init__(
        self,
        target_salary_min_lpa: float = 25.0,
        target_salary_max_lpa: float = 60.0,
    ):
        """
        Args:
            target_salary_min_lpa: Minimum acceptable salary in LPA.
            target_salary_max_lpa: Maximum acceptable salary in LPA.
        """
        self.target_salary_min = target_salary_min_lpa
        self.target_salary_max = target_salary_max_lpa

    # ── location ──────────────────────────────────────────────────────────────

    @staticmethod
    def location_fit(location: str, willing_to_relocate: bool) -> float:
        """Score location fit based on city tiers and relocation willingness.

        Pune/Noida = 1.0
        Hyd/Mumbai/Delhi/Bangalore = 0.8
        Other India = 0.6 if willing to relocate, else 0.3
        Non-India = 0.2
        """
        loc = str(location).lower().strip()

        if any(city in loc for city in TIER_1_CITIES):
            return 1.0

        if any(city in loc for city in TIER_2_CITIES):
            return 0.8

        if any(city in loc for city in TIER_3_INDIA_MARKERS):
            return 0.6 if willing_to_relocate else 0.3

        # Check if it's India at all
        if "india" in loc:
            return 0.6 if willing_to_relocate else 0.3

        # Non-India
        return 0.2

    # ── notice period ─────────────────────────────────────────────────────────

    @staticmethod
    def notice_period_fit(notice_period_days: int) -> float:
        """Score notice period fit.

        <30 days = 1.0
        30-60 = 0.7
        60-90 = 0.5
        >90 = 0.3
        """
        if notice_period_days < 0:
            return 0.5  # unknown
        if notice_period_days < 30:
            return 1.0
        if notice_period_days <= 60:
            return 0.7
        if notice_period_days <= 90:
            return 0.5
        return 0.3

    # ── compensation ──────────────────────────────────────────────────────────

    def comp_fit(self, expected_min_lpa: float, expected_max_lpa: float) -> float:
        """Score compensation fit against target salary band.

        Perfect fit when candidate range overlaps target range.
        Penalise when candidate expects much more or much less.
        """
        if expected_min_lpa <= 0 and expected_max_lpa <= 0:
            return 0.5  # Unknown salary expectation

        candidate_mid = (expected_min_lpa + expected_max_lpa) / 2.0
        target_mid = (self.target_salary_min + self.target_salary_max) / 2.0

        # Check overlap
        overlap_min = max(expected_min_lpa, self.target_salary_min)
        overlap_max = min(expected_max_lpa, self.target_salary_max)

        if overlap_min <= overlap_max:
            # There is overlap
            overlap_width = overlap_max - overlap_min
            candidate_width = max(expected_max_lpa - expected_min_lpa, 1.0)
            return round(min(1.0, 0.7 + 0.3 * (overlap_width / candidate_width)), 4)

        # No overlap — penalise based on distance
        if candidate_mid > target_mid:
            gap = expected_min_lpa - self.target_salary_max
        else:
            gap = self.target_salary_min - expected_max_lpa

        # Normalise gap: 10 LPA gap → 0.3, 20 LPA gap → 0.1
        penalty = max(0.1, 1.0 - gap / 15.0)
        return round(penalty, 4)

    # ── composite scorer ──────────────────────────────────────────────────────

    def score_candidate(self, candidate: Dict[str, Any]) -> Dict[str, float]:
        """Compute all logistics features for a single candidate.

        Args:
            candidate: full candidate dict with profile, redrob_signals

        Returns:
            dict of feature_name → value
        """
        profile = candidate.get("profile", {})
        redrob = candidate.get("redrob_signals", {})

        location = str(profile.get("location", ""))
        willing = bool(redrob.get("willing_to_relocate", False))
        notice_days = int(redrob.get("notice_period_days", -1) or -1)

        # Salary range
        salary_range = redrob.get("expected_salary_range_inr_lpa", {})
        if isinstance(salary_range, dict):
            sal_min = float(salary_range.get("min", 0) or 0)
            sal_max = float(salary_range.get("max", 0) or 0)
        else:
            sal_min = 0.0
            sal_max = 0.0

        loc_score = self.location_fit(location, willing)
        notice_score = self.notice_period_fit(notice_days)
        comp_score = self.comp_fit(sal_min, sal_max)

        # Composite
        composite = 0.50 * loc_score + 0.30 * notice_score + 0.20 * comp_score

        return {
            "location_fit_score": round(loc_score, 4),
            "notice_period_score": round(notice_score, 4),
            "comp_fit_score": round(comp_score, 4),
            "willing_to_relocate": 1 if willing else 0,
            "logistics_fit_score": round(composite, 6),
        }
