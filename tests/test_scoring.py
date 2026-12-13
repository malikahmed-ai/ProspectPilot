from app.services.lead_scoring import calculate_lead_score


def test_score_uses_verified_opportunities_only():
    findings = [
        {
            "verified": True,
            "status": "supported",
            "finding_type": "strength",
            "priority": "high",
        },
        {
            "verified": False,
            "status": "insufficient_evidence",
            "finding_type": "opportunity",
            "priority": "high",
        },
        {
            "verified": True,
            "status": "supported",
            "finding_type": "opportunity",
            "priority": "medium",
        },
    ]

    result = calculate_lead_score(findings)
    assert result["score"] == 15
    assert result["verified_opportunities"] == 1
    assert result["verified_strengths"] == 1
