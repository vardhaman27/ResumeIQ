"""Streamlit frontend: send a resume to the local FastAPI server."""
import json
import os
import requests
import streamlit as st

API = os.getenv('RESUMEIQ_API', 'http://127.0.0.1:8000').rstrip('/')
st.set_page_config(page_title='ResumeIQ', page_icon='📄', layout='wide')
st.title('ResumeIQ')
st.caption('Understand how your resume aligns with a specific job. Local analysis • transparent scoring')
with st.sidebar:
    st.header('How it works')
    st.write('1. Extract text\n2. Detect known skills\n3. Compare keywords and TF-IDF vectors\n4. Calculate a weighted score')
    st.info('This is a heuristic, not an official ATS score. No external AI API is used.')
    try:
        response = requests.get(API + '/health', timeout=2)
        st.write('Backend: ' + ('Connected' if response.ok else 'Unavailable'))
    except requests.RequestException:
        st.warning('Backend unavailable. Start the FastAPI server first.')
with st.form('analysis'):
    left, right = st.columns(2)
    with left:
        upload = st.file_uploader('Resume (PDF, DOCX or TXT; up to 5 MB)', type=['pdf','docx','txt'])
    with right:
        jd = st.text_area('Paste job description', height=210, max_chars=30000)
    submitted = st.form_submit_button('Analyze resume', type='primary')
if submitted:
    st.session_state.pop('result', None)
    if not upload or not jd.strip():
        st.error('Upload a resume and paste a job description.')
    elif upload.size > 5 * 1024 * 1024:
        st.error('Choose a resume under 5 MB.')
    else:
        try:
            with st.spinner('Analyzing resume...'):
                response = requests.post(API + '/analyze', files={'resume': (upload.name, upload.getvalue(), upload.type)}, data={'job_description': jd}, timeout=60)
            if response.ok:
                st.session_state['result'] = response.json()
            else:
                st.error(f'Analysis failed ({response.status_code}): {response.json().get("detail", "Unknown error")}')
        except (requests.RequestException, ValueError):
            st.error('Could not reach the analysis service or read its response. Check the backend terminal.')
if result := st.session_state.get('result'):
    st.divider()
    a,b,c,d = st.columns(4)
    a.metric('Match score', f"{result['score']}/100")
    b.metric('Skill coverage', 'N/A' if result['skill_match_pct'] is None else f"{result['skill_match_pct']}%")
    c.metric('Keyword coverage', f"{result['keyword_coverage_pct']}%")
    d.metric('Text similarity', f"{result['similarity_pct']}%")
    st.progress(result['score'] / 100)
    st.subheader('Where the score comes from')
    for name, detail in result['breakdown'].items():
        if detail['max']:
            st.write(f"{name}: {detail['earned']} / {detail['max']}")
            st.progress(min(1.0, detail['earned'] / detail['max']))
    x,y = st.columns(2)
    with x:
        st.subheader('Matched skills')
        st.write(', '.join(result['matched_skills']) or 'None detected')
        st.subheader('Recognized resume sections')
        st.write(', '.join(result['sections']) or 'None detected')
    with y:
        st.subheader('Missing detected skills')
        st.write(', '.join(result['missing_skills']) or 'None among recognized JD skills')
        st.subheader('Missing keywords')
        st.write(', '.join(result['missing_keywords']) or 'None')
    st.subheader('Recommendations')
    for tip in result['tips']:
        st.write('• ' + tip)
    st.download_button('Download analysis (JSON)', json.dumps(result, indent=2), 'resumeiq-analysis.json', 'application/json')
