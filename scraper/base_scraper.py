import random
import time
import logging
from typing import Optional
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import REQUEST_DELAY_MIN, REQUEST_DELAY_MAX, MAX_RETRIES, RETRY_WAIT

logger = logging.getLogger(__name__)

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/121.0",
]

try:
    from fake_useragent import UserAgent as _UA
    _ua_gen = _UA()
    def random_ua(): return _ua_gen.random
except Exception:
    def random_ua(): return random.choice(_USER_AGENTS)


class BaseScraper:
    def __init__(self):
        self.session = requests.Session()
        self._robots_cache: dict[str, RobotFileParser] = {}

    def fetch(self, url: str, **kwargs) -> requests.Response:
        self._rate_limit()
        headers = {
            "User-Agent":      random_ua(),
            "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
        }
        return self._fetch_retry(url, headers=headers, **kwargs)

    @retry(
        stop=stop_after_attempt(MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=RETRY_WAIT, max=30),
        retry=retry_if_exception_type(requests.RequestException),
        reraise=True,
    )
    def _fetch_retry(self, url: str, **kw) -> requests.Response:
        r = self.session.get(url, timeout=15, **kw)
        r.raise_for_status()
        return r

    def parse(self, html: str) -> BeautifulSoup:
        return BeautifulSoup(html, "lxml")

    def _rate_limit(self):
        time.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))

    @staticmethod
    def clean_price(raw: str) -> Optional[float]:
        if not raw:
            return None
        filtered = "".join(c for c in raw if c.isdigit() or c in ".,")
        if "," in filtered and "." in filtered:
            filtered = filtered.replace(".", "").replace(",", ".")
        elif "," in filtered:
            filtered = filtered.replace(",", ".")
        try:
            return float(filtered)
        except ValueError:
            return None
