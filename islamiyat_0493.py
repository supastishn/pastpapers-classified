"""0493-only archive discovery, acquisition, TEXT extraction and reviewed publication."""
import argparse
import concurrent.futures as cf
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, unquote
from paper_scraping import session, download_url
from TEXT import extract_pdf_to_txt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'papers_ISL'
TEXT = ROOT / 'papers_ISL_text'
BASE = 'https://pastpapers.papacambridge.com/'
INDEX = BASE + 'papers/caie/igcse-islamiyat-0493'
NAME = re.compile(r'0493_[swm]\d{2}_qp_(?:0?[12]|[12][123])\.pdf', re.I)

def get(url):
    r = session.get(url, timeout=40)
    r.raise_for_status()
    return r

def acquire():
    OUT.mkdir(exist_ok=True)
    TEXT.mkdir(exist_ok=True)
    pages, failures, urls = {}, [], {}
    def page(url):
        try:
            r = get(url)
            return url, r.text
        except Exception as e:
            return url, {'error': str(e)}
    _, index = page(INDEX)
    if isinstance(index, str):
        pages[INDEX] = index
        links = {BASE + 'papers/caie/' + m for m in re.findall(r'igcse-islamiyat-0493-(?:\d{4}-[^"\'<>\s#]+|may-june-2020)', index)}
        with cf.ThreadPoolExecutor(max_workers=6) as pool:
            for u, h in pool.map(page, sorted(links)):
                if isinstance(h, str): pages[u] = h
                else: failures.append({'url': u, **h})
    else: failures.append({'url': INDEX, **index})
    for u, h in pages.items():
        for name in NAME.findall(unquote(h)):
            urls[name.lower()] = BASE + 'directories/CAIE/CAIE-pastpapers/upload/' + name
    def download(item):
        name, url = item
        path = OUT / name
        rec = {'filename': name, 'url': url}
        try:
            if not path.exists():
                r = get(download_url(name))
                if not r.content.startswith(b'%PDF'): raise ValueError('non-PDF response')
                path.with_suffix('.part').write_bytes(r.content)
                path.with_suffix('.part').replace(path)
            rec.update(status='downloaded', sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        except Exception as e: rec.update(status='blocked_or_missing', error=str(e))
        return rec
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        records = list(pool.map(download, sorted(urls.items())))
    (TEXT/'acquisition.json').write_text(json.dumps({'index_pages': sorted(pages), 'discovered': len(urls), 'archive_failures': failures, 'sources': records}, indent=2))
    print('Discovery:', len(pages), 'pages;', len(records), 'question papers;', sum(r['status']=='downloaded' for r in records), 'downloaded', flush=True)
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        def extract(path):
            dest = TEXT / (path.stem+'.txt')
            if not dest.exists(): dest.write_text(extract_pdf_to_txt(path), encoding='utf-8')
        list(pool.map(extract, sorted(OUT.glob('*.pdf'))))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['acquire'])
    args = parser.parse_args()
    if args.action == 'acquire': acquire()
