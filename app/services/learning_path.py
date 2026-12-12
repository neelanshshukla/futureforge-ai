"""Personalized learning path: sequences a target career's skill gaps into weekly phases."""
from .career import get_career, normalize, parse_skills


def build_path(target_career, current_skills="", weeks=12, hours_per_week=6.0):
    if weeks < 1 or hours_per_week <= 0:
        raise ValueError("weeks and hours_per_week must be positive")

    career = get_career(target_career)
    if career is None:
        raise ValueError(f"unknown career '{target_career}'")

    have = parse_skills(current_skills)
    required = [normalize(s) for s in career["skills"]]
    gaps = [s for s in required if s not in have][:weeks]  # never plan more skills than weeks

    phases = []
    if gaps:
        base, extra = divmod(weeks, len(gaps))
        start = 1
        for index, skill in enumerate(gaps):
            length = base + (1 if index < extra else 0)
            end = start + length - 1
            phases.append({
                "phase": index + 1,
                "focus": skill,
                "start_week": start,
                "end_week": end,
                "estimated_hours": round(length * hours_per_week, 1),
                "tasks": [
                    f"Learn the core concepts of {skill}",
                    f"Build a small project that uses {skill}",
                    f"Write a short summary of what you learned about {skill}",
                ],
                "resources": [f"Official documentation or a free course on {skill}"],
            })
            start = end + 1
    else:
        phases.append({
            "phase": 1,
            "focus": "Advanced projects and interview preparation",
            "start_week": 1,
            "end_week": weeks,
            "estimated_hours": round(weeks * hours_per_week, 1),
            "tasks": [
                f"Build a portfolio project aligned with {career['title']}",
                "Practise five technical and five behavioural interview questions each week",
            ],
            "resources": career.get("courses", []),
        })

    return {
        "target_career": career["title"],
        "weeks": weeks,
        "hours_per_week": hours_per_week,
        "total_hours": round(weeks * hours_per_week, 1),
        "skills_already_known": sorted(have & set(required)),
        "phases": phases,
        "suggested_courses": career.get("courses", []),
    }
