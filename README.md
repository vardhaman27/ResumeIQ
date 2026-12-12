# ResumeIQ — Explainable Resume Matching

A standalone Python portfolio project that compares a resume with a job description and explains its matching score. This is a fresh, AI-assisted implementation created for Vardhaman's learning; it does not incorporate source files or Git history from the earlier third-party resume analyzer. Review and understand the code before representing your contribution in an interview.

## Features

- Upload PDF, DOCX or TXT resumes; paste a job description.
- Detect known technical and professional skills, compare keywords and calculate TF-IDF cosine similarity.
- Explain the weighted score and identify missing skills, keywords and standard headings.
- Download a JSON analysis report.
- FastAPI HTTP interface and Streamlit dashboard. No external AI API, database or paid service required.

## Run on Windows (Python 3.11 recommended)

In a terminal opened in this folder:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Terminal 1:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Terminal 2 (same folder):

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --server.maxUploadSize 5 --browser.gatherUsageStats false
```

Dashboard: http://127.0.0.1:8501 | API docs: http://127.0.0.1:8000/docs

## Architecture

`Browser → Streamlit dashboard → POST /analyze → FastAPI → analyzer.py → JSON result → dashboard`

| File | Responsibility |
|---|---|
| `analyzer.py` | File extraction, skill dictionary, tokenization, TF-IDF, score |
| `api.py` | HTTP endpoints and input validation |
| `dashboard.py` | Upload form, metrics, report download |
| `tests/test_analyzer.py` | Unit and API integration tests |

## Scoring

With recognized JD skills: 45% skill coverage + 25% keyword coverage + 20% TF-IDF cosine similarity + 10% section detection. When no JD skills are recognized, weights become 55% keyword coverage, 35% similarity and 10% sections. The analyzer returns the individual earned and maximum scores. It does not claim to reproduce any company's ATS.

## Limitations

This uses a curated skill dictionary and basic exact phrase/heading detection; synonyms and unusual layouts may be missed. TF-IDF is lexical similarity, not deep semantic understanding. Scanned PDFs require OCR, not included. There is no persistence, authentication or LLM integration. Keep the application bound to localhost for personal resumes; do not expose it publicly without reviewing privacy and upload security.

## Learning path

Read `analyze` in `analyzer.py`, then `api.py`, then the request code in `dashboard.py`. Run tests and add a skill alias or a new test yourself. In an interview explain what you learned, what you changed and that the starting implementation was AI-assisted.
