from app.agent import analyze_business

def main():

    result = analyze_business(
        business_name="ABC Marketing",
        website="https://example.com",
        description=(
            "A digital marketing agency "
            "providing marketing services to businesses."
        )
    )

    print("\n========== PROSPECTPILOT ==========\n")

    if not result["success"]:
        print("ERROR:", result["error"])
        return

    print("Business:", result["business_name"])
    print("Website:", result["website"])

    print("\nBUSINESS SUMMARY:")
    print(result["business_summary"])

    print("\nPAGES RESEARCHED:")
    for page in result["pages_researched"]:
        print("-", page["url"])

    print("\nEVIDENCE FINDINGS:")

    for finding in result["findings"]:

        print("\nOpportunity:", finding.get("opportunity"))
        print("Status:", finding.get("status"))
        print("Verified:", finding.get("verified"))
        print("Evidence:", finding.get("evidence_quote"))
        print("Recommendation:", finding.get("recommendation"))
        print("Priority:", finding.get("priority"))

    print("\n========== LEAD SCORE ==========")
    print(result["lead_score"])

    print("\n========== OUTREACH DRAFT ==========")
    if result["outreach"]["success"]:
        print(result["outreach"]["draft"])
    else:
        print(result["outreach"]["message"])

if __name__ == "__main__":
    main()