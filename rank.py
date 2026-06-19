"""
TIMED ENTRY POINT — rank.py
============================
Must complete in <5 minutes, CPU only, no network.

Loads precomputed artifacts (embeddings, features, model),
runs LightGBM inference, applies hard filters, generates reasoning,
and writes submission.csv.

Usage:
    python rank.py --candidates data/candidates.jsonl --out submission.csv
    python rank.py  # uses defaults
"""

import argparse
import json
import os
import sys
import time
import pickle
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
import pandas as pd
import lightgbm as lgb

from scoring.feature_vector import FEATURE_COLUMNS, FeatureVectorAssembler
from scoring.reasoning import ReasoningGenerator
from scoring.diversity_reranker import apply_mmr_diversity


# ── configuration ─────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
DATA_DIR = PROJECT_ROOT / "data"

TOP_N = 100  # Number of candidates to output

# NDCG@10 quality gates — top 10 must pass ALL of these
NDCG10_GATES = {
    "career_only_cosine_sim": 0.4,
    "production_retrieval_score": 0.3,
    "location_fit_score": 0.5,
    "behavioral_multiplier": 0.4,
}


def load_artifacts(artifacts_dir: Path) -> dict:
    """Load all precomputed artifacts from disk."""
    artifacts = {}

    # Feature table
    features_path = artifacts_dir / "candidate_features.parquet"
    if not features_path.exists():
        print(f"[ERROR] {features_path} not found. Run build_features.py first.")
        sys.exit(1)
    artifacts["features_df"] = pd.read_parquet(features_path)
    print(f"  Loaded features: {len(artifacts['features_df'])} candidates")

    # LightGBM model
    model_path = artifacts_dir / "model.txt"
    if model_path.exists():
        artifacts["model"] = lgb.Booster(model_file=str(model_path))
        print(f"  Loaded LightGBM model: {model_path}")
        artifacts["use_model"] = True
    else:
        print(f"  [WARN] {model_path} not found. Using rule-based scoring.")
        artifacts["use_model"] = False

    # Parsed candidates (for reasoning)
    parsed_path = artifacts_dir / "candidates_parsed.pkl"
    if parsed_path.exists():
        with open(parsed_path, "rb") as f:
            artifacts["candidates_parsed"] = pickle.load(f)
        print(f"  Loaded parsed candidates: {len(artifacts['candidates_parsed'])}")
    else:
        artifacts["candidates_parsed"] = None
        print(f"  [WARN] {parsed_path} not found. Reasoning will be limited.")

    return artifacts


def apply_hard_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Apply hard trust filters — honeypots and pure research get score = 0."""
    df = df.copy()
    mask_honeypot = df["honeypot_flag"] == 1
    mask_research = df["pure_research_flag"] == 1
    df.loc[mask_honeypot | mask_research, "final_score"] = 0.0

    n_honeypot = mask_honeypot.sum()
    n_research = mask_research.sum()
    print(f"  Hard-filtered: {n_honeypot} honeypots, {n_research} pure research")

    return df


def apply_ndcg10_quality_gates(
    df: pd.DataFrame, top_n: int = 10
) -> pd.DataFrame:
    """Re-rank top candidates to ensure NDCG@10 quality gates are met.

    Candidates in the top 10 must pass ALL quality gates.
    If they fail, they're pushed down and replaced with the next qualifying candidate.
    """
    df = df.copy()
    df = df.sort_values(by=["final_score", "candidate_id"], ascending=[False, True]).reset_index(drop=True)

    top_10 = []
    rest = []

    for idx, row in df.iterrows():
        if len(top_10) >= top_n:
            rest.append(row)
            continue

        # Check all quality gates
        passes = True
        for feature, threshold in NDCG10_GATES.items():
            if feature in row and row[feature] < threshold:
                passes = False
                break

        # Also check trust flags
        if row.get("honeypot_flag", 0) == 1:
            passes = False
        if row.get("pure_research_flag", 0) == 1:
            passes = False
        if row.get("title_domain_mismatch_score", 0) > 0.5:
            passes = False

        if passes:
            top_10.append(row)
        else:
            rest.append(row)

    # If we couldn't fill top 10 with qualifying candidates, fill from rest
    while len(top_10) < top_n and rest:
        top_10.append(rest.pop(0))

    result = pd.DataFrame(top_10 + rest).reset_index(drop=True)
    return result


def generate_submission(
    df: pd.DataFrame,
    candidates_parsed: List[Dict[str, Any]] = None,
    top_n: int = TOP_N,
) -> pd.DataFrame:
    """Generate the final submission CSV.

    Returns DataFrame with columns: candidate_id, rank, score, reasoning
    (column order per PDF Section 15 submission spec)
    """
    # Take top N in their current order (which is the MMR re-ranked order)
    top_df = df.head(top_n).copy().reset_index(drop=True)

    # To satisfy the non-increasing score constraint without undoing the MMR ranking,
    # we map the sorted scores in descending order to the MMR-ranked candidates.
    original_scores_desc = sorted(top_df["final_score"].values, reverse=True)
    top_df["final_score"] = original_scores_desc

    # Pre-round scores to 4 decimals
    top_df["rounded_score"] = top_df["final_score"].round(4)

    # Enforce strict monotonically decreasing scores via micro-adjustments
    # This prevents identical scores (which hurt NDCG if within-tie ordering is random)
    scores = top_df["rounded_score"].values.copy()
    for i in range(1, len(scores)):
        if scores[i] >= scores[i - 1]:
            # Decrease by tiny amount to break tie, preserving 4 decimal precision
            scores[i] = round(scores[i - 1] - 0.0001, 4)
            # Floor at 0
            if scores[i] < 0:
                scores[i] = 0.0
    top_df["rounded_score"] = scores

    # Build candidate lookup for fast reasoning generation
    parsed_lookup = {}
    if candidates_parsed is not None:
        for c in candidates_parsed:
            parsed_lookup[c.get("candidate_id", "")] = c

    # Generate reasoning
    reasoner = ReasoningGenerator()

    rows = []
    for rank_idx, (_, row) in enumerate(top_df.iterrows(), start=1):
        candidate_id = row.get("candidate_id", f"CAND_{rank_idx:07d}")
        score = row.get("rounded_score", 0.0)

        # Get parsed candidate data for reasoning
        cand_data = parsed_lookup.get(candidate_id)
        if cand_data is not None:
            reasoning = reasoner.generate(cand_data, row.to_dict(), rank_idx)
        else:
            reasoning = _fallback_reasoning(row, rank_idx)

        rows.append({
            "candidate_id": candidate_id,
            "rank": rank_idx,
            "score": score,
            "reasoning": reasoning,
        })

    # Ensure correct column order per submission spec
    return pd.DataFrame(rows)[["candidate_id", "rank", "score", "reasoning"]]


def _fallback_reasoning(row: Dict, rank: int) -> str:
    """Generate reasoning from feature scores when parsed candidate data is unavailable."""
    parts = []
    sem = row.get("semantic_score", 0)
    career = row.get("career_evidence_score", 0)
    loc = row.get("location_fit_score", 0)
    assess = row.get("assessment_avg_score_norm", 0)

    if sem > 0.5:
        parts.append(f"strong semantic match ({sem:.2f})")
    elif sem > 0.3:
        parts.append(f"moderate semantic match ({sem:.2f})")

    if career > 0.4:
        parts.append("solid career evidence of relevant production work")
    elif career > 0.2:
        parts.append("some relevant career experience")

    if assess > 0.6:
        parts.append(f"strong platform assessments ({assess*100:.0f}/100)")

    if loc > 0.8:
        parts.append("good location fit")

    if row.get("consulting_only_flag", 0) == 1:
        parts.append("career predominantly at IT consulting firms")

    if rank <= 10:
        prefix = "Top candidate: "
    elif rank <= 30:
        prefix = "Strong fit: "
    else:
        prefix = "Candidate: "

    return prefix + "; ".join(parts) + "." if parts else f"{prefix}ranked by composite ML scoring model."


def main():
    parser = argparse.ArgumentParser(
        description="TIMED ENTRY POINT — Rank candidates and produce submission.csv"
    )
    parser.add_argument(
        "--candidates",
        type=str,
        default=str(DATA_DIR / "candidates.jsonl"),
        help="Path to candidates file (not used — features are precomputed)",
    )
    parser.add_argument(
        "--out",
        type=str,
        default="submission.csv",
        help="Output CSV path",
    )
    parser.add_argument(
        "--artifacts-dir",
        type=str,
        default=str(ARTIFACTS_DIR),
        help="Directory with precomputed artifacts",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=TOP_N,
        help="Number of candidates to output",
    )
    args = parser.parse_args()

    start_time = time.time()
    print(f"\n{'═'*60}")
    print(f"  Redrob AI Candidate Ranker — Timed Ranking")
    print(f"  Constraint: <5 min, CPU only, no network")
    print(f"{'═'*60}")

    # ── Step 1: Load artifacts ────────────────────────────────────────────
    print("\n═══ Step 1: Load Precomputed Artifacts ═══")
    t1 = time.time()
    artifacts = load_artifacts(Path(args.artifacts_dir))
    df = artifacts["features_df"]
    print(f"  Loaded in {time.time() - t1:.2f}s")

    # ── Step 2: Score candidates ──────────────────────────────────────────
    print("\n═══ Step 2: Score Candidates ═══")
    t2 = time.time()

    if artifacts["use_model"]:
        # LightGBM model inference
        model = artifacts["model"]

        # Prepare feature matrix
        for col in FEATURE_COLUMNS:
            if col not in df.columns:
                df[col] = 0.0

        X = df[FEATURE_COLUMNS].values.astype(np.float32)
        model_scores = model.predict(X)
        df["model_score"] = model_scores

        # Normalise model scores to 0-1
        score_min = model_scores.min()
        score_range = model_scores.max() - score_min
        if score_range > 0:
            df["final_score"] = (model_scores - score_min) / score_range
        else:
            df["final_score"] = 0.5

        print(f"  LightGBM inference on {len(df)} candidates: {time.time() - t2:.2f}s")
    else:
        # Fall back to rule-based scoring
        if "rule_based_score" in df.columns:
            df["final_score"] = df["rule_based_score"]
        else:
            df["final_score"] = df.apply(
                lambda row: FeatureVectorAssembler.compute_rule_based_score(
                    row.to_dict()
                ),
                axis=1,
            )
        print(f"  Rule-based scoring on {len(df)} candidates: {time.time() - t2:.2f}s")

    # ── Step 3: Apply hard filters ────────────────────────────────────────
    print("\n═══ Step 3: Apply Hard Filters ═══")
    df = apply_hard_filters(df)

    # ── Step 4: Sort and apply NDCG@10 quality gates ──────────────────────
    print("\n═══ Step 4: NDCG@10 Quality Gates ═══")
    df = df.sort_values(by=["final_score", "candidate_id"], ascending=[False, True]).reset_index(drop=True)
    df = apply_ndcg10_quality_gates(df, top_n=10)
    print(f"  Top 10 quality-gated")

    # ── Step 4.5: MMR Diversity Re-Ranking ───────────────────────────────
    print("\n═══ Step 4.5: MMR Diversity Re-Ranking ═══")
    t_mmr = time.time()
    df = apply_mmr_diversity(
        df,
        score_col="final_score",
        lambda_param=0.7,   # 70% relevance, 30% diversity
        top_k=args.top_n,
        verbose=True,
    )
    print(f"  MMR re-ranking complete: {time.time() - t_mmr:.2f}s")

    # ── Step 5: Generate submission ───────────────────────────────────────
    print("\n═══ Step 5: Generate Submission ═══")
    target_top_n = min(args.top_n, len(df))
    submission = generate_submission(
        df,
        candidates_parsed=artifacts.get("candidates_parsed"),
        top_n=target_top_n,
    )

    # Validation per PDF Section 15
    assert len(submission) == target_top_n, f"Expected {target_top_n} rows, got {len(submission)}"
    assert len(set(submission["candidate_id"])) == target_top_n, "Duplicate candidate IDs!"
    assert list(submission["rank"]) == list(range(1, target_top_n + 1)), "Ranks not continuous 1-N!"
    assert submission["reasoning"].str.len().min() > 0, "Empty reasoning found!"
    # Scores must be monotonically non-increasing (rank 1 = highest)
    scores_list = submission["score"].tolist()
    assert all(scores_list[i] >= scores_list[i+1] for i in range(len(scores_list)-1)), \
        "Scores not monotonically decreasing! Rank 1 must have highest score."

    # ── Step 6: Write output ──────────────────────────────────────────────
    print(f"\n═══ Step 6: Write Submission ═══")
    
    # Save parsed profiles of the top candidates for Streamlit dashboard to avoid loading 396MB in app.py
    top_ids = set(submission["candidate_id"].tolist())
    if artifacts.get("candidates_parsed"):
        ranked_parsed = [c for c in artifacts["candidates_parsed"] if c.get("candidate_id") in top_ids]
        ranked_parsed_path = ARTIFACTS_DIR / "ranked_candidates_parsed.pkl"
        with open(ranked_parsed_path, "wb") as f:
            pickle.dump(ranked_parsed, f)
        print(f"  Saved ranked candidate profiles for dashboard: {len(ranked_parsed)} profiles")
        
    output_path = Path(args.out)
    submission.to_csv(output_path, index=False)
    print(f"  Saved: {output_path} ({len(submission)} rows)")

    # ── Summary ───────────────────────────────────────────────────────────
    elapsed = time.time() - start_time
    print(f"\n{'═'*60}")
    print(f"  RANKING COMPLETE")
    print(f"  Time: {elapsed:.1f}s ({elapsed/60:.1f} min)")
    print(f"  Output: {output_path}")
    print(f"  Candidates ranked: {len(df)}")
    print(f"  Top 100 written: {len(submission)}")
    print(f"{'═'*60}")

    # Time budget check
    if elapsed > 300:
        print(f"\n  ⚠ WARNING: Exceeded 5-minute limit ({elapsed:.0f}s)!")
    else:
        print(f"\n  ✓ Within 5-minute budget ({elapsed:.0f}s / 300s)")

    # Print top 10 preview
    print(f"\n  Top 10 Preview:")
    print(f"  {'Rank':>4}  {'Candidate ID':<16}  {'Score':>8}  Reasoning")
    print(f"  {'─'*4}  {'─'*16}  {'─'*8}  {'─'*50}")
    for _, row in submission.head(10).iterrows():
        reasoning_preview = row["reasoning"][:60] + "..." if len(row["reasoning"]) > 60 else row["reasoning"]
        print(f"  {row['rank']:>4}  {row['candidate_id']:<16}  {row['score']:>8.4f}  {reasoning_preview}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    main()
