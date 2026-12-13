import socket

import pytest

from app.tools import website_research as research


def _addr(ip: str):
    family = socket.AF_INET6 if ":" in ip else socket.AF_INET
    return (family, socket.SOCK_STREAM, 6, "", (ip, 0))


def test_rejects_non_http_scheme():
    assert research.is_safe_url("file:///etc/passwd") is False


def test_rejects_credentials():
    assert research.is_safe_url("https://user:pass@example.com/") is False


def test_rejects_non_standard_port():
    assert research.is_safe_url("https://example.com:8443/") is False


def test_rejects_private_dns_answer(monkeypatch):
    monkeypatch.setattr(
        research.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [_addr("93.184.216.34"), _addr("10.0.0.8")],
    )
    assert research.is_safe_url("https://example.test/") is False


def test_accepts_only_public_dns_answers(monkeypatch):
    monkeypatch.setattr(
        research.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [_addr("93.184.216.34")],
    )
    assert research.is_safe_url("https://example.test/") is True


def test_rejects_dns_resolution_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise socket.gaierror("not found")

    monkeypatch.setattr(research.socket, "getaddrinfo", fail)
    assert research.is_safe_url("https://missing.test/") is False


def test_pinned_connection_uses_validated_ip(monkeypatch):
    calls = []

    class FakeSocket:
        def close(self):
            pass

    def fake_create_connection(address, timeout, source_address):
        calls.append((address, timeout, source_address))
        return FakeSocket()

    monkeypatch.setattr(research.socket, "create_connection", fake_create_connection)
    connection = research._PinnedHTTPConnection(
        "example.test", 80, "93.184.216.34", 4
    )
    connection.connect()

    assert calls[0][0] == ("93.184.216.34", 80)
    connection.close()


def test_research_returns_safe_error_for_private_address(monkeypatch):
    monkeypatch.setattr(
        research.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [_addr("127.0.0.1")],
    )
    result = research.research_website("http://internal.test/")
    assert result["success"] is False
    assert "non-public" in result["error"]
