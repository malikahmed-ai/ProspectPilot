"""SSRF-resistant, bounded public website fetching.

This module deliberately uses a socket connected to a validated IP address.
The original hostname is retained for the HTTP Host header and TLS SNI/cert
verification, preventing a second DNS lookup during the connection.
"""

from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup

MAX_PAGE_SIZE = 1_000_000  # 1 MiB
MAX_REDIRECTS = 5
MAX_LINKS = 200
TIMEOUT = 12
USER_AGENT = "ProspectPilot/1.0 (+https://prospectpilot-ef3w.netlify.app)"


class URLRejected(ValueError):
    pass


def _normalise_and_resolve(url: str) -> tuple[str, str, int, str, list[str]]:
    """Validate URL and resolve all addresses; return normalized URL details."""
    try:
        parsed = urlsplit(url)
        scheme = parsed.scheme.lower()
        if scheme not in {"http", "https"}:
            raise URLRejected("Only HTTP and HTTPS URLs are allowed.")
        if parsed.username is not None or parsed.password is not None:
            raise URLRejected("URLs containing credentials are not allowed.")
        if not parsed.hostname:
            raise URLRejected("URL hostname is missing.")

        hostname = parsed.hostname.encode("idna").decode("ascii").lower().rstrip(".")
        if not hostname or hostname == "localhost" or hostname.endswith(".localhost"):
            raise URLRejected("Local hostnames are not allowed.")

        port = parsed.port or (443 if scheme == "https" else 80)
        if (scheme, port) not in {("http", 80), ("https", 443)}:
            raise URLRejected("Only standard HTTP and HTTPS ports are allowed.")

        # Reject literal IPs unless globally routable. DNS answers are all checked.
        try:
            literal = ipaddress.ip_address(hostname)
            addresses = [str(literal)]
        except ValueError:
            infos = socket.getaddrinfo(
                hostname,
                port,
                type=socket.SOCK_STREAM,
            )
            addresses = list(dict.fromkeys(info[4][0] for info in infos))

        if not addresses:
            raise URLRejected("Hostname did not resolve.")

        parsed_ips = [ipaddress.ip_address(item.split("%", 1)[0]) for item in addresses]
        # Reject the entire hostname if ANY answer is non-public. Do not pick
        # only the public answer from a mixed public/private DNS response.
        if any(not address.is_global for address in parsed_ips):
            raise URLRejected("Private or non-public network addresses are blocked.")

        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"
        normalized = urlunsplit((scheme, parsed.netloc, parsed.path or "/", parsed.query, ""))
        return normalized, hostname, port, path, addresses
    except URLRejected:
        raise
    except (ValueError, UnicodeError, socket.gaierror, OSError) as exc:
        raise URLRejected("URL could not be validated.") from exc


def is_safe_url(url: str) -> bool:
    try:
        _normalise_and_resolve(url)
        return True
    except URLRejected:
        return False


class _PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host: str, port: int, pinned_ip: str, timeout: int):
        super().__init__(host, port=port, timeout=timeout)
        self._pinned_ip = pinned_ip

    def connect(self) -> None:
        self.sock = socket.create_connection(
            (self._pinned_ip, self.port),
            self.timeout,
            self.source_address,
        )


class _PinnedHTTPSConnection(_PinnedHTTPConnection):
    def __init__(self, host: str, port: int, pinned_ip: str, timeout: int):
        super().__init__(host, port, pinned_ip, timeout)
        self._context = ssl.create_default_context()

    def connect(self) -> None:
        raw_socket = socket.create_connection(
            (self._pinned_ip, self.port),
            self.timeout,
            self.source_address,
        )
        try:
            # SNI and certificate hostname verification use the original host,
            # while the TCP connection is pinned to the already-validated IP.
            self.sock = self._context.wrap_socket(
                raw_socket,
                server_hostname=self.host,
            )
        except Exception:
            raw_socket.close()
            raise


def _fetch_once(url: str) -> tuple[int, dict[str, str], bytes]:
    normalized, hostname, port, path, addresses = _normalise_and_resolve(url)
    scheme = urlsplit(normalized).scheme
    last_error: Exception | None = None

    for ip in addresses:
        connection_cls = _PinnedHTTPSConnection if scheme == "https" else _PinnedHTTPConnection
        connection = connection_cls(hostname, port, ip, TIMEOUT)
        host_header = f"[{hostname}]" if ":" in hostname else hostname
        try:
            connection.request(
                "GET",
                path,
                headers={
                    "Host": host_header,
                    "User-Agent": USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Encoding": "identity",
                    "Connection": "close",
                },
            )
            response = connection.getresponse()
            headers = {key.lower(): value for key, value in response.getheaders()}

            if response.status in {301, 302, 303, 307, 308}:
                response.read(0)
                return response.status, headers, b""

            if response.status < 200 or response.status >= 300:
                raise http.client.HTTPException(f"Upstream returned HTTP {response.status}.")

            content_encoding = headers.get("content-encoding", "identity").lower()
            if content_encoding not in {"", "identity"}:
                raise URLRejected("Compressed responses are not accepted.")

            content_type = headers.get("content-type", "").lower()
            if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
                raise URLRejected("Website did not return an HTML page.")

            declared_length = headers.get("content-length")
            if declared_length:
                try:
                    if int(declared_length) > MAX_PAGE_SIZE:
                        raise URLRejected("Website page is too large.")
                except ValueError:
                    raise URLRejected("Invalid response content length.")

            body = bytearray()
            while True:
                chunk = response.read(min(8192, MAX_PAGE_SIZE + 1 - len(body)))
                if not chunk:
                    break
                body.extend(chunk)
                if len(body) > MAX_PAGE_SIZE:
                    raise URLRejected("Website page is too large.")
            return response.status, headers, bytes(body)
        except (OSError, ssl.SSLError, http.client.HTTPException) as exc:
            last_error = exc
        finally:
            connection.close()

    raise URLRejected("Could not connect to the validated public website.") from last_error


def _decode_html(content: bytes, content_type: str) -> str:
    charset = "utf-8"
    for part in content_type.split(";")[1:]:
        key, _, value = part.strip().partition("=")
        if key.lower() == "charset" and value.strip("\"' "):
            charset = value.strip("\"' ")
            break
    try:
        return content.decode(charset, errors="replace")
    except LookupError:
        return content.decode("utf-8", errors="replace")


def research_website(url: str) -> dict:
    """Fetch one HTML page with IP pinning, redirect checks and size limits."""
    current_url = url
    try:
        for redirect_count in range(MAX_REDIRECTS + 1):
            status_code, headers, content = _fetch_once(current_url)
            if status_code in {301, 302, 303, 307, 308}:
                location = headers.get("location")
                if not location or redirect_count >= MAX_REDIRECTS:
                    raise URLRejected("Too many or invalid redirects.")
                current_url = urljoin(current_url, location)
                # Next loop fully re-resolves, validates and pins the redirect target.
                continue
            soup = BeautifulSoup(
                _decode_html(content, headers.get("content-type", "")),
                "html.parser",
            )
            title = soup.title.get_text(" ", strip=True) if soup.title else ""
            headings = [
                node.get_text(" ", strip=True)
                for node in soup.find_all(["h1", "h2", "h3"])
                if node.get_text(" ", strip=True)
            ][:30]

            # Extract links from the already-fetched, bounded HTML. No second request.
            links = []
            for anchor in soup.find_all("a", href=True):
                absolute = urljoin(current_url, anchor["href"].strip())
                if absolute not in links:
                    links.append(absolute)
                if len(links) >= MAX_LINKS:
                    break

            for element in soup(["script", "style", "nav", "footer"]):
                element.decompose()
            page_text = soup.get_text(separator=" ", strip=True)
            return {
                "success": True,
                "url": current_url,
                "title": title,
                "headings": headings,
                "page_text": page_text[:10000],
                "links": links,
            }
        raise URLRejected("Redirect limit exceeded.")
    except (URLRejected, OSError, http.client.HTTPException, ssl.SSLError) as exc:
        return {
            "success": False,
            "url": current_url,
            "error": str(exc) if isinstance(exc, URLRejected) else "Website request failed.",
        }
