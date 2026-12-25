"""Thin Freqtrade Exchange subclass for Alpaca (crypto spot, paper-first)."""
import os

from freqtrade.exchange import Exchange

PAPER_TRADER_URL = "https://paper-api.alpaca.markets"


class PaperOnlyError(RuntimeError):
    pass


def assert_paper_only(ccxt_configs: list[dict]) -> None:
    """Fail closed: live endpoint, live env flag, or missing trader URL refuses."""
    if os.environ.get("ALPACA_LIVE_TRADING") == "1":
        raise PaperOnlyError("ALPACA_LIVE_TRADING=1 refuses paper adapter startup")
    for cfg in ccxt_configs:
        urls = (cfg or {}).get("urls") or {}
        trader = urls.get("trader") or (urls.get("api") or {}).get("trader")
        if trader is None:
            continue  # ccxt default is overridden by config template; checked in validate_config
        if trader != PAPER_TRADER_URL:
            raise PaperOnlyError(f"refusing non-paper Alpaca trader URL: {trader!r}")


class Alpaca(Exchange):
    """Alpaca via upstream ccxt.alpaca. Defaults already fit spot/GTC; the only
    job here is the paper-only guard plus resolver registration (see install())."""

    _ft_has = {"order_time_in_force": ["GTC"], "ws_enabled": False}

    def validate_config(self, config) -> None:
        super().validate_config(config)
        ex = config.get("exchange", {})
        cfgs = [ex.get("ccxt_config") or {}, ex.get("ccxt_async_config") or {}]
        for cfg in cfgs:
            _u = cfg.get("urls") or {}
            _trader = _u.get("trader") or (_u.get("api") or {}).get("trader")
            if _trader != PAPER_TRADER_URL:
                raise PaperOnlyError(
                    "Alpaca adapter requires ccxt urls.trader == "
                    f"{PAPER_TRADER_URL} (paper only)"
                )
        assert_paper_only(cfgs)
