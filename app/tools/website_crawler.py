"""Multi-page discovery using only the centralized safe fetcher."""

from urllib.parse import urlparse

from app.tools.website_research import research_website, is_safe_url

IMPORTANT_PAGES = {
    "about",
    "about-us",
    "services",
    "our-services",
    "contact",
    "contact-us",
}


def find_important_pages(homepage_url: str) -> list[str]:
    homepage = research_website(homepage_url)
    if not homepage.get("success"):
        return []

    base = urlparse(homepage["url"])
    base_host = (base.hostname or "").lower().rstrip(".")
    found_pages: list[str] = []

    for page_url in homepage.get("links", []):
        parsed = urlparse(page_url)
        page_host = (parsed.hostname or "").lower().rstrip(".")

        # Keep discovery strictly on the same scheme, host and port.
        if (
            parsed.scheme != base.scheme
            or page_host != base_host
            or parsed.port != base.port
            or not is_safe_url(page_url)
        ):
            continue

        page_name = parsed.path.strip("/").lower().split("/")[-1]
        if page_name in IMPORTANT_PAGES and page_url not in found_pages:
            found_pages.append(page_url)

        if len(found_pages) >= 3:
            break

    return found_pages


def research_multiple_pages(homepage_url: str) -> list[dict]:
    homepage = research_website(homepage_url)
    if not homepage.get("success"):
        return []

    results = [homepage]
    base = urlparse(homepage["url"])
    base_host = (base.hostname or "").lower().rstrip(".")

    found_pages = []
    for page_url in homepage.get("links", []):
        parsed = urlparse(page_url)
        if (
            parsed.scheme == base.scheme
            and (parsed.hostname or "").lower().rstrip(".") == base_host
            and parsed.port == base.port
            and is_safe_url(page_url)
            and parsed.path.strip("/").lower().split("/")[-1] in IMPORTANT_PAGES
        ):
            if page_url not in found_pages:
                found_pages.append(page_url)
        if len(found_pages) >= 3:
            break

    for page_url in found_pages:
        page = research_website(page_url)
        if page.get("success"):
            results.append(page)

    return results
