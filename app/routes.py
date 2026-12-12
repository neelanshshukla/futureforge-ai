"""REST API. Every feature in Problem Statement 01 is exposed under /api."""
from flask import Blueprint, current_app, jsonify, request

from . import llm
from .services import admission, career, interview, learning_path, performance, resume, students

api_bp = Blueprint("api", __name__)


def _error(message, status=400):
    return jsonify({"error": message}), status


def _json():
    return request.get_json(silent=True) or {}


@api_bp.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "llm_enabled": llm.is_enabled(),
        "provider": current_app.config["LLM_PROVIDER"],
    })


# ---------- Smart student management ----------
@api_bp.get("/dashboard")
def dashboard():
    return jsonify(students.dashboard())


@api_bp.get("/students")
def list_students():
    return jsonify(students.list_all())


@api_bp.post("/students")
def create_student():
    try:
        return jsonify(students.create(_json())), 201
    except ValueError as exc:
        return _error(str(exc))


@api_bp.get("/students/<int:student_id>")
def get_student(student_id):
    student = students.get(student_id)
    return jsonify(student) if student else _error("student not found", 404)


@api_bp.put("/students/<int:student_id>")
def update_student(student_id):
    try:
        student = students.update(student_id, _json())
    except ValueError as exc:
        return _error(str(exc))
    return jsonify(student) if student else _error("student not found", 404)


@api_bp.delete("/students/<int:student_id>")
def delete_student(student_id):
    if not students.delete(student_id):
        return _error("student not found", 404)
    return jsonify({"deleted": student_id})


# ---------- Student performance prediction + combined insights ----------
@api_bp.get("/students/<int:student_id>/insights")
def student_insights(student_id):
    student = students.get(student_id)
    if not student:
        return _error("student not found", 404)
    return jsonify({
        "student": {"id": student["id"], "name": student["name"]},
        "performance": performance.predict(student),
        "career_recommendations": career.recommend(student["skills"], student["interests"]),
    })


# ---------- AI admission assistant ----------
@api_bp.post("/admissions/ask")
def ask_admissions():
    question = (_json().get("question") or "").strip()
    if not question:
        return _error("question is required")

    result = admission.answer(question)
    if llm.is_enabled() and result["context"]:
        context = "\n\n".join(f"Q: {f['question']}\nA: {f['answer']}" for f in result["context"])
        generated = llm.generate(
            system=(
                "You are the admissions assistant for a university. Answer using ONLY the FAQ context "
                "provided. If the context does not contain the answer, say so and advise contacting the "
                "admissions office. Be concise."
            ),
            prompt=f"FAQ context:\n{context}\n\nStudent question: {question}",
        )
        if generated:
            result["answer"] = generated
            result["generated_by"] = "llm"
    result.pop("context", None)
    return jsonify(result)


# ---------- Career recommendation engine ----------
@api_bp.post("/career/recommend")
def recommend_careers():
    body = _json()
    if not body.get("skills") and not body.get("interests"):
        return _error("provide skills and/or interests")
    top_n = int(body.get("top_n", 3))
    return jsonify({
        "recommendations": career.recommend(body.get("skills", ""), body.get("interests", ""), top_n=top_n),
    })


# ---------- AI resume analyzer ----------
@api_bp.post("/resume/analyze")
def analyze_resume():
    body = _json()
    target_role = request.form.get("target_role") or body.get("target_role", "")
    upload = request.files.get("file")

    if upload and upload.filename:
        try:
            text = resume.extract_text(upload.filename, upload.read())
        except Exception:  # corrupt or unreadable file of any type
            return _error("could not read the uploaded file; try PDF, DOCX or TXT")
    else:
        text = request.form.get("text") or body.get("text", "")

    if not text.strip():
        return _error("upload a PDF, DOCX or TXT file, or paste resume text")

    report = resume.analyze(text, target_role)
    if llm.is_enabled():
        feedback = llm.generate(
            system="You are an expert career coach. Give exactly 3 specific, actionable resume improvements.",
            prompt=f"Target role: {target_role or 'not specified'}\n\nResume:\n{text[:6000]}",
        )
        if feedback:
            report["ai_feedback"] = feedback
    return jsonify(report)


# ---------- AI interview preparation ----------
@api_bp.get("/interview/questions")
def interview_questions():
    role = request.args.get("role", "general")
    kind = request.args.get("type", "all")
    count = min(request.args.get("count", default=5, type=int), 15)
    return jsonify(interview.get_questions(role, kind, count))


@api_bp.post("/interview/evaluate")
def evaluate_answer():
    return jsonify(interview.evaluate(_json().get("answer", "")))


# ---------- Personalized learning path ----------
@api_bp.post("/learning-path")
def learning_path_route():
    body = _json()
    try:
        plan = learning_path.build_path(
            body.get("target_career", ""),
            body.get("current_skills", ""),
            weeks=int(body.get("weeks", 12)),
            hours_per_week=float(body.get("hours_per_week", 6)),
        )
    except (TypeError, ValueError) as exc:
        return _error(str(exc))
    return jsonify(plan)
