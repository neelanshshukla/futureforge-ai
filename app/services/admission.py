"""AI admission assistant: retrieves the most relevant FAQ entries for a question."""
import re

from .data import load_json

STOPWORDS = {
    "the", "and", "for", "are", "you", "your", "can", "how", "what", "when", "which", "with",
    "that", "this", "there", "do", "does", "is", "it", "to", "of", "in", "on", "a", "an", "i",
    "my", "me", "we", "our", "be", "or", "if", "at", "by", "from", "any",
}
FALLBACK = (
    "I couldn't find an answer to that in our admissions FAQ. Please contact the "
    "admissions office directly for a personalised answer."
)


def _tokens(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS and len(w) > 1}


def answer(question, top_k=3):
    query = _tokens(question)
    scored = []
    for faq in load_json("admission_faq.json")["faqs"]:
        doc = _tokens(" ".join([faq["question"], *faq.get("tags", [])]))
        overlap = len(query & doc)
        if overlap:
            scored.append((overlap, faq))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    top = scored[:top_k]
    if not top:
        return {"matched": False, "answer": FALLBACK, "matched_question": None,
                "confidence": 0.0, "context": []}

    best_overlap, best = top[0]
    return {
        "matched": True,
        "answer": best["answer"],
        "matched_question": best["question"],
        "confidence": round(min(1.0, best_overlap / max(len(query), 1)), 2),
        "context": [faq for _, faq in top],
    }
