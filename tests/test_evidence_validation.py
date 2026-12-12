
import json

from app.services.llm import validate_evidence_with_ai



finding = {
    "opportunity": "The website explicitly states that booking is currently unavailable.",
    "finding_type": "opportunity",
    "status": "supported",
    "evidence_quote": "Booking is currently unavailable.",
    "source_url": "https://example.com"
}


website_pages = [
    {
        "url": "https://example.com",
        "title": "Example Business",
        "page_text": (
            "Welcome to our business. "
            "Booking is currently unavailable."
        )
    }
]


response = validate_evidence_with_ai(
    finding=finding,
    website_pages=website_pages
)

print("\n========== VALIDATION RESULT ==========")

try:
    result = json.loads(response)

    print(json.dumps(result, indent=4))

    assert isinstance(result.get("supported"), bool)
    assert result.get("confidence") in (
        "high", "medium", "low"
    )

    print("\nVALIDATOR RESPONSE FORMAT PASSED")

except (json.JSONDecodeError, AssertionError) as error:
    print("VALIDATION TEST FAILED:", error)
    print("Raw response:", response)

print("=======================================")
