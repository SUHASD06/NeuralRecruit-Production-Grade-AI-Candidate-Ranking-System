"""
Streamlit Dashboard — app.py  (HACKATHON EDITION)
===================================================
World-class interactive UI for judges to explore ranked candidates.

Features:
  - Glassmorphism dark UI with animated elements
  - Live Plotly radar charts + animated score bars
  - Podium view for top-3 with trophy animation
  - Score distribution with Plotly
  - Per-candidate career timeline
  - Full search + multi-filter sidebar
  - Animated counters via custom JS

Usage:
    streamlit run app.py
"""

import os
import sys
import json
import pickle
import time
from pathlib import Path

import streamlit as st
import pandas as pd
import numpy as np

try:
    import plotly.graph_objects as go
    import plotly.express as px
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False

# ── Page config ────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="NeuralRecruit — AI Candidate Ranker",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Paths ──────────────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).parent
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
SUBMISSION_PATH = PROJECT_ROOT / "submission.csv"

# ── Mega CSS ───────────────────────────────────────────────────────────────────

st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;700&display=swap');

  /* ── Global reset ── */
  html, body, [class*="css"] {
    font-family: 'Inter', sans-serif !important;
  }

  /* ── Dark page bg ── */
  .stApp {
    background: #050810 !important;
    color: #f1f5f9 !important;
  }

  /* ── Animated gradient hero ── */
  @keyframes gradShift {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
  }
  @keyframes fadeUp {
    from { opacity: 0; transform: translateY(24px); }
    to   { opacity: 1; transform: translateY(0); }
  }
  @keyframes scaleIn {
    from { opacity: 0; transform: scale(0.92); }
    to   { opacity: 1; transform: scale(1); }
  }
  @keyframes shimmer {
    0%   { background-position: -200% center; }
    100% { background-position: 200% center; }
  }
  @keyframes pulseGlow {
    0%, 100% { box-shadow: 0 0 20px rgba(124,58,237,0.3); }
    50%       { box-shadow: 0 0 40px rgba(124,58,237,0.7); }
  }
  @keyframes floatY {
    0%, 100% { transform: translateY(0px); }
    50%       { transform: translateY(-8px); }
  }
  @keyframes countUp {
    from { opacity: 0; transform: translateY(10px); }
    to   { opacity: 1; transform: translateY(0); }
  }

  /* ── Hero banner ── */
  .hero-banner {
    background: linear-gradient(-45deg, #0f0c29, #302b63, #24243e, #0f0c29, #1a1a2e, #16213e);
    background-size: 400% 400%;
    animation: gradShift 12s ease infinite;
    padding: 3rem 2rem; border-radius: 24px;
    text-align: center; margin-bottom: 2rem;
    border: 1px solid rgba(124,58,237,0.3);
    position: relative; overflow: hidden;
  }
  .hero-banner::before {
    content: '';
    position: absolute; inset: 0;
    background: radial-gradient(circle at 30% 50%, rgba(124,58,237,0.15), transparent 60%),
                radial-gradient(circle at 70% 50%, rgba(59,130,246,0.1), transparent 60%);
  }
  .hero-title {
    font-size: clamp(1.8rem, 4vw, 3.5rem) !important;
    font-weight: 900 !important;
    background: linear-gradient(135deg, #a78bfa, #60a5fa, #34d399);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin: 0 0 0.5rem 0 !important;
    animation: fadeUp 0.8s ease both;
    position: relative; z-index: 1;
  }
  .hero-sub {
    color: #94a3b8; font-size: 1rem; margin: 0;
    animation: fadeUp 0.8s 0.2s ease both;
    position: relative; z-index: 1;
  }
  .hero-badge {
    display: inline-flex; align-items: center; gap: 8px;
    background: rgba(124,58,237,0.2); border: 1px solid rgba(124,58,237,0.4);
    padding: 6px 14px; border-radius: 100px;
    font-size: 0.78rem; font-weight: 700; color: #a78bfa;
    margin-bottom: 1.5rem;
    animation: fadeUp 0.8s ease both;
    position: relative; z-index: 1;
  }
  .live-dot {
    width: 8px; height: 8px; border-radius: 50%;
    background: #10b981;
    animation: pulseGlow 1.5s infinite;
  }

  /* ── Glassmorphism metric cards ── */
  .metric-glass {
    background: rgba(255,255,255,0.04);
    backdrop-filter: blur(20px);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px; padding: 1.5rem;
    text-align: center;
    transition: all 0.3s ease;
    animation: scaleIn 0.5s ease both;
    position: relative; overflow: hidden;
  }
  .metric-glass::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: var(--accent, linear-gradient(90deg,#7c3aed,#3b82f6));
    border-radius: 16px 16px 0 0;
  }
  .metric-glass:hover {
    border-color: rgba(124,58,237,0.4);
    transform: translateY(-4px);
    box-shadow: 0 20px 40px rgba(0,0,0,0.4);
  }
  .metric-val {
    font-size: 2.4rem; font-weight: 900;
    background: linear-gradient(135deg, #a78bfa, #60a5fa);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    line-height: 1; margin-bottom: 0.4rem;
  }
  .metric-label {
    font-size: 0.78rem; color: #64748b; text-transform: uppercase;
    letter-spacing: 1.5px; font-weight: 600;
  }

  /* ── Candidate card ── */
  .cand-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 16px; padding: 1.25rem 1.5rem;
    margin-bottom: 0.75rem;
    transition: all 0.25s ease;
    animation: fadeUp 0.4s ease both;
    position: relative; overflow: hidden;
  }
  .cand-card::after {
    content: '';
    position: absolute; left: 0; top: 0; bottom: 0; width: 4px;
    background: var(--left-bar, linear-gradient(180deg,#7c3aed,#3b82f6));
    border-radius: 16px 0 0 16px;
  }
  .cand-card:hover {
    border-color: rgba(124,58,237,0.4);
    background: rgba(124,58,237,0.05);
    transform: translateX(4px);
    box-shadow: 0 8px 30px rgba(0,0,0,0.3);
  }
  .cand-card.top1 { --left-bar: linear-gradient(180deg,#f59e0b,#d97706); border-color: rgba(245,158,11,0.3); }
  .cand-card.top2 { --left-bar: linear-gradient(180deg,#9ca3af,#6b7280); border-color: rgba(156,163,175,0.3); }
  .cand-card.top3 { --left-bar: linear-gradient(180deg,#cd7f32,#a0522d); border-color: rgba(205,127,50,0.3); }

  /* ── Rank badges ── */
  .rank-badge {
    display: inline-flex; align-items: center; justify-content: center;
    width: 38px; height: 38px; border-radius: 10px;
    font-weight: 800; font-size: 0.9rem;
    flex-shrink: 0;
  }
  .rank-gold   { background: linear-gradient(135deg,#f59e0b,#d97706); color:white; box-shadow:0 4px 15px rgba(245,158,11,0.5); animation: pulseGlow 2s infinite; }
  .rank-silver { background: linear-gradient(135deg,#9ca3af,#6b7280); color:white; }
  .rank-bronze { background: linear-gradient(135deg,#cd7f32,#a0522d); color:white; }
  .rank-other  { background: rgba(255,255,255,0.08); color: #94a3b8; font-family:'JetBrains Mono',monospace; }

  /* ── Score bar ── */
  .sbar-wrap  { margin: 4px 0; }
  .sbar-meta  { display:flex; justify-content:space-between; font-size:0.75rem; color:#64748b; margin-bottom:3px; }
  .sbar-track { height:7px; background:rgba(255,255,255,0.06); border-radius:4px; overflow:hidden; }
  .sbar-fill  {
    height:100%; border-radius:4px;
    transition: width 1s cubic-bezier(.22,1,.36,1);
  }

  /* ── Tag pills ── */
  .tag { display:inline-flex; align-items:center; gap:4px; padding:3px 10px; border-radius:100px; font-size:0.72rem; font-weight:700; margin:2px; }
  .tag-red    { background:rgba(239,68,68,0.15);  color:#f87171; }
  .tag-green  { background:rgba(16,185,129,0.15); color:#6ee7b7; }
  .tag-amber  { background:rgba(245,158,11,0.15); color:#fcd34d; }
  .tag-blue   { background:rgba(59,130,246,0.15); color:#93c5fd; }
  .tag-violet { background:rgba(124,58,237,0.15); color:#a78bfa; }

  /* ── Podium ── */
  .podium-wrap { display:flex; align-items:flex-end; justify-content:center; gap:1rem; margin:2rem 0; }
  .podium-col  { display:flex; flex-direction:column; align-items:center; gap:0.5rem; flex:1; max-width:200px; }
  .podium-card {
    width:100%; background:rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius:16px; padding:1.25rem; text-align:center;
    transition: transform 0.3s;
  }
  .podium-card:hover { transform: translateY(-8px); }
  .podium-card.p1 { border-color:rgba(245,158,11,0.5); box-shadow:0 0 40px rgba(245,158,11,0.2); animation:floatY 3s ease infinite; }
  .podium-card.p2 { border-color:rgba(156,163,175,0.4); }
  .podium-card.p3 { border-color:rgba(205,127,50,0.4); }
  .podium-base {
    width:80%; border-radius:8px 8px 0 0; padding:0.5rem;
    font-size:0.75rem; font-weight:700; text-align:center;
  }
  .podium-base.pb1 { height:80px; background:linear-gradient(135deg,#f59e0b,#d97706); }
  .podium-base.pb2 { height:55px; background:linear-gradient(135deg,#6b7280,#4b5563); }
  .podium-base.pb3 { height:40px; background:linear-gradient(135deg,#92400e,#78350f); }

  /* ── Sidebar ── */
  [data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d0d1a 0%, #13102a 50%, #0d0d1a 100%) !important;
    border-right: 1px solid rgba(124,58,237,0.2) !important;
  }
  [data-testid="stSidebar"] * { color: #e2e8f0 !important; }
  [data-testid="stSidebar"] .stSlider > div > div > div { background: rgba(124,58,237,0.3) !important; }

  /* ── Tab styling ── */
  .stTabs [data-baseweb="tab-list"] {
    background: rgba(255,255,255,0.03);
    border-radius: 12px; padding: 4px; gap: 4px;
    border: 1px solid rgba(255,255,255,0.07);
  }
  .stTabs [data-baseweb="tab"] {
    border-radius: 8px; padding: 8px 20px;
    color: #64748b !important;
    transition: all 0.2s;
  }
  .stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, rgba(124,58,237,0.3), rgba(59,130,246,0.2)) !important;
    color: white !important;
    border: 1px solid rgba(124,58,237,0.4) !important;
  }

  /* ── Divider ── */
  .glow-line {
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(124,58,237,0.5), rgba(59,130,246,0.5), transparent);
    margin: 1.5rem 0;
  }

  /* ── Main block bg ── */
  .main .block-container { padding-top: 1.5rem; }

  /* ── Code blocks ── */
  code { background: rgba(124,58,237,0.1) !important; color: #a78bfa !important; border-radius:4px; padding:1px 6px; }

  /* ── Info / warning boxes ── */
  .stAlert { border-radius: 12px !important; border: none !important; }

  /* ── Scrollbar ── */
  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: #050810; }
  ::-webkit-scrollbar-thumb { background: #334155; border-radius: 3px; }
  ::-webkit-scrollbar-thumb:hover { background: #7c3aed; }
</style>
""", unsafe_allow_html=True)


# ── Data loading ───────────────────────────────────────────────────────────────

@st.cache_data
def load_submission():
    if SUBMISSION_PATH.exists():
        return pd.read_csv(SUBMISSION_PATH)
    return None

@st.cache_data
def load_features():
    path = ARTIFACTS_DIR / "candidate_features.parquet"
    if path.exists():
        return pd.read_parquet(path)
    return None

@st.cache_data
def load_parsed_candidates():
    path = ARTIFACTS_DIR / "ranked_candidates_parsed.pkl"
    if not path.exists():
        path = ARTIFACTS_DIR / "candidates_parsed.pkl"
    if path.exists():
        with open(path, "rb") as f:
            return pickle.load(f)
    return None


# ── Helpers ────────────────────────────────────────────────────────────────────

def glass_metric(label: str, value: str, accent_gradient: str = "linear-gradient(90deg,#7c3aed,#3b82f6)"):
    st.markdown(f"""
    <div class="metric-glass" style="--accent:{accent_gradient}">
      <div class="metric-val">{value}</div>
      <div class="metric-label">{label}</div>
    </div>
    """, unsafe_allow_html=True)


def score_bar(label: str, value: float, max_val: float = 1.0, color: str = None):
    pct = min(100, max(0, value / max_val * 100))
    if color is None:
        color = "#10b981" if pct >= 70 else "#f59e0b" if pct >= 40 else "#ef4444"
    st.markdown(f"""
    <div class="sbar-wrap">
      <div class="sbar-meta"><span>{label}</span><span style="font-weight:700;color:#e2e8f0">{value:.3f}</span></div>
      <div class="sbar-track">
        <div class="sbar-fill" style="width:{pct:.1f}%;background:{color}"></div>
      </div>
    </div>
    """, unsafe_allow_html=True)


def rank_badge_html(rank: int) -> str:
    if rank == 1:   return f'<div class="rank-badge rank-gold">🥇</div>'
    elif rank == 2: return f'<div class="rank-badge rank-silver">🥈</div>'
    elif rank == 3: return f'<div class="rank-badge rank-bronze">🥉</div>'
    else:           return f'<div class="rank-badge rank-other">#{rank}</div>'


# ── Main App ───────────────────────────────────────────────────────────────────

def main():
    # ── Hero Header ───────────────────────────────────────────────────────────
    st.markdown("""
    <div class="hero-banner">
      <div class="hero-badge"><span class="live-dot"></span> Live Analytics Dashboard</div>
      <h1 class="hero-title">🏆 NeuralRecruit AI Ranker</h1>
      <p class="hero-sub">3-Layer ML Architecture · LightGBM LambdaRank · 5 Scoring Families · 23 Behavioral Signals</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Load data ──────────────────────────────────────────────────────────────
    submission_df  = load_submission()
    features_df    = load_features()
    candidates_parsed = load_parsed_candidates()

    has_submission = submission_df is not None
    has_features   = features_df   is not None
    has_candidates = candidates_parsed is not None

    # ── Sidebar ────────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("""
        <div style="text-align:center;padding:1rem 0 0.5rem">
          <div style="font-size:1.8rem">🧠</div>
          <div style="font-weight:800;font-size:1.1rem;background:linear-gradient(135deg,#a78bfa,#60a5fa);-webkit-background-clip:text;-webkit-text-fill-color:transparent">NeuralRecruit</div>
          <div style="font-size:0.72rem;color:#64748b;margin-top:2px">AI Candidate Intelligence</div>
        </div>
        <div class="glow-line"></div>
        """, unsafe_allow_html=True)

        if has_features:
            st.markdown(f"**📦 Candidates loaded:** `{len(features_df):,}`")
        if has_submission:
            st.markdown(f"**🏆 Ranked in top 100:** `{len(submission_df)}`")

        st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)
        st.markdown("**🔍 Filters**")

        min_score = 0.0
        show_honeypots = False
        show_consulting = True
        search_query = ""

        if has_features:
            min_score = st.slider("Min Score Threshold", 0.0, 1.0, 0.0, 0.01)
            show_honeypots = st.checkbox("Show Honeypot-Flagged", value=False)
            show_consulting = st.checkbox("Show Consulting-Only", value=True)
        search_query = st.text_input("🔎 Search Candidate ID", placeholder="CAND_0012345")

        st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)
        st.markdown("""
        <div style="font-size:0.72rem;color:#475569;text-align:center;line-height:1.6">
          <div>Python · LightGBM · Transformers</div>
          <div>Redrob Hackathon 2026</div>
        </div>
        """, unsafe_allow_html=True)

    # ── No data state ──────────────────────────────────────────────────────────
    if not has_submission and not has_features:
        st.warning("⚠️ No data found. Run the pipeline first:")
        st.code("python build_features.py --candidates data/candidates.jsonl\npython train_ranker.py\npython rank.py", language="bash")
        _render_architecture_overview()
        return

    # ── Tabs ───────────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏆 Rankings", "🔬 Candidate Profile", "🚩 Trust Analysis", "📈 Score Distribution", "📐 Architecture"
    ])

    with tab1:
        if has_submission:
            _render_rankings_tab(submission_df, features_df)
        elif has_features:
            st.info("Showing feature table. Run `python rank.py` to generate rankings.")
            st.dataframe(features_df.head(100), use_container_width=True)
        else:
            st.warning("No data available.")

    with tab2:
        if has_features:
            _render_candidate_profile(features_df, submission_df, candidates_parsed)
        else:
            st.warning("Feature data not available. Run `build_features.py` first.")

    with tab3:
        if has_features:
            _render_trust_flags(features_df)
        else:
            st.warning("Feature data not available.")

    with tab4:
        if has_features:
            _render_distributions(features_df)
        else:
            st.warning("Feature data not available.")

    with tab5:
        _render_architecture_overview()


# ── Tab: Rankings ──────────────────────────────────────────────────────────────

def _render_rankings_tab(submission_df: pd.DataFrame, features_df: pd.DataFrame = None):
    # KPI row
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        glass_metric("Total Ranked", str(len(submission_df)), "linear-gradient(90deg,#7c3aed,#5b21b6)")
    with c2:
        glass_metric("Average Score", f"{submission_df['score'].mean():.4f}", "linear-gradient(90deg,#3b82f6,#06b6d4)")
    with c3:
        glass_metric("Top Score", f"{submission_df['score'].max():.4f}", "linear-gradient(90deg,#10b981,#059669)")
    with c4:
        glass_metric("Score Range", f"{(submission_df['score'].max()-submission_df['score'].min()):.4f}", "linear-gradient(90deg,#f59e0b,#d97706)")

    st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)

    # Podium — top 3
    if len(submission_df) >= 3:
        st.markdown("### 🥇 Top 3 Podium")
        top3 = submission_df.head(3)
        rows = top3.to_dict('records')

        podium_order = [rows[1], rows[0], rows[2]]  # silver, gold, bronze
        classes      = ["p2", "p1", "p3"]
        bases        = ["pb2", "pb1", "pb3"]
        emojis       = ["🥈", "🥇", "🥉"]

        cols = st.columns([1,1,1])
        for col, r, cls, base, emoji in zip(cols, podium_order, classes, bases, emojis):
            with col:
                score_pct = r['score'] * 100
                st.markdown(f"""
                <div class="podium-col">
                  <div class="podium-card {cls}">
                    <div style="font-size:2rem">{emoji}</div>
                    <div style="font-size:0.72rem;color:#94a3b8;font-family:'JetBrains Mono',monospace;margin:4px 0">{r['candidate_id']}</div>
                    <div style="font-size:1.5rem;font-weight:900;background:linear-gradient(135deg,#a78bfa,#60a5fa);-webkit-background-clip:text;-webkit-text-fill-color:transparent">{r['score']:.4f}</div>
                    <div style="font-size:0.75rem;color:#64748b;margin-top:4px">Rank #{r['rank']}</div>
                  </div>
                  <div class="podium-base {base}" style="display:flex;align-items:center;justify-content:center;color:white">#{r['rank']}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)

    # Full ranked list
    st.markdown("### 📋 Full Rankings")
    for _, row in submission_df.iterrows():
        rank  = int(row["rank"])
        cid   = row["candidate_id"]
        score = row["score"]
        reason = str(row.get("reasoning", ""))[:180]

        badge = rank_badge_html(rank)
        cls_extra = "top1" if rank == 1 else "top2" if rank == 2 else "top3" if rank == 3 else ""
        score_pct = score * 100

        # Color for score text
        sc_color = "#10b981" if score >= 0.8 else "#f59e0b" if score >= 0.6 else "#f87171"

        st.markdown(f"""
        <div class="cand-card {cls_extra}">
          <div style="display:flex;align-items:center;gap:12px;margin-bottom:8px">
            {badge}
            <span style="font-family:'JetBrains Mono',monospace;font-weight:700;font-size:0.9rem;color:#e2e8f0">{cid}</span>
            <span style="margin-left:auto;font-weight:900;font-size:1.2rem;color:{sc_color}">{score:.4f}</span>
          </div>
          <div style="color:#64748b;font-size:0.82rem;line-height:1.5">{reason}</div>
          <div style="margin-top:8px">
            <div style="height:4px;background:rgba(255,255,255,0.06);border-radius:2px;overflow:hidden">
              <div style="height:100%;width:{score_pct:.1f}%;background:linear-gradient(90deg,#7c3aed,#06b6d4);border-radius:2px;transition:width 1s"></div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)


# ── Tab: Candidate Profile ─────────────────────────────────────────────────────

def _render_candidate_profile(features_df, submission_df=None, candidates_parsed=None):
    st.markdown("### 🔬 Deep Candidate Profile")

    if submission_df is not None:
        candidate_ids = submission_df["candidate_id"].tolist()
    elif "candidate_id" in features_df.columns:
        candidate_ids = features_df["candidate_id"].head(100).tolist()
    else:
        st.warning("No candidate IDs available.")
        return

    selected_id = st.selectbox("🎯 Select Candidate", candidate_ids, key="profile_select")

    if not selected_id or "candidate_id" not in features_df.columns:
        return

    feat_row = features_df[features_df["candidate_id"] == selected_id]
    if feat_row.empty:
        st.warning(f"No feature data found for {selected_id}")
        return
    feat_row = feat_row.iloc[0]

    # Score overview
    c1, c2 = st.columns([1, 1])

    with c1:
        st.markdown("#### 📊 Scoring Families")
        families = {
            "Semantic Score":       feat_row.get("semantic_score", 0),
            "Career Evidence":      feat_row.get("career_evidence_score", 0),
            "Trust Multiplier":     feat_row.get("trust_multiplier", 0),
            "Logistics Fit":        feat_row.get("logistics_fit_score", 0),
            "Behavioral Score":     feat_row.get("behavioral_multiplier", 0),
        }
        colors = ["linear-gradient(90deg,#7c3aed,#a78bfa)",
                  "linear-gradient(90deg,#3b82f6,#60a5fa)",
                  "linear-gradient(90deg,#10b981,#34d399)",
                  "linear-gradient(90deg,#f59e0b,#fcd34d)",
                  "linear-gradient(90deg,#f43f5e,#fb7185)"]
        for (lbl, val), col in zip(families.items(), colors):
            pct = min(100, max(0, val * 100))
            st.markdown(f"""
            <div class="sbar-wrap">
              <div class="sbar-meta"><span>{lbl}</span><span style="font-weight:700;color:#e2e8f0">{val:.3f}</span></div>
              <div class="sbar-track"><div class="sbar-fill" style="width:{pct:.1f}%;background:{col}"></div></div>
            </div>
            """, unsafe_allow_html=True)

    with c2:
        st.markdown("#### 🔍 Feature Details")
        details = {
            "Full Profile Sim":     feat_row.get("full_profile_cosine_sim", 0),
            "Career-Only Sim":      feat_row.get("career_only_cosine_sim", 0),
            "BM25 Lexical":         feat_row.get("bm25_lexical_score", 0),
            "Production Retrieval": feat_row.get("production_retrieval_score", 0),
            "Assessment Avg":       feat_row.get("assessment_avg_score_norm", 0),
        }
        for lbl, val in details.items():
            score_bar(lbl, val)

    st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)

    # Radar chart (Plotly)
    if HAS_PLOTLY:
        st.markdown("#### 🕸️ Scoring Radar")
        cats   = list(families.keys())
        values = list(families.values())
        values_norm = [min(1.0, max(0.0, v)) for v in values]

        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=values_norm + [values_norm[0]],
            theta=cats + [cats[0]],
            fill='toself',
            line=dict(color='#7c3aed', width=2),
            fillcolor='rgba(124,58,237,0.15)',
            name=selected_id,
        ))
        fig.update_layout(
            polar=dict(
                bgcolor='rgba(0,0,0,0)',
                radialaxis=dict(visible=True, range=[0,1], gridcolor='rgba(255,255,255,0.1)', tickfont=dict(color='#64748b')),
                angularaxis=dict(gridcolor='rgba(255,255,255,0.08)', tickfont=dict(color='#94a3b8')),
            ),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter', color='#e2e8f0'),
            showlegend=False,
            margin=dict(l=40,r=40,t=40,b=40),
            height=350,
        )
        st.plotly_chart(fig, use_container_width=True)

    # Trust flags
    st.markdown("#### 🚩 Trust Flag Analysis")
    flags = {
        "Honeypot":           feat_row.get("honeypot_flag", 0),
        "Title Mismatch":     feat_row.get("title_domain_mismatch_score", 0),
        "Skill Contradiction":feat_row.get("skill_assessment_contradiction", 0),
        "Consulting Only":    feat_row.get("consulting_only_flag", 0),
        "Pure Research":      feat_row.get("pure_research_flag", 0),
        "Title Chaser":       feat_row.get("title_chaser_flag", 0),
    }
    html = ""
    for name, val in flags.items():
        if val > 0.5:
            html += f'<span class="tag tag-red">⚠ {name}</span> '
        elif val > 0:
            html += f'<span class="tag tag-amber">⚡ {name} ({val:.2f})</span> '
        else:
            html += f'<span class="tag tag-green">✓ {name}</span> '
    st.markdown(html, unsafe_allow_html=True)

    # Career history
    if candidates_parsed:
        cand_data = next((c for c in candidates_parsed if c.get("candidate_id") == selected_id), None)
        if cand_data:
            st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)
            st.markdown("#### 💼 Career History")
            profile = cand_data.get("profile", {})
            st.markdown(f"""
            <div style="background:rgba(124,58,237,0.08);border:1px solid rgba(124,58,237,0.2);border-radius:12px;padding:1rem;margin-bottom:1rem">
              <div style="font-weight:700;font-size:1.1rem">{profile.get('current_title','N/A')}</div>
              <div style="color:#94a3b8;font-size:0.875rem">{profile.get('current_company','N/A')} · {profile.get('years_of_experience','N/A')} yrs · {profile.get('location','N/A')}</div>
            </div>
            """, unsafe_allow_html=True)
            career = cand_data.get("career_history", [])
            if career:
                records = [{"Company": j.get("company","N/A"), "Title": j.get("title","N/A"),
                            "Months": j.get("duration_months",0), "Industry": j.get("industry","N/A")}
                           for j in career[:6]]
                st.dataframe(pd.DataFrame(records), use_container_width=True, height=240)


# ── Tab: Trust Flags ───────────────────────────────────────────────────────────

def _render_trust_flags(features_df: pd.DataFrame):
    st.markdown("### 🚩 Trust & Integrity Analysis")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        n = int(features_df.get("honeypot_flag", pd.Series([0])).sum())
        glass_metric("Honeypots Caught", str(n), "linear-gradient(90deg,#ef4444,#dc2626)")
    with c2:
        n = int(features_df.get("consulting_only_flag", pd.Series([0])).sum())
        glass_metric("Consulting-Only", str(n), "linear-gradient(90deg,#f59e0b,#d97706)")
    with c3:
        n = int(features_df.get("pure_research_flag", pd.Series([0])).sum())
        glass_metric("Pure Research", str(n), "linear-gradient(90deg,#6b7280,#4b5563)")
    with c4:
        n = int(features_df.get("title_chaser_flag", pd.Series([0])).sum())
        glass_metric("Title Chasers", str(n), "linear-gradient(90deg,#8b5cf6,#7c3aed)")

    st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)

    if HAS_PLOTLY:
        # Pie chart of trust issues
        flag_data = {
            "Honeypot":        features_df.get("honeypot_flag", pd.Series([])).sum(),
            "Title Mismatch":  (features_df.get("title_domain_mismatch_score", pd.Series([])) > 0.5).sum(),
            "Consulting Only": features_df.get("consulting_only_flag", pd.Series([])).sum(),
            "Pure Research":   features_df.get("pure_research_flag", pd.Series([])).sum(),
            "Title Chaser":    features_df.get("title_chaser_flag", pd.Series([])).sum(),
        }
        flag_data = {k: int(v) for k, v in flag_data.items() if v > 0}
        if flag_data:
            fig = go.Figure(go.Pie(
                labels=list(flag_data.keys()),
                values=list(flag_data.values()),
                hole=0.5,
                marker=dict(colors=['#ef4444','#f59e0b','#8b5cf6','#6b7280','#f43f5e']),
                textfont=dict(color='white'),
            ))
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(family='Inter', color='#e2e8f0'),
                legend=dict(bgcolor='rgba(0,0,0,0)', font=dict(color='#94a3b8')),
                margin=dict(l=20,r=20,t=40,b=20),
                height=350,
            )
            st.plotly_chart(fig, use_container_width=True)

    # Flagged table
    flag_cols = ["candidate_id","honeypot_flag","title_domain_mismatch_score",
                 "skill_assessment_contradiction","consulting_only_flag","pure_research_flag","title_chaser_flag"]
    available = [c for c in flag_cols if c in features_df.columns]
    if available:
        flagged_mask = (
            (features_df.get("honeypot_flag", 0) == 1) |
            (features_df.get("pure_research_flag", 0) == 1) |
            (features_df.get("title_domain_mismatch_score", 0) > 0.5) |
            (features_df.get("consulting_only_flag", 0) == 1) |
            (features_df.get("title_chaser_flag", 0) == 1)
        )
        flagged_df = features_df[flagged_mask][available]
        st.markdown(f"**{len(flagged_df)} candidates with trust flags detected**")
        st.dataframe(flagged_df.head(200), use_container_width=True, height=380)


# ── Tab: Distributions ─────────────────────────────────────────────────────────

def _render_distributions(features_df: pd.DataFrame):
    st.markdown("### 📈 Score Distributions")

    if not HAS_PLOTLY:
        st.info("Install plotly for interactive charts: `pip install plotly`")
        return

    n = len(features_df)
    # Smart bin count: sqrt rule, capped 10–50 (avoids empty bins on small datasets)
    nbins = max(10, min(50, int(n ** 0.5)))

    DARK = dict(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter', color='#e2e8f0'),
        title_font=dict(color='white', size=14),
        xaxis=dict(gridcolor='rgba(255,255,255,0.06)', color='#94a3b8', showline=False),
        yaxis=dict(gridcolor='rgba(255,255,255,0.06)', color='#94a3b8', showline=False),
        margin=dict(l=10, r=10, t=40, b=30),
        height=320,
    )

    def hist(col, title, color):
        if col not in features_df.columns:
            st.info(f"Column '{col}' not available.")
            return
        vals = features_df[col].dropna()
        fig = go.Figure(go.Histogram(
            x=vals, nbinsx=nbins,
            marker_color=color, opacity=0.85,
            hovertemplate='Score: %{x:.3f}<br>Count: %{y}<extra></extra>',
        ))
        fig.update_layout(title=title, **DARK)
        st.plotly_chart(fig, use_container_width=True)

    # ── Row 1: rule_based_score | semantic_score ────────────────────────────
    c1, c2 = st.columns(2)
    with c1: hist("rule_based_score",  "Rule-Based Score Distribution", "#7c3aed")
    with c2: hist("semantic_score",    "Semantic Score Distribution",   "#3b82f6")

    st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)

    # ── Row 2: Average score per family (bar chart) ─────────────────────────
    st.markdown("#### 📊 Average Score per Scoring Family")
    family_map = {
        "Semantic":        "semantic_score",
        "Career Evidence": "career_evidence_score",
        "Trust":           "trust_multiplier",
        "Logistics":       "logistics_fit_score",
        "Behavioral":      "behavioral_multiplier",
        "Full Profile":    "full_profile_cosine_sim",
        "Career Cosine":   "career_only_cosine_sim",
        "Production":      "production_retrieval_score",
        "Assessment":      "assessment_avg_score_norm",
    }
    palette = ['#7c3aed','#3b82f6','#10b981','#f59e0b','#f43f5e','#06b6d4','#8b5cf6','#ec4899','#14b8a6']
    bar_labels, bar_means, bar_colors = [], [], []
    for i, (lbl, col) in enumerate(family_map.items()):
        if col in features_df.columns:
            bar_labels.append(lbl)
            bar_means.append(round(float(features_df[col].mean()), 4))
            bar_colors.append(palette[i % len(palette)])
    if bar_labels:
        fig = go.Figure(go.Bar(
            x=bar_labels, y=bar_means,
            marker_color=bar_colors, opacity=0.85,
            text=[f"{v:.3f}" for v in bar_means],
            textposition='outside',
            textfont=dict(color='#e2e8f0', size=11),
            hovertemplate='%{x}: %{y:.4f}<extra></extra>',
        ))
        fig.update_layout(
            title="Mean Score Per Scoring Family",
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter', color='#e2e8f0'),
            title_font=dict(color='white', size=14),
            xaxis=dict(color='#94a3b8'),
            yaxis=dict(range=[0, max(bar_means) * 1.3], gridcolor='rgba(255,255,255,0.06)', color='#94a3b8'),
            margin=dict(l=10, r=10, t=40, b=10),
            height=360,
        )
        st.plotly_chart(fig, use_container_width=True)

    st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)

    # ── Row 3: career_evidence_score | behavioral_multiplier ────────────────
    c3, c4 = st.columns(2)
    with c3: hist("career_evidence_score", "Career Evidence Distribution", "#10b981")
    with c4: hist("behavioral_multiplier", "Behavioral Score Distribution", "#f59e0b")

    st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)

    # ── Row 4: Correlation heatmap ──────────────────────────────────────────
    hmap_cols = ["semantic_score", "career_evidence_score", "trust_multiplier",
                 "logistics_fit_score", "behavioral_multiplier",
                 "full_profile_cosine_sim", "career_only_cosine_sim",
                 "production_retrieval_score", "assessment_avg_score_norm"]
    available = [c for c in hmap_cols if c in features_df.columns]
    if len(available) >= 3:
        st.markdown("#### 🔗 Feature Correlation Matrix")
        corr = features_df[available].corr().round(2)
        labels_short = [c.replace("_score","").replace("_multiplier","")
                         .replace("_sim","").replace("_norm","")
                         .replace("_"," ").title() for c in available]
        fig = go.Figure(go.Heatmap(
            z=corr.values,
            x=labels_short, y=labels_short,
            colorscale=[[0,'#1e1b4b'],[0.5,'#7c3aed'],[1,'#06b6d4']],
            text=corr.values.round(2), texttemplate="%{text}",
            textfont=dict(size=10, color='white'),
            hovertemplate='%{x} vs %{y}: %{z:.2f}<extra></extra>',
            zmin=-1, zmax=1,
        ))
        fig.update_layout(
            title="Score Feature Correlations",
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter', color='#e2e8f0'),
            title_font=dict(color='white', size=14),
            xaxis=dict(color='#94a3b8', tickangle=-30),
            yaxis=dict(color='#94a3b8'),
            margin=dict(l=10, r=10, t=50, b=10),
            height=440,
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── Stats table ─────────────────────────────────────────────────────────
    st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)
    st.markdown("#### 📋 Feature Statistics Summary")
    if available:
        stats = features_df[available].describe().T[["mean","std","min","max"]].round(4)
        stats.columns = ["Mean", "Std Dev", "Min", "Max"]
        st.dataframe(stats, use_container_width=True)




# ── Tab: Architecture ──────────────────────────────────────────────────────────

def _render_architecture_overview():
    st.markdown("### 🏗️ System Architecture")

    c1, c2, c3 = st.columns(3)
    arch_cards = [
        ("🏗️", "Layer 1 — Feature Engineering", "linear-gradient(135deg,#7c3aed,#5b21b6)",
         ["Parse 100K candidates JSONL", "Dual embedding strategy (full + career)", "BM25 lexical index", "Feature store (parquet)", "all-MiniLM-L6-v2 model"]),
        ("🎯", "Layer 2 — Scoring Engine", "linear-gradient(135deg,#3b82f6,#1d4ed8)",
         ["Semantic retrieval (dense+BM25)", "Career evidence NLP scan", "Trust & integrity 6-detector", "Logistics fit scoring", "Behavioral 23-signal module"]),
        ("🏆", "Layer 3 — LightGBM Ranker", "linear-gradient(135deg,#10b981,#059669)",
         ["Weak label generation", "LambdaRank training", "30+ feature dimensions", "NDCG@10 quality gates", "MMR diversity re-ranking"]),
    ]
    for col, (icon, title, grad, bullets) in zip([c1,c2,c3], arch_cards):
        with col:
            bullets_html = "".join(f"<li style='color:#94a3b8;font-size:0.82rem;margin:4px 0'>{b}</li>" for b in bullets)
            st.markdown(f"""
            <div style="background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.08);border-radius:16px;padding:1.5rem;height:100%">
              <div style="font-size:2rem;margin-bottom:0.5rem">{icon}</div>
              <div style="font-weight:800;font-size:0.95rem;background:{grad};-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:1rem">{title}</div>
              <ul style="list-style:none;padding:0;margin:0">{bullets_html}</ul>
            </div>
            """, unsafe_allow_html=True)

    st.markdown('<div class="glow-line" style="margin:2rem 0"></div>', unsafe_allow_html=True)
    st.markdown("#### ⚡ Quick Start")
    st.code("""# Build features (offline, ~20-40 min)
python build_features.py --candidates data/candidates.jsonl

# Train ranker (offline, ~5 min)
python train_ranker.py

# TIMED: Rank candidates (<5 min, CPU only, no network)
python rank.py --candidates data/candidates.jsonl --out submission.csv

# Launch this dashboard
streamlit run app.py""", language="bash")


if __name__ == "__main__":
    main()
