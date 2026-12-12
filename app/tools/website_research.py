
import requests
import socket
import ipaddress

from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup


MAX_PAGE_SIZE = 1_000_000  # 1 MB
MAX_REDIRECTS = 5
TIMEOUT = 15


def is_safe_url(url: str) -> bool:
    """Check whether a URL points to a publicly accessible website."""

    try:
        parsed = urlparse(url)

        # Only allow HTTP and HTTPS
        if parsed.scheme not in ("http", "https"):
            return False

        # Reject URLs containing usernames or passwords
        if parsed.username or parsed.password:
            return False

        hostname = parsed.hostname

        if not hostname:
            return False

        # Allow only standard web ports
        port = parsed.port

        if port is not None and port not in (80, 443):
            return False

        # Resolve hostname to IP addresses
        addresses = socket.getaddrinfo(
            hostname,
            port or (443 if parsed.scheme == "https" else 80)
        )

        if not addresses:
            return False

        # Reject private, local and otherwise non-public IP addresses
        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                return False

        return True

    except (ValueError, socket.gaierror, OSError):
        return False


def research_website(url: str) -> dict:

    headers = {
        "User-Agent": "ProspectPilot/1.0 (Website Research)"
    }

    try:
        current_url = url

        # STEP 1: Validate URL and redirects
        for redirect_count in range(MAX_REDIRECTS + 1):

            if not is_safe_url(current_url):
                return {
                    "success": False,
                    "url": current_url,
                    "error": "URL rejected by security validation."
                }

            response = requests.get(
                current_url,
                headers=headers,
                timeout=TIMEOUT,
                allow_redirects=False,
                stream=True
            )

            # Handle redirects manually
            if response.is_redirect or response.is_permanent_redirect:

                location = response.headers.get("Location")
                response.close()

                if not location or redirect_count == MAX_REDIRECTS:
                    return {
                        "success": False,
                        "url": current_url,
                        "error": "Too many or invalid redirects."
                    }

                current_url = urljoin(current_url, location)
                continue

            response.raise_for_status()

            # STEP 2: Accept HTML pages only
            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if "text/html" not in content_type:
                response.close()

                return {
                    "success": False,
                    "url": current_url,
                    "error": "Website did not return an HTML page."
                }

            # STEP 3: Limit downloaded content
            content = bytearray()

            for chunk in response.iter_content(chunk_size=8192):

                if not chunk:
                    continue

                content.extend(chunk)

                if len(content) > MAX_PAGE_SIZE:
                    response.close()

                    return {
                        "success": False,
                        "url": current_url,
                        "error": "Website page is too large."
                    }

            response.close()
            break

        else:
            return {
                "success": False,
                "url": current_url,
                "error": "Redirect limit exceeded."
            }

        # STEP 4: Parse HTML
        soup = BeautifulSoup(
    content.decode("utf-8", errors="replace"),
    "html.parser"
)

        title = (
            soup.title.get_text(strip=True)
            if soup.title else ""
        )

        headings = []

        for heading in soup.find_all(["h1", "h2", "h3"]):

            text = heading.get_text(" ", strip=True)

            if text:
                headings.append(text)

        # Remove unnecessary elements
        for element in soup([
            "script", "style", "nav", "footer"
        ]):
            element.decompose()

        page_text = soup.get_text(
            separator=" ",
            strip=True
        )

        return {
            "success": True,
            "url": current_url,
            "title": title,
            "headings": headings[:30],
            "page_text": page_text[:10000]
        }

    except requests.RequestException as error:

        return {
            "success": False,
            "url": url,
            "error": str(error)
        }
