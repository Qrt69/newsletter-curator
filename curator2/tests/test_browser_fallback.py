"""A site that refuses plain HTTP clients (403) is tried once more with the browser."""
import httpx

from src.email.browser import needs_browser
from src.email.extractor import ContentExtractor

PAGE = "<html><head><title>Een artikel</title></head><body><article>" + "<p>Echte inhoud van het artikel.</p>" * 40 + "</article></body></html>"


class FakeBrowser:
    def __init__(self):
        self.fetched = []

    def fetch_page(self, url):
        self.fetched.append(url)
        return PAGE, None


def _extractor(status):
    browser = FakeBrowser()
    ex = ContentExtractor(browser_fetcher=browser)
    ex._client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(status, text="nee")))
    return ex, browser


def test_403_falls_back_to_browser():
    ex, browser = _extractor(403)
    out = ex.extract_article("https://example.org/artikel")
    assert browser.fetched == ["https://example.org/artikel"]
    assert out["extraction_status"] != "fetch_failed"


def test_404_does_not_use_browser():
    ex, browser = _extractor(404)
    out = ex.extract_article("https://example.org/weg")
    assert browser.fetched == [] and out["extraction_status"] == "fetch_failed"


def test_medium_publications_on_own_domain_use_browser():
    assert needs_browser("https://pub.towardsai.net/x") and needs_browser("https://python.plainenglish.io/y")
    assert needs_browser("https://substack.com/redirect/abc") and not needs_browser("https://example.org")
