"""
Layer 3 — LightGBM Ranker Training
====================================
Trains a LightGBM LambdaRank model using weak labels generated from
the rule-based scoring engine.

Runs offline (once, ~5 min). Produces artifacts/model.txt.

Usage:
    python train_ranker.py
    python train_ranker.py --n-train 2000 --n-estimators 300
"""

import argparse
import os
import sys
import time
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import GroupKFold

from scoring.feature_vector import FEATURE_COLUMNS, FeatureVectorAssembler


# ── configuration ─────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"


def main():
    parser = argparse.ArgumentParser(
        description="Layer 3 — Train LightGBM LambdaRank on weak labels"
    )
    parser.add_argument(
        "--artifacts-dir",
        type=str,
        default=str(ARTIFACTS_DIR),
        help="Directory with precomputed artifacts from build_features.py",
    )
    parser.add_argument(
        "--n-train",
        type=int,
        default=5000,
        help="Number of candidates to use for training (sampled from full set)",
    )
    parser.add_argument(
        "--n-estimators",
        type=int,
        default=200,
        help="Number of boosting rounds",
    )
    parser.add_argument(
        "--learning-rate",
        type=float,
        default=0.05,
        help="Learning rate",
    )
    parser.add_argument(
        "--num-leaves",
        type=int,
        default=31,
        help="Number of leaves per tree",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility",
    )
    args = parser.parse_args()

    artifacts = Path(args.artifacts_dir)
    start_time = time.time()

    # ── Step 1: Load precomputed features ─────────────────────────────────
    print("\n═══ Step 1: Load Precomputed Features ═══")

    features_path = artifacts / "candidate_features.parquet"
    if not features_path.exists():
        print(f"  [ERROR] {features_path} not found!")
        print("  Run build_features.py first.")
        sys.exit(1)

    df = pd.read_parquet(features_path)
    print(f"  Loaded {len(df)} candidates with {len(df.columns)} columns")

    # ── Step 2: Generate weak labels ──────────────────────────────────────
    print("\n═══ Step 2: Generate Weak Labels ═══")

    # Use rule-based score if available, otherwise compute
    if "rule_based_score" not in df.columns:
        print("  Computing rule-based scores...")
        df["rule_based_score"] = df.apply(
            lambda row: FeatureVectorAssembler.compute_rule_based_score(
                row.to_dict()
            ),
            axis=1,
        )

    # Convert to relevance labels (0-3)
    df["relevance_label"] = df["rule_based_score"].apply(
        FeatureVectorAssembler.score_to_relevance_label
    )

    label_dist = df["relevance_label"].value_counts().sort_index()
    print(f"  Label distribution (full dataset):")
    for label, count in label_dist.items():
        print(f"    Label {label}: {count} ({count/len(df)*100:.1f}%)")

    # ── Step 3: Sample training set ───────────────────────────────────────
    print(f"\n═══ Step 3: Sample Training Set (n={args.n_train}) ═══")

    np.random.seed(args.seed)
    n_train = min(args.n_train, len(df))

    # Stratified sampling to ensure all labels are represented
    sampled_indices = []
    for label in sorted(df["relevance_label"].unique()):
        label_indices = df[df["relevance_label"] == label].index.tolist()
        # Sample proportionally but ensure minimum representation
        n_sample = max(
            10,
            int(n_train * len(label_indices) / len(df)),
        )
        n_sample = min(n_sample, len(label_indices))
        sampled = np.random.choice(label_indices, size=n_sample, replace=False)
        sampled_indices.extend(sampled)

    # Fill remaining with random samples
    remaining = n_train - len(sampled_indices)
    if remaining > 0:
        available = list(set(range(len(df))) - set(sampled_indices))
        extra = np.random.choice(available, size=min(remaining, len(available)), replace=False)
        sampled_indices.extend(extra)

    train_df = df.iloc[sampled_indices].reset_index(drop=True)
    print(f"  Training set: {len(train_df)} candidates")

    label_dist_train = train_df["relevance_label"].value_counts().sort_index()
    print(f"  Training label distribution:")
    for label, count in label_dist_train.items():
        print(f"    Label {label}: {count} ({count/len(train_df)*100:.1f}%)")

    # ── Step 4: Prepare LightGBM data ─────────────────────────────────────
    print("\n═══ Step 4: Prepare LightGBM Data ═══")

    # Ensure all feature columns exist
    for col in FEATURE_COLUMNS:
        if col not in train_df.columns:
            train_df[col] = 0.0

    # Split into train (80%) and eval (20%) for early stopping
    n_total = len(train_df)
    n_eval = max(50, int(n_total * 0.2))
    n_train_actual = n_total - n_eval

    # Shuffle before splitting
    train_df = train_df.sample(frac=1, random_state=args.seed).reset_index(drop=True)

    train_split = train_df.iloc[:n_train_actual]
    eval_split = train_df.iloc[n_train_actual:]

    X_train = train_split[FEATURE_COLUMNS].values.astype(np.float32)
    y_train = train_split["relevance_label"].values.astype(np.int32)
    X_eval = eval_split[FEATURE_COLUMNS].values.astype(np.float32)
    y_eval = eval_split["relevance_label"].values.astype(np.int32)

    # For LambdaRank, we need group sizes
    # Split into multiple groups for better training signal
    n_groups = max(1, n_train_actual // 50)
    group_size = n_train_actual // n_groups
    group_sizes = [group_size] * (n_groups - 1)
    group_sizes.append(n_train_actual - sum(group_sizes))  # remaining

    n_eval_groups = max(1, n_eval // 50)
    eval_group_size = n_eval // n_eval_groups
    eval_group_sizes = [eval_group_size] * (n_eval_groups - 1)
    eval_group_sizes.append(n_eval - sum(eval_group_sizes))

    print(f"  Train: {X_train.shape[0]} candidates, {len(group_sizes)} groups")
    print(f"  Eval:  {X_eval.shape[0]} candidates, {len(eval_group_sizes)} groups")
    print(f"  Features: {X_train.shape[1]}")

    # ── Step 5: Train LightGBM ────────────────────────────────────────────
    print(f"\n═══ Step 5: Train LightGBM ({args.n_estimators} rounds, early stopping) ═══")

    model = lgb.LGBMRanker(
        objective="lambdarank",
        n_estimators=args.n_estimators,
        learning_rate=args.learning_rate,
        num_leaves=args.num_leaves,
        min_child_samples=5,
        min_child_weight=0.001,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=1.0,
        random_state=args.seed,
        n_jobs=-1,
        verbose=-1,
        importance_type="gain",
    )

    # Train with early stopping on eval set using ndcg@10
    model.fit(
        X_train,
        y_train,
        group=group_sizes,
        eval_set=[(X_eval, y_eval)],
        eval_group=[eval_group_sizes],
        eval_metric="ndcg",
        eval_at=[10, 50],
        callbacks=[
            lgb.early_stopping(stopping_rounds=30, verbose=True),
            lgb.log_evaluation(period=20),
        ],
    )

    print(f"  Training complete! Best iteration: {model.best_iteration_}")

    # ── Step 6: Feature importance ────────────────────────────────────────
    print("\n═══ Step 6: Feature Importance ═══")

    importance = model.feature_importances_
    feat_importance = sorted(
        zip(FEATURE_COLUMNS, importance),
        key=lambda x: x[1],
        reverse=True,
    )

    print(f"  {'Feature':<40} {'Importance':>10}")
    print(f"  {'─'*40} {'─'*10}")
    for feat, imp in feat_importance:
        bar = "█" * int(imp / max(importance) * 20)
        print(f"  {feat:<40} {imp:>10.1f}  {bar}")

    # ── Step 7: Save model ────────────────────────────────────────────────
    print("\n═══ Step 7: Save Model ═══")

    model_path = artifacts / "model.txt"
    model.booster_.save_model(str(model_path))
    print(f"  Saved: {model_path}")

    # Also save the sklearn wrapper for convenience
    model_pkl_path = artifacts / "model.pkl"
    with open(model_pkl_path, "wb") as f:
        pickle.dump(model, f)
    print(f"  Saved: {model_pkl_path}")

    # ── Step 8: Quick validation ──────────────────────────────────────────
    print("\n═══ Step 8: Quick Validation ═══")

    # Score the training set
    train_scores = model.predict(X_train)
    train_ranking = np.argsort(-train_scores)

    # Check if top-ranked candidates have higher labels
    top_10_labels = y_train[train_ranking[:10]]
    bottom_10_labels = y_train[train_ranking[-10:]]

    print(f"  Top 10 predicted labels:    {top_10_labels.tolist()}")
    print(f"  Bottom 10 predicted labels: {bottom_10_labels.tolist()}")
    print(f"  Top 10 mean label: {top_10_labels.mean():.2f}")
    print(f"  Bottom 10 mean label: {bottom_10_labels.mean():.2f}")

    if top_10_labels.mean() > bottom_10_labels.mean():
        print("  ✓ Model correctly ranks higher-label candidates above lower-label ones")
    else:
        print("  ✗ WARNING: Model ranking may be inverted — check feature engineering")

    # ── Done ──────────────────────────────────────────────────────────────
    elapsed = time.time() - start_time
    print(f"\n{'═'*60}")
    print(f"  Training complete in {elapsed:.1f} seconds")
    print(f"  Model saved to: {model_path}")
    print(f"{'═'*60}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    main()
