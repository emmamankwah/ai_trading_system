"""Unit tests verifying MT5DemoAdapter blocks non-loopback gateway URLs."""

from __future__ import annotations

import pytest

from app.execution.mt5_adapter import MT5DemoAdapter


@pytest.mark.security
@pytest.mark.parametrize(
    "bad_url",
    ["https://evil.example.com", "http://10.0.0.5:8787", "http://0.0.0.0:8787"],
)
def test_mt5_adapter_rejects_non_loopback_urls(bad_url: str) -> None:
    with pytest.raises(ValueError, match="loopback"):
        MT5DemoAdapter(gateway_url=bad_url, ipc_auth_token="secret")
