
import logging

from app.tools.website_crawler import research_multiple_pages

from app.services.evidence_extractor import extract_evidence
from app.services.lead_scoring import calculate_lead_score
from app.services.outreach_generator import generate_outreach


logger = logging.getLogger(__name__)


def analyze_business(
    business_name: str,
    website: str,
    description: str
) -> dict:
    """
    Main ProspectPilot orchestration pipeline.

    Flow:
    Website Research
        -> Evidence Extraction
        -> Evidence Verification
        -> Opportunity Scoring
        -> Outreach Generation
        -> Final Result
    """

    # =====================================================
    # 1. INPUT VALIDATION
    # =====================================================

    if not isinstance(business_name, str) or not business_name.strip():
        return {
            "success": False,
            "error": "A valid business name is required."
        }

    if not isinstance(website, str) or not website.strip():
        return {
            "success": False,
            "error": "A valid website URL is required."
        }

    if not isinstance(description, str) or not description.strip():
        return {
            "success": False,
            "error": "A business description is required."
        }

    business_name = business_name.strip()
    website = website.strip()
    description = description.strip()

    # =====================================================
    # 2. WEBSITE RESEARCH
    # =====================================================

    logger.info(
        "Starting website research: %s",
        business_name
    )

    try:
        pages = research_multiple_pages(website)

    except Exception:
        logger.exception("Website research failed.")

        return {
            "success": False,
            "error": "Website research failed. Please try again."
        }

    if not isinstance(pages, list) or not pages:
        return {
            "success": False,
            "error": "No usable website pages were found."
        }

    successful_pages = [
        page for page in pages
        if isinstance(page, dict)
        and page.get("success") is True
    ]

    if not successful_pages:
        return {
            "success": False,
            "error": "Website research did not return valid page content."
        }

    logger.info(
        "Website research completed. Pages collected: %s",
        len(successful_pages)
    )

    # =====================================================
    # 3. EVIDENCE EXTRACTION AND VERIFICATION
    # =====================================================

    logger.info("Starting evidence extraction.")

    try:
        evidence = extract_evidence(
            business_name=business_name,
            description=description,
            pages=successful_pages
        )

    except Exception:
        logger.exception("Evidence extraction failed.")

        return {
            "success": False,
            "error": "Evidence extraction failed. Please retry."
        }

    if not isinstance(evidence, dict) or evidence.get("success") is not True:
        return {
            "success": False,
            "error": (
                evidence.get("error", "Evidence extraction failed.")
                if isinstance(evidence, dict)
                else "Invalid evidence extraction response."
            )
        }

    evidence_data = evidence.get("data", {})

    if not isinstance(evidence_data, dict):
        return {
            "success": False,
            "error": "Evidence extraction returned invalid data."
        }

    findings = evidence_data.get("findings", [])

    if not isinstance(findings, list):
        findings = []

    business_summary = evidence_data.get("business_summary", "")

    if not isinstance(business_summary, str):
        business_summary = ""

    # =====================================================
    # 4. OPPORTUNITY SCORING
    # =====================================================

    logger.info("Calculating website opportunity score.")

    try:
        lead_score = calculate_lead_score(findings)

    except Exception:
        logger.exception("Lead scoring failed.")

        lead_score = {
            "scored": False,
            "score": None,
            "label": "Scoring unavailable",
            "verified_opportunities": 0,
            "verified_strengths": 0,
            "message": "The opportunity score could not be calculated."
        }

    # =====================================================
    # 5. OUTREACH GENERATION
    # =====================================================

    logger.info("Generating outreach draft.")

    try:
        outreach = generate_outreach(
            business_name=business_name,
            findings=findings
        )

    except Exception:
        logger.exception("Outreach generation failed.")

        outreach = {
            "success": False,
            "draft": "",
            "message": "Outreach generation is temporarily unavailable.",
            "requires_human_review": True
        }

    # =====================================================
    # 6. FINAL RESPONSE
    # =====================================================

    logger.info(
        "Business analysis pipeline completed: %s",
        business_name
    )

    return {
        "success": True,
        "business_name": business_name,
        "website": website,
        "description": description,
        "pages_researched": len(successful_pages),
        "business_summary": business_summary,
        "findings": findings,
        "lead_score": lead_score,
        "outreach": outreach
    }
