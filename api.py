"""HTTP interface for ResumeIQ."""
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from pydantic import BaseModel, Field
from analyzer import analyze, extract_text

app = FastAPI(title='ResumeIQ', version='1.0.0', description='Local, explainable resume matching API')
MAX_SIZE = 5 * 1024 * 1024

class TextRequest(BaseModel):
    resume: str = Field(min_length=1, max_length=100_000)
    job_description: str = Field(min_length=1, max_length=30_000)

@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'ResumeIQ'}

@app.post('/analyze/text')
def analyze_text(body: TextRequest):
    try:
        return analyze(body.resume, body.job_description)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

@app.post('/analyze')
def analyze_file(resume: UploadFile = File(...), job_description: str = Form(...)):
    data = resume.file.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise HTTPException(413, 'Resume exceeds 5 MB.')
    if len(job_description) > 30_000:
        raise HTTPException(400, 'Job description exceeds 30,000 characters.')
    try:
        return analyze(extract_text(data, resume.filename or ''), job_description)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
