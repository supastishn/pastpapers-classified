import time
from pathlib import Path
try:
    import cloudscraper
    session = cloudscraper.create_scraper()
    USING_CLOUDSCRAPER = True
except ImportError:
    import requests
    session = requests.Session()
    USING_CLOUDSCRAPER = False
SUBJECT_CODE = "0620"
START_YEAR = 2
END_YEAR = 26
OUTPUT_DIR = Path("papers_CHEM")
DELAY_SECONDS = 1.5
SESSIONS = ["m", "s", "w"]
PAPER_CODES = [
    "21",
    "22",
    "23",
    "41",
    "42",
    "43",
    "61",
    "62",
    "63",
    "11",
    "12",
    "13",
    "31",
    "32",
    "33",
    "51",
    "52",
    "53",
    "1",
    "2",
    "3",
    "4",
    "5",
    "6",
    *[
        f"{paper}{variant}"
        for paper in range(1, 7)
        for variant in (1, 2, 3)
    ],
]
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/128.0.0.0 Safari/537.36"
    ),
    "Referer": "https://pastpapers.papacambridge.com/",
}

def eligible_paper_codes(year: int):
    """Keep historical shared papers and exclude the Core-only route."""
    families = {1, 3, 5, 6} if year <= 15 else {2, 4, 5, 6}
    return [code for code in dict.fromkeys(PAPER_CODES) if int(code[0]) in families]

def download_paper(filename: str) -> str:
    dest = OUTPUT_DIR / filename
    if dest.exists() and dest.stat().st_size > 0:
        with dest.open("rb") as existing:
            if existing.read(5) == b"%PDF-":
                return "exists"
        # Preserve an existing unexpected file instead of replacing user data.
        return "invalid_existing"
    file_url = (
        "https://pastpapers.papacambridge.com/"
        f"directories/CAIE/CAIE-pastpapers/upload/{filename}"
    )
    download_endpoint = "https://pastpapers.papacambridge.com/download_file.php"
    try:
        with session.get(
            download_endpoint,
            params={"files": file_url},
            headers=HEADERS,
            stream=True,
            timeout=30,
        ) as resp:
            chunks = resp.iter_content(chunk_size=8192)
            first_chunk = b""
            for chunk in chunks:
                if chunk:
                    first_chunk = chunk
                    break
            if resp.status_code != 200 or not first_chunk.startswith(b"%PDF"):
                preview = first_chunk.decode("utf-8", errors="ignore").lower()
                if (
                    resp.status_code in (403, 503)
                    or "cloudflare" in preview
                    or "just a moment" in preview
                ):
                    return "cloudflare_blocked"
                return "missing"
            tmp_dest = OUTPUT_DIR / f"{filename}.part"
            with open(tmp_dest, "wb") as f:
                f.write(first_chunk)
                for chunk in chunks:
                    if chunk:
                        f.write(chunk)
            tmp_dest.rename(dest)
            return "downloaded"
    except Exception as e:
        print(f"  [ERROR] {filename}: {e}")
        return "error"
def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    downloaded_count = 0
    for year in range(START_YEAR, END_YEAR + 1):
        for sess in SESSIONS:
            for paper_code in eligible_paper_codes(year):
                filename = f"{SUBJECT_CODE}_{sess}{year:02d}_qp_{paper_code}.pdf"
                status = download_paper(filename)
                if status == "downloaded":
                    downloaded_count += 1
                    print(f"[OK]      {filename}")
                    time.sleep(DELAY_SECONDS)
                elif status == "exists":
                    print(f"[SKIP]    {filename} (already exists)")
                elif status == "missing":
                    print(f"[MISSING] {filename} (not available)")
                    time.sleep(DELAY_SECONDS)
                elif status == "invalid_existing":
                    print(f"[INVALID] {filename} (existing file preserved; not a PDF)")
                elif status == "cloudflare_blocked":
                    print(f"\n[BLOCKED] Cloudflare blocked request at {filename}.")
                    if not USING_CLOUDSCRAPER:
                        print("Try installing cloudscraper: pip install cloudscraper")
                    else:
                        print("Wait a few minutes or increase DELAY_SECONDS and re-run.")
                    return
                else:
                    time.sleep(DELAY_SECONDS)
    print(f"\nDone! Downloaded {downloaded_count} new paper(s) into '{OUTPUT_DIR}/'.")
if __name__ == "__main__":
    main()
