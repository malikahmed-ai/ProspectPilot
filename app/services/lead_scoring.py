
def calculate_lead_score(findings: list) -> dict:
    """
    Calculate a website opportunity score.

    This score measures verified website weaknesses.
    It does NOT predict purchase intent or willingness to buy.
    """

    if not isinstance(findings, list):
        return {
            "scored": False,
            "score": None,
            "label": "Invalid findings",
            "verified_opportunities": 0,
            "verified_strengths": 0,
            "message": "Findings data must be a list."
        }

    weights = {
        "high": 25,
        "medium": 15,
        "low": 8
    }

    opportunities = []
    strengths = []

    for finding in findings:
        if not isinstance(finding, dict):
            continue

        verified = (
            finding.get("verified") is True
            and finding.get("status") == "supported"
        )

        if not verified:
            continue

        finding_type = finding.get("finding_type")

        if finding_type == "opportunity":
            opportunities.append(finding)

        elif finding_type == "strength":
            strengths.append(finding)

    if not opportunities:
        return {
            "scored": False,
            "score": None,
            "label": "No verified opportunities",
            "verified_opportunities": 0,
            "verified_strengths": len(strengths),
            "message": (
                "No verified website weaknesses were identified. "
                "Business strengths are not counted as opportunities."
            ),
            "score_type": "website_opportunity_score"
        }

    score = sum(
        weights.get(finding.get("priority"), 0)
        for finding in opportunities
    )

    score = min(score, 100)

    if score >= 70:
        label = "High opportunity"

    elif score >= 40:
        label = "Medium opportunity"

    else:
        label = "Low opportunity"

    priority_counts = {
        "high": 0,
        "medium": 0,
        "low": 0,
        "unknown": 0
    }

    for finding in opportunities:
        priority = finding.get("priority", "unknown")

        if priority in priority_counts:
            priority_counts[priority] += 1
        else:
            priority_counts["unknown"] += 1

    return {
        "scored": True,
        "score": score,
        "label": label,
        "verified_opportunities": len(opportunities),
        "verified_strengths": len(strengths),
        "priority_breakdown": priority_counts,
        "message": (
            "Score is based only on verified website weaknesses. "
            "It does not measure purchase intent or buying probability."
        ),
        "score_type": "website_opportunity_score"
    }
