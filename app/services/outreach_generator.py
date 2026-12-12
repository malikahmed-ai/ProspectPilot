
from app.services.llm import ask_ai


def generate_outreach(
    business_name: str,
    findings: list
) -> dict:
    """
    Generate a professional outreach draft using
    verified website opportunities only.
    """

    if not isinstance(business_name, str) or not business_name.strip():
        return {
            "success": False,
            "message": "A valid business name is required.",
            "draft": ""
        }

    if not isinstance(findings, list):
        return {
            "success": False,
            "message": "Invalid findings data.",
            "draft": ""
        }

    opportunities = []

    for finding in findings:
        if not isinstance(finding, dict):
            continue

        if (
            finding.get("verified") is True
            and finding.get("status") == "supported"
            and finding.get("finding_type") == "opportunity"
        ):
            opportunities.append({
                "opportunity": finding.get("opportunity", ""),
                "evidence_quote": finding.get("evidence_quote", ""),
                "source_url": finding.get("source_url", ""),
                "priority": finding.get("priority", "unknown"),
                "recommendation": finding.get("recommendation", "")
            })

    if not opportunities:
        return {
            "success": True,
            "draft": "",
            "message": (
                "No verified website opportunities were found. "
                "An outreach draft was not generated."
            ),
            "opportunities_used": 0
        }

    prompt = f"""
You are a professional B2B sales copywriter.

Your task is to create a personalized, honest,
professional cold outreach email.

BUSINESS NAME:
{business_name.strip()}

VERIFIED WEBSITE OPPORTUNITIES:
{opportunities}

STRICT RULES:

1. Use only the supplied verified opportunities.
2. Do not invent business problems.
3. Do not invent results, statistics, or customer testimonials.
4. Do not claim that the business is losing money.
5. Do not exaggerate the importance of an opportunity.
6. Do not pretend that you personally contacted or researched
   the business outside the supplied information.
7. Keep the email concise and natural.
8. Do not make guaranteed promises.
9. Suggest a relevant improvement without being pushy.
10. Include a professional subject line.
11. Write in clear, professional English.

OUTPUT FORMAT:

Subject: [Email subject]

[Greeting]

[Personalized opening]

[Relevant observation based on verified evidence]

[Potential improvement]

[Polite call to action]

[Professional closing]

Return only the email draft.
"""

    try:
        draft = ask_ai(
            prompt,
            max_output_tokens=700
        )

        if not isinstance(draft, str) or not draft.strip():
            raise ValueError("AI returned an empty outreach draft.")

        return {
            "success": True,
            "draft": draft.strip(),
            "message": "Outreach draft generated successfully.",
            "opportunities_used": len(opportunities),
            "requires_human_review": True
        }

    except Exception:
        return {
            "success": False,
            "draft": "",
            "message": (
                "Outreach generation is temporarily unavailable. "
                "Please try again."
            ),
            "opportunities_used": len(opportunities)
        }
