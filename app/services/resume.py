"""AI resume analyzer: parses resume text and scores structure, impact and role fit."""
import io
import re

import docx
from pypdf import PdfReader

from .career import all_known_skills, get_career, normalize

SECTION_PATTERNS = {
    "summary": r"summary|objective|profile",
    "experience": r"experience|work history|employment|internship",
    "education": r"education|academic|degree",
    "skills": r"skills?|technologies|tech stack",
    "projects": r"projects?",
    "certifications": r"certifications?|certificates?|licen[cs]es?|courses",
}
ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "led", "managed", "created", "improved",
    "reduced", "increased", "launched", "analyzed", "automated", "delivered", "optimized",
    "collaborated", "researched", "trained", "deployed", "architected", "mentored", "published",
}
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d[\s-]?){8,}\d")
LINKEDIN_RE = re.compile(r"linkedin\.com/in/", re.IGNORECASE)
METRIC_RE = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|percent|x\b|k\b|m\b|million|users|customers|students|hours|days)",
    re.IGNORECASE,
)


def extract_text(filename, data):
    name = filename.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if name.endswith(".docx"):
        document = docx.Document(io.BytesIO(data))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)
    return data.decode("utf-8", errors="ignore")


def analyze(text, target_role=""):
    lower = text.lower()
    words = len(text.split())

    contact = {
        "email": bool(EMAIL_RE.search(text)),
        "phone": bool(PHONE_RE.search(text)),
        "linkedin": bool(LINKEDIN_RE.search(text)),
    }
    sections = {name: bool(re.search(rf"\b(?:{pattern})\b", lower))
                for name, pattern in SECTION_PATTERNS.items()}
    verbs = sum(1 for word in re.findall(r"[a-z]+", lower) if word in ACTION_VERBS)
    metrics = len(METRIC_RE.findall(lower))
    skills_detected = sorted(
        skill for skill in all_known_skills()
        if re.search(rf"(?<![a-z]){re.escape(skill)}(?![a-z])", lower)
    )

    contact_points = 5 * sum(contact.values())               # max 15
    section_points = 5 * sum(sections.values())              # max 30
    verb_points = min(verbs * 2, 20)                         # max 20
    metric_points = min(metrics * 4, 20)                     # max 20
    length_points = 15 if 300 <= words <= 800 else 8 if words >= 150 else 3  # max 15
    score = contact_points + section_points + verb_points + metric_points + length_points

    role_fit = None
    career = get_career(target_role) if target_role else None
    if career:
        required = {normalize(s) for s in career["skills"]}
        present = required & set(skills_detected)
        role_fit = {
            "role": career["title"],
            "match_percent": round(100 * len(present) / len(required)),
            "missing_skills": sorted(required - present),
        }

    suggestions = []
    if not contact["email"]:
        suggestions.append("Add a professional email address in the header.")
    if not sections["experience"]:
        suggestions.append("Add an Experience section; internships and volunteer work count.")
    if not sections["projects"]:
        suggestions.append("Add a Projects section with 2 to 3 relevant projects.")
    if not sections["skills"]:
        suggestions.append("Add a Skills section so recruiters and ATS software can find keywords.")
    if verbs < 5:
        suggestions.append("Start bullet points with strong action verbs such as built, led or improved.")
    if metrics < 3:
        suggestions.append("Quantify achievements, for example 'reduced load time by 30%'.")
    if words < 300:
        suggestions.append("The resume looks short; expand project and experience details.")
    elif words > 800:
        suggestions.append("Trim the resume to one or two pages.")
    if role_fit and role_fit["missing_skills"]:
        suggestions.append(
            f"For {role_fit['role']}, add or demonstrate: {', '.join(role_fit['missing_skills'][:4])}."
        )

    return {
        "score": score,
        "word_count": words,
        "contact": contact,
        "sections": sections,
        "action_verbs_found": verbs,
        "quantified_achievements": metrics,
        "skills_detected": skills_detected,
        "role_fit": role_fit,
        "suggestions": suggestions or ["Strong resume structure. Tailor keywords for each application."],
    }
