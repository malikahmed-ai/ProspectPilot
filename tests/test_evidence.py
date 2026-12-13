from app.services.evidence_extractor import extract_evidence, is_placeholder_page


def test_placeholder_content_is_not_misrepresented_as_business_evidence():
    pages = [{
        "success": True,
        "url": "https://example.test/",
        "title": "Example Domain",
        "headings": ["Example Domain"],
        "page_text": "Example Domain. For use in documentation examples.",
    }]

    assert is_placeholder_page(pages[0]) is True
    result = extract_evidence(
        business_name="Example Business",
        description="A sample business",
        pages=pages,
    )

    assert result["success"] is True
    assert result["data"]["findings"][0]["status"] == "insufficient_evidence"
    assert result["data"]["findings"][0]["verified"] is False


def test_extract_evidence_rejects_empty_pages():
    result = extract_evidence(
        business_name="Example",
        description="Example description",
        pages=[],
    )
    assert result["success"] is False
