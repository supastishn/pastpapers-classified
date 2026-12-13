"""Discover advertised 0580 Extended papers, download validated PDFs, extract via TEXT.

No topic assignment is inferred by this acquisition utility. Human/agent reviews
of extracted text are staged separately and merged only after coverage checks.
"""
import concurrent.futures as cf
import hashlib
import html
import json
import re
import time
from pathlib import Path
from urllib.parse import unquote

import requests
from paper_scraping import session, download_url
from TEXT import extract_pdf_to_txt

ROOT = Path(__file__).resolve().parent
PDF = ROOT / 'papers_MATH'
TXT = ROOT / 'papers_MATH_text'
AUDIT = ROOT / 'papers_MATH_research'
BASE = 'https://pastpapers.papacambridge.com/'
INDEX = BASE + 'papers/caie/igcse-mathematics-0580'
NAME = re.compile(r'0580_[msw]\d{2}_qp_(?:0?[24]|[24][123])\.pdf', re.I)


def get(url):
    last = None
    for attempt in range(3):
        try:
            response = session.get(url, timeout=45)
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            last = exc
            time.sleep(attempt + 1)
    raise last


def discover():
    index = get(INDEX).text
    (AUDIT / 'archive_index.html').write_text(index)
    paths = sorted(set(re.findall(r'href=["\'](papers/caie/igcse-mathematics-0580-[^"\']+)', index)))
    paths = [p for p in paths if re.search(r'20\d\d', p) and 'topical' not in p]
    advertised, failures = {}, []

    def page(path):
        url = BASE + path
        try:
            text = unquote(html.unescape(get(url).text))
            filenames = sorted(set(NAME.findall(text)))
            return url, filenames, None
        except Exception as exc:
            return url, [], str(exc)

    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        for url, filenames, error in pool.map(page, paths):
            if error:
                failures.append({'url': url, 'error': error})
            for filename in filenames:
                advertised.setdefault(filename.lower(), []).append(url)
    result = {'index': INDEX, 'session_pages': len(paths), 'page_failures': failures,
              'advertised': advertised, 'checked': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    (AUDIT / 'discovery.json').write_text(json.dumps(result, indent=2))
    return result


def acquire(item):
    filename, pages = item
    dest = PDF / filename
    direct = BASE + 'directories/CAIE/CAIE-pastpapers/upload/' + filename
    record = {'filename': filename, 'advertised_at': pages, 'url': direct}
    try:
        if not dest.exists():
            errors = []
            for url in (download_url(filename), direct):
                try:
                    data = get(url).content
                    if not data.startswith(b'%PDF'):
                        raise ValueError('Non-PDF response')
                    part = dest.with_suffix('.pdf.part')
                    part.write_bytes(data)
                    part.replace(dest)
                    record['url'] = url
                    break
                except Exception as exc:
                    errors.append(str(exc))
            else:
                raise ValueError('; '.join(errors))
        data = dest.read_bytes()
        if not data.startswith(b'%PDF'):
            raise ValueError('Existing file is not PDF')
        component = re.search(r'_qp_(\d+)', filename)[1]
        target = TXT / ('paper' + str(int(component[0]) if len(component) == 2 and component[0] != '0' else int(component))) / (dest.stem + '.txt')
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_text(extract_pdf_to_txt(dest), encoding='utf-8')
        text = target.read_text()
        cover = text.split('--- Page 2 ---')[0]
        # Covers are verified from extracted text; historical covers may list 0580 and 0581.
        valid = bool(re.search(r'0580', cover) and re.search(r'MATHEMATICS', cover, re.I)
                     and re.search(r'Paper\s*[24].*?Extended', cover, re.I | re.S))
        record.update(status='extracted' if valid else 'cover_unresolved', text=str(target.relative_to(ROOT)),
                      sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), cover=cover,
                      paper_calculator='non_calculator' if int(filename[6:8]) >= 25 and component.lstrip('0').startswith('2') else 'calculator_permitted')
    except Exception as exc:
        record.update(status='failed', error=str(exc))
    return record


def main():
    for path in (PDF, TXT, AUDIT):
        path.mkdir(exist_ok=True)
    discovery = discover()
    records = []
    print(f"Discovered {len(discovery['advertised'])} papers", flush=True)
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        for record in pool.map(acquire, sorted(discovery['advertised'].items())):
            records.append(record)
            print(record['filename'], record['status'], flush=True)
            (AUDIT / 'acquisition.json').write_text(json.dumps(records, indent=2))


if __name__ == '__main__':
    main()
