import pytest

from app import create_app
from app.services import admission, career, interview, learning_path, performance, resume


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "DATABASE_PATH": str(tmp_path / "test.db")})
    return app.test_client()


def test_career_recommend_ranks_matching_role_first():
    result = career.recommend("python, sql, pandas, statistics, excel", "data analytics numbers")
    assert result[0]["title"] == "Data Analyst"


def test_interview_rewards_star_answer_over_weak_answer():
    strong = (
        "When our checkout failed during a holiday sale, I was responsible for restoring it. "
        "I built a retry queue and added monitoring, which reduced failed payments by 40% "
        "and recovered 120 orders within a day."
    )
    weak = "I am good at teamwork."
    assert interview.evaluate(strong)["score"] > interview.evaluate(weak)["score"]


def test_performance_ranks_low_performer_as_higher_risk():
    low = {"attendance": 45, "avg_score": 35, "study_hours": 2, "on_time_submissions": 40}
    high = {"attendance": 95, "avg_score": 92, "study_hours": 20, "on_time_submissions": 95}
    assert performance.predict(low)["at_risk_probability"] > performance.predict(high)["at_risk_probability"]


def test_learning_path_covers_gaps_and_all_weeks():
    plan = learning_path.build_path("Data Analyst", "excel", weeks=12, hours_per_week=5)
    focuses = [p["focus"] for p in plan["phases"]]
    assert "excel" not in focuses
    assert "python" in focuses
    assert sum(p["end_week"] - p["start_week"] + 1 for p in plan["phases"]) == 12


def test_resume_detects_sections_contact_and_skills():
    text = (
        "Jane Doe\njane@example.com\nSkills: Python, SQL\n"
        "Experience\nBuilt a dashboard that increased sales by 20%.\n"
        "Projects\nEducation\nB.Tech CSE"
    )
    report = resume.analyze(text, "Data Analyst")
    assert report["contact"]["email"] is True
    assert report["sections"]["experience"] is True
    assert "python" in report["skills_detected"]
    assert report["role_fit"]["role"] == "Data Analyst"


def test_admission_matches_relevant_faq():
    result = admission.answer("What documents do I need?")
    assert result["matched"] is True
    assert "certificate" in result["answer"].lower()


def test_admission_falls_back_when_no_match():
    result = admission.answer("zzzz qqqq")
    assert result["matched"] is False


def test_student_crud_and_insights_api(client):
    payload = {
        "name": "Asha", "email": "asha@example.com", "attendance": 88, "avg_score": 76,
        "study_hours": 12, "on_time_submissions": 90, "skills": "python, sql", "interests": "data analytics",
    }
    created = client.post("/api/students", json=payload)
    assert created.status_code == 201
    student_id = created.get_json()["id"]

    insights = client.get(f"/api/students/{student_id}/insights")
    assert insights.status_code == 200
    assert insights.get_json()["career_recommendations"]

    duplicate = client.post("/api/students", json=payload)
    assert duplicate.status_code == 400

    assert client.delete(f"/api/students/{student_id}").status_code == 200
    assert client.get(f"/api/students/{student_id}").status_code == 404


def test_admission_endpoint(client):
    response = client.post("/api/admissions/ask", json={"question": "What documents are required?"})
    assert response.status_code == 200
    assert "certificate" in response.get_json()["answer"].lower()
