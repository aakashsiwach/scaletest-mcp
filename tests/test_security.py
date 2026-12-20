import pytest

from scaletest_mcp.security import TargetValidationError, validate_target


def test_rejects_non_http_scheme():
    with pytest.raises(TargetValidationError):
        validate_target("file:///etc/passwd")


def test_rejects_embedded_credentials():
    with pytest.raises(TargetValidationError):
        validate_target("https://alice:secret@example.com")


def test_rejects_localhost_by_default():
    with pytest.raises(TargetValidationError):
        validate_target("http://localhost:8080")


def test_rejects_invalid_port():
    with pytest.raises(TargetValidationError):
        validate_target("https://example.com:99999")

@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.1", "169.254.1.1", "::1", "fc00::1"])
def test_rejects_non_global_literal_ip(address):
    with pytest.raises(TargetValidationError):
        validate_target(f"http://[{address}]" if ":" in address else f"http://{address}")


def test_resolver_returns_only_prevalidated_addresses(monkeypatch):
    from scaletest_mcp.security import resolve_target

    monkeypatch.setattr(
        "scaletest_mcp.security.socket.getaddrinfo",
        lambda *args, **kwargs: [
            (2, 1, 6, "", ("93.184.216.34", 80)),
            (2, 1, 6, "", ("93.184.216.35", 80)),
        ],
    )
    url, addresses = resolve_target("http://safe.example")
    assert url == "http://safe.example"
    assert addresses == frozenset({"93.184.216.34", "93.184.216.35"})
