from app.tools import website_research


def test_research_parses_bounded_html_and_extracts_links(monkeypatch):
    html = b"""<html><head><title>Acme</title></head>
    <body><h1>Welcome</h1><a href='/about'>About</a>
    <script>secret()</script><p>Public content</p></body></html>"""

    monkeypatch.setattr(
        website_research,
        "_fetch_once",
        lambda url: (200, {"content-type": "text/html; charset=utf-8"}, html),
    )

    result = website_research.research_website("https://example.test/")

    assert result["success"] is True
    assert result["title"] == "Acme"
    assert "Welcome" in result["page_text"]
    assert "secret" not in result["page_text"]
    assert "https://example.test/about" in result["links"]
