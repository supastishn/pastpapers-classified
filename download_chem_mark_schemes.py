"""Download mark schemes for every bundled 0620 question paper.

Existing valid PDFs are preserved. Missing/unavailable source files are recorded in
papers_CHEM/mark_scheme_download_report.json for a resumable run.
"""
from __future__ import annotations
import json
import time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
PAPERS = ROOT / 'papers_CHEM'
DELAY_SECONDS = 0.35
URL = 'https://pastpapers.papacambridge.com/directories/CAIE/CAIE-pastpapers/upload/'
ENDPOINT = 'https://pastpapers.papacambridge.com/download_file.php'
HEADERS = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36',
           'Referer': 'https://pastpapers.papacambridge.com/'}


def main():
    session = requests.Session()
    sources = sorted(PAPERS.glob('*_qp_*.pdf'))
    results = {'downloaded': [], 'existing': [], 'missing': [], 'errors': []}
    for index, qp in enumerate(sources, 1):
        name = qp.name.replace('_qp_', '_ms_')
        dest = PAPERS / name
        if dest.is_file() and dest.stat().st_size > 5 and dest.open('rb').read(5) == b'%PDF-':
            results['existing'].append(name)
            continue
        target = URL + name
        try:
            with session.get(ENDPOINT, params={'files': target}, headers=HEADERS, stream=True, timeout=45) as response:
                iterator = response.iter_content(65536)
                first = next(iterator, b'')
                if response.status_code != 200 or not first.startswith(b'%PDF-'):
                    results['missing'].append({'file': name, 'status': response.status_code})
                else:
                    tmp = dest.with_suffix(dest.suffix + '.part')
                    with tmp.open('wb') as out:
                        out.write(first)
                        for chunk in iterator:
                            if chunk: out.write(chunk)
                    tmp.replace(dest)
                    results['downloaded'].append(name)
        except Exception as exc:
            results['errors'].append({'file': name, 'error': str(exc)})
        if index % 25 == 0:
            (PAPERS / 'mark_scheme_download_report.json').write_text(json.dumps(results, indent=2) + '\n')
            print(f'{index}/{len(sources)} papers checked; {len(results["downloaded"])} downloaded; {len(results["missing"])} missing', flush=True)
        time.sleep(DELAY_SECONDS)
    (PAPERS / 'mark_scheme_download_report.json').write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps({k: len(v) for k, v in results.items()}, indent=2))


if __name__ == '__main__':
    main()
