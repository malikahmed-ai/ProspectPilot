
from app.tools.website_crawler import research_multiple_pages

from app.services.evidence_extractor import (
    extract_evidence
)


# STEP 1: Research website
pages = research_multiple_pages(
    "https://example.com"
)


# STEP 2: Extract evidence using AI
result = extract_evidence(
    business_name="ABC Marketing",
    description=(
        "A digital marketing agency "
        "providing marketing services to businesses."
    ),
    pages=pages
)


# STEP 3: Display results
print("\n========== EVIDENCE EXTRACTION ==========\n")

if result["success"]:

    data = result["data"]

    print("Business Summary:")
    print(data.get("business_summary"))

    print("\nFindings:")

    for index, finding in enumerate(
        data["findings"], start=1
    ):

        print(f"\nFinding {index}")
        print("Opportunity:", finding.get("opportunity"))
        print("Status:", finding.get("status"))
        print("Verified:", finding.get("verified"))
        print("Evidence:", finding.get("evidence_quote"))
        print("Source:", finding.get("source_url"))
        print("Reasoning:", finding.get("reasoning"))
        print("Recommendation:", finding.get("recommendation"))
        print("Priority:", finding.get("priority"))

else:

    print("Error:", result["error"])
