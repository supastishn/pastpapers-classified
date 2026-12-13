import html
import json
import re
import time
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, unquote, urljoin, urlparse
try:
    import cloudscraper
    session = cloudscraper.create_scraper()
    USING_CLOUDSCRAPER = True
except ImportError:
    import requests
    session = requests.Session()
    USING_CLOUDSCRAPER = False
OUTPUT_DIR = Path("papers_PHYS")
DELAY_SECONDS = 1.0
CRAWL_DELAY_SECONDS = 0.6
INCLUDE_MARK_SCHEMES = False
INCLUDE_EXAMINER_REPORTS = False
INCLUDE_SPECIMEN_PAPERS = False
SAVEMYEXAMS_INDEX_URLS = [
    "https://www.savemyexams.com/igcse/physics/edexcel/past-papers/",
    "https://www.savemyexams.com/igcse/physics/edexcel/past-papers/paper-1p/",
    "https://www.savemyexams.com/igcse/physics/edexcel/past-papers/paper-2p/",
]
PEARSON_COURSE_MATERIALS_URLS = [
    "https://qualifications.pearson.com/en/qualifications/edexcel-international-gcses/international-gcse-physics-2017.coursematerials.html",
    "https://qualifications.pearson.com/en/qualifications/edexcel-international-gcses/international-gcse-physics-2017.html",
]
FREEEXAMPAPERS_ROOT_URLS = [
    "https://freeexampapers.com/exam-papers/IGCSE/Physics/Edexcel/",
    "https://freeexampapers.com/exam-papers/IGCSE/Science-(Double-Award)/Edexcel/",
]
PMT_INDEX_URLS = [
    "https://www.physicsandmathstutor.com/past-papers/gcse-physics/edexcel-igcse-paper-1/",
    "https://www.physicsandmathstutor.com/past-papers/gcse-physics/edexcel-igcse-paper-2/",
]
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/128.0.0.0 Safari/537.36"
)
def build_headers(referer: str) -> dict[str, str]:
    return {
        "User-Agent": USER_AGENT,
        "Referer": referer,
    }
def is_cloudflare_response(status_code: int, text_preview: str) -> bool:
    lowered = text_preview.lower()
    if "cloudflare" in lowered or "just a moment" in lowered or "cf-browser-verification" in lowered:
        return True
    return status_code in (403, 503) and ("enable javascript" in lowered or "ray id" in lowered)
def fetch_text(url: str, referer: str) -> tuple[str, str]:
    try:
        resp = session.get(url, headers=build_headers(referer), timeout=30)
        if is_cloudflare_response(resp.status_code, resp.text[:2000]):
            return "cloudflare_blocked", ""
        if resp.status_code != 200:
            return f"http_{resp.status_code}", ""
        return "ok", resp.text
    except Exception as exc:
        print(f"  [ERROR] Failed to fetch {url}: {exc}")
        return "error", ""
def walk_json_strings(node, found_strings: list[str]) -> None:
    if isinstance(node, str):
        found_strings.append(node)
    elif isinstance(node, list):
        for item in node:
            walk_json_strings(item, found_strings)
    elif isinstance(node, dict):
        for value in node.values():
            walk_json_strings(value, found_strings)
def extract_links_from_html(page_html: str, base_url: str) -> tuple[set[str], dict[str, str]]:
    pdf_urls: set[str] = set()
    paper_pages: dict[str, str] = {}
    unescaped = html.unescape(page_html).replace("\\/", "/")
    for href in re.findall(r'href=["\']([^"\'#]+)["\']', unescaped, re.IGNORECASE):
        if "pdf=" in href.lower():
            parsed_href = urlparse(href)
            for q_pdf in parse_qs(parsed_href.query).get("pdf", []):
                decoded = unquote(q_pdf)
                if ".pdf" in decoded.lower():
                    pdf_urls.add(urljoin(base_url, decoded))
        elif urlparse(href).path.lower().endswith(".pdf"):
            pdf_urls.add(urljoin(base_url, href))
    for encoded_pdf in re.findall(r'[?&]pdf=([^"\'\s<>&#]+)', unescaped):
        decoded = unquote(encoded_pdf)
        if ".pdf" in decoded.lower():
            pdf_urls.add(urljoin(base_url, decoded))
    for match in re.findall(r'https?://[^\s"\'<>\\]+\.pdf(?:\?[^\s"\'<>\\]*)?', unescaped, re.IGNORECASE):
        if "pdf=" in match:
            parsed = urlparse(match)
            for q_pdf in parse_qs(parsed.query).get("pdf", []):
                pdf_urls.add(unquote(q_pdf))
        else:
            pdf_urls.add(match)
    for rel_dam_pdf in re.findall(r'/content/dam/pdf/[^\s"\'<>\\]+\.pdf', unescaped, re.IGNORECASE):
        pdf_urls.add(urljoin("https://qualifications.pearson.com", rel_dam_pdf))
    next_data_match = re.search(
        r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
        page_html,
        re.DOTALL | re.IGNORECASE,
    )
    if next_data_match:
        try:
            next_data = json.loads(next_data_match.group(1))
            strings: list[str] = []
            walk_json_strings(next_data, strings)
            for item in strings:
                clean_item = item.replace("\\/", "/")
                if ".pdf" in clean_item.lower():
                    if clean_item.startswith("http"):
                        pdf_urls.add(clean_item)
                    elif clean_item.startswith("/content/dam/"):
                        pdf_urls.add(urljoin("https://qualifications.pearson.com", clean_item))
                ppr_match = re.search(r'(ppr_[A-Za-z0-9]+)', clean_item)
                if ppr_match and "/past-papers/paper/" in clean_item:
                    paper_pages[ppr_match.group(1)] = urljoin(base_url, clean_item)
        except Exception:
            pass
    for ppr_id in re.findall(
        r'(?:https://www\.savemyexams\.com)?/igcse/physics/edexcel/past-papers/paper/(ppr_[A-Za-z0-9]+)/?(?:\?[^"\'\s<>]*)?',
        unescaped,
    ):
        full_ppr_url = (
            f"https://www.savemyexams.com/igcse/physics/edexcel/past-papers/paper/{ppr_id}/"
        )
        paper_pages.setdefault(ppr_id, full_ppr_url)
    for ppr_id, encoded_pdf in re.findall(
        r'(?:https://www\.savemyexams\.com)?/igcse/physics/edexcel/past-papers/paper/(ppr_[A-Za-z0-9]+)/?\?pdf=([^"\'\s<>&#]+)',
        unescaped,
    ):
        decoded_pdf = unquote(encoded_pdf)
        if ".pdf" in decoded_pdf.lower():
            pdf_urls.add(decoded_pdf)
            paper_pages.pop(ppr_id, None)
    return pdf_urls, paper_pages
def canonical_filename(pdf_url: str) -> str:
    raw_name = Path(unquote(urlparse(pdf_url).path)).name
    # PMT repeats filenames between components and specifications.
    path = unquote(urlparse(pdf_url).path)
    pmt = re.search(r'/(New-Spec-)?Paper-([12])/', path, re.I)
    if pmt:
        raw_name = f"{'4ph1' if pmt.group(1) else '4ph0'}_{pmt.group(2)}p_{raw_name}"
    return re.sub(r"\s+", "_", raw_name)

def qualification(name_or_url: str) -> str | None:
    text = unquote(name_or_url).lower()
    for code in ('4ph1', '4ph0', '4420'):
        if re.search(rf'(?<![a-z0-9]){code}(?![a-z0-9])', text):
            return code
    if 'edexcel-igcse/new-spec-paper-' in text:
        return '4ph1'
    if re.search(r'edexcel-igcse/paper-[12]/', text):
        return '4ph0'
    return None
def extract_paper_key(name_or_url: str) -> str | None:
    lower = unquote(name_or_url).lower()
    if "specimen" in lower or "sample" in lower:
        return None
    paper_code = None
    code_match = re.search(r'(?:^|[^a-z0-9])(1pr|2pr|1p|2p)(?:[^a-z0-9]|$)', lower)
    if code_match:
        paper_code = code_match.group(1)
    else:
        pmt_paper_match = re.search(r'paper[-_ ]*([12])(?:[^0-9a-z]|$)', lower)
        if pmt_paper_match:
            base = f"{pmt_paper_match.group(1)}p"
            is_regional = bool(re.search(r'\(r\)|[-_ ]r(?:[-_ .]|$)', lower))
            paper_code = f"{base}r" if is_regional else base
        else:
            legacy_match = re.search(r'4420[-_]([0-9]+[a-z]?)(?:[-_.]|$)', lower)
            if legacy_match:
                paper_code = f"4420_{legacy_match.group(1)}"
    if not paper_code:
        return None
    year = None
    session_name = None
    date_match = re.search(r'(?<!\d)(20\d{2})(0[1-9]|1[0-2])\d{2}(?!\d)', lower)
    if date_match:
        year = date_match.group(1)
        month = int(date_match.group(2))
        if month in (1, 2, 3):
            session_name = "jan"
        elif month in (5, 6, 7):
            session_name = "jun"
        elif month in (10, 11, 12):
            session_name = "nov"
    else:
        month_year_match = re.search(
            r'(jan(?:uary)?|may|jun(?:e)?|oct(?:ober)?|nov(?:ember)?)[-_ ]*(20\d{2}|\d{2})(?!\d)',
            lower,
        )
        year_month_match = re.search(
            r'(?<!\d)(20\d{2})[-_ ]*(jan(?:uary)?|may|jun(?:e)?|oct(?:ober)?|nov(?:ember)?)',
            lower,
        )
        raw_month = None
        raw_year = None
        if month_year_match:
            raw_month, raw_year = month_year_match.group(1), month_year_match.group(2)
        elif year_month_match:
            raw_year, raw_month = year_month_match.group(1), year_month_match.group(2)
        if raw_month and raw_year:
            year = f"20{raw_year}" if len(raw_year) == 2 else raw_year
            if raw_month.startswith("jan"):
                session_name = "jan"
            elif raw_month.startswith(("may", "jun")):
                session_name = "jun"
            elif raw_month.startswith(("oct", "nov")):
                session_name = "nov"
    if not year or not session_name:
        return None
    spec = qualification(name_or_url)
    if not spec:
        return None
    if '(r)' in lower and not paper_code.endswith('r'):
        paper_code += 'r'
    return f"{spec}_{year}_{session_name}_{paper_code}"
def is_target_physics_pdf(pdf_url: str) -> bool:
    unquoted_url = unquote(pdf_url).lower()
    filename_lower = canonical_filename(pdf_url).lower()
    if not filename_lower.endswith(".pdf"):
        return False
    is_known_code = qualification(pdf_url) is not None
    is_pmt_edexcel_physics = (
        "physicsandmathstutor.com" in unquoted_url
        and "edexcel" in unquoted_url
        and "physics" in unquoted_url
        and "igcse" in unquoted_url
    )
    if not is_known_code and not is_pmt_edexcel_physics:
        return False
    if not INCLUDE_SPECIMEN_PAPERS and ("specimen" in filename_lower or "sample" in filename_lower):
        return False
    excluded_tokens = (
        "equation",
        "formula",
        "spec",
        "sam",
        "guide",
        "errata",
        "data-booklet",
        "teacher",
        "sow",
        "tsm",
        "notes",
        "definition",
    )
    if any(token in filename_lower for token in excluded_tokens):
        return False
    is_mark_scheme = bool(re.search(r"(?:^|[-_ ])(rms|ms|msc)(?:[-_. ]|$)", filename_lower))
    is_examiner_report = bool(re.search(r"(?:^|[-_ ])(pef|er|rep)(?:[-_. ]|$)", filename_lower))
    is_question_paper = bool(re.search(r"(?:^|[-_ ])(que|qp)(?:[-_. ]|$)", filename_lower))
    if is_mark_scheme:
        return INCLUDE_MARK_SCHEMES
    if is_examiner_report:
        return INCLUDE_EXAMINER_REPORTS
    return is_question_paper
def crawl_savemyexams() -> tuple[list[str], bool]:
    discovered_pdfs: list[str] = []
    seen_urls: set[str] = set()
    unresolved_paper_pages: dict[str, str] = {}
    for index_url in SAVEMYEXAMS_INDEX_URLS:
        print(f"[CRAWL]   {index_url}")
        status, body = fetch_text(index_url, "https://www.savemyexams.com/")
        if status == "cloudflare_blocked":
            print(f"[BLOCKED] Cloudflare blocked Save My Exams at {index_url}.")
            return discovered_pdfs, True
        if status == "ok":
            pdfs, paper_pages = extract_links_from_html(body, index_url)
            for pdf in sorted(pdfs):
                if pdf not in seen_urls:
                    seen_urls.add(pdf)
                    discovered_pdfs.append(pdf)
            for ppr_id, page_url in paper_pages.items():
                if not any(ppr_id in existing for existing in seen_urls):
                    unresolved_paper_pages.setdefault(ppr_id, page_url)
        time.sleep(CRAWL_DELAY_SECONDS)
    for ppr_id, paper_page_url in sorted(unresolved_paper_pages.items()):
        if any(ppr_id in existing for existing in seen_urls):
            continue
        print(f"[CRAWL]   {paper_page_url}")
        status, body = fetch_text(paper_page_url, "https://www.savemyexams.com/igcse/physics/edexcel/past-papers/")
        if status == "cloudflare_blocked":
            print(f"[BLOCKED] Cloudflare blocked Save My Exams at {paper_page_url}.")
            return discovered_pdfs, True
        if status == "ok":
            pdfs, _ = extract_links_from_html(body, paper_page_url)
            for pdf in sorted(pdfs):
                if pdf not in seen_urls:
                    seen_urls.add(pdf)
                    discovered_pdfs.append(pdf)
        time.sleep(CRAWL_DELAY_SECONDS)
    return discovered_pdfs, False
def crawl_pearson() -> list[str]:
    discovered_pdfs: list[str] = []
    seen_urls: set[str] = set()
    for url in PEARSON_COURSE_MATERIALS_URLS:
        print(f"[CRAWL]   {url}")
        status, body = fetch_text(url, "https://qualifications.pearson.com/")
        if status == "ok":
            pdfs, _ = extract_links_from_html(body, url)
            for pdf in sorted(pdfs):
                if pdf not in seen_urls:
                    seen_urls.add(pdf)
                    discovered_pdfs.append(pdf)
        elif status == "cloudflare_blocked":
            print(f"[BLOCKED] Cloudflare blocked Pearson at {url}.")
            break
        time.sleep(CRAWL_DELAY_SECONDS)
    return discovered_pdfs
def crawl_freeexampapers() -> list[str]:
    discovered_pdfs: list[str] = []
    seen_urls: set[str] = set()
    visited_dirs: set[str] = set()
    for root_url in FREEEXAMPAPERS_ROOT_URLS:
        queue: list[tuple[str, int]] = [(root_url, 0)]
        while queue:
            current_url, depth = queue.pop(0)
            if current_url in visited_dirs or depth > 2:
                continue
            visited_dirs.add(current_url)
            print(f"[CRAWL]   {current_url}")
            status, body = fetch_text(current_url, root_url)
            if status == "cloudflare_blocked":
                print(f"[BLOCKED] Cloudflare blocked freeexampapers at {current_url}.")
                return discovered_pdfs
            if status == "ok":
                pdfs, _ = extract_links_from_html(body, current_url)
                for pdf in sorted(pdfs):
                    if pdf not in seen_urls:
                        seen_urls.add(pdf)
                        discovered_pdfs.append(pdf)
                for href in re.findall(r'href=["\']([^"\'#?]+/)["\']', html.unescape(body), re.IGNORECASE):
                    subdir_url = urljoin(current_url, href)
                    if (
                        subdir_url.startswith(root_url)
                        and subdir_url not in visited_dirs
                         and "resources/" not in subdir_url.lower()
                         and subdir_url != root_url
                    ):
                        queue.append((subdir_url, depth + 1))
            time.sleep(CRAWL_DELAY_SECONDS)
    return discovered_pdfs
def crawl_pmt() -> list[str]:
    discovered_pdfs: list[str] = []
    seen_urls: set[str] = set()
    for url in PMT_INDEX_URLS:
        print(f"[CRAWL]   {url}")
        status, body = fetch_text(url, "https://www.physicsandmathstutor.com/")
        if status == "ok":
            pdfs, _ = extract_links_from_html(body, url)
            for pdf in sorted(pdfs):
                if pdf not in seen_urls:
                    seen_urls.add(pdf)
                    discovered_pdfs.append(pdf)
        elif status == "cloudflare_blocked":
            print(f"[BLOCKED] Cloudflare blocked PMT at {url}.")
            break
        time.sleep(CRAWL_DELAY_SECONDS)
    return discovered_pdfs
def scan_existing_papers() -> tuple[set[str], set[str]]:
    existing_names: set[str] = set()
    existing_keys: set[str] = set()
    for pdf_path in OUTPUT_DIR.glob("*.pdf"):
        if valid_pdf(pdf_path):
            existing_names.add(pdf_path.name)
            key = extract_paper_key(pdf_path.name)
            if key:
                existing_keys.add(key)
    return existing_names, existing_keys
def download_pdf(pdf_url: str) -> str:
    filename = canonical_filename(pdf_url)
    dest = OUTPUT_DIR / filename
    if dest.exists() and valid_pdf(dest):
        return "exists"
    parsed = urlparse(pdf_url)
    referer = f"{parsed.scheme}://{parsed.netloc}/"
    try:
        with session.get(
            pdf_url,
            headers=build_headers(referer),
            stream=True,
            timeout=30,
        ) as resp:
            chunks = resp.iter_content(chunk_size=8192)
            first_chunk = b""
            for chunk in chunks:
                if chunk:
                    first_chunk = chunk
                    break
            preview = first_chunk.decode("utf-8", errors="ignore")
            if is_cloudflare_response(resp.status_code, preview):
                return "cloudflare_blocked"
            if resp.status_code in (401, 403):
                return "locked"
            if resp.status_code != 200 or not first_chunk.startswith(b"%PDF"):
                return "missing"
            tmp_dest = OUTPUT_DIR / f"{filename}.part"
            with open(tmp_dest, "wb") as f:
                f.write(first_chunk)
                for chunk in chunks:
                    if chunk:
                        f.write(chunk)
            if not valid_pdf(tmp_dest):
                tmp_dest.unlink(missing_ok=True)
                return 'invalid_pdf'
            tmp_dest.rename(dest)
            return "downloaded"
    except Exception as exc:
        print(f"  [ERROR] {filename}: {exc}")
        return "error"
def valid_pdf(path: Path) -> bool:
    try:
        if path.read_bytes()[:4] != b'%PDF':
            return False
        return subprocess.run(['pdfinfo', str(path)], capture_output=True).returncode == 0
    except (OSError, ValueError):
        return False

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    existing_names, existing_keys = scan_existing_papers()
    sme_pdfs, sme_blocked = crawl_savemyexams()
    pearson_pdfs = crawl_pearson()
    freeexam_pdfs = crawl_freeexampapers()
    pmt_pdfs = crawl_pmt()
    ordered_candidates = sme_pdfs + pearson_pdfs + freeexam_pdfs + pmt_pdfs
    selected_downloads: list[tuple[str, str, str | None]] = []
    queued_urls: set[str] = set()
    for pdf_url in ordered_candidates:
        if not is_target_physics_pdf(pdf_url):
            continue
        name = canonical_filename(pdf_url)
        key = extract_paper_key(pdf_url)
        if pdf_url in queued_urls:
            continue
        queued_urls.add(pdf_url)
        selected_downloads.append((name, pdf_url, key))
    if not selected_downloads:
        print(f"\nNo new papers to download. {len(existing_names)} paper(s) already in '{OUTPUT_DIR}/'.")
        if sme_blocked and not USING_CLOUDSCRAPER:
            print("Try installing cloudscraper: pip install cloudscraper")
        return
    print(
        f"\nFound {len(selected_downloads)} new paper(s) to download "
        f"({len(existing_names)} already present). Starting downloads...\n"
    )
    downloaded_count = 0
    outcomes = []
    for filename, pdf_url, key in selected_downloads:
        if key and key in existing_keys:
            outcomes.append(dict(url=pdf_url, key=key, filename=filename, status='equivalent_exists'))
            continue
        status = download_pdf(pdf_url)
        outcomes.append(dict(url=pdf_url, key=key, filename=filename, status=status))
        if status == "downloaded":
            downloaded_count += 1
            if key:
                existing_keys.add(key)
            print(f"[OK]      {filename}")
            time.sleep(DELAY_SECONDS)
        elif status == "exists":
            print(f"[SKIP]    {filename} (already exists)")
        elif status == "locked":
            print(f"[LOCKED]  {filename} (requires Pearson centre login)")
            time.sleep(DELAY_SECONDS)
        elif status == "missing":
            print(f"[MISSING] {filename} (not available)")
            time.sleep(DELAY_SECONDS)
        elif status == "cloudflare_blocked":
            print(f"\n[BLOCKED] Cloudflare blocked request at {filename}.")
            if not USING_CLOUDSCRAPER:
                print("Try installing cloudscraper: pip install cloudscraper")
            else:
                print("Wait a few minutes or increase DELAY_SECONDS and re-run.")
            continue
        else:
            time.sleep(DELAY_SECONDS)
    (OUTPUT_DIR / 'download_manifest.json').write_text(json.dumps(outcomes, indent=2))
    print(f"\nDone! Downloaded {downloaded_count} new paper(s) into '{OUTPUT_DIR}/'.")
if __name__ == "__main__":
    main()
