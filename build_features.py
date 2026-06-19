"""
Layer 1 — Offline Feature Engineering Pipeline (Memory-Optimized)
================================================================
Runs once before the timed ranking step. Has access to the network
(for downloading the embedding model), has no time limit.

Streams candidates line-by-line in chunks to maintain a minimal RAM footprint
(<500 MB), allowing it to run on machines with limited free memory.

Produces precomputed artifacts that rank.py loads in milliseconds:
  - artifacts/candidate_embeddings.npy    (100K × 384)
  - artifacts/career_embeddings.npy       (100K × 384)
  - artifacts/jd_embedding.npy            (384,)
  - artifacts/candidate_features.parquet  (100K rows × 25-30 columns)
  - artifacts/candidate_tokens.pkl        (tokenised text for BM25)
  - artifacts/jd_tokens.pkl               (tokenised JD text)
  - artifacts/candidate_ids.pkl           (ordered list of candidate IDs)
  - artifacts/candidates_parsed.pkl       (parsed candidate data for reasoning)
"""

try:
    import torch
except ImportError:
    pass

import argparse
import json
import os
import re
import sys
import time
import pickle
import gc
from pathlib import Path
from typing import Dict, Any, List, Tuple

import numpy as np
import pandas as pd

try:
    from docx import Document as DocxDocument
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


# ── configuration ─────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"

EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM = 384
BATCH_SIZE = 256  # sentences per batch for encoding
CHUNK_SIZE = 5000  # Number of candidates to process per chunk for memory efficiency

DEFAULT_JD_TEXT = """
Senior AI Engineer — Founding Team, Series A

We are looking for a Senior AI Engineer to join our founding team. You will be
responsible for building and scaling our core AI infrastructure including:

- Information retrieval and ranking systems (semantic search, dense retrieval, reranking)
- RAG (Retrieval-Augmented Generation) pipelines with LLMs
- Building and deploying ML models in production at scale
- Evaluation frameworks (NDCG, MRR, A/B testing, offline evaluation)
- Vector databases (FAISS, Pinecone, Weaviate, Qdrant, Milvus)
- NLP/NLU systems, embeddings, transformer models
- Fine-tuning LLMs (LoRA, QLoRA, RLHF)

Requirements:
- 4-10 years of experience in ML/AI engineering
- Strong production ML deployment experience
- Experience with information retrieval, search, or recommendation systems
- Hands-on experience with LLMs and RAG architectures
- Product company experience preferred (not consulting-only)
- Location: Pune/Noida preferred, other Indian metros acceptable
- Notice period: ideally under 60 days
"""


# ── text extraction ───────────────────────────────────────────────────────────

def read_jd_from_docx(path: Path) -> str:
    """Read job description from .docx file."""
    if not HAS_DOCX:
        print("  [WARN] python-docx not installed, using default JD text")
        return DEFAULT_JD_TEXT
    if not path.exists():
        print(f"  [WARN] {path} not found, using default JD text")
        return DEFAULT_JD_TEXT

    doc = DocxDocument(str(path))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def extract_text_blob(candidate: Dict[str, Any]) -> str:
    """Build full profile text blob for embedding.

    Combines: headline + summary + all career descriptions + skill names
    """
    parts = []
    profile = candidate.get("profile", {})

    headline = profile.get("headline", "")
    if headline:
        parts.append(str(headline))

    summary = profile.get("summary", "")
    if summary:
        parts.append(str(summary))

    for job in candidate.get("career_history", []):
        desc = job.get("description", "")
        if desc:
            parts.append(str(desc))
        title = job.get("title", "")
        company = job.get("company", "")
        if title and company:
            parts.append(f"{title} at {company}")

    skills = candidate.get("skills", [])
    skill_names = [str(s.get("name", "")) for s in skills if s.get("name")]
    if skill_names:
        parts.append("Skills: " + ", ".join(skill_names))

    return " ".join(parts)


def extract_career_blob(candidate: Dict[str, Any]) -> str:
    """Build career-only text blob for embedding."""
    parts = []
    for job in candidate.get("career_history", []):
        desc = job.get("description", "")
        if desc:
            parts.append(str(desc))
    return " ".join(parts)


def tokenise(text: str) -> List[str]:
    """Simple whitespace + punctuation tokeniser for BM25."""
    text = text.lower()
    tokens = re.findall(r"\b\w+\b", text)
    stopwords = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "shall",
        "should", "may", "might", "can", "could", "and", "but", "or", "nor",
        "not", "so", "for", "yet", "both", "either", "neither", "each",
        "every", "all", "any", "few", "more", "most", "other", "some",
        "such", "no", "only", "own", "same", "than", "too", "very",
        "just", "because", "as", "until", "while", "of", "at", "by",
        "about", "against", "between", "through", "during", "before",
        "after", "above", "below", "to", "from", "up", "down", "in",
        "out", "on", "off", "over", "under", "again", "further", "then",
        "once", "here", "there", "when", "where", "why", "how", "with",
        "this", "that", "these", "those", "i", "me", "my", "myself",
        "we", "our", "ours", "ourselves", "you", "your", "yours",
        "he", "him", "his", "she", "her", "hers", "it", "its",
        "they", "them", "their", "theirs",
    }
    return [t for t in tokens if len(t) > 1 and t not in stopwords]


def stream_candidates(path: str):
    """Generator to yield candidates one-by-one from a .jsonl or .json file without loading all into RAM."""
    path = Path(path)
    if path.suffix == ".jsonl":
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                yield json.loads(line)
    elif path.suffix == ".json":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            for cand in data:
                yield cand
        else:
            yield data
    else:
        raise ValueError(f"Unsupported file format: {path.suffix}")


def main():
    parser = argparse.ArgumentParser(
        description="Layer 1 — Memory-Optimized Feature Engineering Pipeline"
    )
    parser.add_argument(
        "--candidates",
        type=str,
        default=str(DATA_DIR / "candidates.jsonl"),
        help="Path to candidates file (.jsonl or .json)",
    )
    parser.add_argument(
        "--jd",
        type=str,
        default=str(DATA_DIR / "job_description.docx"),
        help="Path to job description .docx file",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=str(ARTIFACTS_DIR),
        help="Directory to save artifacts",
    )
    parser.add_argument(
        "--skip-embeddings",
        action="store_true",
        help="Skip embedding generation (use existing .npy files)",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    start_time = time.time()

    # ── Step 1: Load JD ───────────────────────────────────────────────────
    print("\n═══ Step 1: Load Job Description ═══")
    jd_text = read_jd_from_docx(Path(args.jd))
    print(f"  JD length: {len(jd_text)} chars")

    jd_tokens = tokenise(jd_text)
    print(f"  JD tokens: {len(jd_tokens)}")

    with open(output_dir / "jd_tokens.pkl", "wb") as f:
        pickle.dump(jd_tokens, f)
    print("  Saved: jd_tokens.pkl")

    # ── Step 2: Get total count and precompute IDs/Tokens/Parsed ──────────
    print("\n═══ Step 2: Stream Candidates & Parse Basic Data ═══")
    
    candidate_ids = []
    all_tokens = []
    parsed_candidates = []
    
    # Check if files already exist and can be skipped to save time
    cache_exist = (
        (output_dir / "candidate_ids.pkl").exists() and 
        (output_dir / "candidate_tokens.pkl").exists() and 
        (output_dir / "candidates_parsed.pkl").exists()
    )
    
    if cache_exist:
        print("  Existing parser caches found. Loading metadata...")
        with open(output_dir / "candidate_ids.pkl", "rb") as f:
            candidate_ids = pickle.load(f)
        total_candidates = len(candidate_ids)
        print(f"  Loaded {total_candidates} candidate IDs from cache.")
    else:
        print("  No caches found. Extracting candidate metadata...")
        t_start = time.time()
        for idx, cand in enumerate(stream_candidates(args.candidates)):
            candidate_ids.append(cand.get("candidate_id", f"CAND_{idx:07d}"))
            
            full_text = extract_text_blob(cand)
            all_tokens.append(tokenise(full_text))
            
            parsed = {
                "candidate_id": cand.get("candidate_id", ""),
                "profile": cand.get("profile", {}),
                "career_history": cand.get("career_history", []),
                "skills": cand.get("skills", []),
                "redrob_signals": cand.get("redrob_signals", {}),
                "education": cand.get("education", []),
            }
            parsed_candidates.append(parsed)
            
            if (idx + 1) % 10000 == 0:
                print(f"    ... processed {idx + 1} candidates")
                
        total_candidates = len(candidate_ids)
        print(f"  Processed {total_candidates} candidates in {time.time() - t_start:.2f}s")
        
        # Save parsed files
        with open(output_dir / "candidate_ids.pkl", "wb") as f:
            pickle.dump(candidate_ids, f)
        with open(output_dir / "candidate_tokens.pkl", "wb") as f:
            pickle.dump(all_tokens, f)
        with open(output_dir / "candidates_parsed.pkl", "wb") as f:
            pickle.dump(parsed_candidates, f)
        print("  Saved: candidate_ids.pkl, candidate_tokens.pkl, candidates_parsed.pkl")
        
        # Free memory of parsed candidates list since we can reload or stream
        del parsed_candidates
        gc.collect()

    # ── Step 3: Load SentenceTransformer model once ───────────────────────
    from sentence_transformers import SentenceTransformer
    
    # ── Step 4: Build Embeddings in Chunks ──────────────────────────────────
    if not args.skip_embeddings:
        print("\n═══ Step 4: Build Embeddings (Chunked) ═══")
        
        # JD embedding
        print("  Encoding JD...")
        model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        jd_embedding = model.encode([jd_text], show_progress_bar=False, normalize_embeddings=True)[0]
        np.save(output_dir / "jd_embedding.npy", jd_embedding)
        print(f"  Saved: jd_embedding.npy (shape: {jd_embedding.shape})")
        
        # Pre-allocate output arrays
        full_embeddings = np.zeros((total_candidates, EMBEDDING_DIM), dtype=np.float32)
        career_embeddings = np.zeros((total_candidates, EMBEDDING_DIM), dtype=np.float32)
        
        full_texts_chunk = []
        career_texts_chunk = []
        chunk_indices = []
        
        t_start = time.time()
        for idx, cand in enumerate(stream_candidates(args.candidates)):
            full_texts_chunk.append(extract_text_blob(cand))
            c_text = extract_career_blob(cand)
            career_texts_chunk.append(c_text if c_text.strip() else "no career description available")
            chunk_indices.append(idx)
            
            if len(chunk_indices) == CHUNK_SIZE:
                # Encode chunk
                full_emb = model.encode(full_texts_chunk, batch_size=BATCH_SIZE, show_progress_bar=False, normalize_embeddings=True)
                career_emb = model.encode(career_texts_chunk, batch_size=BATCH_SIZE, show_progress_bar=False, normalize_embeddings=True)
                
                # Copy to pre-allocated arrays
                full_embeddings[chunk_indices[0]:chunk_indices[-1]+1] = full_emb
                career_embeddings[chunk_indices[0]:chunk_indices[-1]+1] = career_emb
                
                # Print progress
                elapsed = time.time() - t_start
                rate = (idx + 1) / elapsed
                est_rem = (total_candidates - (idx + 1)) / rate
                print(f"    Encoded chunk {idx//CHUNK_SIZE + 1} ({idx+1}/{total_candidates}) | Rate: {rate:.1f} cand/s | Rem: {est_rem/60:.1f}m")
                
                # Clear lists and run GC
                full_texts_chunk.clear()
                career_texts_chunk.clear()
                chunk_indices.clear()
                gc.collect()
                
        # Process remaining
        if chunk_indices:
            full_emb = model.encode(full_texts_chunk, batch_size=BATCH_SIZE, show_progress_bar=False, normalize_embeddings=True)
            career_emb = model.encode(career_texts_chunk, batch_size=BATCH_SIZE, show_progress_bar=False, normalize_embeddings=True)
            full_embeddings[chunk_indices[0]:chunk_indices[-1]+1] = full_emb
            career_embeddings[chunk_indices[0]:chunk_indices[-1]+1] = career_emb
            full_texts_chunk.clear()
            career_texts_chunk.clear()
            chunk_indices.clear()
            gc.collect()
            
        # Save final arrays
        np.save(output_dir / "candidate_embeddings.npy", full_embeddings)
        np.save(output_dir / "career_embeddings.npy", career_embeddings)
        print(f"  Saved candidate_embeddings.npy and career_embeddings.npy")
        
        # Free embedding model and GPU/CPU tensors completely
        del model
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    else:
        print("\n═══ Step 4: Skipping Embeddings (--skip-embeddings) ═══")
        jd_embedding = np.load(output_dir / "jd_embedding.npy")
        full_embeddings = np.load(output_dir / "candidate_embeddings.npy")
        career_embeddings = np.load(output_dir / "career_embeddings.npy")

    # ── Step 5: Build Feature Table in Chunks ───────────────────────────────
    print("\n═══ Step 5: Build Feature Table (Chunked) ═══")
    
    from scoring.semantic import SemanticScorer
    from scoring.career_evidence import CareerEvidenceScorer
    from scoring.trust import TrustScorer
    from scoring.logistics import LogisticsScorer
    from scoring.behavioral import BehavioralScorer
    from scoring.feature_vector import FeatureVectorAssembler

    # Load tokens if not in memory
    if len(all_tokens) == 0:
        print("  Loading token caches...")
        with open(output_dir / "candidate_tokens.pkl", "rb") as f:
            all_tokens = pickle.load(f)

    # Initialise scorers
    semantic_scorer = SemanticScorer(jd_embedding, jd_tokens)
    career_scorer = CareerEvidenceScorer()
    trust_scorer = TrustScorer()
    logistics_scorer = LogisticsScorer()
    behavioral_scorer = BehavioralScorer()
    assembler = FeatureVectorAssembler(
        semantic_scorer, career_scorer, trust_scorer, logistics_scorer, behavioral_scorer
    )

    all_features = []
    batch_candidates = []
    batch_tokens = []
    
    t_start = time.time()
    for idx, cand in enumerate(stream_candidates(args.candidates)):
        batch_candidates.append(cand)
        batch_tokens.append(all_tokens[idx])
        
        if len(batch_candidates) == CHUNK_SIZE:
            batch_start = idx - CHUNK_SIZE + 1
            batch_end = idx + 1
            
            batch_full_emb = full_embeddings[batch_start:batch_end]
            batch_career_emb = career_embeddings[batch_start:batch_end]
            
            batch_df = assembler.assemble_batch(
                batch_candidates, batch_full_emb, batch_career_emb, batch_tokens
            )
            all_features.append(batch_df)
            
            print(f"    Features computed for candidates {batch_start+1}-{batch_end} in {time.time() - t_start:.1f}s")
            
            # Clear lists to free memory
            batch_candidates.clear()
            batch_tokens.clear()
            gc.collect()
            
    # Process remaining
    if batch_candidates:
        batch_start = idx - len(batch_candidates) + 1
        batch_end = idx + 1
        
        batch_full_emb = full_embeddings[batch_start:batch_end]
        batch_career_emb = career_embeddings[batch_start:batch_end]
        
        batch_df = assembler.assemble_batch(
            batch_candidates, batch_full_emb, batch_career_emb, batch_tokens
        )
        all_features.append(batch_df)
        batch_candidates.clear()
        batch_tokens.clear()
        gc.collect()

    # Combine all feature batches
    features_df = pd.concat(all_features, ignore_index=True)
    
    # Compute rule-based composite scores
    print("  Computing rule-based composite scores...")
    features_df["rule_based_score"] = features_df.apply(
        lambda row: assembler.compute_rule_based_score(row.to_dict()), axis=1
    )

    # Save final features dataframe
    save_cols = [c for c in features_df.columns if c != "honeypot_reasons"]
    features_df[save_cols].to_parquet(
        output_dir / "candidate_features.parquet", index=False
    )
    print(f"  Saved candidate_features.parquet ({len(features_df)} rows, {len(save_cols)} cols)")

    # ── Summary Statistics ────────────────────────────────────────────────
    elapsed = time.time() - start_time
    print(f"\n{'═'*60}")
    print(f"  Feature engineering complete in {elapsed/60:.1f} minutes")
    print(f"  Artifacts saved to: {output_dir}")
    print(f"{'═'*60}")
    
    print(f"\n  Feature Summary Statistics:")
    print(f"    Candidates: {len(features_df)}")
    print(f"    Features: {len(save_cols)}")
    print(f"    Honeypots detected: {features_df['honeypot_flag'].sum()}")
    print(f"    Pure research: {features_df['pure_research_flag'].sum()}")
    print(f"    Consulting only: {features_df['consulting_only_flag'].sum()}")
    print(f"    Mean semantic score: {features_df['semantic_score'].mean():.4f}")
    print(f"    Mean career evidence: {features_df['career_evidence_score'].mean():.4f}")
    print(f"    Mean rule-based score: {features_df['rule_based_score'].mean():.4f}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    main()
