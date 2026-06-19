"""
Family 3 — Trust & Integrity Scorer
Produces FLAGS, not scores. Any strong flag overrides the base score.

7 detectors (per FULL Guide Section 9):
  1. honeypot_flag             — impossible career timelines
  2. title_domain_mismatch     — non-tech title + ML skills
  3. pure_research_flag        — all academic, no production language
  4. title_chaser_flag         — short tenures + escalating seniority
  5. consulting_only_flag      — all career at IT services companies
  6. wrong_domain_flag         — CV/speech/robotics without NLP/IR
  7. skill_assessment_contradiction — claimed proficiency vs test score

Output: dict with flags and a trust_multiplier (0.0–1.0)
"""

from typing import Dict, Any, List, Optional


# ── constants ─────────────────────────────────────────────────────────────────

CONSULTING_COMPANIES = {
    "tcs", "tata consultancy", "infosys", "wipro", "accenture",
    "cognizant", "capgemini", "hcl", "hcl technologies",
    "tech mahindra", "mindtree", "ltimindtree", "lti", "mphasis",
    "hexaware", "niit", "cyient", "persistent systems",
    "l&t infotech", "larsen", "atos", "dxc", "unisys",
}

# Expanded per PDF Section 9 — includes all non-tech titles the guide flags
NON_TECH_TITLES = {
    "hr", "human resource", "human resources", "marketing", "sales",
    "content", "content writer", "recruiter", "recruiting",
    "talent acquisition", "business development", "account manager",
    "customer success", "social media", "copywriter", "copy writer",
    "public relations", "communications", "admin", "administration",
    "finance", "accounting", "accountant", "legal", "compliance",
    "graphic designer", "civil engineer", "civil engineering",
    "operations manager", "operations", "brand design",
    "marketing manager", "sales manager",
}

ML_SKILLS = {
    "machine learning", "deep learning", "neural network", "nlp",
    "natural language processing", "computer vision", "tensorflow",
    "pytorch", "scikit-learn", "transformers", "bert", "gpt",
    "llm", "large language model", "fine-tuning", "rag",
    "retrieval", "ranking", "recommendation", "embedding",
    "faiss", "pinecone", "weaviate", "qdrant", "milvus",
}

RESEARCH_INDUSTRIES = {
    "academic", "academia", "research", "university", "institute",
    "college", "laboratory", "lab", "higher education",
    "education", "teaching",
}

DEPLOYMENT_KEYWORDS = {
    "production", "deployed", "deployment", "users", "scale",
    "serving", "inference", "pipeline", "api", "endpoint",
    "kubernetes", "docker", "aws", "gcp", "azure", "mlops",
}

TITLE_SENIORITY = {
    "intern": 0, "trainee": 0, "fresher": 0,
    "junior": 1, "associate": 1,
    "engineer": 2, "developer": 2, "analyst": 2,
    "senior": 3, "sr": 3,
    "lead": 4, "tech lead": 4,
    "staff": 5, "principal": 5,
    "manager": 6, "director": 7,
    "vp": 8, "head": 7, "chief": 9, "cto": 9,
}

WRONG_DOMAIN_KEYWORDS = {
    "computer vision", "image processing", "object detection", "yolo",
    "opencv", "speech recognition", "speech synthesis", "tts",
    "robotics", "autonomous", "autonomous vehicles", "self-driving",
    "lidar", "slam", "image segmentation", "face recognition",
    "pose estimation",
}

# Right-domain keywords that override wrong-domain if present
RIGHT_DOMAIN_KEYWORDS = {
    "nlp", "natural language", "information retrieval", "search",
    "retrieval", "ranking", "recommendation", "text", "rag",
    "llm", "language model", "transformer", "semantic search",
    "reranking", "re-ranking",
}


class TrustScorer:
    """Detects trust red flags in candidate profiles."""

    # ── Detector 1: Honeypot ──────────────────────────────────────────────────

    @staticmethod
    def detect_honeypot(candidate: Dict[str, Any]) -> Dict[str, Any]:
        """Detect impossible profiles — career timelines that don't add up.

        Checks (per PDF Section 9, hardened):
        1. sum(career_history.duration_months) > years_of_experience * 14
           (allow 20% buffer over 12 months/year = factor 14.4, we use 14)
        2. proficiency=expert with duration_months < 3
        3. Multiple overlapping is_current entries
        4. Senior/Staff/Principal title with < 2 years experience (NEW)
        5. Excessive number of expert-level skills (> 12) (NEW)
        6. Career months sum but 0 reported years of experience (NEW)

        CRITICAL: A single strong signal is enough to flag honeypot.
        """
        flags = []
        critical_flags = []  # Single critical flag = honeypot
        career = candidate.get("career_history", [])
        profile = candidate.get("profile", {})
        skills = candidate.get("skills", [])

        years_exp = float(profile.get("years_of_experience", 0) or 0)
        expected_months_max = years_exp * 14  # 20% buffer per PDF

        # Check 1: total career months >> years_of_experience (with buffer)
        total_career_months = sum(
            job.get("duration_months", 0) or 0 for job in career
        )
        if expected_months_max > 0 and total_career_months > expected_months_max:
            ratio = total_career_months / expected_months_max
            msg = (
                f"career_months({total_career_months}) > "
                f"allowed_max({expected_months_max:.0f}) ratio={ratio:.1f}x"
            )
            if ratio > 1.5:
                critical_flags.append(msg)  # Extreme mismatch = instant flag
            else:
                flags.append(msg)

        # Check 1b: Has career entries but claims 0 years experience
        if years_exp == 0 and total_career_months > 24:
            critical_flags.append(
                f"claims_0_yrs_exp_but_has_{total_career_months}_career_months"
            )

        # Check 2: expert/advanced proficiency with duration < 3 months
        expert_zero_count = 0
        for skill in skills:
            proficiency = str(skill.get("proficiency", "")).lower()
            duration = skill.get("duration_months", 0) or 0
            if proficiency in ("expert", "advanced") and duration < 3:
                expert_zero_count += 1
                flags.append(
                    f"expert_skill_zero_duration: {skill.get('name', '?')} "
                    f"({proficiency}, {duration}mo)"
                )
        # 3+ expert skills with zero duration = honeypot pattern
        if expert_zero_count >= 3:
            critical_flags.append(
                f"mass_expert_claims_zero_duration: {expert_zero_count} skills"
            )

        # Check 3: multiple is_current entries (overlapping jobs)
        current_count = sum(
            1 for job in career if job.get("is_current", False)
        )
        if current_count > 2:
            critical_flags.append(
                f"multiple_overlapping_current: {current_count} concurrent jobs"
            )
        elif current_count > 1:
            flags.append(f"overlapping_current_entries: {current_count}")

        # Check 3b: significant date overlaps in career history
        import datetime
        parsed_intervals = []
        for job in career:
            start_str = job.get("start_date")
            end_str = job.get("end_date")
            is_curr = job.get("is_current", False)
            
            if not start_str:
                continue
            
            try:
                # Format: YYYY-MM-DD or similar ISO format
                start_dt = datetime.date.fromisoformat(start_str)
                if end_str:
                    end_dt = datetime.date.fromisoformat(end_str)
                elif is_curr:
                    end_dt = datetime.date(2026, 6, 19)
                else:
                    end_dt = start_dt
                
                if start_dt <= end_dt:
                    parsed_intervals.append((start_dt, end_dt, job.get("company", ""), job.get("title", "")))
            except Exception:
                pass
        
        for i in range(len(parsed_intervals)):
            for j in range(i + 1, len(parsed_intervals)):
                s1, e1, c1, t1 = parsed_intervals[i]
                s2, e2, c2, t2 = parsed_intervals[j]
                
                # Overlap: max(start) < min(end)
                start_max = max(s1, s2)
                end_min = min(e1, e2)
                
                if start_max < end_min:
                    overlap_days = (end_min - start_max).days
                    if overlap_days > 90:  # More than 3 months of overlap
                        if overlap_days > 365:  # More than 1 year is highly suspicious
                            critical_flags.append(
                                f"extreme_date_overlap: '{t1}' at '{c1}' and '{t2}' at '{c2}' "
                                f"overlap by {overlap_days} days"
                            )
                        else:
                            flags.append(
                                f"date_overlap: '{t1}' at '{c1}' and '{t2}' at '{c2}' "
                                f"overlap by {overlap_days} days"
                            )

        # Check 4: Senior/Staff/Principal title with < 2 years experience (NEW)
        current_title = str(profile.get("current_title", "")).lower()
        senior_keywords = {"senior", "staff", "principal", "lead", "director", "vp", "chief", "cto", "head"}
        has_senior_title = any(kw in current_title for kw in senior_keywords)
        if has_senior_title and years_exp < 2:
            critical_flags.append(
                f"senior_title_insufficient_exp: '{profile.get('current_title')}' "
                f"with only {years_exp} yrs"
            )

        # Check 5: Excessive expert-level skill claims (> 12) (NEW)
        expert_count = sum(
            1 for s in skills
            if str(s.get("proficiency", "")).lower() in ("expert", "advanced")
        )
        if expert_count > 12:
            flags.append(f"excessive_expert_claims: {expert_count} advanced/expert skills")

        # Any critical flag alone = honeypot; OR 2+ regular flags
        is_honeypot = len(critical_flags) >= 1 or len(flags) >= 2

        return {
            "honeypot_flag": 1 if is_honeypot else 0,
            "honeypot_reasons": critical_flags + flags,
        }

    # ── Detector 2: Title-Domain Mismatch ─────────────────────────────────────

    @staticmethod
    def detect_title_domain_mismatch(candidate: Dict[str, Any]) -> float:
        """Non-technical job title but ML-heavy skills list.

        Per PDF: current_title contains HR, Marketing, Content Writer, Sales,
        Recruiter, Accountant, Graphic Designer, Civil Engineer, Operations Manager
        → Score × 0.1 (near-disqualify)
        """
        profile = candidate.get("profile", {})
        skills = candidate.get("skills", [])

        current_title = str(profile.get("current_title", "")).lower()

        # Check if current title is non-technical
        is_non_tech_title = any(nt in current_title for nt in NON_TECH_TITLES)
        if not is_non_tech_title:
            return 0.0

        # Check if skills are ML-heavy
        skill_names = " ".join(
            str(s.get("name", "")).lower() for s in skills
        )
        ml_skill_count = sum(1 for kw in ML_SKILLS if kw in skill_names)

        if ml_skill_count >= 3:
            return 1.0  # Strong mismatch
        elif ml_skill_count >= 1:
            return 0.5  # Moderate mismatch

        # Even without ML skills, a non-tech title for an AI role is a mismatch
        return 0.8

    # ── Detector 3: Pure Research Only ────────────────────────────────────────

    @staticmethod
    def detect_pure_research(candidate: Dict[str, Any]) -> int:
        """ALL career entries in academic/research AND no deployment language.

        Per PDF: ALL career_history entries have industry IN
        (Higher Education, Research, Academia, University) AND
        no description contains deployment keywords → Score = 0.0
        """
        career = candidate.get("career_history", [])
        if not career:
            return 0

        # Check if all industries are research
        industries = [
            str(job.get("industry", "")).lower()
            for job in career if job.get("industry")
        ]
        descriptions = " ".join(
            str(job.get("description", "")).lower() for job in career
        )

        if not industries:
            return 0

        research_count = sum(
            1 for ind in industries
            if any(ri in ind for ri in RESEARCH_INDUSTRIES)
        )

        all_research = research_count == len(industries)
        has_deployment = any(dk in descriptions for dk in DEPLOYMENT_KEYWORDS)

        return 1 if all_research and not has_deployment else 0

    # ── Detector 4: Title Chaser ──────────────────────────────────────────────

    @staticmethod
    def detect_title_chaser(candidate: Dict[str, Any]) -> int:
        """Short tenures + many jobs + escalating seniority titles.

        Per PDF: avg(duration_months) < 18 AND len(career_history) >= 4
        AND title sequence shows escalating seniority
        (Junior→Senior→Staff→Principal by switching companies) → Score × 0.5
        """
        career = candidate.get("career_history", [])
        if len(career) < 4:
            return 0

        durations = [
            job.get("duration_months", 0) or 0 for job in career
        ]
        valid_durations = [d for d in durations if d > 0]
        if not valid_durations:
            return 0

        avg_tenure = sum(valid_durations) / len(valid_durations)
        if avg_tenure >= 18:
            return 0  # Not short enough tenures

        # Check for escalating titles
        titles = [str(job.get("title", "")).lower() for job in career]
        levels = []
        for t in titles:
            best = -1
            for keyword, level in TITLE_SENIORITY.items():
                if keyword in t:
                    best = max(best, level)
            if best >= 0:
                levels.append(best)

        if len(levels) < 3:
            return 0

        # Count upward transitions
        upward = sum(1 for i in range(1, len(levels)) if levels[i] > levels[i - 1])
        if upward >= len(levels) - 1:  # Almost all transitions are upward
            return 1

        return 0

    # ── Detector 5: Consulting Only ───────────────────────────────────────────

    @staticmethod
    def detect_consulting_only(candidate: Dict[str, Any]) -> int:
        """ALL companies in career_history are IT services / consulting.

        Per PDF: ALL companies in {TCS, Infosys, Wipro, Accenture, Cognizant,
        Capgemini, HCL, Tech Mahindra, Hexaware, Mphasis, ...} → Score × 0.6
        """
        career = candidate.get("career_history", [])
        if not career:
            return 0

        companies = [
            str(job.get("company", "")).lower().strip()
            for job in career if job.get("company")
        ]
        if not companies:
            return 0

        consulting_count = sum(
            1 for c in companies
            if any(cc in c for cc in CONSULTING_COMPANIES)
        )

        return 1 if consulting_count == len(companies) else 0

    # ── Detector 6: Wrong Domain ──────────────────────────────────────────────

    @staticmethod
    def detect_wrong_domain(candidate: Dict[str, Any]) -> float:
        """CV/speech/robotics dominates WITHOUT any NLP/IR/retrieval exposure.

        Per PDF: Skills or career industries dominated by Computer Vision,
        Speech Recognition, Robotics, Autonomous Vehicles WITHOUT any of
        NLP, Information Retrieval, Search, Ranking → Score × 0.7
        """
        skills = candidate.get("skills", [])
        career = candidate.get("career_history", [])

        skill_text = " ".join(str(s.get("name", "")).lower() for s in skills)
        career_text = " ".join(
            str(j.get("description", "")).lower() for j in career
        )
        all_text = skill_text + " " + career_text

        wrong_count = sum(1 for kw in WRONG_DOMAIN_KEYWORDS if kw in all_text)
        right_count = sum(1 for kw in RIGHT_DOMAIN_KEYWORDS if kw in all_text)

        if wrong_count >= 3 and right_count <= 1:
            return 1.0  # Strong wrong domain
        elif wrong_count >= 2 and right_count == 0:
            return 0.7
        return 0.0

    # ── Detector 7: Skill Assessment Contradiction ────────────────────────────

    @staticmethod
    def detect_skill_assessment_contradiction(candidate: Dict[str, Any]) -> float:
        """Claimed 'advanced/expert' proficiency but platform assessment < 55.

        Per PDF Section 9: For each skill where proficiency IN (advanced, expert):
        if skill_assessment_scores[skill] < 55 — platform verified the claim is false.
        Proportional penalty per contradicted skill.
        """
        skills = candidate.get("skills", [])
        redrob = candidate.get("redrob_signals", {})
        assessments = redrob.get("skill_assessment_scores", {})

        if not assessments or not skills:
            return 0.0

        contradictions = 0
        total_checked = 0

        for skill in skills:
            name = str(skill.get("name", "")).strip()
            proficiency = str(skill.get("proficiency", "")).lower()

            if proficiency not in ("advanced", "expert"):
                continue

            # Check if there's an assessment score for this skill
            for assess_name, assess_score in assessments.items():
                if (
                    name.lower() in assess_name.lower()
                    or assess_name.lower() in name.lower()
                ):
                    total_checked += 1
                    if assess_score is not None and float(assess_score) < 55:
                        contradictions += 1
                    break

        if total_checked == 0:
            return 0.0

        return round(contradictions / total_checked, 4)

    # ── composite scorer ──────────────────────────────────────────────────────

    def score_candidate(self, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """Run all trust detectors and compute trust_multiplier.

        Per PDF Section 9 penalty rules:
          - honeypot → Score = 0.0 (hard disqualify)
          - pure_research → Score = 0.0 (hard disqualify)
          - title-domain mismatch → Score × 0.1 (near-disqualify)
          - consulting only → Score × 0.6
          - title chaser → Score × 0.5
          - wrong domain → Score × 0.7
          - skill contradiction → proportional penalty

        Returns:
            dict with all flag values and a trust_multiplier (0.0–1.0)
            where 1.0 = fully trusted, 0.0 = disqualified
        """
        honeypot = self.detect_honeypot(candidate)
        title_mismatch = self.detect_title_domain_mismatch(candidate)
        pure_research = self.detect_pure_research(candidate)
        title_chaser = self.detect_title_chaser(candidate)
        consulting_only = self.detect_consulting_only(candidate)
        wrong_domain = self.detect_wrong_domain(candidate)
        skill_contradiction = self.detect_skill_assessment_contradiction(candidate)

        # Compute trust multiplier per PDF penalties
        if honeypot["honeypot_flag"] == 1:
            trust_multiplier = 0.0  # Hard disqualify
        elif pure_research == 1:
            trust_multiplier = 0.0  # Hard disqualify
        else:
            multiplier = 1.0
            if title_mismatch > 0.5:
                multiplier *= 0.1  # PDF: Score × 0.1
            if consulting_only == 1:
                multiplier *= 0.6  # PDF: Score × 0.6
            if title_chaser == 1:
                multiplier *= 0.5  # PDF: Score × 0.5
            if wrong_domain > 0.5:
                multiplier *= 0.7  # PDF: Score × 0.7
            # Skill contradiction: proportional penalty
            if skill_contradiction > 0.5:
                multiplier *= 0.5
            elif skill_contradiction > 0.25:
                multiplier *= 0.7
            elif skill_contradiction > 0:
                multiplier *= 0.85
            trust_multiplier = round(multiplier, 4)

        return {
            "honeypot_flag": honeypot["honeypot_flag"],
            "honeypot_reasons": honeypot["honeypot_reasons"],
            "title_domain_mismatch_score": round(title_mismatch, 4),
            "skill_assessment_contradiction": round(skill_contradiction, 4),
            "consulting_only_flag": consulting_only,
            "pure_research_flag": pure_research,
            "title_chaser_flag": title_chaser,
            "wrong_domain_score": round(wrong_domain, 4),
            "trust_multiplier": trust_multiplier,
        }
