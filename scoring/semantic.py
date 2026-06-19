"""
Family 1 — Semantic Retrieval Scorer
Dense cosine similarity (full + career-only) + BM25 lexical overlap.

Output: dict with keys:
  - full_profile_cosine_sim   (0.0–1.0)
  - career_only_cosine_sim    (0.0–1.0)
  - bm25_lexical_score        (0.0–1.0)
  - semantic_score             (0.0–1.0, composite)
"""

import numpy as np
from rank_bm25 import BM25Okapi
from typing import Dict, List, Optional


class SemanticScorer:
    """Computes semantic relevance between candidates and a job description."""

    # Composite weights
    W_DENSE_FULL = 0.5
    W_DENSE_CAREER = 0.3
    W_BM25 = 0.2

    def __init__(
        self,
        jd_embedding: np.ndarray,
        jd_tokens: List[str],
    ):
        """
        Args:
            jd_embedding: JD vector, shape (384,).
            jd_tokens: Tokenised JD text for BM25 query.
        """
        self.jd_embedding = jd_embedding / (np.linalg.norm(jd_embedding) + 1e-10)
        self.jd_tokens = jd_tokens

    # ── helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
        """Cosine similarity between two vectors, clamped to [0, 1]."""
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        if norm_a < 1e-10 or norm_b < 1e-10:
            return 0.0
        sim = float(np.dot(a, b) / (norm_a * norm_b))
        return max(0.0, min(1.0, sim))

    @staticmethod
    def batch_cosine_similarity(
        embeddings: np.ndarray, query: np.ndarray
    ) -> np.ndarray:
        """Cosine similarity for a batch of embeddings against a single query.

        Args:
            embeddings: shape (N, D)
            query: shape (D,)

        Returns:
            similarities: shape (N,) clamped to [0, 1]
        """
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms = np.maximum(norms, 1e-10)
        normalised = embeddings / norms
        q_norm = query / (np.linalg.norm(query) + 1e-10)
        sims = normalised @ q_norm
        return np.clip(sims, 0.0, 1.0)

    # ── single candidate ─────────────────────────────────────────────────────

    def score_candidate(
        self,
        full_embedding: np.ndarray,
        career_embedding: np.ndarray,
        candidate_tokens: List[str],
        bm25_model: Optional[BM25Okapi] = None,
        candidate_idx: Optional[int] = None,
    ) -> Dict[str, float]:
        """Score a single candidate.

        If *bm25_model* and *candidate_idx* are provided the pre-built corpus
        model is used; otherwise a single-document BM25 is constructed on the fly.
        """
        full_sim = self.cosine_similarity(full_embedding, self.jd_embedding)
        career_sim = self.cosine_similarity(career_embedding, self.jd_embedding)

        # BM25
        if bm25_model is not None and candidate_idx is not None:
            bm25_raw = bm25_model.get_scores(self.jd_tokens)[candidate_idx]
        else:
            if candidate_tokens:
                mini_bm25 = BM25Okapi([candidate_tokens])
                bm25_raw = float(mini_bm25.get_scores(self.jd_tokens)[0])
            else:
                bm25_raw = 0.0

        # Normalise BM25 to 0-1 with a soft cap
        bm25_score = min(1.0, bm25_raw / 25.0) if bm25_raw > 0 else 0.0

        composite = (
            self.W_DENSE_FULL * full_sim
            + self.W_DENSE_CAREER * career_sim
            + self.W_BM25 * bm25_score
        )

        return {
            "full_profile_cosine_sim": round(full_sim, 6),
            "career_only_cosine_sim": round(career_sim, 6),
            "bm25_lexical_score": round(bm25_score, 6),
            "semantic_score": round(composite, 6),
        }

    # ── batch scoring ─────────────────────────────────────────────────────────

    def score_batch(
        self,
        full_embeddings: np.ndarray,
        career_embeddings: np.ndarray,
        all_candidate_tokens: List[List[str]],
    ) -> List[Dict[str, float]]:
        """Score all candidates at once (vectorised where possible).

        Args:
            full_embeddings: (N, 384)
            career_embeddings: (N, 384)
            all_candidate_tokens: list of token lists per candidate

        Returns:
            list of score dicts, length N
        """
        n = len(full_embeddings)

        # Batch dense similarity
        full_sims = self.batch_cosine_similarity(full_embeddings, self.jd_embedding)
        career_sims = self.batch_cosine_similarity(
            career_embeddings, self.jd_embedding
        )

        # BM25 corpus — build once
        non_empty_tokens = [t if t else ["_empty_"] for t in all_candidate_tokens]
        bm25 = BM25Okapi(non_empty_tokens)
        bm25_raw_scores = bm25.get_scores(self.jd_tokens)
        bm25_max = max(bm25_raw_scores.max(), 1.0)
        bm25_scores = np.clip(bm25_raw_scores / bm25_max, 0.0, 1.0)

        results = []
        for i in range(n):
            composite = (
                self.W_DENSE_FULL * full_sims[i]
                + self.W_DENSE_CAREER * career_sims[i]
                + self.W_BM25 * bm25_scores[i]
            )
            results.append(
                {
                    "full_profile_cosine_sim": round(float(full_sims[i]), 6),
                    "career_only_cosine_sim": round(float(career_sims[i]), 6),
                    "bm25_lexical_score": round(float(bm25_scores[i]), 6),
                    "semantic_score": round(float(composite), 6),
                }
            )
        return results
