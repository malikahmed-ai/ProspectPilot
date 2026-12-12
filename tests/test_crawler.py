
from app.tools.website_crawler import research_multiple_pages

results = research_multiple_pages(
    "https://example.com"
)

print("\nMULTI-PAGE RESEARCH\n")

print("Pages discovered:", len(results))

for page in results:

    print("\n--------------------")

    print("URL:", page["url"])
    print("Title:", page["title"])
    print("Headings:", page["headings"])
    print("Text:", page["page_text"][:500])
