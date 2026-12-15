import os
import socket

import pytest

from deploy import start_app


def blocked_exec(executable: str, arguments: list[str]) -> None:
    raise AssertionError("Unexpected process execution")


def failed_dns(host: str) -> str:
    raise socket.gaierror("Test DNS failure")


def test_exact_proxy_ip(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[str] = []

    def resolve(host: str) -> str:
        assert host == "booknest-proxy"
        return "192.0.2.10"

    def intercept(executable: str, arguments: list[str]) -> None:
        captured.extend(arguments)
        raise RuntimeError("exec intercepted")

    monkeypatch.setattr(socket, "gethostbyname", resolve)
    monkeypatch.setattr(os, "execv", intercept)
    with pytest.raises(RuntimeError, match="exec intercepted"):
        start_app.main()
    assert "--proxy-headers" in captured
    assert captured[captured.index("--forwarded-allow-ips") + 1] == "192.0.2.10"
    assert "*" not in captured


def test_dns_failure_prevents_start(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "gethostbyname", failed_dns)
    monkeypatch.setattr(os, "execv", blocked_exec)
    with pytest.raises(socket.gaierror):
        start_app.main()


def test_ipv6_prevents_start(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "gethostbyname", lambda host: "::1")
    monkeypatch.setattr(os, "execv", blocked_exec)
    with pytest.raises(ValueError):
        start_app.main()
