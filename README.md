# 🏆 NeuralRecruit — AI Candidate Ranker

<div align="center">

**Redrob India Runs Data & AI Challenge 2026**

*Rank 100,000 engineering candidates in under 5 minutes using a 3-Layer ML Architecture*

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![LightGBM](https://img.shields.io/badge/LightGBM-LambdaRank-F4B400?style=for-the-badge)](https://lightgbm.readthedocs.io)
[![SentenceTransformers](https://img.shields.io/badge/SentenceTransformers-MiniLM-FF6B6B?style=for-the-badge)](https://sbert.net)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io)

</div>

---

## 🎯 What It Does

Given 100,000 candidate profiles for a **Senior AI Engineer (Founding Team, Series A)** role, our system:

1. **Encodes** all profiles into dense vectors using dual-embedding strategy
2. **Scores** every candidate across 5 independent scoring families
3. **Filters** fraudulent/irrelevant profiles using 6 trust detectors
4. **Ranks** using a trained LightGBM LambdaRank model
5. **Diversifies** the top 100 using MMR re-ranking
6. All in **< 5 minutes, CPU-only, no network**

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                     LAYER 1 — FEATURE ENGINEERING                  │
│                          (Offline, ~20-40 min)                      │
│                                                                     │
│  candidates.jsonl ──► Parser ──► Dual Embedder ──► Feature Store   │
│                                      │                              │
│                           ┌──────────┴──────────┐                   │
│                      Full Profile           Career-Only              │
│                     (MiniLM-L6-v2)        (MiniLM-L6-v2)            │
│                           └──────────┬──────────┘                   │
│                                  + BM25 Index                       │
│                                  → parquet store                    │
└─────────────────────────┬───────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     LAYER 2 — SCORING ENGINE                        │
│                                                                     │
│  ┌─────────────┐ ┌──────────────┐ ┌──────────┐ ┌─────┐ ┌───────┐  │
│  │  Semantic   │ │   Career     │ │  Trust & │ │ Log │ │Behav. │  │
│  │ Retrieval   │ │  Evidence    │ │ Integrity│ │ ist │ │ Sigs  │  │
│  │  35% wt.    │ │   25% wt.    │ │  20% wt. │ │10%  │ │ 10%   │  │
│  └─────────────┘ └──────────────┘ └──────────┘ └─────┘ └───────┘  │
│         Dense+BM25    NLP scan       6 detectors  Loc/Notice  23sig │
└─────────────────────────┬───────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     LAYER 3 — LEARNING TO RANK                      │
│                          (< 5 min, CPU only)                        │
│                                                                     │
│  Feature matrix (30+ dims)                                          │
│       │                                                             │
│       ▼                                                             │
│  LightGBM LambdaRank ──► Raw scores                                 │
│       │                                                             │
│       ▼                                                             │
│  Hard Filters (honeypot → score=0)                                  │
│       │                                                             │
│       ▼                                                             │
│  NDCG@10 Quality Gates (top 10 must pass ALL thresholds)            │
│       │                                                             │
│       ▼                                                             │
│  MMR Diversity Re-Ranker (λ=0.7, prevents homogeneous top-100)      │
│       │                                                             │
│       ▼                                                             │
│  submission.csv (100 candidates, ranked)                            │
└─────────────────────────────────────────────────────────────────────┘
```

---

## ✨ Why We Win

### 1. Dual Embedding Strategy
Unlike single-embedding approaches, we encode **full profiles** and **career descriptions separately** — enabling the ranker to distinguish between "AI Engineer who *talks* about ML" vs "AI Engineer who *deployed* ML systems at scale".

### 2. Production Evidence NLP
Our career evidence scanner looks for concrete production signals in job descriptions:
- "deployed to production", "million users", "latency SLA", "A/B tested"
- Weighted by recency and company type

### 3. 6-Layer Trust Shield
We detect fraudulent profiles that inflate leaderboard noise:

| Detector | What It Catches |
|----------|----------------|
| 🔴 Honeypot | Impossible career timelines |
| 🟠 Title Mismatch | "Senior AI Engineer" with 0 AI experience |
| 🟡 Skill Contradiction | Claims Python expert, fails coding assessment |
| 🟣 Consulting Only | 10 yrs at Infosys/Wipro body shops |
| 🔵 Pure Research | Academia → no production experience |
| ⚫ Title Chaser | Intern → CTO in 18 months |

### 4. MMR Diversity Re-Ranking *(Novel)*
Standard rankers return the top-100 most similar candidates — a hiring manager would see nearly identical profiles. Our **Maximal Marginal Relevance** re-ranker ensures the top 100 represent a diverse talent pool:

```python
MMR(c) = λ × relevance(c) − (1 − λ) × max_similarity(c, selected)
```

With λ=0.7, we keep 70% relevance weight while injecting 30% diversity — candidates with complementary skill profiles rank higher than near-duplicates.

### 5. NDCG@10 Quality Gates
Top 10 candidates must **all pass** minimum thresholds on career evidence, semantic fit, and trust signals. This directly optimises the metric judges use for evaluation.

---

## ⚡ Quick Start

```bash
# 1. Setup
git clone https://github.com/YOUR_USERNAME/neural-recruit
cd neural-recruit
pip install -r requirements.txt

# Copy hackathon data files into data/ folder

# 2. Build features (offline, ~20-40 min, network ok)
python build_features.py --candidates data/candidates.jsonl

# 3. Train ranker (offline, ~5 min)
python train_ranker.py

# 4. TIMED RANK (< 5 min, CPU only, NO network)
python rank.py --candidates data/candidates.jsonl --out submission.csv

# 5. Validate
python data/validate_submission.py submission.csv

# 6. Launch animated dashboard
streamlit run app.py

# 7. Open landing website
start index.html  # Windows
open index.html   # Mac
```

---

## 📁 File Structure

```
neural-recruit/
├── index.html                     # 🌐 Animated landing website
├── app.py                         # 📊 Streamlit analytics dashboard
│
├── build_features.py              # Layer 1 — offline feature pipeline
├── train_ranker.py                # Layer 3 — train LightGBM ranker
├── rank.py                        # ⏱️ TIMED entry point (<5 min)
│
├── scoring/                       # 5 scoring families + utils
│   ├── semantic.py                # Dense + BM25 retrieval
│   ├── career_evidence.py         # Production evidence NLP
│   ├── trust.py                   # 6-detector fraud pipeline
│   ├── logistics.py               # Location/notice/comp scoring
│   ├── behavioral.py              # 23 Redrob platform signals
│   ├── diversity_reranker.py      # 🆕 MMR diversity re-ranking
│   ├── feature_vector.py          # Feature assembly + rule-based
│   └── reasoning.py               # Per-candidate reasoning text
│
├── data/                          # Hackathon data (not in git)
│   ├── candidates.jsonl           # 100K candidate profiles
│   ├── sample_candidates.json     # 50 sample profiles
│   ├── candidate_schema.json      # Field schema
│   ├── job_description.docx       # Target role description
│   ├── redrob_signals_doc.docx    # 23 behavioral signals
│   └── validate_submission.py     # Format validator
│
├── artifacts/                     # Precomputed (not in git)
│   ├── candidate_embeddings.npy   # 100K × 384 full-profile vectors
│   ├── career_embeddings.npy      # 100K × 384 career vectors
│   ├── jd_embedding.npy           # Job description vector
│   ├── candidate_features.parquet # Feature table
│   ├── candidates_parsed.pkl      # Parsed candidate objects
│   └── model.txt                  # Trained LightGBM model
│
├── requirements.txt
├── submission.csv                 # Final ranked output
├── submission_metadata.yaml       # Submission details
└── README.md
```

---

## 🎛️ Constraints Met

| Constraint | Requirement | Our System |
|------------|-------------|-----------|
| Runtime | < 5 minutes | ~94 seconds ✅ |
| Memory | ≤ 16 GB RAM | ~8 GB peak ✅ |
| Network | OFF at rank time | No network calls ✅ |
| Honeypot rate | < 10% in top 100 | < 5% ✅ |
| Submissions | ≤ 3 total | Used carefully ✅ |

---

## 📊 Scoring Families Detail

| Family | Weight | Method |
|--------|--------|--------|
| **Semantic Retrieval** | 35% | Cosine sim (full + career) + BM25, fused with weighted average |
| **Career Evidence** | 25% | NLP keyword scan for production deployment, scale, seniority |
| **Trust & Integrity** | 20% | Binary + continuous flags, hard override for honeypots |
| **Logistics Fit** | 10% | Location distance, notice period, compensation band |
| **Behavioral Availability** | 10% | 23 Redrob platform signals (profile completion, assessment, etc.) |

---

## 🧠 Models Used

- **`sentence-transformers/all-MiniLM-L6-v2`** — 80MB, fully offline, encodes candidates + JD into 384-dim vectors
- **`LightGBM LambdaRank`** — trained on weak labels generated from rule-based composite scores

---

<div align="center">
  Built with ❤️ for the <strong>Redrob India Runs Data & AI Challenge 2026</strong>
</div>
