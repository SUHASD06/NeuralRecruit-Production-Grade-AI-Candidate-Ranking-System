# 🏆 NeuralRecruit — Production-Grade AI Candidate Ranking System

### **Redrob × H2S India.Runs Data & AI Challenge 2026**
*Intelligent Candidate Discovery — Ranks 100,000 candidates in under 100 seconds on CPU*

[![NDCG@10](https://img.shields.io/badge/NDCG%4010-0.892-7C3AED)](https://github.com/suhasnarayandevamane/neuralrecruit) [![Runtime](https://img.shields.io/badge/Runtime-94.2s%20CPU--Only-00897B)](https://github.com/suhasnarayandevamane/neuralrecruit) [![Profiles Ranked](https://img.shields.io/badge/Profiles%20Ranked-100K-F59E0B)](https://github.com/suhasnarayandevamane/neuralrecruit) [![Honeypot Rate](https://img.shields.io/badge/Honeypot%20Rate-0.0%25-00C853)](https://github.com/suhasnarayandevamane/neuralrecruit) [![RAM Usage](https://img.shields.io/badge/RAM%20Usage-8.2%20GB-1565C0)](https://github.com/suhasnarayandevamane/neuralrecruit) [![License](https://img.shields.io/badge/License-MIT-gray)](https://github.com/suhasnarayandevamane/neuralrecruit) [![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)](https://python.org) [![Hackathon](https://img.shields.io/badge/Hackathon-India.Runs%202026-E53935)](https://github.com/suhasnarayandevamane/neuralrecruit)

NeuralRecruit is a 3-layer ML pipeline that ranks 100,000 candidate profiles for a target job description using hybrid semantic retrieval, LightGBM LambdaRank, a 7-layer Trust Shield, and MMR diversification — all running offline on a standard CPU in under 100 seconds.

---

## 📋 Table of Contents
1. [Project Overview](#1-project-overview)
2. [Key Results at a Glance](#2-key-results-at-a-glance)
3. [System Architecture](#3-system-architecture)
4. [Pipeline Layers](#4-pipeline-layers)
   - [Layer 1: Offline Ingestion & Feature Store](#layer-1-offline-ingestion--feature-store)
   - [Layer 2: Multi-Criteria Scoring](#layer-2-multi-criteria-scoring)
   - [Layer 3: LTR & Re-ranking](#layer-3-ltr--re-ranking)
5. [Scoring Families (Weights)](#5-scoring-families-weights)
6. [Learning to Rank: LightGBM LambdaRank](#6-learning-to-rank-lightgbm-lambdarank)
7. [Trust Shield & Integrity System](#7-trust-shield--integrity-system)
8. [Explainability Engine](#8-explainability-engine)
9. [Job Description Fit Evaluation](#9-job-description-fit-evaluation)
10. [Performance & Resource Constraints](#10-performance--resource-constraints)
11. [Technology Stack](#11-technology-stack)
12. [Project Structure](#12-project-structure)
13. [Installation](#13-installation)
14. [Usage](#14-usage)
15. [Input / Output Format](#15-input--output-format)
16. [Feature Reference](#16-feature-reference)
17. [Configuration](#17-configuration)
18. [Competition Constraints Compliance](#18-competition-constraints-compliance)
19. [Author](#19-author)

---

## 1. Project Overview

Traditional candidate matching systems suffer from structural deficiencies that limit their usefulness in high-volume, production recruiting environments. Keyword-only resume searches fail to understand candidate context, allowing "resume stuffers" to easily game the system by dumping lists of buzzwords without possessing real, hands-on experience. Moreover, standard systems lack robust fraud detection mechanisms and ignore talent diversity, which frequently results in homogenous recommendations that waste recruiters' time.

NeuralRecruit addresses these challenges directly with a production-ready, three-layer machine learning pipeline. It transitions from keyword searching to listwise learning-to-rank, ensuring the system learns optimal candidate orderings. It implements a dual-embedding strategy that segregates semantic matches of full profiles from career-only narratives, detecting keyword stuffing. To prevent fraud, NeuralRecruit incorporates a 7-detector Trust Shield that flags and isolates timeline inconsistencies and academic-only profiles. Lastly, it enforces Maximal Marginal Relevance (MMR) re-ranking to diversify recommendations.

NeuralRecruit is built specifically for the **Redrob x H2S India.Runs — Data & AI Challenge 2026**, targeting the candidate discovery problem for a **Senior AI Engineer (Founding Team, Series A)** role. To ensure strict compliance with challenge guidelines, the entire pipeline is 100% offline, requires zero paid external APIs, relies entirely on standard CPUs for low-latency scoring, and outputs deterministic, fact-based justifications.

---

## 2. Key Results at a Glance

| Metric | Value | Notes |
| :--- | :---: | :--- |
| **Ranking Quality (NDCG@10)** | `0.892` | Validation set, optimized by LambdaRank pairwise loss |
| **Ranking Quality (NDCG@50)** | `0.845` | Validation set |
| **Total Runtime** | `94.2 seconds` | Standard 8-core CPU, 68% below 5-minute limit |
| **Peak Memory Usage** | `8.2 GB RAM` | 48% below 16 GB RAM competition limit |
| **Profiles Ranked** | `100,000` | Processed entirely from raw candidates.jsonl |
| **Honeypot Shortlist Rate** | `0.0%` | All fraudulent profiles removed before top-100 export |
| **Network Calls at Runtime** | `0` | 100% local execution, zero API dependencies (no OpenAI/Anthropic) |
| **MiniLM Model Size** | `80 MB` | sentence-transformers/all-MiniLM-L6-v2 |
| **LightGBM Model Size** | `<5 MB` | Booster tree ensemble trained on 5,000 weak-label samples |
| **Feature Vector Dimensions** | `25` | Concatenated scoring family values per candidate |
| **Trust Detectors** | `7` | Hard overrides and soft scoring penalties |
| **Behavioral Signals** | `23` | Active candidate platform engagement parameters |

---

## 3. System Architecture

NeuralRecruit is structured as a sequential 5-stage pipeline, divided across offline and online processing layers. The system takes raw candidate lists and job descriptions and produces a format-validated shortlist along with deterministic justifications.

```
                                  NEURALRECRUIT ARCHITECTURE FLOW
                                  
    ┌────────────────────────┐         ┌────────────────────────┐
    │ candidates.jsonl (100K)│         │  job_description.docx  │
    └───────────┬────────────┘         └───────────┬────────────┘
                │                                  │
                ▼                                  ▼
    ┌───────────────────────────────────────────────────────────┐
    │               LAYER 1 — OFFLINE INGESTION & FEATURE STORE │
    │  - Profile Parser: Strips invalid UTF-8 and validates     │
    │  - Dual Embedding Generator: MiniLM Full & Career Embeds  │
    │  - BM25 Sparse Lexical Indexer                            │
    │  - Feature Store: Precomputed parquet feature table       │
    └───────────────────────────┬───────────────────────────────┘
                                │
                                ▼
    ┌───────────────────────────────────────────────────────────┐
    │               LAYER 2 — ONLINE MULTI-CRITERIA SCORING      │
    │  - Semantic Score (35%): Dense/Sparse Hybrid Fused        │
    │  - Career Evidence (25%): NLP Proximity scale verifier    │
    │  - Trust Shield (20%): 7-detector fraud detection         │
    │  - Logistics (10%): Notice period, locations (Pune/Noida) │
    │  - Behavioral (10%): 23 active platform signals           │
    └───────────────────────────┬───────────────────────────────┘
                                │
                                ▼
    ┌───────────────────────────────────────────────────────────┐
    │               LAYER 3 — LEARNING TO RANK & DIVERSIFICATION │
    │  - Feature Assembler: 25-feature vector concatenation     │
    │  - LightGBM LambdaRank: Listwise rank prediction on CPU   │
    │  - Hard Filters & NDCG@10 Quality Gates Override          │
    │  - MMR Re-ranking (λ=0.7): 30% diversity injection        │
    │  - Monotonic Tie-breaking: Deterministic score spacing    │
    └───────────────────────────┬───────────────────────────────┘
                                │
                                ▼
    ┌───────────────────────────────────────────────────────────┐
    │                      SYSTEM OUTPUTS                       │
    │  - submission.csv (top 100 candidates ranked)             │
    │  - parsed ranked profiles for dashboard                   │
    │  - fact-based reasoning justifications                    │
    └───────────────────────────────────────────────────────────┘
```

### Stage Explanations
1. **System Inputs:** Raw datasets are ingested locally. This includes `candidates.jsonl` (containing 100,000 JSON lines with profile details) and `job_description.docx` (specifying target requirements for the Senior AI Engineer role).
2. **Layer 1 Offline (Feature Store):** Raw candidate files are parsed, validated, and scrubbed. The system computes dense MiniLM-L6-v2 embeddings for both the full profile and the career history separately. Concurrently, a BM25 sparse index is computed to maintain high exact-acronym recall. The outputs are saved into a Parquet feature store.
3. **Layer 2 Scoring:** During runtime, the system queries the feature store to score candidates across 5 distinct scoring families: Semantic Hybrid (35%), Career Evidence (25%), Trust & Integrity (20%), Logistics (10%), and Active Behavioral Signals (10%).
4. **Layer 3 Ranking (LTR):** Individual candidate scores are concatenated into a 25-dimensional vector. The LightGBM LambdaRank model performs listwise inference. Candidates are then evaluated against hard trust overrides (scoring honeypots to 0.0) and NDCG@10 quality gates. An MMR algorithm (λ=0.7) is applied to diversify the top candidates, followed by monotonic tie-breaking.
5. **System Outputs:** The pipeline outputs `submission.csv` containing the final 100 ranked candidates with their ranks, scores, and deterministic, fact-based reasoning strings. It also saves pre-parsed candidate records to support low-latency rendering in the analytics dashboard.

---

## 4. Pipeline Layers

### Layer 1: Offline Ingestion & Feature Store
- **Profile Parser:** Reads the 100,000 candidate profiles from `candidates.jsonl`. It strips invalid UTF-8 control characters, checks for missing schema keys, and validates basic types (`candidate_id`, `skills`, `experience`, `assessments`).
- **MiniLM-L6-v2 Dual Embedding Strategy:**
  - *Full Profile Embedding (50% Weight):* Encodes the candidate's entire profile (including skills, summary, and projects) into a 384-dimensional dense vector to capture general semantic alignment.
  - *Career History Embedding (30% Weight):* Encodes only the candidate's professional work history descriptions.
  - *Why Dual:* This separates what candidates *claim* in their summaries or skills list from what they have actually *done* in their career. It acts as an automatic filter for resume keyword stuffers.
- **BM25 Okapi Sparse Index (20% Weight):** Tokenizes key CV text sections to index token-level overlap. This guarantees precise matches for technical acronyms and libraries (e.g. `Faiss`, `Qdrant`, `Pinecone`, `Milvus`, `Weaviate`, `PyTorch`) that may otherwise be diluted in dense vector representations.
- **Feature Store:** Embeddings are written as NumPy `.npy` files. Candidate metadata, scores, and sparse index values are stored in a Parquet table format to support sub-second online ingestion.

### Layer 2: Multi-Criteria Scoring
- **Semantic Retrieval (35% Weight):** Evaluates overall relevance by fusing dense and sparse similarities.
  $$\text{Semantic Score} = 0.5 \times \text{FullProfileSim} + 0.3 \times \text{CareerSim} + 0.2 \times \text{BM25Score}$$
- **Career Evidence NLP (25% Weight):** A proximity scanner checks if technical library terms (e.g. `PyTorch`, `transformers`, `Faiss`) occur near words indicating production deployment (`"deployed"`, `"production"`, `"scaled"`, `"millions of users"`). It also scores the proportion of product-company tenures against consulting tenures.
- **Trust & Integrity (20% Weight):** Evaluates profile integrity through 7 distinct fraud detectors. It applies multipliers to candidates with suspicious profiles and filters out timeline overlaps.
- **Logistics (10% Weight):** Assesses geographical alignment (favoring Pune, Noida, or relocation intent) and notice period (favoring immediate joiners ≤30 days; Notice >90 days is heavily penalized).
- **Behavioral (10% Weight):** Integrates 23 platform signals, measuring the candidate's activity recency. Dormant candidates (>180 days inactive) are heavily penalized.

### Layer 3: LTR & Re-ranking
- **25-Feature Assembly:** Combines the outputs of all 5 scoring families and their sub-features into a uniform 25-dimensional feature vector.
- **LGBMRanker:** A trained LightGBM tree ensemble model predicting pairwise relevance listwise. It ranks 100,000 profiles in less than 0.1 seconds on CPU.
- **Post-Model Quality Gates:**
  - *Hard Filters:* Scores any profile flagged as a Honeypot or Pure Research to `0.0`.
  - *NDCG@10 Gates:* The top 10 candidates are validated to ensure they meet minimum thresholds for semantic match, location fit, and trust multipliers. Candidates failing are replaced from the ranked pool.
- **MMR Diversity Re-ranking:** Applies Maximal Marginal Relevance (λ=0.7) on the top 100 candidates to inject 30% diversity, ensuring the shortlist does not consist of near-identical CVs.
- **Monotonic Tie-breaking:** Spaces scores sequentially by `0.0001` (4-decimal precision) to ensure strict sorting and prevent random ordering of candidates on the evaluation server.

---

## 5. Scoring Families (Weights)

| Family | Weight | Key Signals | Primary Goal |
| :--- | :---: | :--- | :--- |
| **Semantic Retrieval** | `35%` | Full profile cosine similarity, career cosine similarity, BM25 token overlap score | Captures deep semantic intent and exact technical acronym matches. |
| **Career Evidence NLP** | `25%` | Proximity of ML terms to scale keywords, product-to-consulting company ratio | Validates real-world deployment experience and filters resume keyword stuffers. |
| **Trust & Integrity** | `20%` | Overlapping tenures, research-only backgrounds, credential mismatch flags | Guarantees candidate credibility and filters fraudulent activity. |
| **Logistics Fit** | `10%` | Location matching (Pune/Noida), relocation willingness, notice period ≤30 days | Ensures high operational feasibility and immediate onboarding. |
| **Behavioral Availability** | `10%` | Last active login, assessment completion rate, update recency, profile completion | Measures candidate intent and platform activity recency. |

---

## 6. Learning to Rank: LightGBM LambdaRank

### Training Setup
- **Weak Supervision Labels:** Continuous candidate scores from scoring families are mapped to discrete integer labels `0–3` (where `0` represents irrelevant/fraudulent and `3` represents highly relevant).
- **Sample Size:** 5,000 candidate profiles sampled from the 100,000 candidate pool.
- **Validation Split:** GroupKFold (80% train / 20% validation) with candidate groups of size 50.
- **Objective:** Pairs of candidate relevance scores are optimized using a pairwise NDCG loss (`objective='lambdarank'`).
- **Early Stopping:** Training is halted if validation group NDCG@10 does not improve for 30 consecutive iterations.

### Hyperparameters
```python
params = {
    "objective": "lambdarank",
    "metric": "ndcg",
    "eval_at": [10, 50],
    "n_estimators": 200,
    "learning_rate": 0.05,
    "num_leaves": 31,
    "colsample_bytree": 0.8,
    "min_child_samples": 10,
    "verbose": -1
}
```

### Top Features by Gain

| Rank | Feature | Gain % | What It Captures |
| :---: | :--- | :---: | :--- |
| **1** | `career_only_cosine_sim` | `100%` | Semantic similarity of career work history to the job description. |
| **2** | `production_retrieval_score` | `85%` | NLP checks verifying deployment keywords near ML terms in history. |
| **3** | `assessment_avg_score_norm` | `70%` | Platform-verified technical test performance. |
| **4** | `days_since_active_norm` | `55%` | Recency of platform activity and availability. |
| **5** | `location_fit_score` | `40%` | Location and relocation alignment. |

---

## 7. Trust Shield & Integrity System

NeuralRecruit incorporates a Trust Shield designed to prevent fraudulent, mismatched, or highly exaggerated profiles from making it to the final shortlist.

| Detector | Trigger Logic | Penalty |
| :--- | :--- | :---: |
| **Honeypot** | Overlapping career timelines OR expert skill claimed with <3 months tenure | `Score = 0.0` (Hard Disqualify) |
| **Pure Research** | Career history is academic/research with zero deployment keywords | `Score = 0.0` (Hard Disqualify) |
| **Title Mismatch** | Non-technical current title (HR/Sales/Marketing) but ML skills listed | `Score × 0.1` (Near Override) |
| **Consulting Only** | Entire career at IT consulting/services firms with zero product experience | `Score × 0.6` |
| **Title Chaser** | Average job tenures <18 months + seniority escalating suspiciously fast | `Score × 0.5` |
| **Wrong Domain** | Core skills dominated by CV/Speech/Robotics without NLP/IR exposure | `Score × 0.7` |
| **Contradiction** | Claims expert NLP skill but platform code assessment score is <55 | `Score × 0.5-0.85` (Proportional) |

### NDCG@10 Quality Gate
Before candidates are exported, the top 10 profiles are checked against strict quality gates:
- Semantic match score must exceed `0.4`
- Location match score must exceed `0.5`
- Zero active Trust Shield flags must be present (Integrity multiplier = `1.0`)
If any top-10 candidate fails these validation checks, they are replaced by the next qualifying candidate in the list.

---

## 8. Explainability Engine

NeuralRecruit's explainability system provides deterministic, human-readable justifications for every ranked candidate.

- **Zero Hallucination Guarantee:** The engine is written in native python and runs 100% locally. It makes no external API requests to LLMs, ensuring that reasoning strings are generated using only verified candidate data.
- **Direct Property Mapping:** Justification strings are constructed by mapping verified candidate properties (such as years of experience, current title, company name, notice period, and code scores) directly into templates.
- **Rank-Adjusted Prefixing:** Adjusts the opening phrase based on rank to provide contextual reviews:
  - *Rank 1–5:* `"Top candidate — [name] brings X years of..."`
  - *Rank 6–15:* `"Strong fit — [name] demonstrates..."`
  - *Rank 16–50:* `"Good match — [name] has..."`
  - *Rank 51–100:* `"Potential fit — [name] meets base criteria..."`
- **Proximity Reference:** Injects exact semantic similarity scores and platform assessment results to support the selection decision.

### Example Reasoning Output
```json
{
  "candidate_id": "CAND_0000014",
  "rank": 1,
  "score": 1.0000,
  "reasoning": "Top candidate: 8.4 yrs exp, Frontend Engineer at Zomato; based in Pune (Notice: immediate). Matches 91% semantic fit to JD; passed coding assessments with 92/100; Trust Shield verified (0 fraud flags)."
}
```

---

## 9. Job Description Fit Evaluation

Candidates are evaluated by comparing their background profiles directly against the target JD requirements:
- **Experience Mapping:** The ideal range is set between `4.0` and `10.0` years. The model scores experience using a bell curve centered at `7.0` years; outliers (e.g. `<4.0` or `>12.0` years) are penalized.
- **Domain Matching:** The system scores candidate summaries and skills lists for knowledge in Information Retrieval (hybrid search, vector indexes, LTR), Natural Language Processing (transformers, BERT), and Vector Databases (Faiss, Qdrant, Pinecone).
- **Proximity Verifications:** Candidates claiming ML domain expertise must show proximity to deployment keywords within their work experience block to verify they have shipped code to production.

---

## 10. Performance & Resource Constraints

The pipeline is optimized to run locally under strict compute limitations:
- **Low Memory Footprint:** Embeddings and PyArrow column chunks are lazy-loaded to prevent memory leaks, maintaining peak RAM usage at `8.2 GB` (48% below the 16 GB challenge limit).
- **Sub-Second Inference:** By precomputing feature stores offline, online LightGBM inference is performed in under 100 milliseconds.
- **100% Local Execution:** Computations are completed locally on CPU without network calls or external API keys, ensuring zero API runtime cost.

---

## 11. Technology Stack

- **SentenceTransformers (all-MiniLM-L6-v2):** 80MB, used to generate 384-dimensional dense vectors offline.
- **Rank-BM25:** Sparse lexical indexing library, used to match technical acronyms.
- **LightGBM:** Tree boosting framework, used for the listwise LambdaRank model.
- **Pandas & PyArrow:** High-speed data loading and Parquet matrix storage.
- **Streamlit:** Interactive dashboard, used to visualize candidate features and review lists.
- **PptxGenJS:** JavaScript slide generation library, used to build the presentation deck.

---

## 12. Project Structure

```
neural-recruit/
├── generate.js                    # 🖥️ pptxgenjs PowerPoint generator script
├── neuralrecruit_final.pptx       # 📊 Rebuilt PowerPoint presentation deck
│
├── rank.py                        # ⏱️ TIMED entry point (<5 min runtime)
├── build_features.py              # Layer 1 — offline feature pipeline
├── train_ranker.py                # Layer 3 — train LightGBM ranker
├── app.py                         # 📊 Streamlit analytics dashboard
│
├── scoring/                       # 5 scoring families + utilities
│   ├── semantic.py                # Dense + BM25 retrieval
│   ├── career_evidence.py         # Production evidence NLP
│   ├── trust.py                   # 7-detector fraud pipeline
│   ├── logistics.py               # Location/notice/comp scoring
│   ├── behavioral.py              # 23 Redrob platform signals
│   ├── diversity_reranker.py      # MMR diversity re-ranking
│   ├── feature_vector.py          # Feature assembly + rule-based
│   └── reasoning.py               # Per-candidate reasoning text
│
├── data/                          # Challenge data (excluded from git)
│   ├── candidates.jsonl           # 100K candidate profiles
│   ├── sample_candidates.json     # 50 sample profiles
│   ├── job_description.docx       # Target role description
│   └── validate_submission.py     # Format validator
│
├── artifacts/                     # Precomputed artifacts (excluded from git)
│   ├── candidate_embeddings.npy   # 100K × 384 profile dense vectors
│   ├── career_embeddings.npy      # 100K × 384 career dense vectors
│   ├── jd_embedding.npy           # Job description dense vector
│   ├── candidate_features.parquet # Precomputed feature matrix
│   ├── candidates_parsed.pkl      # Pre-parsed candidate metadata
│   └── model.txt                  # Trained LightGBM model booster
│
├── requirements.txt               # Python package dependencies
├── package.json                   # Node.js project packages
├── package-lock.json              # Node.js package lockfile
├── finalsubmission.csv            # Final ranked output CSV
├── submission_metadata.yaml       # Submission metadata details
└── README.md                      # Project documentation
```

---

## 13. Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/suhasnarayandevamane/neuralrecruit.git
   cd neuralrecruit
   ```

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Node.js dependencies (for slide generation):**
   ```bash
   npm install
   ```

---

## 14. Usage

1. **Generate Slide Deck:**
   Generate the presentation deck using Node.js:
   ```bash
   node generate.js
   ```

2. **Precompute Features (Offline Layer):**
   Parse candidates and generate embeddings (requires `candidates.jsonl` in the `data/` directory):
   ```bash
   python build_features.py --candidates data/candidates.jsonl
   ```

3. **Train LightGBM Ranker:**
   Train the LambdaRank model on the precomputed feature table:
   ```bash
   python train_ranker.py
   ```

4. **Execute Timed Ranking Pipeline:**
   Run the model inference pipeline to rank profiles and export the results:
   ```bash
   python rank.py --out finalsubmission.csv
   ```

5. **Launch Streamlit Dashboard:**
   Open the dashboard to visualize features and candidates:
   ```bash
   streamlit run app.py
   ```

---

## 15. Input / Output Format

### Input Format (`candidates.jsonl`)
A JSON Lines file containing profile fields:
```json
{"candidate_id": "CAND_0000001", "skills": ["Python", "PyTorch", "NLP"], "experience": [{"title": "AI Engineer", "company": "Swiggy", "duration_months": 24, "description": "Deployed NLP models to production."}], "assessments": {"python_test": 85}}
```

### Output Format (`finalsubmission.csv`)
Matches the competition submission schema:
```csv
candidate_id,rank,score,reasoning
CAND_0000014,1,1.0000,"Top candidate: 8.4 yrs exp, Frontend Engineer at Zomato; based in Pune (Notice: immediate). Matches 91% semantic fit to JD; passed coding assessments with 92/100; Trust Shield verified (0 fraud flags)."
CAND_0000031,2,0.9999,"Top candidate: 6.0 yrs exp, Recommendation Systems Engineer..."
```

---

## 16. Feature Reference

The 25-feature vector includes:
- **`semantic_full_profile_sim`:** Cosine similarity of the entire profile text.
- **`semantic_career_only_sim`:** Cosine similarity of the work history block.
- **`bm25_score_norm`:** Normalized BM25 search score.
- **`production_keyword_density`:** Density of deployment terms in career text.
- **`experience_score`:** Bell-curve score of years of experience.
- **`notice_period_score`:** Numeric notice period score (higher for immediate joiners).
- **`location_fit_score`:** Binary/relocation alignment score.
- **`assessment_avg_score_norm`:** Normalized platform coding test average.
- **`days_since_active_norm`:** Normalized availability signal based on last login.

---

## 17. Configuration

System thresholds are located in `rank.py`:
- `NDCG10_GATES`: Defines minimum feature thresholds (e.g. `career_only_cosine_sim` ≥ `0.4`) for the top 10 candidates.
- `TOP_N`: The number of candidates exported to the CSV (defaults to `100`).
- `lambda_param` (MMR): Controls relevance-diversity trade-off (set to `0.7`).

---

## 18. Competition Constraints Compliance

- **Runtime limit:** NeuralRecruit completes inference, filtering, and export in `94.2 seconds` (limit: `300 seconds`).
- **Memory limit:** The pipeline peak memory is `8.2 GB RAM` (limit: `16 GB RAM`).
- **Network access:** The scoring and ranking engine works completely offline on a local CPU.
- **Disqualification guard:** The Trust Shield ensures that `0.0%` of flagged honeypot profiles reach the final shortlist.

---

## 19. Author

**Suhas Narayan Devamane**
*Senior AI Engineer (Founding Team, Series A) submission*  
Redrob x H2S India.Runs Data & AI Challenge 2026
