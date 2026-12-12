"""Deterministic resume analysis; no external AI service required."""
import math
import re
from collections import Counter
from io import BytesIO
from pypdf import PdfReader
from docx import Document

SKILLS = {
    'Python': ('python',), 'Java': ('java',), 'JavaScript': ('javascript', 'js'),
    'TypeScript': ('typescript',), 'C++': ('c++',), 'C#': ('c#',), 'SQL': ('sql',),
    'MySQL': ('mysql',), 'PostgreSQL': ('postgresql', 'postgres'), 'MongoDB': ('mongodb',),
    'Git': ('git', 'github'), 'Linux': ('linux',), 'Docker': ('docker',),
    'Kubernetes': ('kubernetes', 'k8s'), 'AWS': ('aws', 'amazon web services'),
    'Azure': ('azure',), 'FastAPI': ('fastapi',), 'Flask': ('flask',),
    'Django': ('django',), 'REST APIs': ('rest api', 'rest apis', 'restful api', 'restful apis'),
    'React': ('react', 'reactjs'), 'HTML': ('html',), 'CSS': ('css',),
    'Machine Learning': ('machine learning',), 'NLP': ('nlp', 'natural language processing'),
    'Computer Vision': ('computer vision', 'opencv'), 'PyTorch': ('pytorch',),
    'TensorFlow': ('tensorflow',), 'Pandas': ('pandas',), 'NumPy': ('numpy',),
    'Excel': ('excel',), 'Power BI': ('power bi',), 'Tableau': ('tableau',),
    'Testing': ('testing', 'pytest', 'unit tests', 'unit testing'),
    'OOP': ('oop', 'object oriented programming', 'object-oriented programming'),
    'DSA': ('dsa', 'data structures and algorithms'),
    'Embedded Systems': ('embedded systems', 'embedded system'),
    'MATLAB': ('matlab',), 'Arduino': ('arduino',), 'Raspberry Pi': ('raspberry pi',),
    'Electronics': ('electronics',), 'PCB Design': ('pcb design',),
    'Communication': ('communication',), 'Leadership': ('leadership',),
    'Problem Solving': ('problem solving', 'problem-solving'),
    'Project Management': ('project management',), 'Teamwork': ('teamwork',),
    'CI/CD': ('ci/cd', 'continuous integration'), 'Networking': ('networking',),
}
STOP = set('a an the is are was were be been being to of in on at by for with from as and or but not this that these those it its we our you your they their he she will would can could should may must have has had do does did about into over under up out also such than then so all any each more most other role roles job description required preferred requirements responsibilities skills experience knowledge ability strong years year work working using including based looking candidate company team'.split())
HEADINGS = {
    'Education': ('education', 'academic background', 'academic qualifications'),
    'Skills': ('skills', 'technical skills', 'core skills', 'technical competencies'),
    'Experience': ('experience', 'work experience', 'professional experience', 'internships', 'internship experience'),
    'Projects': ('projects', 'academic projects', 'personal projects', 'technical projects'),
    'Summary': ('summary', 'profile', 'objective', 'career objective', 'professional summary'),
}

def extract_text(data: bytes, filename: str) -> str:
    suffix = filename.lower().rsplit('.', 1)[-1]
    try:
        if suffix == 'pdf':
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise ValueError('Password-protected PDFs are not supported.')
            if len(reader.pages) > 30:
                raise ValueError('Please upload a PDF with at most 30 pages.')
            text = '\n'.join(page.extract_text() or '' for page in reader.pages)
        elif suffix == 'docx':
            doc = Document(BytesIO(data))
            parts = [p.text for p in doc.paragraphs]
            parts += [cell.text for table in doc.tables for row in table.rows for cell in row.cells]
            text = '\n'.join(parts)
        elif suffix == 'txt':
            text = data.decode('utf-8-sig')
        else:
            raise ValueError('Use a PDF, DOCX or UTF-8 TXT file.')
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('Could not read the document. Check its format and try again.') from exc
    if not text.strip():
        raise ValueError('No text found. Scanned PDFs need OCR, which this app does not support.')
    return text

def has_phrase(text, phrase):
    return re.search(r'(?<![\w])' + re.escape(phrase) + r'(?![\w])', text, re.IGNORECASE) is not None

def detect_skills(text):
    # Avoid interpreting JavaScript as Java, or C++ as another skill.
    return {name for name, aliases in SKILLS.items() if any(has_phrase(text, a) for a in aliases)}

def tokens(text):
    return [w for w in re.findall(r'[a-z][a-z0-9+#]*(?:-[a-z0-9]+)*', text.lower()) if len(w) > 1 and w not in STOP]

def tfidf_similarity(left, right):
    a, b = Counter(tokens(left)), Counter(tokens(right))
    vocabulary = a.keys() | b.keys()
    va, vb = [], []
    for word in vocabulary:
        df = int(word in a) + int(word in b)
        idf = math.log(3 / (1 + df)) + 1
        va.append(a[word] * idf)
        vb.append(b[word] * idf)
    denom = math.sqrt(sum(x*x for x in va) * sum(y*y for y in vb))
    return min(1.0, sum(x*y for x,y in zip(va,vb)) / denom) if denom else 0.0

def detect_sections(text):
    lines = {line.strip().lower().rstrip(':').strip() for line in text.splitlines()}
    return [name for name, aliases in HEADINGS.items() if any(a in lines for a in aliases)]

def analyze(resume, jd):
    if not resume.strip() or not jd.strip():
        raise ValueError('Both resume and job description must contain text.')
    resume_skills, jd_skills = detect_skills(resume), detect_skills(jd)
    matched, missing = sorted(resume_skills & jd_skills), sorted(jd_skills - resume_skills)
    jd_words = set(tokens(jd)); resume_words = set(tokens(resume))
    coverage = len(jd_words & resume_words) / len(jd_words) if jd_words else 0
    similarity = tfidf_similarity(resume, jd)
    sections = detect_sections(resume)
    required_sections = {'Education', 'Skills', 'Experience', 'Projects'}
    section_ratio = len(required_sections & set(sections)) / len(required_sections)
    # If the skill dictionary cannot detect JD skills, redistribute that weight.
    skill_ratio = len(matched) / len(jd_skills) if jd_skills else None
    weights = {'Skill match': 45, 'Keyword coverage': 25, 'Text similarity': 20, 'Resume structure': 10} if jd_skills else {'Skill match': 0, 'Keyword coverage': 55, 'Text similarity': 35, 'Resume structure': 10}
    ratios = {'Skill match': skill_ratio or 0, 'Keyword coverage': coverage, 'Text similarity': similarity, 'Resume structure': section_ratio}
    breakdown = {key: {'earned': round(weights[key] * ratios[key], 2), 'max': weights[key]} for key in weights}
    score = round(sum(weights[key] * ratios[key] for key in weights))
    tips = []
    if not jd_skills: tips.append('No skills recognized in the job description. Skill coverage is unavailable; the score uses reweighted text metrics.')
    if missing: tips.append('Review these role skills and add evidence only if you genuinely have them: ' + ', '.join(missing))
    if 'Projects' not in sections: tips.append('Consider a clearly labeled Projects section if you have relevant projects.')
    if 'Experience' not in sections: tips.append('Consider a clearly labeled Experience section if applicable.')
    if not re.search(r'\d+(?:\.\d+)?\s*%', resume): tips.append('Where truthful, quantify achievements with numbers or measurable outcomes.')
    tips.append('Treat this score as a heuristic, not a hiring prediction or official ATS result.')
    return {'score': score, 'skill_match_pct': round(skill_ratio * 100, 1) if skill_ratio is not None else None,
            'keyword_coverage_pct': round(coverage * 100, 1), 'similarity_pct': round(similarity * 100, 1),
            'matched_skills': matched, 'missing_skills': missing, 'resume_skills': sorted(resume_skills),
            'sections': sections, 'missing_sections': sorted(required_sections - set(sections)),
            'missing_keywords': [w for w,_ in Counter(tokens(jd)).most_common() if w not in resume_words][:15],
            'breakdown': breakdown, 'tips': tips}
