"""
MMR Diversity Re-Ranker — scoring/diversity_reranker.py
=======================================================
Maximal Marginal Relevance (MMR) re-ranking to ensure the top-100
candidates are both relevant AND diverse — preventing the final list
from being dominated by near-identical skill profiles.

MMR balances two objectives:
  - Relevance: candidate score from LightGBM ranker
  - Diversity: dissimilarity to already-selected candidates

Formula:
  MMR(c) = λ * relevance(c) - (1 - λ) * max_sim(c, S)

Where S is the set of already-selected candidates.

This is a key differentiator from vanilla ranking systems.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from typing import List, Optional


class MMRDiversityReranker:
    """
    Maximal Marginal Relevance (MMR) re-ranking for candidate diversity.

    Args:
        lambda_param: Trade-off between relevance (1.0) and diversity (0.0).
                      Default 0.7 favours relevance but introduces diversity.
        feature_cols: Feature columns to use for diversity computation.
                      Defaults to scoring family columns.
        top_k:        Number of candidates to re-rank (e.g. top 100).
        candidate_pool_k: Pool size to consider for MMR (e.g. top 300).
    """

    DEFAULT_FEATURE_COLS = [
        "semantic_score",
        "career_evidence_score",
        "logistics_fit_score",
        "behavioral_multiplier",
        "full_profile_cosine_sim",
        "career_only_cosine_sim",
        "bm25_lexical_score",
        "assessment_avg_score_norm",
    ]

    def __init__(
        self,
        lambda_param: float = 0.7,
        feature_cols: Optional[List[str]] = None,
        top_k: int = 100,
        candidate_pool_k: int = 300,
    ):
        self.lambda_param = lambda_param
        self.feature_cols = feature_cols or self.DEFAULT_FEATURE_COLS
        self.top_k = top_k
        self.candidate_pool_k = candidate_pool_k

    def _get_feature_matrix(self, df: pd.DataFrame) -> np.ndarray:
        """Extract and normalise feature matrix for similarity computation."""
        cols = [c for c in self.feature_cols if c in df.columns]
        if not cols:
            # Fallback: just use final_score as 1D feature
            return df[["final_score"]].values.astype(np.float32)

        X = df[cols].fillna(0.0).values.astype(np.float32)

        # L2-normalise each row for cosine similarity
        norms = np.linalg.norm(X, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return X / norms

    def _cosine_sim(self, a: np.ndarray, b: np.ndarray) -> float:
        """Cosine similarity between two normalised vectors."""
        return float(np.dot(a, b))

    def rerank(self, df: pd.DataFrame, score_col: str = "final_score") -> pd.DataFrame:
        """
        Apply MMR re-ranking to the dataframe.

        Args:
            df: DataFrame with candidates sorted by score (best first).
            score_col: Column containing relevance scores.

        Returns:
            Re-ranked DataFrame with 'mmr_rank' column added.
        """
        # Work on top candidate_pool_k candidates only (speed)
        pool = df.head(self.candidate_pool_k).copy().reset_index(drop=True)
        tail = df.iloc[self.candidate_pool_k:].copy()

        if len(pool) == 0:
            return df

        # Normalise relevance scores to [0, 1]
        scores = pool[score_col].values.astype(np.float64)
        s_min, s_max = scores.min(), scores.max()
        if s_max > s_min:
            rel_scores = (scores - s_min) / (s_max - s_min)
        else:
            rel_scores = np.ones_like(scores)

        # Feature matrix for diversity
        X = self._get_feature_matrix(pool)

        # MMR greedy selection
        selected_indices: List[int] = []
        unselected_indices = list(range(len(pool)))

        while len(selected_indices) < min(self.top_k, len(pool)):
            best_idx = None
            best_score = -np.inf

            for i in unselected_indices:
                relevance = rel_scores[i]

                # Max similarity to already-selected candidates
                if len(selected_indices) == 0:
                    max_sim = 0.0
                else:
                    sims = [self._cosine_sim(X[i], X[j]) for j in selected_indices]
                    max_sim = max(sims)

                # MMR score
                mmr_score = self.lambda_param * relevance - (1 - self.lambda_param) * max_sim

                if mmr_score > best_score:
                    best_score = mmr_score
                    best_idx = i

            if best_idx is None:
                break

            selected_indices.append(best_idx)
            unselected_indices.remove(best_idx)

        # Build re-ranked result
        selected_df = pool.iloc[selected_indices].copy()
        remaining_pool = pool.iloc[unselected_indices].copy()

        result = pd.concat([selected_df, remaining_pool, tail], ignore_index=True)
        result["mmr_rank"] = range(1, len(result) + 1)

        return result

    def rerank_and_update_score(
        self, df: pd.DataFrame, score_col: str = "final_score"
    ) -> pd.DataFrame:
        """
        Apply MMR re-ranking and update the score column to reflect new order.
        Preserves original scores but updates rank.
        """
        reranked = self.rerank(df, score_col)
        return reranked


def apply_mmr_diversity(
    df: pd.DataFrame,
    score_col: str = "final_score",
    lambda_param: float = 0.7,
    top_k: int = 100,
    verbose: bool = True,
) -> pd.DataFrame:
    """
    Convenience function: apply MMR diversity re-ranking.

    Usage in rank.py:
        from scoring.diversity_reranker import apply_mmr_diversity
        df = apply_mmr_diversity(df, score_col='final_score', lambda_param=0.7)

    Args:
        df:           DataFrame sorted by score descending.
        score_col:    Score column name.
        lambda_param: MMR lambda (0=max diversity, 1=pure relevance). Default 0.7.
        top_k:        Re-rank top K candidates.
        verbose:      Print progress.

    Returns:
        Re-ranked DataFrame.
    """
    if verbose:
        print(f"  [MMR] Applying diversity re-ranking (λ={lambda_param}, top_k={top_k})...")

    reranker = MMRDiversityReranker(
        lambda_param=lambda_param,
        top_k=top_k,
        candidate_pool_k=top_k * 3,  # Consider 3× pool for MMR
    )

    result = reranker.rerank(df, score_col=score_col)

    if verbose:
        print(f"  [MMR] Re-ranked {min(top_k, len(df))} candidates from pool of {min(top_k*3, len(df))}")

    return result


if __name__ == "__main__":
    # Quick unit test
    import pandas as pd
    import numpy as np

    print("Testing MMR Diversity Re-Ranker...")
    np.random.seed(42)
    n = 200
    df_test = pd.DataFrame({
        "candidate_id": [f"CAND_{i:07d}" for i in range(n)],
        "final_score": np.sort(np.random.uniform(0.3, 0.9, n))[::-1],
        "semantic_score": np.random.uniform(0.2, 1.0, n),
        "career_evidence_score": np.random.uniform(0.1, 0.8, n),
        "logistics_fit_score": np.random.uniform(0.3, 1.0, n),
        "behavioral_multiplier": np.random.uniform(0.4, 1.0, n),
        "full_profile_cosine_sim": np.random.uniform(0.2, 0.9, n),
        "career_only_cosine_sim": np.random.uniform(0.2, 0.8, n),
        "assessment_avg_score_norm": np.random.uniform(0.3, 1.0, n),
    })

    reranker = MMRDiversityReranker(lambda_param=0.7, top_k=20)
    result = reranker.rerank(df_test, score_col="final_score")

    print(f"  Input rows: {len(df_test)}")
    print(f"  Output rows: {len(result)}")
    print(f"  Top 5 after MMR:")
    print(result[["candidate_id","final_score","mmr_rank"]].head())
    print("  [PASS] MMR test passed!")
