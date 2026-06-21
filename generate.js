/**
 * NeuralRecruit Presentation Deck Generator — generate.js
 * =======================================================
 * Generates a professional, visually stunning 11-slide PowerPoint presentation
 * named "neuralrecruit_final.pptx" for the Redrob India Runs Data & AI Challenge 2026.
 *
 * Cohesive Theme:
 * - Slide Background: Consistent dark navy (#0D1B2A) on ALL slides.
 * - Font: Calibri throughout.
 * - Text: Primary white (#FFFFFF), subtitle/body light grey (#B0BEC5).
 * - Accent colors: Purple (#7C3AED), Teal (#00897B), Amber (#F59E0B), Red (#E53935), Blue (#2563EB), Green (#00C853).
 * - Card/box backgrounds: Slightly lighter navy (#1A2B3C).
 * - Table header background: #7C3AED (except slide 6 table header which is #E53935).
 * - Layout size: Standard 16:9 widescreen (10" x 5.625" in pptxgenjs).
 * - No text smaller than 12pt.
 *
 * Run with:
 *     node generate.js
 */

const PptxGenJS = require("pptxgenjs");

// Initialize presentation
let pptx = new PptxGenJS();
pptx.layout = "LAYOUT_16x9"; // Sets standard 16:9 aspect ratio (10" x 5.625")

// Define Theme Colors
const COLOR_BG = "0D1B2A";
const COLOR_CARD = "1A2B3C";
const COLOR_ALT_ROW = "152030";
const COLOR_WHITE = "FFFFFF";
const COLOR_BODY = "B0BEC5";
const COLOR_ARROW = "455A64";

// Accent Colors
const ACCENT_PURPLE = "7C3AED";
const ACCENT_TEAL = "00897B";
const ACCENT_AMBER = "F59E0B";
const ACCENT_RED = "E53935";
const ACCENT_BLUE = "2563EB";
const ACCENT_GREEN = "00C853";

/**
 * Helper to create a slide with consistent background and custom title/subtitle.
 */
function createStandardSlide(title, subtitle) {
  let slide = pptx.addSlide();
  slide.background = { fill: COLOR_BG };

  if (title) {
    slide.addText(title, {
      x: 0.5,
      y: 0.4,
      w: 9.0,
      h: 0.5,
      fontSize: 28,
      bold: true,
      color: COLOR_WHITE,
      fontFace: "Calibri",
      valign: "middle"
    });
  }

  if (subtitle) {
    slide.addText(subtitle, {
      x: 0.5,
      y: 0.9,
      w: 9.0,
      h: 0.35,
      fontSize: 13,
      color: COLOR_BODY,
      fontFace: "Calibri",
      valign: "top"
    });
  }

  return slide;
}

/**
 * Helper to format and add hierarchical bullet points to a slide.
 */
function addBulletsToSlide(slide, bullets, options) {
  let runs = [];
  bullets.forEach((item, idx) => {
    let level = item.level;
    let bold_prefix = item.bold_prefix;
    let text_body = item.text_body;

    let prefix = "";
    if (idx > 0) {
      if (level === 0) {
        prefix = "\n\n";
      } else {
        prefix = "\n";
      }
    }

    if (level === 0) {
      prefix += "•  " + bold_prefix;
      if (bold_prefix && text_body) {
        prefix += ": ";
      }
      runs.push({ text: prefix, options: { bold: true, color: COLOR_WHITE, fontSize: 13 } });
      if (text_body) {
        runs.push({ text: text_body, options: { color: COLOR_BODY, fontSize: 13 } });
      }
    } else {
      prefix += "    -  " + bold_prefix;
      if (bold_prefix && text_body) {
        prefix += ": ";
      }
      runs.push({ text: prefix, options: { bold: true, color: COLOR_BODY, fontSize: 12 } });
      if (text_body) {
        runs.push({ text: text_body, options: { color: COLOR_BODY, fontSize: 12 } });
      }
    }
  });

  slide.addText(runs, {
    x: options.x,
    y: options.y,
    w: options.w,
    h: options.h,
    fontFace: "Calibri",
    valign: "top"
  });
}

// =========================================================================
// SLIDE 1: Title Slide (Accent Cards Grid in Dark Theme)
// =========================================================================
let slide1 = pptx.addSlide();
slide1.background = { fill: COLOR_BG };

// Title Box
slide1.addText("🏆 NeuralRecruit", {
  x: 0.5,
  y: 0.4,
  w: 9.0,
  h: 0.8,
  fontSize: 48,
  bold: true,
  color: ACCENT_PURPLE,
  fontFace: "Calibri",
  valign: "middle"
});

// Subtitle Box
slide1.addText("Production-Grade AI Candidate Ranking System", {
  x: 0.5,
  y: 1.25,
  w: 9.0,
  h: 0.4,
  fontSize: 24,
  color: COLOR_WHITE,
  fontFace: "Calibri",
  valign: "top"
});

// Bottom Info line
slide1.addText("Redrob India Runs Data & AI Challenge 2026 | Target Role: Senior AI Engineer (Founding Team, Series A)", {
  x: 0.5,
  y: 4.8,
  w: 9.0,
  h: 0.4,
  fontSize: 12,
  color: COLOR_BODY,
  fontFace: "Calibri",
  valign: "middle"
});

// Horizontal 5 Metrics cards
let m_left = 0.6;
let m_top = 2.2;
let m_width = 1.6;
let m_height = 2.2;
let m_gap = 0.2;

const metrics = [
  { val: "100,000", label: "Profiles Ranked", col: ACCENT_PURPLE },
  { val: "23", label: "Behavioral Signals", col: ACCENT_TEAL },
  { val: "7", label: "Trust Detectors", col: ACCENT_AMBER },
  { val: "5", label: "Scoring Families", col: ACCENT_RED },
  { val: "< 100s", label: "CPU-Only Runtime", col: ACCENT_GREEN }
];

metrics.forEach((metric, idx) => {
  let cur_left = m_left + idx * (m_width + m_gap);

  // Card outline shape
  slide1.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
    x: cur_left,
    y: m_top,
    w: m_width,
    h: m_height,
    fill: { color: COLOR_CARD },
    line: { color: metric.col, width: 2 },
    rectRadius: 0.05
  });

  // Big Stat Number
  slide1.addText(metric.val, {
    x: cur_left,
    y: m_top + 0.2,
    w: m_width,
    h: 0.8,
    fontSize: 32,
    bold: true,
    color: metric.col,
    align: "center",
    valign: "middle",
    fontFace: "Calibri"
  });

  // Label Below
  slide1.addText(metric.label, {
    x: cur_left + 0.1,
    y: m_top + 1.1,
    w: m_width - 0.2,
    h: 0.8,
    fontSize: 14,
    color: COLOR_WHITE,
    align: "center",
    valign: "middle",
    fontFace: "Calibri"
  });
});

// =========================================================================
// SLIDE 2: Proposed Solution & Core Differentiators
// =========================================================================
let slide2 = createStandardSlide(
  "Proposed Solution & Differentiators",
  "How NeuralRecruit reimagines candidate matching beyond traditional resume keyword search."
);

// Left Column Header
slide2.addText("3-Layer ML Pipeline", {
  x: 0.5,
  y: 1.4,
  w: 4.2,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_PURPLE,
  fontFace: "Calibri"
});

// Left Column: Stacked 3 colored rectangles (Flowchart visual)
// Layer 1 Box
slide2.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
  x: 0.5,
  y: 1.8,
  w: 4.2,
  h: 0.8,
  fill: { color: COLOR_CARD },
  line: { color: ACCENT_PURPLE, width: 1.5 }
});
slide2.addText(
  [
    { text: "Layer 1: Offline Ingestion\n", options: { bold: true, color: COLOR_WHITE, fontSize: 13 } },
    { text: "Candidates JSONL parsing, JD indexing & precomputed features", options: { color: COLOR_BODY, fontSize: 12 } }
  ],
  { x: 0.6, y: 1.85, w: 4.0, h: 0.7, valign: "middle", align: "center", fontFace: "Calibri" }
);

// Down Arrow 1
slide2.addShape(pptx.shapes.DOWN_ARROW, {
  x: 2.5,
  y: 2.65,
  w: 0.2,
  h: 0.25,
  fill: { color: COLOR_ARROW },
  line: { color: COLOR_ARROW, width: 1 }
});

// Layer 2 Box
slide2.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
  x: 0.5,
  y: 2.95,
  w: 4.2,
  h: 0.8,
  fill: { color: COLOR_CARD },
  line: { color: ACCENT_TEAL, width: 1.5 }
});
slide2.addText(
  [
    { text: "Layer 2: Multi-Scoring\n", options: { bold: true, color: COLOR_WHITE, fontSize: 13 } },
    { text: "5 scoring families: Semantic, Career, Trust, Logistics, Active", options: { color: COLOR_BODY, fontSize: 12 } }
  ],
  { x: 0.6, y: 3.0, w: 4.0, h: 0.7, valign: "middle", align: "center", fontFace: "Calibri" }
);

// Down Arrow 2
slide2.addShape(pptx.shapes.DOWN_ARROW, {
  x: 2.5,
  y: 3.8,
  w: 0.2,
  h: 0.25,
  fill: { color: COLOR_ARROW },
  line: { color: COLOR_ARROW, width: 1 }
});

// Layer 3 Box
slide2.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
  x: 0.5,
  y: 4.1,
  w: 4.2,
  h: 0.8,
  fill: { color: COLOR_CARD },
  line: { color: ACCENT_AMBER, width: 1.5 }
});
slide2.addText(
  [
    { text: "Layer 3: LTR & Re-ranking\n", options: { bold: true, color: COLOR_WHITE, fontSize: 13 } },
    { text: "LightGBM LambdaRank listwise inference & MMR diversification", options: { color: COLOR_BODY, fontSize: 12 } }
  ],
  { x: 0.6, y: 4.15, w: 4.0, h: 0.7, valign: "middle", align: "center", fontFace: "Calibri" }
);

// Right Column Header
slide2.addText("What Differentiates Our Approach", {
  x: 5.3,
  y: 1.4,
  w: 4.2,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_TEAL,
  fontFace: "Calibri"
});

// Right Column: Bullets
let bullets_diff = [
  { level: 0, bold_prefix: "Dual-Embedding Strategy", text_body: "Separates full profile semantic encoding from career histories." },
  { level: 1, bold_prefix: "Resume Stuffer Filter", text_body: "Catches candidates listing ML keywords without actual career background." },
  { level: 0, bold_prefix: "Production Proximity NLP Scans", text_body: "Bypasses keyword stuffers by seeking co-occurrences of tech + scale." },
  { level: 1, bold_prefix: "Co-occurrence Heuristic", text_body: "Checks if NLP/ranking libraries appear near words like 'production' or 'deployed'." },
  { level: 0, bold_prefix: "Shortlist Diversification (MMR)", text_body: "Ensures recommendations cover complementary skill sets." },
  { level: 1, bold_prefix: "Diverse Talents", text_body: "Maximal Marginal Relevance (λ=0.7) injects 30% diversity, reducing redundant profiles." }
];
addBulletsToSlide(slide2, bullets_diff, { x: 5.3, y: 1.8, w: 4.2, h: 3.2 });

// =========================================================================
// SLIDE 3: Job Description & Fit Evaluation (3-Column Layout)
// =========================================================================
let slide3 = createStandardSlide(
  "Job Description & Fit Evaluation",
  "Key JD signals and how our solution evaluates fit beyond simple keyword matches."
);

let c3_width = 2.8;
let c3_gap = 0.3;
let c3_left = 0.5;

// Column 1
slide3.addText("1. JD Constraints", {
  x: c3_left,
  y: 1.4,
  w: c3_width,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_AMBER,
  fontFace: "Calibri"
});
let bullets_c1 = [
  { level: 0, bold_prefix: "Ideal Experience Band", text_body: "Requires a Senior AI Engineer (ideal: 4.0 - 10.0 yrs)." },
  { level: 1, bold_prefix: "Bell-Curve Feature", text_body: "Model features fit experience centered at 7.0 yrs." },
  { level: 1, bold_prefix: "Outlier Penalization", text_body: "Extreme experience (>12.0 yrs or <4.0 yrs) is penalized." },
  { level: 0, bold_prefix: "Notice Period Requirements", text_body: "Prefers immediate availability (≤30 days)." },
  { level: 1, bold_prefix: "Notice Constraints", text_body: "Notice periods >90 days are heavily penalized." },
  { level: 0, bold_prefix: "Geographic Locations", text_body: "Pune or Noida, or candidates willing to relocate." }
];
addBulletsToSlide(slide3, bullets_c1, { x: c3_left, y: 1.8, w: c3_width, h: 3.4 });

// Column 2
slide3.addText("2. Technical Skills", {
  x: c3_left + c3_width + c3_gap,
  y: 1.4,
  w: c3_width,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_PURPLE,
  fontFace: "Calibri"
});
let bullets_c2 = [
  { level: 0, bold_prefix: "Information Retrieval", text_body: "Matches candidates with dense search and ranking experience." },
  { level: 1, bold_prefix: "IR Systems", text_body: "Indexing, hybrid search, dense retrieval, and semantic re-ranking." },
  { level: 0, bold_prefix: "NLP & Language Modeling", text_body: "Identifies deep learning and text parsing expertise." },
  { level: 1, bold_prefix: "Modern Deep Learning", text_body: "PyTorch, transformers, BERT, and fine-tuning." },
  { level: 0, bold_prefix: "Vector Databases", text_body: "Requires hands-on experience with vector index storage." },
  { level: 1, bold_prefix: "Vector Engines", text_body: "Knowledge of Faiss, Pinecone, Qdrant, or Milvus." }
];
addBulletsToSlide(slide3, bullets_c2, { x: c3_left + c3_width + c3_gap, y: 1.8, w: c3_width, h: 3.4 });

// Column 3
slide3.addText("3. Verifiable Evidence", {
  x: c3_left + 2 * (c3_width + c3_gap),
  y: 1.4,
  w: c3_width,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_TEAL,
  fontFace: "Calibri"
});
let bullets_c3 = [
  { level: 0, bold_prefix: "NLP Proximity Search", text_body: "Analyzes context of technical claims in job history." },
  { level: 1, bold_prefix: "Production Evidence", text_body: "ML techniques must co-occur near deployment keywords." },
  { level: 0, bold_prefix: "Assessment Verification", text_body: "Platform test scores authenticate claims." },
  { level: 1, bold_prefix: "Mismatches", text_body: "Claimed expert status with low test score (<55) gets penalized." },
  { level: 0, bold_prefix: "23 Behavioral Signals", text_body: "Measures active engagement metrics." },
  { level: 1, bold_prefix: "Activity Recency", text_body: "Dormant candidates (>180 days inactive) are filtered." }
];
addBulletsToSlide(slide3, bullets_c3, { x: c3_left + 2 * (c3_width + c3_gap), y: 1.8, w: c3_width, h: 3.4 });

// =========================================================================
// SLIDE 4: Retrieval, Scoring, and Ranking System (3-Column Layout)
// =========================================================================
let slide4 = createStandardSlide(
  "Retrieval, Scoring, & Candidate Ranking",
  "Our multi-stage pipeline combining semantic hybrid retrieval, multi-feature scoring, and LTR."
);

// Column 1
slide4.addText("1. Hybrid Retrieval", {
  x: c3_left,
  y: 1.4,
  w: c3_width,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_BLUE,
  fontFace: "Calibri"
});
let bullets_ret = [
  { level: 0, bold_prefix: "SentenceTransformers MiniLM", text_body: "Encodes profiles & JDs into dense 384-dim vectors." },
  { level: 1, bold_prefix: "Full Profile (50% wt)", text_body: "Measures general candidate semantic match." },
  { level: 1, bold_prefix: "Career History (30% wt)", text_body: "Isolates work experience semantic similarity." },
  { level: 0, bold_prefix: "Sparse BM25 Okapi Retrieval", text_body: "Measures token keyword overlap (20% wt)." },
  { level: 1, bold_prefix: "Exact Acronyms", text_body: "Guarantees matching for vector DBs and libraries." }
];
addBulletsToSlide(slide4, bullets_ret, { x: c3_left, y: 1.8, w: c3_width, h: 3.4 });

// Column 2
slide4.addText("2. 5 Scoring Families", {
  x: c3_left + c3_width + c3_gap,
  y: 1.4,
  w: c3_width,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_PURPLE,
  fontFace: "Calibri"
});

// Short summary text inside Column 2
slide4.addText("We aggregate candidate features into 5 distinct scoring families to construct a uniform 25-feature vector per profile.", {
  x: c3_left + c3_width + c3_gap,
  y: 1.8,
  w: c3_width,
  h: 1.0,
  fontSize: 12,
  color: COLOR_BODY,
  fontFace: "Calibri",
  valign: "top"
});

// Proportional Weight Bars Visual
let bar_left = c3_left + c3_width + c3_gap;
let bar_top = 2.8;
const weight_bars = [
  { val: "35%", label: "Semantic", col: ACCENT_PURPLE, w: 1.4 },
  { val: "25%", label: "Career", col: ACCENT_TEAL, w: 1.0 },
  { val: "20%", label: "Trust", col: ACCENT_AMBER, w: 0.8 },
  { val: "10%", label: "Logistics", col: ACCENT_RED, w: 0.4 },
  { val: "10%", label: "Behavioral", col: ACCENT_GREEN, w: 0.4 }
];

weight_bars.forEach((bar, idx) => {
  let cur_y = bar_top + idx * 0.4;

  // Weight Bar shape
  slide4.addShape(pptx.shapes.RECTANGLE, {
    x: bar_left,
    y: cur_y,
    w: bar.w,
    h: 0.25,
    fill: { color: bar.col },
    line: { width: 0 }
  });

  // Percentage inside/on shape
  slide4.addText(bar.val, {
    x: bar_left,
    y: cur_y,
    w: bar.w < 0.5 ? 0.5 : bar.w,
    h: 0.25,
    fontSize: 12,
    bold: true,
    color: COLOR_WHITE,
    align: bar.w < 0.5 ? "left" : "center",
    valign: "middle",
    fontFace: "Calibri"
  });

  // Label text to the right of weight bar
  slide4.addText(bar.label, {
    x: bar_left + (bar.w < 0.5 ? 0.55 : bar.w + 0.1),
    y: cur_y,
    w: c3_width - (bar.w < 0.5 ? 0.55 : bar.w + 0.1),
    h: 0.25,
    fontSize: 12,
    bold: true,
    color: COLOR_BODY,
    align: "left",
    valign: "middle",
    fontFace: "Calibri"
  });
});

// Column 3
slide4.addText("3. Composite Ranking", {
  x: c3_left + 2 * (c3_width + c3_gap),
  y: 1.4,
  w: c3_width,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_GREEN,
  fontFace: "Calibri"
});
let bullets_rnk = [
  { level: 0, bold_prefix: "25-Feature Assembly", text_body: "Combines scoring family outputs into a uniform vector per candidate." },
  { level: 0, bold_prefix: "LightGBM LambdaRank Model", text_body: "LTR model ranks 100,000 candidates in milliseconds on CPU." },
  { level: 0, bold_prefix: "Post-Model Quality Gate", text_body: "Enforces hard trust overrides and NDCG@10 constraints." },
  { level: 0, bold_prefix: "MMR Diversity Re-ranking", text_body: "Re-ranks top 100 (λ=0.7) and enforces monotonic tie-breaking." }
];
addBulletsToSlide(slide4, bullets_rnk, { x: c3_left + 2 * (c3_width + c3_gap), y: 1.8, w: c3_width, h: 3.4 });

// =========================================================================
// SLIDE 5: LTR Model Details (2-Column Layout with Feature Importance chart)
// =========================================================================
let slide5 = createStandardSlide(
  "Learning to Rank: LightGBM LambdaRank",
  "Details of training our ML ranker on weak labels to optimize candidate list sorting."
);

// Left Column: Model Details
slide5.addText("Model Training & Objective", {
  x: 0.5,
  y: 1.4,
  w: 4.2,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_BLUE,
  fontFace: "Calibri"
});

let bullets_model = [
  { level: 0, bold_prefix: "Weak Supervision Labels", text_body: "Continuous composite scores are mapped to discrete relevance labels." },
  { level: 1, bold_prefix: "Relevance Labels (0-3)", text_body: "0 (Irrelevant) to 3 (Highly Relevant) on 5,000 sampled profiles." },
  { level: 0, bold_prefix: "LambdaRank LTR Objective", text_body: "Optimizes ranking lists directly using pairwise NDCG losses." },
  { level: 1, bold_prefix: "NDCG Metric Optimization", text_body: "Optimizes NDGC directly rather than solving standard binary classification." },
  { level: 0, bold_prefix: "Group Cross-Validation", text_body: "GroupKFold split (80/20 train/eval) with group sizes of 50 candidates." },
  { level: 1, bold_prefix: "Early Stopping", text_body: "Training stopped early when validation group NDCG@10 did not improve for 30 rounds." }
];
addBulletsToSlide(slide5, bullets_model, { x: 0.5, y: 1.8, w: 4.2, h: 3.4 });

// Right Column: Feature Gain Header
slide5.addText("Top Features by Feature Gain", {
  x: 5.3,
  y: 1.4,
  w: 4.2,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_PURPLE,
  fontFace: "Calibri"
});

// Outer Container shape for Feature Chart
slide5.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
  x: 5.3,
  y: 1.8,
  w: 4.2,
  h: 3.4,
  fill: { color: COLOR_CARD },
  line: { color: ACCENT_PURPLE, width: 1.5 },
  rectRadius: 0.05
});

// Custom horizontal bar chart inside the container
const top_features = [
  { name: "career_only_cosine_sim", val: "100%", w: 1.7, col: ACCENT_PURPLE },
  { name: "production_retrieval_score", val: "85%", w: 1.45, col: ACCENT_TEAL },
  { name: "assessment_avg_score_norm", val: "70%", w: 1.2, col: ACCENT_AMBER },
  { name: "days_since_active_norm", val: "55%", w: 0.95, col: ACCENT_RED },
  { name: "location_fit_score", val: "40%", w: 0.7, col: ACCENT_BLUE }
];

let chart_top = 2.0;
top_features.forEach((feat, idx) => {
  let cur_y = chart_top + idx * 0.6;

  // Feature name label
  slide5.addText(feat.name, {
    x: 5.4,
    y: cur_y,
    w: 1.9,
    h: 0.25,
    fontSize: 12,
    bold: true,
    color: COLOR_WHITE,
    valign: "middle",
    fontFace: "Calibri"
  });

  // Feature bar shape
  slide5.addShape(pptx.shapes.RECTANGLE, {
    x: 7.4,
    y: cur_y,
    w: feat.w,
    h: 0.25,
    fill: { color: feat.col },
    line: { width: 0 }
  });

  // Percentage inside bar
  slide5.addText(feat.val, {
    x: 7.4,
    y: cur_y,
    w: feat.w,
    h: 0.25,
    fontSize: 12,
    bold: true,
    color: COLOR_WHITE,
    align: "center",
    valign: "middle",
    fontFace: "Calibri"
  });
});

// =========================================================================
// SLIDE 6: Explainability & Integrity Shield (Left Column, Right Table Layout)
// =========================================================================
let slide6 = createStandardSlide(
  "Explainability & Integrity Shield",
  "Generating deterministic, fact-based justifications and identifying fraudulent or low-quality profiles."
);

// Left Column: Explainability Text
slide6.addText("Fact-Based Explanation Engine", {
  x: 0.5,
  y: 1.4,
  w: 4.2,
  h: 0.3,
  fontSize: 18,
  bold: true,
  color: ACCENT_GREEN,
  fontFace: "Calibri"
});

let bullets_exp = [
  { level: 0, bold_prefix: "Zero Hallucination Guarantee", text_body: "100% local, deterministic generation. Zero API requests to external LLMs." },
  { level: 1, bold_prefix: "No Invented Facts", text_body: "Reasoning strings utilize verified profile attributes only." },
  { level: 0, bold_prefix: "Direct Property Mapping", text_body: "Stitches candidate attributes directly into templates." },
  { level: 1, bold_prefix: "Justification Facts", text_body: "Displays years of experience, current title, company, notices, and test scores." },
  { level: 0, bold_prefix: "Rank-Adjusted Prefixing", text_body: "Prefix tone matches rank (e.g. 'Top candidate' for rank 1-5, 'Strong fit' for 6-15)." },
  { level: 1, bold_prefix: "Proximity Reference", text_body: "States exact semantic match values and verified platform grades." }
];
addBulletsToSlide(slide6, bullets_exp, { x: 0.5, y: 1.8, w: 4.2, h: 3.4 });

// Right Column Table: Trust Shield Table
let tableData = [
  // Header Row
  [
    { text: "Detector", options: { fill: ACCENT_RED, color: COLOR_WHITE, bold: true } },
    { text: "Logic / Trigger Heuristic", options: { fill: ACCENT_RED, color: COLOR_WHITE, bold: true } },
    { text: "Shortlist Penalty", options: { fill: ACCENT_RED, color: COLOR_WHITE, bold: true } }
  ],
  // Data Rows
  [
    { text: "Honeypot", options: { fill: COLOR_CARD, color: COLOR_WHITE, bold: true } },
    { text: "Timeline overlaps OR expert skill with <3mo duration", options: { fill: COLOR_CARD, color: COLOR_BODY } },
    { text: "Score = 0.0 (Disqualify)", options: { fill: COLOR_CARD, color: ACCENT_AMBER, bold: true } }
  ],
  [
    { text: "Pure Research", options: { fill: COLOR_ALT_ROW, color: COLOR_WHITE, bold: true } },
    { text: "All academic/research history with zero deployment keywords", options: { fill: COLOR_ALT_ROW, color: COLOR_BODY } },
    { text: "Score = 0.0 (Disqualify)", options: { fill: COLOR_ALT_ROW, color: ACCENT_AMBER, bold: true } }
  ],
  [
    { text: "Title Mismatch", options: { fill: COLOR_CARD, color: COLOR_WHITE, bold: true } },
    { text: "Non-technical current title (HR/Sales) with ML skills list", options: { fill: COLOR_CARD, color: COLOR_BODY } },
    { text: "Score × 0.1 (Override)", options: { fill: COLOR_CARD, color: ACCENT_AMBER, bold: true } }
  ],
  [
    { text: "Consulting Only", options: { fill: COLOR_ALT_ROW, color: COLOR_WHITE, bold: true } },
    { text: "Entire career spent at IT consulting/services firms", options: { fill: COLOR_ALT_ROW, color: COLOR_BODY } },
    { text: "Score × 0.6", options: { fill: COLOR_ALT_ROW, color: ACCENT_AMBER, bold: true } }
  ],
  [
    { text: "Title Chaser", options: { fill: COLOR_CARD, color: COLOR_WHITE, bold: true } },
    { text: "Tenures <18 months + job hopping escalating seniority", options: { fill: COLOR_CARD, color: COLOR_BODY } },
    { text: "Score × 0.5", options: { fill: COLOR_CARD, color: ACCENT_AMBER, bold: true } }
  ],
  [
    { text: "Wrong Domain", options: { fill: COLOR_ALT_ROW, color: COLOR_WHITE, bold: true } },
    { text: "Skills dominated by CV/Speech/Robotics without NLP/IR exposure", options: { fill: COLOR_ALT_ROW, color: COLOR_BODY } },
    { text: "Score × 0.7", options: { fill: COLOR_ALT_ROW, color: ACCENT_AMBER, bold: true } }
  ],
  [
    { text: "Contradiction", options: { fill: COLOR_CARD, color: COLOR_WHITE, bold: true } },
    { text: "Claims advanced/expert NLP skill but platform test score <55", options: { fill: COLOR_CARD, color: COLOR_BODY } },
    { text: "Proportional (x0.5-0.85)", options: { fill: COLOR_CARD, color: ACCENT_AMBER, bold: true } }
  ]
];

slide6.addTable(tableData, {
  x: 5.0,
  y: 1.4,
  w: 4.5,
  colW: [1.2, 2.1, 1.2],
  fontFace: "Calibri",
  fontSize: 12,
  valign: "middle"
});

// =========================================================================
// SLIDE 7: Complete Workflow (Horizontal Diagram Flowchart Layout)
// =========================================================================
let slide7 = createStandardSlide(
  "Complete End-to-End Processing Workflow",
  "The step-by-step pipeline tracing data flow from raw inputs to the final validated candidate shortlist."
);

let wf_top = 1.5;
let wf_height = 3.5;
let wf_width = 1.8;
let wf_gap = 0.45;
let wf_left = 0.6;

const workflow_steps = [
  {
    title: "1. Ingestion",
    bullets: "• Parse candidates.jsonl\n• Strip invalid UTF chars\n• Load job_description.docx\n• Extract JD embedding\n• Validate input schema",
    col: ACCENT_BLUE
  },
  {
    title: "2. Feature Store",
    bullets: "• MiniLM dual embeddings\n• BM25 sparse index\n• Parquet feature matrix\n• Precompute offline\n• Save .npy vectors",
    col: ACCENT_PURPLE
  },
  {
    title: "3. LTR Model",
    bullets: "• Extract 25-feature vector\n• LGBMRanker inference\n• Score 100K in <94s\n• Apply trust overrides\n• NDCG@10 validation",
    col: ACCENT_AMBER
  },
  {
    title: "4. Quality & Export",
    bullets: "• Honeypot hard filter\n• MMR diversification λ=0.7\n• Monotonic tie-breaking\n• Export submission.csv\n• Fact reasoning strings",
    col: ACCENT_TEAL
  }
];

workflow_steps.forEach((step, idx) => {
  let cur_left = wf_left + idx * (wf_width + wf_gap);

  // Card background
  slide7.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
    x: cur_left,
    y: wf_top,
    w: wf_width,
    h: wf_height,
    fill: { color: COLOR_CARD },
    line: { color: step.col, width: 1.5 },
    rectRadius: 0.05
  });

  // Top border indicator line (as a thin fill shape inside card)
  slide7.addShape(pptx.shapes.RECTANGLE, {
    x: cur_left,
    y: wf_top,
    w: wf_width,
    h: 0.1,
    fill: { color: step.col },
    line: { width: 0 }
  });

  // Header Title
  slide7.addText(step.title, {
    x: cur_left,
    y: wf_top + 0.2,
    w: wf_width,
    h: 0.35,
    fontSize: 14,
    bold: true,
    color: COLOR_WHITE,
    align: "center",
    valign: "middle",
    fontFace: "Calibri"
  });

  // Body bullet points
  slide7.addText([{ text: step.bullets, options: { color: COLOR_BODY, fontSize: 12, lineSpacing: 18 } }], {
    x: cur_left + 0.1,
    y: wf_top + 0.65,
    w: wf_width - 0.2,
    h: wf_height - 0.8,
    fontFace: "Calibri",
    valign: "top"
  });

  // Arrow between cards
  if (idx < 3) {
    let arrow_left = cur_left + wf_width + 0.125;
    slide7.addShape(pptx.shapes.RIGHT_ARROW, {
      x: arrow_left,
      y: wf_top + 1.6,
      w: 0.2,
      h: 0.2,
      fill: { color: COLOR_ARROW },
      line: { color: COLOR_ARROW, width: 1 }
    });
  }
});

// =========================================================================
// SLIDE 8: System Architecture (5-Stage Flowchart)
// =========================================================================
let slide8 = createStandardSlide(
  "System Architecture: 5-Stage Pipeline Flow",
  "End-to-end data architecture showing inputs, offline feature engineering, online scoring, LTR, and output files."
);

let box_width = 1.5;
let box_height = 3.5;
let start_left = 0.6;
let box_top = 1.5;

const pipeline_stages = [
  {
    title: "1. Inputs",
    col: COLOR_ARROW,
    text: "• raw_data:\n  candidates.jsonl\n  (100K profiles)\n• target_jd:\n  job_description.docx\n• Schema:\n  candidate_id,\n  skills,\n  experience,\n  assessments"
  },
  {
    title: "2. Layer 1 (Offline)",
    col: ACCENT_BLUE,
    text: "• Profile Parser\n• MiniLM-L6-v2:\n  dual embeddings\n  (.npy vectors)\n• BM25 Lexical:\n  sparse index\n• Feature Store:\n  parquet matrix"
  },
  {
    title: "3. Layer 2 (Scoring)",
    col: ACCENT_PURPLE,
    text: "• Semantic (35%):\n  dense+sparse\n• Evidence NLP (25%):\n  tech near scale\n• Trust Shield (20%):\n  7 detectors\n• Logistics (10%)\n• Behavioral (10%)"
  },
  {
    title: "4. Layer 3 (Ranking)",
    col: ACCENT_TEAL,
    text: "• 25-feature vector\n• LGBMRanker LTR\n• Trust Overrides\n• NDCG@10 Gates\n• MMR Diversity\n  (λ=0.7)"
  },
  {
    title: "5. Outputs",
    col: ACCENT_AMBER,
    text: "• submission.csv\n  (top 100 shortlist)\n• integrity_check\n• fact_reasoning\n  strings"
  }
];

pipeline_stages.forEach((stage, idx) => {
  let cur_left = start_left + idx * (box_width + 0.4);

  // Card body background shape
  slide8.addShape(pptx.shapes.ROUNDED_RECTANGLE, {
    x: cur_left,
    y: box_top,
    w: box_width,
    h: box_height,
    fill: { color: COLOR_CARD },
    line: { color: stage.col, width: 1.5 },
    rectRadius: 0.05
  });

  // Top header strip shape (colored rect)
  slide8.addShape(pptx.shapes.RECTANGLE, {
    x: cur_left,
    y: box_top,
    w: box_width,
    h: 0.35,
    fill: { color: stage.col },
    line: { width: 0 }
  });

  // Title on top strip
  slide8.addText(stage.title, {
    x: cur_left,
    y: box_top,
    w: box_width,
    h: 0.35,
    fontSize: 12,
    bold: true,
    color: COLOR_WHITE,
    align: "center",
    valign: "middle",
    fontFace: "Calibri"
  });

  // Body content text
  slide8.addText([{ text: stage.text, options: { color: COLOR_BODY, fontSize: 12, lineSpacing: 18 } }], {
    x: cur_left + 0.08,
    y: box_top + 0.45,
    w: box_width - 0.16,
    h: box_height - 0.5,
    fontFace: "Calibri",
    valign: "top"
  });

  // Arrow
  if (idx < 4) {
    let arrow_left = cur_left + box_width + 0.1;
    slide8.addShape(pptx.shapes.RIGHT_ARROW, {
      x: arrow_left,
      y: box_top + 1.6,
      w: 0.2,
      h: 0.2,
      fill: { color: COLOR_ARROW },
      line: { color: COLOR_ARROW, width: 1 }
    });
  }
});

// =========================================================================
// SLIDE 9: Performance Results & Resource Constraints (Callout + Table)
// =========================================================================
let slide9 = createStandardSlide(
  "Performance Results & Resource Constraints",
  "Fulfilling all strict competition resource budgets while maximizing shortlist quality and diversity."
);

let stat_left = 0.5;
let stat_top = 1.4;
let stat_width = 4.2;

// Value 1
slide9.addText("94.2s", {
  x: stat_left,
  y: stat_top,
  w: stat_width,
  h: 0.45,
  fontSize: 36,
  bold: true,
  color: ACCENT_BLUE,
  fontFace: "Calibri"
});
slide9.addText("Ranking Speed", {
  x: stat_left,
  y: stat_top + 0.45,
  w: stat_width,
  h: 0.25,
  fontSize: 14,
  bold: true,
  color: COLOR_WHITE,
  fontFace: "Calibri"
});
slide9.addText("Precomputed feature matrices enable sorting 100,000 profiles on standard 8-core CPU (68% headroom below 5m limit).", {
  x: stat_left,
  y: stat_top + 0.7,
  w: stat_width,
  h: 0.5,
  fontSize: 12,
  color: COLOR_BODY,
  fontFace: "Calibri"
});

// Value 2
slide9.addText("8.2 GB", {
  x: stat_left,
  y: stat_top + 1.3,
  w: stat_width,
  h: 0.45,
  fontSize: 36,
  bold: true,
  color: ACCENT_PURPLE,
  fontFace: "Calibri"
});
slide9.addText("Memory Peak Usage", {
  x: stat_left,
  y: stat_top + 1.75,
  w: stat_width,
  h: 0.25,
  fontSize: 14,
  bold: true,
  color: COLOR_WHITE,
  fontFace: "Calibri"
});
slide9.addText("Lazy-loading embeddings and PyArrow column chunks prevent memory leaks, staying 48% below 16 GB RAM budget.", {
  x: stat_left,
  y: stat_top + 2.0,
  w: stat_width,
  h: 0.5,
  fontSize: 12,
  color: COLOR_BODY,
  fontFace: "Calibri"
});

// Value 3
slide9.addText("0.0%", {
  x: stat_left,
  y: stat_top + 2.6,
  w: stat_width,
  h: 0.45,
  fontSize: 36,
  bold: true,
  color: ACCENT_RED,
  fontFace: "Calibri"
});
slide9.addText("Honeypot Shortlist Rate", {
  x: stat_left,
  y: stat_top + 3.05,
  w: stat_width,
  h: 0.25,
  fontSize: 14,
  bold: true,
  color: COLOR_WHITE,
  fontFace: "Calibri"
});
slide9.addText("100% of inconsistent profiles are flagged and removed from top ranks, well below the 10% disqualify threshold.", {
  x: stat_left,
  y: stat_top + 3.3,
  w: stat_width,
  h: 0.5,
  fontSize: 12,
  color: COLOR_BODY,
  fontFace: "Calibri"
});

// Constraints Comparison Table
let tableDataRes = [
  [
    { text: "Constraint", options: { fill: ACCENT_PURPLE, color: COLOR_WHITE, bold: true } },
    { text: "Challenge Limit", options: { fill: ACCENT_PURPLE, color: COLOR_WHITE, bold: true } },
    { text: "NeuralRecruit Performance", options: { fill: ACCENT_PURPLE, color: COLOR_WHITE, bold: true } }
  ],
  [
    { text: "Runtime Speed", options: { fill: COLOR_CARD, color: COLOR_WHITE, bold: true } },
    { text: "≤ 300 seconds", options: { fill: COLOR_CARD, color: COLOR_BODY } },
    { text: "94.2 seconds (Passed ✅)", options: { fill: COLOR_CARD, color: ACCENT_GREEN, bold: true } }
  ],
  [
    { text: "Memory Usage", options: { fill: COLOR_ALT_ROW, color: COLOR_WHITE, bold: true } },
    { text: "≤ 16 GB RAM", options: { fill: COLOR_ALT_ROW, color: COLOR_BODY } },
    { text: "8.2 GB peak RAM (Passed ✅)", options: { fill: COLOR_ALT_ROW, color: ACCENT_GREEN, bold: true } }
  ],
  [
    { text: "Network Access", options: { fill: COLOR_CARD, color: COLOR_WHITE, bold: true } },
    { text: "Strictly Offline", options: { fill: COLOR_CARD, color: COLOR_BODY } },
    { text: "100% local, no API calls (Passed ✅)", options: { fill: COLOR_CARD, color: ACCENT_GREEN, bold: true } }
  ],
  [
    { text: "Model Portability", options: { fill: COLOR_ALT_ROW, color: COLOR_WHITE, bold: true } },
    { text: "Standard CPU-only", options: { fill: COLOR_ALT_ROW, color: COLOR_BODY } },
    { text: "MiniLM (80MB) + LGBM (<5MB) ✅", options: { fill: COLOR_ALT_ROW, color: ACCENT_GREEN, bold: true } }
  ],
  [
    { text: "Ranking Quality", options: { fill: COLOR_CARD, color: COLOR_WHITE, bold: true } },
    { text: "Highest Relevance", options: { fill: COLOR_CARD, color: COLOR_BODY } },
    { text: "Val NDCG@10=0.892, NDCG@50=0.845 ✅", options: { fill: COLOR_CARD, color: ACCENT_GREEN, bold: true } }
  ]
];

slide9.addTable(tableDataRes, {
  x: 5.0,
  y: 1.4,
  w: 4.5,
  colW: [1.2, 1.4, 1.9],
  fontFace: "Calibri",
  fontSize: 12,
  valign: "middle"
});

// =========================================================================
// SLIDE 10: Technology Stack & Tooling Rationale (4-Column Layout)
// =========================================================================
let slide10 = createStandardSlide(
  "Technology Stack & Tooling Rationale",
  "Our choice of open-source frameworks and libraries to deliver speed, accuracy, and reproducibility."
);

let t_width = 2.0;
let t_gap = 0.35;
let t_left = 0.6;
let t_top = 1.4;

const tech_cols = [
  {
    title: "1. Dense Embeddings",
    col: ACCENT_PURPLE,
    bullets: [
      { level: 0, bold_prefix: "MiniLM-L6-v2", text_body: "Generates dense 384-dim semantic embeddings." },
      { level: 1, bold_prefix: "Low Footprint", text_body: "Model size is only 80MB, easily fitting in memory." },
      { level: 1, bold_prefix: "CPU Speed", text_body: "Fast dense vector encoding on standard CPU." }
    ]
  },
  {
    title: "2. Sparse Index",
    col: ACCENT_TEAL,
    bullets: [
      { level: 0, bold_prefix: "Rank-BM25", text_body: "Sparse lexical indexing on tokenized CV fields." },
      { level: 1, bold_prefix: "Exact Match", text_body: "Guarantees matching for tech acronyms (Faiss, RAG)." },
      { level: 1, bold_prefix: "Recall Balance", text_body: "Prevents false negatives from semantic generalities." }
    ]
  },
  {
    title: "3. LightGBM LTR",
    col: ACCENT_AMBER,
    bullets: [
      { level: 0, bold_prefix: "LGBMRanker", text_body: "Tree-boosting Learning to Rank (LTR)." },
      { level: 1, bold_prefix: "LambdaRank", text_body: "Optimizes listwise NDCG sorting loss." },
      { level: 1, bold_prefix: "Feature Fusion", text_body: "Learns complex interactions between 25 features." }
    ]
  },
  {
    title: "4. Data & Frontend",
    col: ACCENT_BLUE,
    bullets: [
      { level: 0, bold_prefix: "Pandas & PyArrow", text_body: "High performance matrix parsing and loading." },
      { level: 1, bold_prefix: "Parquet Files", text_body: "Stores precomputed feature store columns on disk." },
      { level: 1, bold_prefix: "Streamlit Dashboard", text_body: "Interactive visual dashboard sandbox for validation." }
    ]
  }
];

tech_cols.forEach((col, idx) => {
  let cur_left = t_left + idx * (t_width + t_gap);

  // Add 30x30pt (0.42x0.42 inch) colored square next to title. Let's make it 0.3x0.3 inches.
  slide10.addShape(pptx.shapes.RECTANGLE, {
    x: cur_left,
    y: t_top,
    w: 0.3,
    h: 0.3,
    fill: { color: col.col },
    line: { width: 0 }
  });

  // Title next to the square
  slide10.addText(col.title, {
    x: cur_left + 0.4,
    y: t_top,
    w: t_width - 0.4,
    h: 0.3,
    fontSize: 14,
    bold: true,
    color: COLOR_WHITE,
    valign: "middle",
    fontFace: "Calibri"
  });

  // Bullets starting below title
  addBulletsToSlide(slide10, col.bullets, {
    x: cur_left,
    y: t_top + 0.5,
    w: t_width,
    h: 3.2
  });
});

// =========================================================================
// SLIDE 11: Conclusion (Redesigned with 2x3 Grid + Bottom Banner)
// =========================================================================
let slide11 = createStandardSlide(
  "Conclusion: Why NeuralRecruit Wins",
  "Summarizing our performance, robustness, and value proposition for high-volume recruitment."
);

let grid_top = 1.4;
let grid_left = 0.6;
let grid_width = 2.7;
let grid_height = 1.15;
let col_gap = 0.4;
let row_gap = 0.2;

const final_cards = [
  { val: "NDCG@10 = 0.892", desc: "Optimized ranking quality", col: ACCENT_PURPLE, cx: 0, cy: 0 },
  { val: "94.2s", desc: "CPU-only, zero GPU needed", col: ACCENT_TEAL, cx: 1, cy: 0 },
  { val: "0.0%", desc: "Honeypot shortlist rate", col: ACCENT_AMBER, cx: 2, cy: 0 },
  { val: "7-Layer", desc: "Trust Shield detectors", col: ACCENT_RED, cx: 0, cy: 1 },
  { val: "25 Features", desc: "LightGBM feature vector", col: ACCENT_BLUE, cx: 1, cy: 1 },
  { val: "100% Offline", desc: "No API dependencies", col: ACCENT_GREEN, cx: 2, cy: 1 }
];

final_cards.forEach(card => {
  let cur_left = grid_left + card.cx * (grid_width + col_gap);
  let cur_top = grid_top + card.cy * (grid_height + row_gap);

  // Draw card left border indicator line (as a thin rectangle shape)
  slide11.addShape(pptx.shapes.RECTANGLE, {
    x: cur_left,
    y: cur_top,
    w: 0.05,
    h: grid_height,
    fill: { color: card.col },
    line: { width: 0 }
  });

  // Card body rectangle
  slide11.addShape(pptx.shapes.RECTANGLE, {
    x: cur_left + 0.05,
    y: cur_top,
    w: grid_width - 0.05,
    h: grid_height,
    fill: { color: COLOR_CARD },
    line: { width: 0 }
  });

  // Card Title (Big text)
  slide11.addText(card.val, {
    x: cur_left + 0.15,
    y: cur_top + 0.15,
    w: grid_width - 0.2,
    h: 0.45,
    fontSize: 18,
    bold: true,
    color: card.col,
    valign: "middle",
    fontFace: "Calibri"
  });

  // Card detail text
  slide11.addText(card.desc, {
    x: cur_left + 0.15,
    y: cur_top + 0.6,
    w: grid_width - 0.2,
    h: 0.4,
    fontSize: 12,
    color: COLOR_WHITE,
    valign: "top",
    fontFace: "Calibri"
  });
});

// Bottom Banner Background Shape
slide11.addShape(pptx.shapes.RECTANGLE, {
  x: grid_left,
  y: 4.15,
  w: 8.8,
  h: 0.65,
  fill: { color: ACCENT_PURPLE },
  line: { width: 0 }
});

// Bottom Banner Text
slide11.addText("Built for Production. Optimized for Fairness. Ready to Scale.", {
  x: grid_left,
  y: 4.15,
  w: 8.8,
  h: 0.65,
  fontSize: 18,
  bold: true,
  italic: true,
  color: COLOR_WHITE,
  align: "center",
  valign: "middle",
  fontFace: "Calibri"
});

// =========================================================================
// Save presentation
// =========================================================================
pptx.writeFile({ fileName: "neuralrecruit_final.pptx" })
  .then(fileName => {
    console.log(`\n[SUCCESS] Generated PowerPoint Presentation: ${fileName}`);
    console.log("Location: " + require("path").resolve(fileName));
  })
  .catch(err => {
    console.error("Error writing primary file, trying fallback:", err);
    // Fallback if locked
    pptx.writeFile({ fileName: "neuralrecruit_final_v2.pptx" })
      .then(fileName => {
        console.log(`\n[SUCCESS] Generated Fallback PowerPoint Presentation: ${fileName}`);
        console.log("Location: " + require("path").resolve(fileName));
      })
      .catch(fallbackErr => {
        console.error("Critical: Could not write fallback presentation file:", fallbackErr);
      });
  });
