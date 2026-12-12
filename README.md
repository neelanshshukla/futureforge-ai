# Futureforge AI: AI-Powered Education & Career Intelligence Platform

An AI-driven platform that helps institutions manage students and helps students plan their
admissions, careers, interviews and learning. Built for **Problem Statement 01: AI-Powered
Education & Career Intelligence Platform**.

## Features

| # | Feature | What it does | Endpoint |
|---|---------|--------------|----------|
| 1 | AI Admission Assistant | Answers applicant questions from an admissions knowledge base (optional LLM for natural answers) | `POST /api/admissions/ask` |
| 2 | Student Performance Prediction | Logistic-regression model estimates at-risk probability and names the main risk drivers | `GET /api/students/{id}/insights` |
| 3 | Career Recommendation Engine | Ranks careers by skill coverage and interest match, lists skill gaps | `POST /api/career/recommend` |
| 4 | AI Interview Preparation | Serves role-specific technical and behavioural questions and scores answers with the STAR method | `GET /api/interview/questions`, `POST /api/interview/evaluate` |
| 5 | Smart Student Management | Validated CRUD for student records plus a dashboard with programme and risk summaries | `/api/students`, `/api/dashboard` |
| 6 | AI Resume Analyzer | Parses PDF, DOCX or TXT resumes, scores structure, impact and keywords, and checks role fit | `POST /api/resume/analyze` |
| 7 | Personalized Learning Path Generator | Turns a career's skill gaps into a week-by-week plan within your time budget | `POST /api/learning-path` |

## Tech stack

- **Backend:** Python 3.10 to 3.12, Flask, SQLite
- **ML:** scikit-learn (logistic regression), NumPy
- **Parsing:** pypdf, python-docx
- **Frontend:** HTML, CSS and vanilla JavaScript (no build step)
- **Optional AI:** Anthropic or OpenAI APIs, used only when a key is configured
- **Tests:** pytest

## Quick start

```bash
# 1. Clone and enter the project
git clone https://github.com/<your-team>/<your-project>.git
cd <your-project>

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment (optional; the defaults work offline)
cp .env.example .env

# 5. Run the app
python run.py
```

Open http://127.0.0.1:5000 in your browser.

The SQLite database is created automatically at `instance/students.db` on first run.

### Enabling AI-generated answers (optional)

Edit `.env`:

```env
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=your-key-here
```

or set `LLM_PROVIDER=openai` with `OPENAI_API_KEY`. Without a key, every feature still works
using the deterministic, rule-based logic. The header badge shows which mode is active.

### Run with Docker

```bash
docker build -t futureforge-ai .
docker run -p 5000:5000 futureforge-ai
```

## Running tests

```bash
pytest -q
```

## API overview

All endpoints are prefixed with `/api`.

```
GET    /health
GET    /dashboard
GET    /students                      POST   /students
GET    /students/{id}                 PUT    /students/{id}
DELETE /students/{id}
GET    /students/{id}/insights
POST   /admissions/ask                {"question": "..."}
POST   /career/recommend              {"skills": "...", "interests": "...", "top_n": 3}
POST   /resume/analyze                multipart: file (pdf|docx|txt) and/or text, target_role
GET    /interview/questions?role=&type=&count=
POST   /interview/evaluate            {"answer": "..."}
POST   /learning-path                 {"target_career": "...", "current_skills": "...", "weeks": 12, "hours_per_week": 6}
```

Example:

```bash
curl -X POST http://127.0.0.1:5000/api/career/recommend \
  -H "Content-Type: application/json" \
  -d '{"skills": "python, sql, excel", "interests": "data, business"}'
```

## Project structure

```
.
├── run.py                     # Entry point
├── app/
│   ├── __init__.py            # Application factory
│   ├── config.py              # Environment-based configuration
│   ├── db.py                  # SQLite connection and schema
│   ├── llm.py                 # Optional LLM client with silent fallback
│   ├── routes.py              # REST API blueprint
│   ├── services/              # One module per feature (business logic)
│   ├── data/                  # Career catalogue, FAQ, interview question bank (JSON)
│   ├── templates/index.html   # Single-page UI
│   └── static/                # CSS and JavaScript
├── tests/test_services.py     # Unit and API tests
├── docs/architecture.md       # Architecture overview
├── screenshots/               # UI screenshots for the README and slides
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Design decisions

- **Explainable predictions.** The performance model reports which factors drive each risk
  score and gives targeted suggestions, so advisers can act on the result.
- **Works offline, improves with AI.** Every feature has a deterministic path. The LLM only
  enriches answers and feedback, and failures never break a request.
- **Content as data.** Careers, FAQs and interview questions live in JSON files that non-developers
  can edit.
- **Secure by default.** Secrets come from environment variables, uploads are size-limited, and
  database columns are whitelisted before any SQL is built.

## Limitations and future work

- The performance model is trained on a synthetic dataset for demonstration. Production use
  requires real, consented historical student data and fairness auditing.
- The admission FAQ uses sample content and a sample contact address. Update
  `app/data/admission_faq.json` with your institution's details.
- Authentication and role-based access (admin, faculty, student) are not included yet.
- Future work: calendar integration for deadlines, real course catalogue APIs, and
  speech-based mock interviews.

## Team

<!-- Add team member names and roles here -->
