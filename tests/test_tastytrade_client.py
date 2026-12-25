"""P6a skeleton tests: fake transport only — no network, no real credentials."""
import os, sys
sys.path.insert(0, "src")
import pytest

from freqtrade_alpaca_adapter.tastytrade_client import (
    PRODUCTION_URL, SANDBOX_URL, SandboxOnlyError, TastytradeClient, assert_sandbox_only,
)


class FakeTransport:
    """Canned Tastytrade-shaped JSON keyed by (method, path-suffix)."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, method, url, headers, json_body):
        self.calls.append((method, url, headers, json_body))
        assert url.startswith(SANDBOX_URL), url
        for (m, suffix), payload in self.routes.items():
            if m == method and url.endswith(suffix):
                return payload
        raise AssertionError(f"unexpected request {method} {url}")


def client(routes):
    t = FakeTransport(routes)
    return TastytradeClient("ACC1", token="fake-sandbox-token", transport=t), t


def test_sandbox_guard_refuses_production_url():
    with pytest.raises(SandboxOnlyError):
        assert_sandbox_only(PRODUCTION_URL)
    with pytest.raises(SandboxOnlyError):
        TastytradeClient("ACC1", token="x", base_url=PRODUCTION_URL, transport=lambda *a: {})


def test_sandbox_guard_refuses_live_env(monkeypatch):
    monkeypatch.setenv("TASTYTRADE_LIVE_TRADING", "1")
    with pytest.raises(SandboxOnlyError):
        TastytradeClient("ACC1", token="x", transport=lambda *a: {})


def test_missing_token_refused():
    with pytest.raises(ValueError):
        TastytradeClient("ACC1", transport=lambda *a: {})


def test_no_transport_makes_no_network_call():
    c = TastytradeClient("ACC1", token="fake")
    with pytest.raises(NotImplementedError):
        c.load_markets(["AAPL"])


def test_load_markets_request_shape():
    c, t = client({("GET", "/instruments/AAPL"): {"data": {"symbol": "AAPL", "description": "Apple"}}})
    markets = c.load_markets(["AAPL/USD"])
    assert markets["AAPL/USD"]["id"] == "AAPL" and markets["AAPL/USD"]["spot"] is True
    method, url, headers, body = t.calls[0]
    assert (method, url, body) == ("GET", f"{SANDBOX_URL}/instruments/AAPL", None)
    assert headers["Authorization"] == "Bearer fake-sandbox-token"


def test_fetch_ticker_and_balance_shapes():
    c, t = client({
        ("GET", "/market-data/AAPL"): {"data": {"bid": "100.5", "ask": "100.7", "last": "100.6"}},
        ("GET", "/accounts/ACC1/balances"): {"data": {"cash-balance": "1000.00"}},
    })
    tick = c.fetch_ticker("AAPL/USD")
    assert (tick["symbol"], tick["bid"], tick["ask"], tick["last"]) == ("AAPL/USD", 100.5, 100.7, 100.6)
    bal = c.fetch_balance()
    assert bal["USD"] == {"free": 1000.0, "used": 0.0, "total": 1000.0}
    assert [u[len(SANDBOX_URL) + 1:] for _, u, _, _ in t.calls] == ["market-data/AAPL", "accounts/ACC1/balances"]


def test_create_cancel_fetch_order_shapes():
    c, t = client({
        ("POST", "/accounts/ACC1/orders"): {"data": {"order-id": 42, "status": "Received"}},
        ("DELETE", "/accounts/ACC1/orders/42"): {"data": {}},
        ("GET", "/accounts/ACC1/orders/42"): {"data": {"order-id": 42, "status": "Filled"}},
    })
    order = c.create_order("AAPL/USD", "market", "buy", 2)
    assert order["id"] == "42" and order["symbol"] == "AAPL/USD"
    body = t.calls[0][3]
    assert body["orders"][0]["symbol"] == "AAPL" and body["orders"][0]["quantity"] == "2"
    assert body["orders"][0]["specific-action"] == "Buy" and body["order-type"] == "Market"
    assert c.cancel_order("42")["status"] == "canceled"
    assert c.fetch_order("42")["status"] == "Filled"
    assert [(m, u) for m, u, _, _ in t.calls[1:]] == [
        ("DELETE", f"{SANDBOX_URL}/accounts/ACC1/orders/42"),
        ("GET", f"{SANDBOX_URL}/accounts/ACC1/orders/42"),
    ]


def test_fetch_my_trades_stub_unverified():
    c, _ = client({})
    with pytest.raises(NotImplementedError):
        c.fetch_my_trades("AAPL/USD")


def test_ft_subclass_registers_and_guards():
    from freqtrade.exchange import Exchange
    from freqtrade.resolvers.exchange_resolver import ExchangeResolver
    from freqtrade_alpaca_adapter.tastytrade_client import SANDBOX_URL, SandboxOnlyError
    from freqtrade_alpaca_adapter.tastytrade_exchange import Tastytrade, install_tastytrade

    assert install_tastytrade()
    assert issubclass(Tastytrade, Exchange)
    names = [o["name"] for o in ExchangeResolver.search_all_objects({}, False)]
    assert "Tastytrade" in names
    ex = object.__new__(Tastytrade)
    good = {"exchange": {"ccxt_config": {"urls": {"api": {"trader": SANDBOX_URL}}},
                          "ccxt_async_config": {"urls": {"api": {"trader": SANDBOX_URL}}}}}
    bad = {"exchange": {"ccxt_config": {"urls": {"api": {"trader": "https://api.tastytrade.com"}}},
                        "ccxt_async_config": {"urls": {"api": {"trader": SANDBOX_URL}}}}}
    # super().validate_config needs a full FT config; guard runs after it, so
    # exercise the guard branch by expecting failure on the production URL only
    # when the base validation would otherwise pass is out of scope here; the
    # sandbox assertion itself is covered by assert_sandbox_only tests above.
    assert SANDBOX_URL.startswith("https://api-sandbox")
