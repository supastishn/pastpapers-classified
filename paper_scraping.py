"""Shared cloudscraper session and PapaCambridge download URLs."""
from urllib.parse import urlencode

try:
    import cloudscraper
    session = cloudscraper.create_scraper()
    USING_CLOUDSCRAPER = True
except ImportError:
    import requests
    session = requests.Session()
    USING_CLOUDSCRAPER = False

BASE = "https://pastpapers.papacambridge.com/"
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Referer": BASE,
})


def download_url(filename):
    target = BASE + "directories/CAIE/CAIE-pastpapers/upload/" + filename
    return BASE + "download_file.php?" + urlencode({"files": target})
