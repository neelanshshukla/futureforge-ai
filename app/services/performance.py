"""Student performance prediction: a logistic-regression classifier.

The model is trained on a deterministic synthetic dataset so the project runs
out of the box. To use it in production, replace _training_data() with real
historical student records (same four features, label = dropped out or failed).
"""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["attendance", "avg_score", "study_hours", "on_time_submissions"]
SUGGESTIONS = {
    "attendance": "Attend at least 85% of classes; missed lectures are the fastest way to fall behind.",
    "avg_score": "Schedule weekly revision sessions and ask instructors about your weakest topics.",
    "study_hours": "Aim for 10 to 15 focused study hours per week, split into short daily sessions.",
    "on_time_submissions": "Set a reminder 48 hours before each deadline so work is submitted on time.",
}

_model = None


def _training_data(n=2000, seed=42):
    rng = np.random.default_rng(seed)
    attendance = rng.uniform(40, 100, n)
    avg_score = rng.uniform(30, 100, n)
    study_hours = rng.uniform(0, 30, n)
    on_time = rng.uniform(30, 100, n)

    # Latent academic health combines every feature, plus a little noise.
    health = (
        0.35 * avg_score / 100
        + 0.25 * attendance / 100
        + 0.20 * on_time / 100
        + 0.20 * np.minimum(study_hours / 20, 1)
    )
    health += rng.normal(0, 0.03, n)
    labels = (health < 0.55).astype(int)  # 1 = at risk
    X = np.column_stack([attendance, avg_score, study_hours, on_time])
    return X, labels


def get_model():
    global _model
    if _model is None:
        X, y = _training_data()
        _model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        _model.fit(X, y)
    return _model


def predict(student):
    model = get_model()
    values = np.array([[float(student.get(f) or 0) for f in FEATURES]])
    probability = float(model.predict_proba(values)[0][1])

    # Per-feature contribution to the at-risk logit: positive values push risk up.
    scaled = model.named_steps["standardscaler"].transform(values)[0]
    contributions = model.named_steps["logisticregression"].coef_[0] * scaled
    ranked = sorted(zip(FEATURES, contributions), key=lambda t: t[1], reverse=True)
    drivers = [name for name, value in ranked if value > 0][:2]

    level = "high" if probability >= 0.7 else "medium" if probability >= 0.4 else "low"
    return {
        "at_risk_probability": round(probability, 3),
        "risk_level": level,
        "risk_factors": drivers,
        "suggestions": [SUGGESTIONS[f] for f in drivers]
        or ["Performance indicators look healthy. Keep up the current habits."],
    }
