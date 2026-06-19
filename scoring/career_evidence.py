"""
Family 2 — Career Evidence Scorer
Scans career_history descriptions for evidence of real production work.

Output: dict with keys:
  - production_retrieval_score     (0.0–1.0)
  - evaluation_framework_score    (0.0–1.0)
  - product_company_ratio         (0.0–1.0)
  - avg_tenure_months             (0–120+)
  - years_exp_band_fit            (0.0–1.0)
  - career_progression_score      (0.0–1.0)
  - career_evidence_score         (0.0–1.0, composite)
"""

import re
from typing import Dict, List, Any


# ── keyword dictionaries ──────────────────────────────────────────────────────

RETRIEVAL_KEYWORDS = {
    "faiss", "pinecone", "weaviate", "qdrant", "milvus", "opensearch",
    "elasticsearch", "embeddings", "embedding", "vector", "retrieval",
    "ranking", "search", "recommendation", "reranking", "re-ranking",
    "information retrieval", "dense retrieval", "ann", "approximate nearest",
    "vector database", "vector search", "semantic search", "rag",
    "retrieval augmented", "knowledge base", "llm", "large language model",
    "transformer", "fine-tuning", "fine tuning", "lora", "qlora",
    "prompt engineering", "langchain", "llamaindex",
}

DEPLOYMENT_KEYWORDS = {
    "production", "deployed", "deployment", "users", "scale", "serving",
    "inference", "pipeline", "real-time", "realtime", "api", "endpoint",
    "kubernetes", "docker", "aws", "gcp", "azure", "ci/cd", "mlops",
    "monitoring", "latency", "throughput", "sla", "microservice",
    "million", "billion", "traffic", "load balancing",
}

EVAL_KEYWORDS = {
    "ndcg", "mrr", "map", "precision", "recall", "f1", "auc", "roc",
    "a/b test", "ab test", "a/b testing", "offline eval", "online eval",
    "evaluation", "benchmark", "metric", "bleu", "rouge", "hit rate",
    "mean reciprocal rank", "click-through", "ctr", "conversion",
}

# IT consulting / services companies
CONSULTING_COMPANIES = {
    "tcs", "tata consultancy", "infosys", "wipro", "accenture",
    "cognizant", "capgemini", "hcl", "hcl technologies",
    "tech mahindra", "mindtree", "ltimindtree", "lti", "mphasis",
    "hexaware", "niit", "cyient", "persistent systems",
    "l&t infotech", "larsen", "atos", "dxc", "unisys",
    "deloitte", "ey", "ernst", "kpmg", "pwc", "pricewaterhouse",
    "mckinsey", "bain", "bcg", "boston consulting",
}

# Title seniority ladder for progression scoring
TITLE_SENIORITY = {
    "intern": 0, "trainee": 0, "fresher": 0,
    "junior": 1, "associate": 1,
    "engineer": 2, "developer": 2, "analyst": 2, "scientist": 2,
    "senior": 3, "sr": 3, "sr.": 3,
    "lead": 4, "tech lead": 4, "team lead": 4,
    "staff": 5, "principal": 5,
    "manager": 6, "engineering manager": 6,
    "director": 7, "vp": 8, "vice president": 8,
    "head": 7, "chief": 9, "cto": 9, "ceo": 9,
}


class CareerEvidenceScorer:
    """Scores candidates based on career history evidence of real production work."""

    def __init__(self, target_years_min: float = 4.0, target_years_max: float = 10.0):
        """
        Args:
            target_years_min: Lower end of ideal experience range.
            target_years_max: Upper end of ideal experience range.
        """
        self.target_years_min = target_years_min
        self.target_years_max = target_years_max

    # ── internal helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _text_has_keywords(text: str, keywords: set) -> int:
        """Count how many distinct keywords appear in text."""
        text_lower = text.lower()
        return sum(1 for kw in keywords if kw in text_lower)

    @staticmethod
    def _get_title_seniority(title: str) -> int:
        """Map a job title to a seniority level (0-9)."""
        title_lower = title.lower().strip()
        best = -1
        for keyword, level in TITLE_SENIORITY.items():
            if keyword in title_lower:
                best = max(best, level)
        return best if best >= 0 else 2  # default to mid-level

    # ── scoring methods ───────────────────────────────────────────────────────

    def production_retrieval_score(self, career_descriptions: List[str]) -> float:
        """Score for evidence of production retrieval/ranking work in descriptions.

        Requires BOTH retrieval keywords AND deployment keywords nearby.
        """
        if not career_descriptions:
            return 0.0

        total_retrieval = 0
        total_deployment = 0

        for desc in career_descriptions:
            r_count = self._text_has_keywords(desc, RETRIEVAL_KEYWORDS)
            d_count = self._text_has_keywords(desc, DEPLOYMENT_KEYWORDS)
            total_retrieval += r_count
            total_deployment += d_count

        # Need both retrieval AND deployment evidence
        retrieval_signal = min(1.0, total_retrieval / 5.0)
        deployment_signal = min(1.0, total_deployment / 3.0)

        # Geometric mean rewards having both
        if retrieval_signal > 0 and deployment_signal > 0:
            return round((retrieval_signal * deployment_signal) ** 0.5, 4)
        elif retrieval_signal > 0:
            return round(retrieval_signal * 0.3, 4)  # retrieval without deployment
        return 0.0

    def evaluation_framework_score(self, career_descriptions: List[str]) -> float:
        """Score for evidence of evaluation/metrics frameworks in descriptions."""
        if not career_descriptions:
            return 0.0

        total_eval = 0
        for desc in career_descriptions:
            total_eval += self._text_has_keywords(desc, EVAL_KEYWORDS)

        return round(min(1.0, total_eval / 4.0), 4)

    def product_company_ratio(self, companies: List[str]) -> float:
        """Fraction of career history at non-consulting (product) companies."""
        if not companies:
            return 0.5  # unknown

        product_count = 0
        for company in companies:
            company_lower = company.lower().strip()
            is_consulting = any(c in company_lower for c in CONSULTING_COMPANIES)
            if not is_consulting:
                product_count += 1

        return round(product_count / len(companies), 4)

    @staticmethod
    def compute_avg_tenure(durations: List[float]) -> float:
        """Average tenure in months across career history entries."""
        if not durations:
            return 0.0
        valid = [d for d in durations if d > 0]
        if not valid:
            return 0.0
        return round(sum(valid) / len(valid), 2)

    def years_exp_band_fit(self, years_of_experience: float) -> float:
        """Bell curve score centered at 6-8 years.

        4-5 and 9-10 score well. Outside 3-12 penalized.
        """
        yrs = years_of_experience
        center = (self.target_years_min + self.target_years_max) / 2.0  # 7.0
        half_range = (self.target_years_max - self.target_years_min) / 2.0  # 3.0

        if self.target_years_min <= yrs <= self.target_years_max:
            return 1.0
        elif yrs < self.target_years_min:
            # Penalize below range
            dist = self.target_years_min - yrs
            return round(max(0.0, 1.0 - (dist / (half_range + 2.0))), 4)
        else:
            # Penalize above range
            dist = yrs - self.target_years_max
            return round(max(0.0, 1.0 - (dist / (half_range + 4.0))), 4)

    def career_progression_score(self, titles: List[str]) -> float:
        """Score based on whether title seniority increases over career history.

        Ordered from oldest to newest (assuming career_history is chronological).
        """
        if len(titles) < 2:
            return 0.5  # Not enough data

        levels = [self._get_title_seniority(t) for t in titles]
        # Count upward transitions
        up = sum(1 for i in range(1, len(levels)) if levels[i] > levels[i - 1])
        down = sum(1 for i in range(1, len(levels)) if levels[i] < levels[i - 1])
        total = len(levels) - 1

        if total == 0:
            return 0.5

        progression_ratio = (up - down) / total
        return round(max(0.0, min(1.0, 0.5 + 0.5 * progression_ratio)), 4)

    # ── composite scorer ──────────────────────────────────────────────────────

    def score_candidate(self, candidate: Dict[str, Any]) -> Dict[str, float]:
        """Compute all career evidence features for a single candidate.

        Args:
            candidate: full candidate dict with career_history, profile, etc.

        Returns:
            dict of feature_name → value
        """
        career_history = candidate.get("career_history", [])
        profile = candidate.get("profile", {})

        # Extract from career history
        descriptions = [
            job.get("description", "") for job in career_history if job.get("description")
        ]
        companies = [
            job.get("company", "") for job in career_history if job.get("company")
        ]
        durations = [
            job.get("duration_months", 0) for job in career_history
        ]
        titles = [
            job.get("title", "") for job in career_history if job.get("title")
        ]
        years_exp = float(profile.get("years_of_experience", 0) or 0)

        # Compute features
        prod_score = self.production_retrieval_score(descriptions)
        eval_score = self.evaluation_framework_score(descriptions)
        prod_ratio = self.product_company_ratio(companies)
        avg_tenure = self.compute_avg_tenure(durations)
        band_fit = self.years_exp_band_fit(years_exp)
        progression = self.career_progression_score(titles)

        # Composite: weighted combination
        career_composite = (
            0.35 * prod_score
            + 0.20 * eval_score
            + 0.15 * prod_ratio
            + 0.10 * min(1.0, avg_tenure / 48.0)  # normalise tenure
            + 0.10 * band_fit
            + 0.10 * progression
        )

        return {
            "production_retrieval_score": prod_score,
            "evaluation_framework_score": eval_score,
            "product_company_ratio": prod_ratio,
            "avg_tenure_months": avg_tenure,
            "years_exp_band_fit": band_fit,
            "career_progression_score": progression,
            "career_evidence_score": round(career_composite, 6),
        }
