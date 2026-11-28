import json
import re
import requests
from pypdf import PdfReader
from google import genai
from google.genai import types
from pydantic import BaseModel
from roles_db import ROLE_TAXONOMY


class RoadmapWeek(BaseModel):
    week: int
    focus_skill: str
    objective: str
    action_items: list[str]
    portfolio_project: str
    estimated_hours: int


class QuizQuestion(BaseModel):
    skill: str
    question: str
    options: list[str]
    correct_index: int
    explanation: str


class CareerPlan(BaseModel):
    career_summary: str
    recommended_roles: list[str]
    roadmap: list[RoadmapWeek]
    verification_quiz: list[QuizQuestion]


def extract_pdf_text(uploaded_file) -> str:
    reader = PdfReader(uploaded_file)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


def fetch_github_signals(username: str) -> dict:
    if not username.strip():
        return {"languages": [], "topics": [], "repo_count": 0}
    url = f"https://api.github.com/users/{username.strip()}/repos?per_page=30&sort=updated"
    try:
        resp = requests.get(url, timeout=8)
        if resp.status_code != 200:
            return {"languages": [], "topics": [], "repo_count": 0}
        repos = resp.json()
        languages = set()
        topics = set()
        for repo in repos:
            if repo.get("language"):
                languages.add(repo["language"])
            for t in repo.get("topics", []):
                topics.add(t)
        return {
            "languages": list(languages),
            "topics": list(topics),
            "repo_count": len(repos),
        }
    except Exception:
        return {"languages": [], "topics": [], "repo_count": 0}


def analyze_skill_gap(profile_text: str, github_data: dict, target_role: str) -> dict:
    combined_corpus = (
        profile_text
        + " "
        + " ".join(github_data.get("languages", []))
        + " "
        + " ".join(github_data.get("topics", []))
    ).lower()

    role_spec = ROLE_TAXONOMY[target_role]
    core_skills = role_spec["core_skills"]

    matched = []
    missing = []
    earned_weight = 0
    total_weight = sum(core_skills.values())

    for skill, weight in core_skills.items():
        tokens = [t.strip().lower() for t in re.split(r"[/&]", skill)]
        found = any(re.search(rf"\b{re.escape(tok)}\b", combined_corpus) for tok in tokens if tok)
        if found:
            matched.append({"skill": skill, "weight": weight})
            earned_weight += weight
        else:
            missing.append({"skill": skill, "weight": weight})

    missing.sort(key=lambda x: x["weight"], reverse=True)
    readiness_score = round((earned_weight / total_weight) * 100, 1) if total_weight else 0.0

    domain_scores = {}
    for domain, skills in role_spec["domains"].items():
        hits = sum(
            1
            for s in skills
            if any(
                re.search(rf"\b{re.escape(tok.strip().lower())}\b", combined_corpus)
                for tok in re.split(r"[/&]", s)
                if tok.strip()
            )
        )
        domain_scores[domain] = round((hits / len(skills)) * 100, 1)

    return {
        "readiness_score": readiness_score,
        "matched": matched,
        "missing": missing,
        "domain_scores": domain_scores,
    }


def generate_ai_plan(
    api_key: str,
    target_role: str,
    profile_text: str,
    github_data: dict,
    gap_result: dict,
    hours_per_week: int,
) -> CareerPlan:
    client = genai.Client(api_key=api_key)
    missing_skills = [m["skill"] for m in gap_result["missing"]]
    matched_skills = [m["skill"] for m in gap_result["matched"]]

    prompt = f"""
    Act as a senior technical career architect.
    Target Role: {target_role}
    Available Study Time: {hours_per_week} hours/week
    Current Readiness Score: {gap_result['readiness_score']}%
    Verified Matched Skills: {matched_skills}
    Prioritized Missing Skills: {missing_skills}
    GitHub Signals: {json.dumps(github_data)}
    Resume Excerpt: {profile_text[:2500]}

    Generate:
    1. A sharp 2-sentence career summary addressing where the student stands.
    2. Three best-fit alternative or adjacent career roles.
    3. A 4-week actionable learning roadmap targeting the highest-weight missing skills, where each week includes concrete action items and a specific resume-worthy portfolio project.
    4. Three multiple-choice technical verification questions (4 options each) testing the student's claimed or target skills.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=CareerPlan,
            temperature=0.3,
        ),
    )
    return CareerPlan.model_validate_json(response.text)
