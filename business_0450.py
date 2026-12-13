"""Indexed acquisition and audited publication for Cambridge IGCSE 0450 only."""
import concurrent.futures as cf
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urljoin
from paper_scraping import session, download_url
from TEXT import extract_pdf_to_txt

ROOT = Path(__file__).resolve().parent
PDF = ROOT / 'papers_BUS'
TXT = ROOT / 'papers_BUS_text'
BASE = 'https://pastpapers.papacambridge.com/'
INDEX = BASE + 'papers/caie/igcse-business-studies-0450'
TOPICS = ['Understanding business activity', 'People in business', 'Marketing',
          'Operations management', 'Financial information and decisions',
          'External influences on business activity']

def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n')

def acquire():
    PDF.mkdir(exist_ok=True)
    TXT.mkdir(exist_ok=True)
    def fetch_index(url):
        r = session.get(url, timeout=45)
        r.raise_for_status()
        html = r.text
        return url, html
    _, html = fetch_index(INDEX)
    links = sorted({urljoin(BASE, h) for h in re.findall(r'href=[\"\']([^\"\']+)', html)
                    if re.fullmatch(r'papers/caie/igcse-business-studies-0450-.+', h)})
    files, indices = {}, []
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(fetch_index, u): u for u in links}
        for f in cf.as_completed(futures):
            try:
                u, text = f.result()
                found = re.findall(r'files=([^\"\'&]+)', text)
                names = []
                for encoded in found:
                    target = unquote(encoded)
                    name = target.rsplit('/', 1)[-1]
                    if re.fullmatch(r'0450_[msw]\d\d_(?:qp|in)_[12]\d?\.pdf', name):
                        files.setdefault(name, {'url': target, 'indices': []})['indices'].append(u)
                        names.append(name)
                indices.append({'url': u, 'files': sorted(set(names))})
            except Exception as e:
                indices.append({'url': futures[f], 'error': str(e)})
    save(TXT / 'archive_index.json', {'source': INDEX, 'indices': indices, 'files': files})
    def download(item):
        name, record = item
        path = PDF / name
        try:
            if not path.exists():
                r = session.get(download_url(name), timeout=60)
                r.raise_for_status()
                if not r.content.startswith(b'%PDF-'):
                    raise ValueError('Response is not PDF')
                path.write_bytes(r.content)
            data = path.read_bytes()
            out = TXT / (path.stem + '.txt')
            if not out.exists():
                out.write_text(extract_pdf_to_txt(path), encoding='utf-8')
            text = out.read_text()
            cover = text.split('--- Page 2 ---')[0]
            verified = bool(re.search(r'BUSINESS\s+STUDIES', cover, re.I) and re.search(r'0450\s*/\s*[12]', cover))
            return dict(record, file=name, sha256=hashlib.sha256(data).hexdigest(),
                        text=str(out.relative_to(ROOT)), cover_verified=verified,
                        cover=cover, status='extracted')
        except Exception as e:
            return dict(record, file=name, status='failed', error=str(e))
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        records = list(pool.map(download, sorted(files.items())))
    save(TXT / 'sources.json', records)
    print(json.dumps({'indexed': len(files), 'extracted': sum(x['status']=='extracted' for x in records),
                      'verified': sum(x.get('cover_verified', False) for x in records)}))

if __name__ == '__main__':
    acquire()
