"""Career recommendation engine: ranks careers by skill coverage and interest overlap."""
import re

from .data import load_json

ALIASES = {
    "js": "javascript", "py": "python", "ml": "machine learning", "ai": "machine learning",
    "reactjs": "react", "react.js": "react", "postgres": "sql", "postgresql": "sql",
    "mysql": "sql", "html5": "html", "css3": "css", "dl": "deep learning", "ux": "user experience",
}


def normalize(skill):
    text = str(skill).strip().lower()
    return ALIASES.get(text, text)


def parse_skills(value):
    if isinstance(value, str):
        items = re.split(r"[,;\n]", value)
    else:
        items = list(value or [])
    return {normalize(item) for item in items if str(item).strip()}


def _careers():
    return load_json("careers.json")["careers"]


def get_career(title):
    wanted = str(title).strip().lower()
    for career in _careers():
        if career["title"].lower() == wanted:
            return career
    return None


def all_known_skills():
    return {normalize(s) for career in _careers() for s in career["skills"]}


def recommend(skills, interests="", top_n=3):
    if isinstance(interests, list):
        interests = " ".join(interests)
    have = parse_skills(skills)
    interest_words = set(re.findall(r"[a-z]+", str(interests).lower()))

    results = []
    for career in _careers():
        required = {normalize(s) for s in career["skills"]}
        matched = required & have
        career_words = {w for i in career["interests"] for w in re.findall(r"[a-z]+", i.lower())}

        skill_fit = len(matched) / len(required) if required else 0
        interest_fit = min(len(interest_words & career_words) / 3, 1.0)
        score = round(100 * (0.75 * skill_fit + 0.25 * interest_fit))

        results.append({
            "title": career["title"],
            "description": career["description"],
            "match_score": score,
            "matched_skills": sorted(matched),
            "missing_skills": sorted(required - have),
            "suggested_courses": career.get("courses", []),
        })

    results.sort(key=lambda r: r["match_score"], reverse=True)
    return results[:top_n]
