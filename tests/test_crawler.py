from app.tools import website_crawler


def test_crawler_discovers_internal_pages_without_second_fetch(monkeypatch):
    calls = []
    homepage = {
        "success": True,
        "url": "https://example.test/",
        "title": "Example",
        "headings": [],
        "page_text": "Home",
        "links": [
            "https://example.test/about",
            "https://example.test/services",
            "https://outside.test/about",
            "http://example.test/contact",
        ],
    }

    def fake_research(url):
        calls.append(url)
        if url == "https://example.test/":
            return homepage
        return {
            "success": True,
            "url": url,
            "title": "Internal",
            "headings": [],
            "page_text": "Page",
            "links": [],
        }

    monkeypatch.setattr(website_crawler, "research_website", fake_research)
    monkeypatch.setattr(website_crawler, "is_safe_url", lambda url: True)

    results = website_crawler.research_multiple_pages("https://example.test/")

    assert len(results) == 3
    assert calls == [
        "https://example.test/",
        "https://example.test/about",
        "https://example.test/services",
    ]
    assert all("outside.test" not in item["url"] for item in results)
