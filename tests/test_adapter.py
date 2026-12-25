import os, sys
sys.path.insert(0, "src")
import pytest

from freqtrade_alpaca_adapter import Alpaca, assert_paper_only, install
from freqtrade_alpaca_adapter.alpaca_exchange import PAPER_TRADER_URL, PaperOnlyError
from freqtrade.exchange import Exchange


def test_paper_guard_accepts_paper():
    assert_paper_only([{"urls": {"api": {"trader": PAPER_TRADER_URL}}}])


def test_paper_guard_rejects_live(monkeypatch):
    with pytest.raises(PaperOnlyError):
        assert_paper_only([{"urls": {"api": {"trader": "https://api.alpaca.markets"}}}])


def test_paper_guard_rejects_live_env(monkeypatch):
    monkeypatch.setenv("ALPACA_LIVE_TRADING", "1")
    with pytest.raises(PaperOnlyError):
        assert_paper_only([{"urls": {"api": {"trader": PAPER_TRADER_URL}}}])


def test_install_registers_for_resolver():
    assert install()
    import freqtrade.exchange as exchanges
    found = getattr(exchanges, "Alpaca")
    assert found is Alpaca and issubclass(found, Exchange)


def test_ccxt_alpaca_validates_in_freqtrade():
    from freqtrade.exchange.exchange_utils import validate_exchange

    valid, *_ = validate_exchange("alpaca")
    assert valid is True


def test_resolver_loads_alpaca_subclass():
    install()
    cfg = {
        "dry_run": True, "runmode": "trade", "stake_currency": "USD",
        "stake_amount": 100, "max_open_trades": 1, "tradable_balance_ratio": 0.99,
        "fiat_display_currency": "USD", "timeframe": "5m",
        "exchange": {"name": "alpaca", "key": "", "secret": "",
                     "ccxt_config": {"urls": {"api": {"trader": PAPER_TRADER_URL}}},
                     "ccxt_async_config": {"urls": {"api": {"trader": PAPER_TRADER_URL}}},
                     "pair_whitelist": ["BTC/USD"], "pair_blacklist": []},
        "pairlists": [{"method": "StaticPairList"}],
        "entry_pricing": {"price_side": "same", "use_order_book": False},
        "exit_pricing": {"price_side": "same", "use_order_book": False},
        "order_types": {"entry": "market", "exit": "market", "stoploss": "market"},
        "trading_mode": "spot", "margin_mode": "",
    }
    from freqtrade.resolvers.exchange_resolver import ExchangeResolver
    ex = ExchangeResolver.load_exchange(cfg, validate=False)
    assert type(ex).__name__ == "Alpaca"
