import pytest
from io import BytesIO
from docx import Document
from analyzer import analyze, detect_skills, extract_text, tfidf_similarity, tokens
from fastapi.testclient import TestClient
from api import app

client = TestClient(app)

def test_java_is_not_javascript():
    assert detect_skills('JavaScript and C++') == {'JavaScript', 'C++'}

def test_score_and_missing_skills():
    result = analyze('Education\nSkills\nPython and SQL', 'Python SQL Docker')
    assert result['matched_skills'] == ['Python', 'SQL']
    assert result['missing_skills'] == ['Docker']
    assert result['skill_match_pct'] == 66.7
    assert 0 <= result['score'] <= 100
    assert sum(d['max'] for d in result['breakdown'].values()) == 100

def test_no_known_skills():
    r = analyze('Education\nWriting articles', 'Writing articles')
    assert r['skill_match_pct'] is None
    assert sum(d['max'] for d in r['breakdown'].values()) == 100

def test_similarity_and_stopwords():
    assert tfidf_similarity('python sql', 'python sql') == pytest.approx(1)
    assert tfidf_similarity('python', 'docker') == 0
    assert tokens('the python and sql') == ['python','sql']

def test_docx_extraction():
    doc = Document(); doc.add_paragraph('Python developer')
    buf = BytesIO(); doc.save(buf)
    assert 'Python developer' in extract_text(buf.getvalue(), 'resume.docx')

def test_health_and_file_api():
    assert client.get('/health').json()['status'] == 'ok'
    r = client.post('/analyze', files={'resume': ('resume.txt', b'Skills\nPython SQL', 'text/plain')}, data={'job_description': 'Python Docker'})
    assert r.status_code == 200
    assert r.json()['missing_skills'] == ['Docker']

def test_api_invalid_input():
    r = client.post('/analyze', files={'resume': ('resume.txt', b'', 'text/plain')}, data={'job_description': 'Python'})
    assert r.status_code == 400

def test_blank_text():
    with pytest.raises(ValueError): analyze(' ', 'Python')
