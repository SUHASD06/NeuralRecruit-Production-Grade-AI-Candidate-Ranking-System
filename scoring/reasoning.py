"""
Reasoning Generator — Stage 4 Compliance
Generates unique, fact-based reasoning text for each ranked candidate.

Rules:
  1. Pull REAL fields from the candidate — never invent
  2. Reference specific facts (years, company, title, scores)
  3. Connect to JD requirements
  4. Mention honest concerns
  5. No hallucination — only reference fields that exist
  6. Every candidate gets a unique reasoning string
  7. Tone matches rank position
"""

from typing import Dict, Any, List, Optional

# Target cities for this role
TARGET_CITIES = {
    "pune", "noida", "hyderabad", "mumbai", "delhi", "delhi ncr",
    "bangalore", "bengaluru", "gurgaon", "gurugram", "new delhi",
}


class ReasoningGenerator:
    """Generates per-candidate reasoning text that complies with Stage 4 evaluation."""

    def __init__(self, jd_summary: str = "Senior AI Engineer (Founding Team, Series A)"):
        """
        Args:
            jd_summary: Short description of the target role.
        """
        self.jd_summary = jd_summary

    def generate(
        self,
        candidate: Dict[str, Any],
        scores: Dict[str, float],
        rank: int,
    ) -> str:
        """Generate a fact-based reasoning string for a single candidate.

        Args:
            candidate: full candidate dict
            scores: all computed feature scores for this candidate
            rank: final rank position (1 = best)

        Returns:
            reasoning string (non-empty, unique per candidate)
        """
        facts = []
        profile = candidate.get("profile", {})
        redrob = candidate.get("redrob_signals", {})
        career = candidate.get("career_history", [])

        # ── Fact 1: Core identity ─────────────────────────────────────────────
        years_exp = profile.get("years_of_experience", 0) or 0
        title = profile.get("current_title", "Unknown Role")
        company = profile.get("current_company", "Unknown Company")
        facts.append(f"{years_exp:.1f} yrs exp, {title} at {company}")

        # ── Fact 2: Location ──────────────────────────────────────────────────
        location = str(profile.get("location", "")).strip()
        if location:
            loc_lower = location.lower()
            if any(c in loc_lower for c in TARGET_CITIES):
                facts.append(f"based in {location} — target city")
            else:
                willing = redrob.get("willing_to_relocate", False)
                if willing:
                    facts.append(f"based in {location}, willing to relocate")
                else:
                    facts.append(f"based in {location}, not willing to relocate — logistics concern")

        # ── Fact 3: Career evidence ───────────────────────────────────────────
        prod_score = scores.get("production_retrieval_score", 0)
        if prod_score > 0.5:
            facts.append("career history shows strong production retrieval/ranking work")
        elif prod_score > 0.2:
            facts.append("some retrieval/ML deployment evidence in career history")
        elif prod_score <= 0.1:
            facts.append("limited evidence of production ML deployment in career history")

        # ── Fact 4: Semantic match ────────────────────────────────────────────
        career_sim = scores.get("career_only_cosine_sim", 0)
        full_sim = scores.get("full_profile_cosine_sim", 0)
        if career_sim > 0.5:
            facts.append(f"strong career-to-JD semantic match ({career_sim:.2f})")
        elif career_sim > 0.3:
            facts.append(f"moderate career-to-JD match ({career_sim:.2f})")
        else:
            if full_sim > career_sim + 0.15:
                facts.append(
                    f"profile keywords match JD ({full_sim:.2f}) but career evidence "
                    f"is weaker ({career_sim:.2f}) — potential skill padding"
                )

        # ── Fact 5: Assessment scores ─────────────────────────────────────────
        assessment_avg = scores.get("assessment_avg_score_norm", 0)
        if assessment_avg > 0.7:
            facts.append(f"platform assessments strong (avg {assessment_avg*100:.0f}/100)")
        elif assessment_avg > 0.4:
            facts.append(f"platform assessments moderate (avg {assessment_avg*100:.0f}/100)")
        elif assessment_avg > 0:
            facts.append(f"platform assessments below average (avg {assessment_avg*100:.0f}/100)")

        # ── Fact 6: Trust concerns ────────────────────────────────────────────
        if scores.get("skill_assessment_contradiction", 0) > 0.3:
            facts.append("claimed skill proficiency contradicts platform assessment scores")
        if scores.get("consulting_only_flag", 0) == 1:
            facts.append("entire career at IT consulting/services companies")
        if scores.get("title_domain_mismatch_score", 0) > 0.5:
            facts.append("current title domain does not match claimed ML skill set")

        # ── Fact 7: Notice period ─────────────────────────────────────────────
        notice_days = redrob.get("notice_period_days", -1) or -1
        if notice_days > 0:
            if notice_days > 90:
                facts.append(f"{notice_days}-day notice period is a concern")
            elif notice_days <= 30:
                facts.append(f"{notice_days}-day notice period — available quickly")

        # ── Fact 8: Behavioral signals ────────────────────────────────────────
        activity = scores.get("days_since_active_norm", 0)
        if activity >= 0.8:
            facts.append("recently active on platform")
        elif activity <= 0.3:
            facts.append("inactive on platform for extended period")

        github = scores.get("github_activity_score_norm", 0)
        if github > 0.6:
            facts.append(f"strong GitHub activity ({github*100:.0f}/100)")

        # ── Fact 9: Career details (for top candidates) ───────────────────────
        if rank <= 20 and career:
            recent_job = career[0] if career else {}
            desc = str(recent_job.get("description", ""))[:120]
            if desc:
                facts.append(f"recent role: {desc.strip()}")

        # ── Fact 10: Company type ─────────────────────────────────────────────
        prod_ratio = scores.get("product_company_ratio", 0.5)
        if prod_ratio >= 0.8:
            facts.append("career predominantly at product companies")
        elif prod_ratio <= 0.2:
            facts.append("career predominantly at services/consulting companies")

        # ── Tone adjustment based on rank ─────────────────────────────────────
        if rank <= 5:
            prefix = "Top candidate: "
        elif rank <= 15:
            prefix = "Strong fit: "
        elif rank <= 50:
            prefix = "Good match: "
        elif rank <= 80:
            prefix = "Acceptable: "
        else:
            prefix = "Marginal fit: "

        reasoning = prefix + "; ".join(facts) + "."

        # Ensure non-empty
        if len(reasoning) < 20:
            reasoning = (
                f"{prefix}{years_exp:.1f} yrs exp as {title} at {company}; "
                f"semantic match {full_sim:.2f}."
            )

        return reasoning

    def generate_batch(
        self,
        candidates: List[Dict[str, Any]],
        all_scores: List[Dict[str, float]],
        ranks: List[int],
    ) -> List[str]:
        """Generate reasoning for a batch of candidates.

        Args:
            candidates: list of candidate dicts
            all_scores: list of score dicts (one per candidate)
            ranks: list of rank positions

        Returns:
            list of reasoning strings
        """
        return [
            self.generate(cand, scores, rank)
            for cand, scores, rank in zip(candidates, all_scores, ranks)
        ]
