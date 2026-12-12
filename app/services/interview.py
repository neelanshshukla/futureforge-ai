"""AI interview preparation: question retrieval and rule-based answer scoring (STAR method)."""
import random
import re

from .data import load_json

ROLE_ALIASES = {
    "developer": "software engineer", "swe": "software engineer", "software developer": "software engineer",
    "analyst": "data analyst", "pm": "product manager",
}
STAR = {
    "situation": ["situation", "context", "background", "when ", "during ", "at the time"],
    "task": ["task", "goal", "responsible", "challenge", "needed to", "had to"],
    "action": ["i built", "i implemented", "i led", "i decided", "i designed", "i created",
               "i analyzed", "i organized", "i wrote", "i developed"],
    "result": ["result", "outcome", "resulted", "increased", "reduced", "improved", "saved", "%", "percent"],
}
FEEDBACK = {
    "situation": "Set the scene: describe the context or situation you were in.",
    "task": "State your specific task or goal and what was expected of you.",
    "action": "Explain what YOU did, step by step, using 'I' statements.",
    "result": "Close with a clear, measurable result and what you learned.",
}


def get_questions(role="general", kind="all", count=5):
    bank = load_json("interview_bank.json")
    key = str(role).strip().lower()
    key = ROLE_ALIASES.get(key, key)
    if key not in bank:
        key = "general"

    kinds = ["technical", "behavioral"] if kind == "all" else [kind]
    pool = [{"type": k, "question": q} for k in kinds for q in bank[key].get(k, [])]
    return {"role": key, "questions": random.sample(pool, min(count, len(pool)))}


def evaluate(answer):
    text = (answer or "").strip().lower()
    words = len(text.split())
    if words == 0:
        return {
            "score": 0,
            "star_coverage": {part: False for part in STAR},
            "feedback": ["No answer provided. Aim for roughly 60 to 200 words."],
        }

    coverage = {part: any(p in text for p in patterns) for part, patterns in STAR.items()}
    star_points = sum(coverage.values()) / len(STAR) * 50

    if 60 <= words <= 200:
        length_points = 30
    elif 30 <= words < 60 or 200 < words <= 300:
        length_points = 18
    else:
        length_points = 8

    numbers = len(re.findall(r"\d+(?:\.\d+)?", text))
    specificity_points = min(numbers * 5, 20)

    feedback = [FEEDBACK[part] for part, ok in coverage.items() if not ok]
    if length_points < 30:
        feedback.append("Aim for roughly 60 to 200 words so the answer is complete but concise.")
    if specificity_points < 20:
        feedback.append("Add concrete numbers (team size, percentages, time saved) to make the result credible.")
    if not feedback:
        feedback.append("Strong answer: clear situation, task, action and measurable result.")

    return {
        "score": round(star_points + length_points + specificity_points),
        "star_coverage": coverage,
        "feedback": feedback,
    }
