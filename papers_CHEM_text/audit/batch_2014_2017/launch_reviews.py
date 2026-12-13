import concurrent.futures
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = pathlib.Path(__file__).resolve().parent

def review(year):
    prompt = f'''You are a Chemistry question classification reviewer. Own ONLY papers_CHEM_text/audit/batch_2014_2017/year_{year}/ and scripts inside it. Review ALL inventory sources for exam year {year}, every session and variant. FIRST read CLASSIFICATION_RULES.md, papers_CHEM_text/audit/RESEARCH.md, topics.json, and current syllabus audit/research/697205-2026-2028-syllabus.txt. Inspect Biology CLASSIFIED format without editing it. Inventory is papers_CHEM_text/audit/inventory.json and actual extracted texts audit/sources/*.txt. Read actual eligible question text including MCQ options and theory/practical subparts, not keyword-only mapping. No PDFs in context. Cover-check qualification 0620, session/year and component; audit Core/specimen/wrong identity exclusions. Through 2015 include P1/P3/P5/P6, from 2016 P2/P4/P5/P6. Current syllabus objectives; split disjoint mixed retired/current subquestions. Write records.json, coverage.json, README.md in your owned year directory following RESEARCH.md schema exactly. Every eligible question must be model reviewed with content-specific reason/evidence; explicit unresolved only concrete extraction issues. Complete all eligible sources, not samples. Do not edit any files outside owned year directory. No further delegation. Return counts. You are explicitly authorized as a subagent by user.'''
    with (OUT / f'year_{year}.log').open('w') as log:
        result = subprocess.run(['opencode', 'run', '--format', 'json', '--title', f'CHEM review {year}', prompt], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    return year, result.returncode

if __name__ == '__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(review, range(2014, 2018)):
            print(result, flush=True)
