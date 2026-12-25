"""Thin Freqtrade Exchange subclass for Tastytrade (P6a skeleton).

UNVERIFIED-LIVE. Unlike Alpaca there is no upstream ccxt.tastytrade, so FT's
ccxt-object construction cannot resolve this exchange by name today: this
subclass registers for ExchangeResolver discovery and enforces the sandbox
guard, but load_exchange still needs the _api injection override (P6b) before
FT can trade through it. See docs/tastytrade-design.md.
"""
import os

from freqtrade.exchange import Exchange

from .tastytrade_client import SANDBOX_URL, SandboxOnlyError, assert_sandbox_only

__all__ = ["Tastytrade", "SandboxOnlyError", "install_tastytrade"]


class Tastytrade(Exchange):
    _ft_has = {"order_time_in_force": ["GTC", "DAY"], "ws_enabled": False}

    def validate_config(self, config) -> None:
        super().validate_config(config)
        ex = config.get("exchange", {})
        for cfg in (ex.get("ccxt_config") or {}, ex.get("ccxt_async_config") or {}):
            u = cfg.get("urls") or {}
            trader = u.get("trader") or (u.get("api") or {}).get("trader")
            if trader != SANDBOX_URL:
                raise SandboxOnlyError(
                    f"Tastytrade adapter requires urls.api.trader == {SANDBOX_URL} (sandbox only)"
                )
        if os.environ.get("TASTYTRADE_LIVE_TRADING") == "1":
            raise SandboxOnlyError("TASTYTRADE_LIVE_TRADING=1 refuses sandbox adapter startup")


def install_tastytrade() -> bool:
    import freqtrade.exchange as exchanges

    exchanges.Tastytrade = Tastytrade
    return True
