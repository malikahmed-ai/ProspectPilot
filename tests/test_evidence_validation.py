import json

from app.services import evidence_extractor


def test_evidence_requires_exact_quote_and_source_match(monkeypatch):
    monkeypatch.setattr(
        evidence_extractor,
        "validate_evidence_with_ai",
        lambda **kwargs: json.dumps({
            "supported": True,
            "reason": "The claim is directly supported.",
            "confidence": "high",
        }),
    )

    finding = {
        "opportunity": "Booking is unavailable",
        "finding_type": "opportunity",
        "status": "supported",
        "priority": "medium",
        "evidence_quote": "Booking is currently unavailable.",
        "source_url": "https://example.test/booking",
    }
    pages = [{
        "url": "https://example.test/booking",
        "page_text": "Booking is currently unavailable.",
        "title": "Booking",
    }]

    result = evidence_extractor.verify_evidence(finding, pages)
    assert result["verified"] is True
    assert result["status"] == "supported"


def test_evidence_with_wrong_quote_is_not_verified(monkeypatch):
    def should_not_call_ai(**kwargs):
        raise AssertionError("AI validator should not run for missing exact quote")

    monkeypatch.setattr(
        evidence_extractor,
        "validate_evidence_with_ai",
        should_not_call_ai,
    )

    finding = {
        "opportunity": "Invented claim",
        "finding_type": "opportunity",
        "status": "supported",
        "priority": "high",
        "evidence_quote": "This quote is not on the page.",
        "source_url": "https://example.test/",
    }
    pages = [{
        "url": "https://example.test/",
        "page_text": "Only verified content is shown here.",
    }]

    result = evidence_extractor.verify_evidence(finding, pages)
    assert result["verified"] is False
    assert result["status"] == "insufficient_evidence"
