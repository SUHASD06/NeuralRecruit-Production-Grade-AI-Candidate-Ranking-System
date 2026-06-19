"""
Feature Vector Assembler
Combines all 5 scoring family outputs into a single 25-30 feature vector per candidate.

This module is used by:
  - train_ranker.py  (to build training feature matrix)
  - rank.py          (to build inference feature matrix)
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List

from scoring.semantic import SemanticScorer
from scoring.career_evidence import CareerEvidenceScorer
from scoring.trust import TrustScorer
from scoring.logistics import LogisticsScorer
from scoring.behavioral import BehavioralScorer


# Canonical feature column order — must be consistent between training and inference
FEATURE_COLUMNS = [
    # Semantic (3)
    "full_profile_cosine_sim",
    "career_only_cosine_sim",
    "bm25_lexical_score",
    # Skills (1)
    "skills_score",
    # Career Evidence (6)
    "production_retrieval_score",
    "evaluation_framework_score",
    "product_company_ratio",
    "avg_tenure_months",
    "years_exp_band_fit",
    "career_progression_score",
    # Trust (6)
    "honeypot_flag",
    "title_domain_mismatch_score",
    "skill_assessment_contradiction",
    "consulting_only_flag",
    "pure_research_flag",
    "title_chaser_flag",
    # Logistics (4)
    "location_fit_score",
    "notice_period_score",
    "comp_fit_score",
    "willing_to_relocate",
    # Behavioral (9)
    "days_since_active_norm",
    "recruiter_response_rate",
    "interview_completion_rate",
    "platform_engagement",
    "github_activity_score_norm",
    "assessment_avg_score_norm",
    "profile_completeness_norm",
    "verified_contact_score",
    "open_to_work_flag",
]

# Features that are NOT fed to the model (used as metadata or post-model overrides)
METADATA_COLUMNS = [
    "candidate_id",
    "semantic_score",
    "career_evidence_score",
    "logistics_fit_score",
    "behavioral_multiplier",
    "trust_multiplier",
    "honeypot_reasons",
    "wrong_domain_score",
]


class FeatureVectorAssembler:
    """Assembles the complete feature vector for each candidate."""

    def __init__(
        self,
        semantic_scorer: SemanticScorer,
        career_scorer: CareerEvidenceScorer,
        trust_scorer: TrustScorer,
        logistics_scorer: LogisticsScorer,
        behavioral_scorer: BehavioralScorer,
    ):
        self.semantic = semantic_scorer
        self.career = career_scorer
        self.trust = trust_scorer
        self.logistics = logistics_scorer
        self.behavioral = behavioral_scorer

    def assemble_single(
        self,
        candidate: Dict[str, Any],
        full_embedding: np.ndarray,
        career_embedding: np.ndarray,
        candidate_tokens: List[str],
    ) -> Dict[str, Any]:
        """Build the full feature dict for one candidate.

        Returns:
            dict with all FEATURE_COLUMNS + METADATA_COLUMNS populated.
        """
        # Score each family
        sem_scores = self.semantic.score_candidate(
            full_embedding, career_embedding, candidate_tokens
        )
        career_scores = self.career.score_candidate(candidate)
        trust_scores = self.trust.score_candidate(candidate)
        logistics_scores = self.logistics.score_candidate(candidate)
        behavioral_scores = self.behavioral.score_candidate(candidate)

        # Merge all into one dict
        features = {}
        features.update(sem_scores)
        features.update(career_scores)
        features.update(trust_scores)
        features.update(logistics_scores)
        features.update(behavioral_scores)

        # Compute skills score
        skills = candidate.get("skills", [])
        matched = 0
        target_skills = {
            "information retrieval", "retrieval", "ranking", "search", "semantic search", "dense retrieval", "reranking", "re-ranking",
            "rag", "retrieval-augmented generation", "llm", "llms", "large language model", "large language models",
            "vector database", "vector databases", "faiss", "pinecone", "weaviate", "qdrant", "milvus",
            "nlp", "nlu", "natural language processing", "embeddings", "embedding", "transformer", "transformers",
            "fine-tuning", "fine tuning", "lora", "qlora", "rlhf", "pytorch", "tensorflow", "machine learning", "deep learning"
        }
        for s in skills:
            name = str(s.get("name", "")).lower().strip()
            if any(ts in name for ts in target_skills):
                matched += 1
        skills_score = min(1.0, matched / 5.0)
        features["skills_score"] = round(skills_score, 4)

        # Add candidate ID
        features["candidate_id"] = candidate.get("candidate_id", "")

        return features

    def assemble_batch(
        self,
        candidates: List[Dict[str, Any]],
        full_embeddings: np.ndarray,
        career_embeddings: np.ndarray,
        all_tokens: List[List[str]],
    ) -> pd.DataFrame:
        """Build feature matrix for a batch of candidates.

        Args:
            candidates: list of candidate dicts
            full_embeddings: (N, 384)
            career_embeddings: (N, 384)
            all_tokens: list of token lists per candidate

        Returns:
            DataFrame with FEATURE_COLUMNS + METADATA_COLUMNS
        """
        # Batch semantic scoring
        sem_results = self.semantic.score_batch(
            full_embeddings, career_embeddings, all_tokens
        )

        rows = []
        for i, candidate in enumerate(candidates):
            row = {}

            # Semantic (from batch)
            row.update(sem_results[i])

            # Career, Trust, Logistics, Behavioral (per candidate)
            row.update(self.career.score_candidate(candidate))
            row.update(self.trust.score_candidate(candidate))
            row.update(self.logistics.score_candidate(candidate))
            row.update(self.behavioral.score_candidate(candidate))

            # Compute skills score
            skills = candidate.get("skills", [])
            matched = 0
            target_skills = {
                "information retrieval", "retrieval", "ranking", "search", "semantic search", "dense retrieval", "reranking", "re-ranking",
                "rag", "retrieval-augmented generation", "llm", "llms", "large language model", "large language models",
                "vector database", "vector databases", "faiss", "pinecone", "weaviate", "qdrant", "milvus",
                "nlp", "nlu", "natural language processing", "embeddings", "embedding", "transformer", "transformers",
                "fine-tuning", "fine tuning", "lora", "qlora", "rlhf", "pytorch", "tensorflow", "machine learning", "deep learning"
            }
            for s in skills:
                name = str(s.get("name", "")).lower().strip()
                if any(ts in name for ts in target_skills):
                    matched += 1
            skills_score = min(1.0, matched / 5.0)
            row["skills_score"] = round(skills_score, 4)

            # Metadata
            row["candidate_id"] = candidate.get("candidate_id", "")

            rows.append(row)

        df = pd.DataFrame(rows)
        return df

    @staticmethod
    def get_feature_matrix(df: pd.DataFrame) -> np.ndarray:
        """Extract the model feature columns from a DataFrame as a numpy matrix.

        Returns:
            numpy array of shape (N, len(FEATURE_COLUMNS))
        """
        # Ensure all columns exist
        for col in FEATURE_COLUMNS:
            if col not in df.columns:
                df[col] = 0.0

        return df[FEATURE_COLUMNS].values.astype(np.float32)

    @staticmethod
    def compute_rule_based_score(row: Dict[str, Any]) -> float:
        """Compute the rule-based composite score (for weak label generation).

        Formula from FULL Guide Section 11:
            base_score = 0.35×semantic + 0.25×career + 0.15×logistics
                         + 0.10×skills + 0.15×assessment
            adjusted = base_score × trust_penalties
            final = adjusted × behavioral_availability_multiplier
            if honeypot or pure_research: final = 0.0
        """
        base_score = (
            0.35 * row.get("semantic_score", 0.0)
            + 0.25 * row.get("career_evidence_score", 0.0)
            + 0.15 * row.get("logistics_fit_score", 0.0)
            + 0.10 * row.get("skills_score", 0.0)
            + 0.15 * row.get("assessment_avg_score_norm", 0.0)
        )

        # Trust penalty override
        trust_mult = row.get("trust_multiplier", 1.0)
        adjusted = base_score * trust_mult

        # Multiply by Behavioral Availability Score -> final_score
        behavioral_mult = row.get("behavioral_multiplier", 1.0)
        final = adjusted * behavioral_mult

        # Hard flags — override to 0.0 regardless of model output
        if row.get("honeypot_flag", 0) == 1:
            final = 0.0
        if row.get("pure_research_flag", 0) == 1:
            final = 0.0

        return round(final, 6)

    @staticmethod
    def score_to_relevance_label(score: float) -> int:
        """Convert a continuous score to a discrete relevance label (0-3).

        Used for LightGBM weak label generation.
        """
        if score <= 0.05:
            return 0  # Irrelevant
        elif score <= 0.20:
            return 1  # Marginal
        elif score <= 0.45:
            return 2  # Relevant
        else:
            return 3  # Highly relevant
