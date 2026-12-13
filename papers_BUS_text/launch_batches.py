"""User-authorized child-session classification batches; outputs are staged separately."""
import json
import os
import subprocess
from pathlib import Path

def api(method, route, body=None):
    args = ['opencode', 'api', method, route]
    if body is not None:
        args += ['--data', json.dumps(body)]
    result = subprocess.run(args, capture_output=True, text=True, check=True)
    value = json.loads(result.stdout)
    return value.get('data', value)

batches = [(2002, 2005), (2006, 2009), (2010, 2013), (2014, 2017),
           (2018, 2021), (2022, 2025), (2026, 2026)]
children = []
for first, last in batches:
    if first == 2002:
        session = 'ses_d932c5de3ffePY6kKk75HzCd6l'
    else:
        child = api('post', '/api/session', {
            'parentID': os.environ['OPENCODE_SESSION_ID'],
            'title': f'Business 0450 content classification {first}-{last}',
            'model': {'providerID': 'xingchi', 'id': 'gpt-6.1-sol'}, 'agent': 'general'})
        session = child['id']
    prompt = f'''You are an explicitly user-requested classification subagent. Own ONLY papers_BUS_text/staging/{first}_{last}.json and optional helpers under a uniquely named staging subdirectory. Read CLASSIFICATION_RULES.md and papers_BUS_text/RESEARCH.md first, plus official syllabus TEXT files in papers_BUS/research. Classify ALL accessible Cambridge IGCSE Business Studies 0450 question papers for {first} through {last} inclusive, using actual full .txt content from papers_BUS_text/0450_*.txt. No PDF model context. Both papers untiered. Do not edit shared app.js/TEXT.py or any other subject, business_0450.py, final CLASSIFIED files, or other batches. Do not spawn more agents.
Read full question text and matching _in_ case-study insert for Paper 2; not keyword automation. Stage incrementally after each paper. Output JSON object with papers array. Each paper: file (txt basename), cover_reference (actual cover identity), case_study_file (matching insert if available), questions array. Each question record: question e.g. Q1(a), topics integers 1..6, status classified/unresolved/retired, evidence concise actual demand quote or paraphrase, rationale current syllabus objective/topic, reference exact Biology-style e.g. 0450/12/M/J/24 Q1(a). Split roman parts when actual separately labelled demands; no invented splits. Preserve historical /01 /02 cover components and actual newer variants. Every actual eligible subquestion must have an outcome, not sample-only. Empty extraction gets paper-level unresolved reason. Old cover_verified flags miss /01 and /02; inspect text covers yourself. No blanket paper assignments, fabricated references or keyword guesses. Current six-topic syllabus in RESEARCH.md; pre-2015 old content must map to a current objective or be unresolved/retired. All text sources and provenance are already available. Complete full assigned year range; final report counts and limitations.'''
    api('post', f'/api/session/{session}/prompt', {'text': prompt})
    children.append({'first': first, 'last': last, 'session': session})
    print(children[-1], flush=True)
Path('papers_BUS_text/batch_sessions.json').write_text(json.dumps(children, indent=2))
