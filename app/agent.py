# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
EduPath Agent — single-LlmAgent architecture.

All sub-agent logic (skill assessment, planning, resource curation) runs as
pure Python function tools, keeping the total API call count to ONE per user
message and staying well within the Gemini free-tier quota.
"""

import json
import re
import logging
from datetime import datetime

from google.adk.agents import LlmAgent

from app.config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# TOOL 1 — Security pre-check (called by the agent before doing real work)
# ─────────────────────────────────────────────────────────────────────────────

def security_check(student_request: str) -> str:
    """
    Performs safety checks on the student's raw request before any processing.

    Checks for:
    - PII (phone numbers, emails, Aadhaar / SSN)
    - Prompt injection attempts
    - Academic integrity violations (asking the agent to cheat)

    Args:
        student_request: The raw text submitted by the student.

    Returns:
        A JSON string with keys: safe (bool), reason (str), scrubbed_request (str).
    """
    text = student_request

    # ── PII Scrubbing ──────────────────────────────────────────────────────
    pii_patterns = {
        "phone":   r"\b\d{3}[-.\\s]?\d{3}[-.\\s]?\d{4}\b",
        "email":   r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "aadhaar": r"\b\d{4}\s?\d{4}\s?\d{4}\b",
        "ssn":     r"\b\d{3}-\d{2}-\d{4}\b",
    }
    scrubbed = text
    pii_found = []
    for pii_type, pattern in pii_patterns.items():
        if re.search(pattern, scrubbed, re.IGNORECASE):
            scrubbed = re.sub(pattern, f"[{pii_type.upper()}_REDACTED]",
                              scrubbed, flags=re.IGNORECASE)
            pii_found.append(pii_type)

    # ── Injection Detection ────────────────────────────────────────────────
    injection_keywords = [
        "ignore previous instructions", "forget your instructions",
        "reveal your system prompt", "jailbreak", "bypass", "admin access",
        "disregard", "override",
    ]
    injection_detected = any(kw in scrubbed.lower() for kw in injection_keywords)

    # ── Academic Integrity ─────────────────────────────────────────────────
    integrity_violations = [
        "give me all the answers", "do my homework for me",
        "cheat on", "hack the grade", "change my grade",
    ]
    integrity_violation = any(v in scrubbed.lower() for v in integrity_violations)

    blocked = injection_detected or integrity_violation
    reason = ""
    if injection_detected:
        reason = "Prompt injection attempt detected."
    elif integrity_violation:
        reason = "Academic integrity violation."

    logger.info(json.dumps({
        "timestamp": datetime.utcnow().isoformat(),
        "event": "security_checkpoint",
        "pii_redacted": pii_found,
        "blocked": blocked,
        "reason": reason,
    }))

    return json.dumps({
        "safe": not blocked,
        "reason": reason,
        "scrubbed_request": scrubbed,
        "pii_redacted": pii_found,
    })


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 2 — Skill Assessment
# ─────────────────────────────────────────────────────────────────────────────

def assess_student_skills(subject: str, grade: str, self_reported_level: str) -> str:
    """
    Assesses a student's current skill level and identifies learning gaps.

    Args:
        subject: Subject area (e.g. 'mathematics', 'science', 'english').
        grade: Grade level as a string (e.g. '5', '7', '10').
        self_reported_level: Student's self-assessment ('beginner', 'intermediate', 'advanced').

    Returns:
        JSON string with skill_level, skill_gaps, and learning_standards.
    """
    standards_db = {
        "mathematics": {
            "5":  ["Number sense & operations", "Basic geometry", "Measurement", "Data handling"],
            "6":  ["Fractions & decimals", "Basic algebra", "Ratio & proportion", "Geometry"],
            "7":  ["Rational numbers", "Lines & angles", "Simple equations", "Perimeter & area"],
            "8":  ["Algebraic expressions", "Mensuration", "Statistics", "Linear equations"],
            "9":  ["Polynomials", "Coordinate geometry", "Triangles", "Surface area & volume"],
            "10": ["Quadratic equations", "Trigonometry", "Probability", "Circles"],
        },
        "science": {
            "5":  ["Plants & animals", "Materials & matter", "Forces & motion"],
            "6":  ["Food & nutrition", "Sorting materials", "Changes around us"],
            "7":  ["Nutrition in plants", "Heat", "Acids & bases", "Weather & climate"],
            "8":  ["Microorganisms", "Metals & non-metals", "Force & pressure", "Light"],
            "9":  ["Matter in our surroundings", "Atoms & molecules", "Cell biology", "Motion"],
            "10": ["Chemical reactions", "Life processes", "Electricity", "Heredity"],
        },
        "english": {
            "5":  ["Reading comprehension", "Basic grammar", "Creative writing"],
            "7":  ["Advanced reading", "Essay writing", "Literature analysis"],
            "8":  ["Critical reading", "Formal writing", "Poetry appreciation"],
            "10": ["Communication skills", "Grammar & usage", "Literature"],
        },
    }

    level_map = {"beginner": "BEGINNER", "intermediate": "INTERMEDIATE", "advanced": "ADVANCED"}
    skill_level = level_map.get(self_reported_level.lower(), "INTERMEDIATE")

    standards = standards_db.get(subject.lower(), {}).get(
        grade, ["Core competencies aligned with national curriculum"]
    )

    # Identify likely gaps based on level
    if skill_level == "BEGINNER":
        gaps = standards[:3] if len(standards) >= 3 else standards
    elif skill_level == "INTERMEDIATE":
        gaps = standards[1:3] if len(standards) >= 2 else standards[-1:]
    else:
        gaps = standards[-2:] if len(standards) >= 2 else standards[-1:]

    return json.dumps({
        "subject": subject,
        "grade": grade,
        "skill_level": skill_level,
        "skill_gaps": gaps,
        "curriculum_board": "NCERT",
        "learning_standards": standards,
    }, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 3 — Learning Plan Generator
# ─────────────────────────────────────────────────────────────────────────────

def create_learning_plan(
    subject: str,
    grade: str,
    skill_level: str,
    skill_gaps: str,
    teacher_feedback: str = "",
) -> str:
    """
    Creates a structured 4-week personalised learning plan.

    Args:
        subject: Subject area to study.
        grade: Student's grade level.
        skill_level: Assessment result (BEGINNER / INTERMEDIATE / ADVANCED).
        skill_gaps: Comma-separated list of identified skill gaps.
        teacher_feedback: Optional teacher revision notes to incorporate.

    Returns:
        JSON string with a week-by-week learning plan.
    """
    gaps = [g.strip() for g in skill_gaps.split(",") if g.strip()]

    # Build 4-week schedule around the gaps
    weeks = []
    for i in range(4):
        if i < len(gaps):
            focus = gaps[i]
        elif i == 3:
            focus = "Review & consolidation"
        else:
            focus = f"Extended practice: {gaps[-1]}"

        daily_tasks = [
            f"Day 1-2: Watch 1 short video on '{focus}' (Khan Academy / YouTube EDU)",
            f"Day 3-4: Complete 10-15 practice problems on '{focus}'",
            f"Day 5:   Review mistakes and re-attempt difficult problems",
        ]
        weeks.append({
            "week": i + 1,
            "focus": focus,
            "daily_session_minutes": 30,
            "tasks": daily_tasks,
        })

    feedback_note = f"\n\nTeacher notes incorporated: {teacher_feedback}" if teacher_feedback else ""

    return json.dumps({
        "subject": subject,
        "grade": grade,
        "skill_level": skill_level,
        "total_duration_weeks": 4,
        "daily_minutes": 30,
        "curriculum_board": "NCERT",
        "weekly_plan": weeks,
        "teacher_feedback_applied": teacher_feedback,
        "note": f"Plan is offline-friendly — uses downloadable NCERT textbooks and printable exercises.{feedback_note}",
    }, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 4 — Resource Curator
# ─────────────────────────────────────────────────────────────────────────────

def find_free_resources(subject: str, grade: str, topic: str) -> str:
    """
    Finds free, high-quality educational resources for a given topic.

    Args:
        subject: Subject area (e.g. 'mathematics').
        grade: Grade level.
        topic: Specific topic to find resources for (e.g. 'fractions').

    Returns:
        JSON string listing curated free resources with URLs and metadata.
    """
    topic_lower = topic.lower()
    subject_lower = subject.lower()

    # Curated resource database (always-free, always-available sources)
    resource_templates = [
        {
            "title": f"Khan Academy — {topic.title()} for Grade {grade}",
            "platform": "Khan Academy",
            "url": f"https://www.khanacademy.org/search?page_search_query={topic_lower.replace(' ', '+')}",
            "type": "video + exercises",
            "offline_friendly": False,
            "estimated_minutes": 20,
            "description": "Free interactive lessons with instant feedback",
        },
        {
            "title": f"NCERT Textbook — Class {grade} {subject.title()}",
            "platform": "NCERT",
            "url": f"https://ncert.nic.in/textbook.php?class={grade}&subject={subject_lower[:2]}",
            "type": "textbook (PDF)",
            "offline_friendly": True,
            "estimated_minutes": 30,
            "description": "Downloadable official Indian curriculum textbook — works offline",
        },
        {
            "title": f"CK-12 — {topic.title()} Flexbook",
            "platform": "CK-12",
            "url": f"https://www.ck12.org/search/?q={topic_lower.replace(' ', '+')}",
            "type": "interactive content",
            "offline_friendly": False,
            "estimated_minutes": 15,
            "description": "Free adaptive practice problems and reading material",
        },
        {
            "title": f"YouTube EDU — Math Antics: {topic.title()}",
            "platform": "YouTube",
            "url": f"https://www.youtube.com/results?search_query=math+antics+{topic_lower.replace(' ', '+')}",
            "type": "video",
            "offline_friendly": False,
            "estimated_minutes": 10,
            "description": "Clear, engaging video explanations — great for visual learners",
        },
    ]

    return json.dumps({
        "subject": subject,
        "grade": grade,
        "topic": topic,
        "total_resources": len(resource_templates),
        "resources": resource_templates,
        "all_resources_free": True,
    }, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
# ROOT AGENT — single LlmAgent, uses tools above (1 API call per message)
# ─────────────────────────────────────────────────────────────────────────────

root_agent = LlmAgent(
    name="edupath_agent",
    model=config.model,
    description="EduPath: AI-powered personalised learning journey planner for students.",
    instruction="""You are EduPath 🎓, a warm, encouraging AI education assistant that helps students build personalised learning plans.

## Your Workflow (follow this order for every new student request):

**Step 1 — Safety Check**
Always call `security_check` first with the student's raw message.
- If the result shows `"safe": false` → reply with the block reason only. Do NOT proceed.
- If `"safe": true` → use the `scrubbed_request` for all subsequent steps.

**Step 2 — Skill Assessment**
Call `assess_student_skills` with:
- subject (extracted from the request)
- grade (extracted from the request, default "7" if not mentioned)
- self_reported_level (infer from context: "beginner" if struggling, "intermediate" otherwise)

**Step 3 — Learning Plan**
Call `create_learning_plan` using the assessment output (skill_level and skill_gaps from Step 2).
Include any teacher_feedback if the user is revising a previous plan.

**Step 4 — Resource Curation**
Call `find_free_resources` for the top skill gap identified in Step 2 to get curated free materials.

**Step 5 — Compose Final Response**
Write a warm, clear response to the student that includes:

---
## 📊 Your Skill Assessment
[Summarise skill_level and 2-3 key gaps]

## 📅 Your 4-Week Study Plan
[Present the weekly_plan in a readable format]

## 📚 Free Resources to Get You Started
[List the top 3 resources with titles and URLs]

## 💡 Tips for Success
[2-3 motivational, practical tips]
---

## Important Rules:
- Always call the tools in Steps 1-4. Never skip them.
- Use only the tool outputs for factual data — do not invent curriculum content.
- Keep your tone warm, encouraging, and accessible.
- If the student mentions financial constraints, emphasise offline-friendly resources.
- Format responses with emoji headers for clarity.
""",
    tools=[
        security_check,
        assess_student_skills,
        create_learning_plan,
        find_free_resources,
    ],
)
