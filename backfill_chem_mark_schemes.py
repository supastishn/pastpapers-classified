"""Backfill Chemistry 0620 mark schemes unavailable from the primary mirror.

Uses direct downloads/alternate mirrors for the 2003/2004/2011 files whose
primary Papacambridge payload is missing or zero-filled. Combined legacy mark
schemes are copied to each paper name they serve so the study page can link
them consistently.
"""
from __future__ import annotations

import json
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
PAPERS = ROOT / 'papers_CHEM'
REPORT = PAPERS / 'mark_scheme_download_report.json'
PAPA = 'https://pastpapers.papacambridge.com/directories/CAIE/CAIE-pastpapers/upload/'
EXAMNOW = 'https://exam.now/api/file/'
CIENOTES = 'https://www.cienotes.com/wp-content/uploads/2018/07/'
HEADERS = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
                         '(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36'}

SINGLE = {
    '0620_w11_ms_11.pdf': EXAMNOW + '0620_w11_ms_11.pdf',
    '0620_w11_ms_12.pdf': EXAMNOW + '0620_w11_ms_12.pdf',
    '0620_w11_ms_13.pdf': EXAMNOW + '0620_w11_ms_13.pdf',
    '0620_w11_ms_31.pdf': EXAMNOW + '0620_w11_ms_31.pdf',
    '0620_w11_ms_32.pdf': EXAMNOW + '0620_w11_ms_32.pdf',
    '0620_w08_ms_03.pdf': PAPA + '0620_w08_ms_3.pdf',
    '0620_w11_ms_21.pdf': CIENOTES + '0620_w11_ms_21.pdf',
    '0620_w11_ms_22.pdf': CIENOTES + '0620_w11_ms_22.pdf',
    '0620_w11_ms_23.pdf': CIENOTES + '0620_w11_ms_23.pdf',
}
COMBINED = {
    '0620_s03_ms_1+2+3+5+6.pdf': ['0620_s03_ms_1.pdf', '0620_s03_ms_2.pdf', '0620_s03_ms_3.pdf',
                                  '0620_s03_ms_5.pdf', '0620_s03_ms_6.pdf'],
    '0620_w03_ms_1+2+3+5+6.pdf': ['0620_w03_ms_1.pdf', '0620_w03_ms_2.pdf', '0620_w03_ms_3.pdf',
                                  '0620_w03_ms_5.pdf', '0620_w03_ms_6.pdf'],
    '0620_s04_ms.pdf': ['0620_s04_ms_1.pdf', '0620_s04_ms_2.pdf', '0620_s04_ms_3.pdf',
                        '0620_s04_ms_5.pdf', '0620_s04_ms_6.pdf'],
    '0620_s08_ms_31+32.pdf': ['0620_s08_ms_3.pdf'],
}


def fetch(url):
    response = requests.get(url, headers=HEADERS, timeout=45)
    if response.status_code != 200 or not response.content.startswith(b'%PDF-'):
        raise RuntimeError(f'{url}: status {response.status_code}')
    return response.content


def main():
    session_results = {'downloaded': [], 'mirrored': []}
    for name, url in SINGLE.items():
        destination = PAPERS / name
        if destination.is_file() and destination.open('rb').read(5) == b'%PDF-':
            continue
        destination.write_bytes(fetch(url))
        session_results['downloaded'].append(name)
    for source, targets in COMBINED.items():
        data = fetch(PAPA + source)
        for name in targets:
            destination = PAPERS / name
            if destination.is_file() and destination.open('rb').read(5) == b'%PDF-':
                continue
            destination.write_bytes(data)
            session_results['mirrored'].append({'file': name, 'source': source})

    missing = []
    existing = []
    for qp in sorted(PAPERS.glob('*_qp_*.pdf')):
        name = qp.name.replace('_qp_', '_ms_')
        path = PAPERS / name
        if path.is_file() and path.stat().st_size > 1000 and path.open('rb').read(5) == b'%PDF-':
            existing.append(name)
        else:
            missing.append({'file': name})
    report = {'downloaded': session_results['downloaded'], 'mirrored': session_results['mirrored'],
              'total_expected': len(existing) + len(missing), 'existing': existing, 'missing': missing}
    REPORT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'downloaded': len(session_results['downloaded']),
                      'mirrored': len(session_results['mirrored']),
                      'total_expected': report['total_expected'],
                      'missing': missing}, indent=2))


if __name__ == '__main__':
    main()
