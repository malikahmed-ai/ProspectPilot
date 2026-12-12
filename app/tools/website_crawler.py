
from urllib.parse import urlparse, urljoin

from app.tools.website_research import (
    research_website,
    is_safe_url
)


IMPORTANT_PAGES = [
    "about",
    "about-us",
    "services",
    "our-services",
    "contact",
    "contact-us"
]


def find_important_pages(homepage_url: str) -> list:

    homepage = research_website(homepage_url)

    if not homepage["success"]:
        return []

    from bs4 import BeautifulSoup
    import requests

    try:
        response = requests.get(
            homepage["url"],
            timeout=15,
            headers={
                "User-Agent": "ProspectPilot/1.0"
            }
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        domain = urlparse(homepage["url"]).netloc

        found_pages = []

        for link in soup.find_all("a", href=True):

            href = link["href"].strip()

            page_url = urljoin(
                homepage["url"],
                href
            )

            parsed = urlparse(page_url)

            if parsed.netloc != domain:
                continue

            if not is_safe_url(page_url):
                continue

            page_name = (
                parsed.path
                .strip("/")
                .lower()
                .split("/")[-1]
            )

            if page_name in IMPORTANT_PAGES:

                if page_url not in found_pages:
                    found_pages.append(page_url)

        return found_pages[:3]

    except requests.RequestException:
        return []


def research_multiple_pages(homepage_url: str) -> list:

    results = []

    # Research homepage
    homepage = research_website(homepage_url)

    if not homepage["success"]:
        return results

    results.append(homepage)

    # Discover important internal pages
    important_pages = find_important_pages(
        homepage_url
    )

    # Research discovered pages
    for page_url in important_pages:

        page_data = research_website(page_url)

        if page_data["success"]:
            results.append(page_data)

    return results
