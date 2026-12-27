"""Download mark schemes for bundled Physics question papers.

Existing valid PDFs are preserved. Sources are Physics & Maths Tutor for the
January/June and November 2021 series, with Pearson/The A Level Physics Tutor
used for the November 2023/2024 papers PMT does not host.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parent
PAPERS = ROOT / 'papers_PHYS'
SOURCES = ROOT / 'papers_PHYS_text/paper_sources.json'
REPORT = PAPERS / 'mark_scheme_download_report.json'
MAPPING = ROOT / 'papers_PHYS_text/mark_scheme_sources.json'

SESSION = {'F/M': 'January', 'M/J': 'June', 'O/N': 'November'}
PMT_BASE = ('https://pmt.physicsandmathstutor.com/download/Physics/GCSE/Past-Papers/'
            'Edexcel-IGCSE/New-Spec-Paper-')
SPECIAL = {
    '4PH1/1P/O/N/23': 'https://thealevelphysicstutor.com/downloads/past-paper-questions/'
                      'past-paper-questions-classification/gcse-physics/edexcel-igcse/'
                      'paper-1-4ph1-1/november-2023/november-2023-mark-scheme.pdf',
    '4PH1/2P/O/N/23': 'https://thealevelphysicstutor.com/downloads/past-paper-questions/'
                      'past-paper-questions-classification/gcse-physics/edexcel-igcse/'
                      'paper-2-4ph1-2/november-2023/november-2023-mark-scheme.pdf',
    '4PH1/1P/O/N/24': 'https://qualifications.pearson.com/content/dam/pdf/International-GCSE/'
                      'Physics/2017/Exam-materials/4ph1-1p-rms-20250123.pdf',
    '4PH1/2P/O/N/24': 'https://qualifications.pearson.com/content/dam/pdf/International-GCSE/'
                      'Physics/2017/Exam-materials/4ph1-2p-rms-20250123.pdf',
}


def mark_scheme_name(question_pdf):
    name = Path(question_pdf).name
    for old, new in (('-que-', '-ms-'), ('_que_', '_ms_'), ('_QP', '_MS'), ('-qp-', '-ms-')):
        if old in name:
            return name.replace(old, new)
    raise ValueError(f'No mark-scheme naming rule for {name}')


def pmt_url(reference):
    code, component, session_first, session_second, year = reference.split('/')
    session = session_first + '/' + session_second
    series = 1 if component.startswith('1') else 2
    regional = ' (R)' if component.endswith('R') else ''
    if code == '4PH0':
        filename = f'{SESSION[session]} 20{year}{regional} MS - Paper {component[:2]} Edexcel Physics IGCSE.pdf'
        return f'{PMT_BASE.replace("New-Spec-", "")}{series}/{quote(filename)}'
    filename = f'{SESSION[session]} 20{year}{regional} MS.pdf'
    return f'{PMT_BASE}{series}/MS/{quote(filename)}'


def valid_pdf(path):
    return path.is_file() and path.stat().st_size > 1000 and path.open('rb').read(5) == b'%PDF-'


def main():
    sources = json.loads(SOURCES.read_text(encoding='utf-8'))
    session = requests.Session()
    session.headers.update({'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                                         '(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36'})
    results = {'downloaded': [], 'existing': [], 'missing': [], 'errors': []}
    mapping = {}
    references = sorted(sources)
    for index, reference in enumerate(references, 1):
        info = sources[reference]
        question_pdf = info['pdf']
        ms_name = mark_scheme_name(question_pdf)
        ms_relative = str(Path(question_pdf).with_name(ms_name))
        url = SPECIAL.get(reference)
        if not url and reference.startswith(('4PH1/', '4PH0/')):
            url = pmt_url(reference)
        if not url and not valid_pdf(ROOT / ms_relative):
            results['missing'].append({'reference': reference, 'file': ms_name,
                                       'status': 'No verified source'})
            continue
        destination = ROOT / ms_relative
        mapping[reference] = {
            'question_pdf': question_pdf,
            'mark_scheme_pdf': ms_relative,
            'source_url': url,
        }
        if valid_pdf(destination):
            results['existing'].append(ms_name)
            continue
        try:
            response = session.get(url, timeout=45)
            if response.status_code == 200 and response.content.startswith(b'%PDF-'):
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(response.content)
                results['downloaded'].append(ms_name)
            else:
                results['missing'].append({'file': ms_name, 'status': response.status_code, 'url': url})
        except Exception as exc:
            results['errors'].append({'file': ms_name, 'error': str(exc), 'url': url})
        if index % 10 == 0:
            REPORT.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
            print(f'{index}/{len(references)} checked; {len(results["downloaded"])} downloaded; '
                  f'{len(results["missing"])} missing', flush=True)
        time.sleep(0.2)
    mapping_out = {
        'subject': 'PHYS',
        'papers': mapping,
        'sha256': {ref: hashlib.sha256((ROOT / row['mark_scheme_pdf']).read_bytes()).hexdigest()
                   for ref, row in mapping.items() if (ROOT / row['mark_scheme_pdf']).is_file()},
    }
    MAPPING.write_text(json.dumps(mapping_out, indent=2) + '\n', encoding='utf-8')
    REPORT.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: len(v) for k, v in results.items()}, indent=2))


if __name__ == '__main__':
    main()
