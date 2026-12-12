
from app.tools.website_research import research_website

result = research_website("https://example.com")

print("\nWEBSITE RESEARCH RESULT:\n")

print("Success:", result["success"])
print("Title:", result.get("title"))
print("Headings:", result.get("headings"))
print("Website Text:", result.get("page_text"))
