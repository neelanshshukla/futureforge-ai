# Architecture

Futureforge AI is a Flask application with a JSON REST API and a vanilla-JS single-page
frontend. Business logic lives in `app/services/`, one module per feature, and is kept
free of HTTP concerns so it can be unit tested directly.

```
Browser (index.html + app.js)
        │  fetch /api/*
        ▼
Flask blueprint (app/routes.py)
        │
        ├── services/admission.py     FAQ retrieval (token overlap)
        ├── services/performance.py   scikit-learn logistic regression
        ├── services/career.py        skill-coverage + interest ranking
        ├── services/resume.py        PDF/DOCX/TXT parsing + scoring
        ├── services/interview.py     question bank + STAR scoring
        ├── services/learning_path.py gap analysis to weekly phases
        ├── services/students.py      validated CRUD + dashboard
        │
        ├── llm.py  (optional: Anthropic or OpenAI, falls back silently)
        └── db.py   SQLite (students table)
```

Data: `app/data/*.json` holds the career catalogue, admission FAQ and interview question bank,
so content can be edited without touching code.
