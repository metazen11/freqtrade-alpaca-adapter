"""P6a Tastytrade equities-spot client SKELETON (CCXT-shaped, sync).

UNVERIFIED-LIVE: endpoint paths/field names below are per the public
Tastytrade API docs at design time and have NOT been exercised against a
live or sandbox account. Verify each path/field against the docs + a
sandbox account before any trading use.

OAuth trade scope is PENDING OWNER DECISION (design: docs/tastytrade-design.md):
existing hosts use scope=read. This skeleton takes a bearer token by
injection only; it never reads credentials from env/files itself beyond
the explicit constructor argument, and holds no network code — all I/O goes
through the injected `transport` callable, so tests run with no network
and no real credentials.

Sandbox-only, fail-closed (mirrors the Alpaca paper guard): the production
URL and TASTYTRADE_LIVE_TRADING=1 refuse. No default transport: forgetting
to inject one raises instead of silently hitting the network.
"""
import os

SANDBOX_URL = "https://api-sandbox.tastytrade.com"
PRODUCTION_URL = "https://api.tastytrade.com"


class SandboxOnlyError(RuntimeError):
    pass


def assert_sandbox_only(base_url: str) -> None:
    if os.environ.get("TASTYTRADE_LIVE_TRADING") == "1":
        raise SandboxOnlyError("TASTYTRADE_LIVE_TRADING=1 refuses sandbox client startup")
    if (base_url or "").rstrip("/") != SANDBOX_URL:
        raise SandboxOnlyError(f"refusing non-sandbox Tastytrade URL: {base_url!r}")


def _bare(symbol: str) -> str:
    """CCXT 'AAPL/USD' -> Tastytrade bare 'AAPL' (equities spot, P6a)."""
    return symbol.split("/")[0].upper()


def _ccxt(symbol: str) -> str:
    return f"{_bare(symbol)}/USD"


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


class TastytradeClient:
    """Transport: callable(method, url, headers, json_body) -> parsed JSON dict."""

    def __init__(self, account_number, token=None, base_url=SANDBOX_URL, transport=None):
        assert_sandbox_only(base_url)
        if not account_number:
            raise ValueError("account_number is required")
        if not token:
            raise ValueError("token is required (inject a sandbox bearer token; none read from env)")
        self.account_number = str(account_number)
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.transport = transport
        self._markets = {}

    # --- transport -----------------------------------------------------
    def _request(self, method, path, json_body=None):
        if self.transport is None:
            raise NotImplementedError("no transport injected; skeleton performs no network I/O")
        headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        resp = self.transport(method, f"{self.base_url}{path}", headers, json_body)
        return resp if isinstance(resp, dict) else {"data": resp}

    @staticmethod
    def _data(resp):
        data = resp.get("data", resp)
        return data if isinstance(data, dict) else {}

    # --- CCXT-shaped surface ------------------------------------------
    def load_markets(self, symbols=None, reload=False):
        """UNVERIFIED-LIVE: GET /instruments/{symbol} (or /instruments list)."""
        if symbols:
            items = []
            for s in symbols:
                d = self._data(self._request("GET", f"/instruments/{_bare(s)}"))
                items.extend(d.get("items") or [d])
        else:
            d = self._data(self._request("GET", "/instruments"))
            items = d.get("items") or []
        self._markets = {
            _ccxt(i.get("symbol", "")): {
                "id": _bare(i.get("symbol", "")), "symbol": _ccxt(i.get("symbol", "")),
                "base": _bare(i.get("symbol", "")), "quote": "USD", "active": True,
                "spot": True, "type": "spot", "info": i,
            }
            for i in items if i.get("symbol")
        }
        return self._markets

    def fetch_ticker(self, symbol):
        """UNVERIFIED-LIVE: GET /market-data/{symbol}."""
        d = self._data(self._request("GET", f"/market-data/{_bare(symbol)}"))
        return {"symbol": _ccxt(symbol), "bid": _f(d.get("bid")), "ask": _f(d.get("ask")),
                "last": _f(d.get("last") or d.get("midpoint")), "info": d}

    def fetch_balance(self, params=None):
        """UNVERIFIED-LIVE: GET /accounts/{account}/balances."""
        d = self._data(self._request("GET", f"/accounts/{self.account_number}/balances"))
        cash = _f(d.get("cash-balance") if "cash-balance" in d else d.get("cashBalance"))
        return {"USD": {"free": cash, "used": 0.0, "total": cash}, "info": d}

    def create_order(self, symbol, type, side, amount, price=None, params=None):
        """UNVERIFIED-LIVE: POST /accounts/{account}/orders (single equity leg)."""
        body = {
            "time-in-force": (params or {}).get("timeInForce", "DAY"),
            "order-type": "Limit" if price is not None else "Market",
            "orders": [{"specific-action": "Buy" if side == "buy" else "Sell",
                        "instrument-type": "Equity", "symbol": _bare(symbol),
                        "quantity": str(amount)}],
        }
        if price is not None:
            body["limit-price"] = str(price)
        d = self._data(self._request("POST", f"/accounts/{self.account_number}/orders", body))
        return {"id": str(d.get("order-id") or d.get("id") or ""), "symbol": _ccxt(symbol),
                "type": type, "side": side, "amount": _f(amount), "price": _f(price),
                "status": d.get("status") or "open", "info": d}

    def cancel_order(self, id, symbol=None, params=None):
        """UNVERIFIED-LIVE: DELETE /accounts/{account}/orders/{id}."""
        self._request("DELETE", f"/accounts/{self.account_number}/orders/{id}")
        return {"id": str(id), "status": "canceled"}

    def fetch_order(self, id, symbol=None, params=None):
        """UNVERIFIED-LIVE: GET /accounts/{account}/orders/{id}."""
        d = self._data(self._request("GET", f"/accounts/{self.account_number}/orders/{id}"))
        return {"id": str(d.get("order-id") or id), "status": d.get("status") or "open", "info": d}

    def fetch_my_trades(self, symbol=None, since=None, limit=None, params=None):
        raise NotImplementedError("fetch_my_trades endpoint unverified (fills/orders-list path unconfirmed); P6a skeleton")
