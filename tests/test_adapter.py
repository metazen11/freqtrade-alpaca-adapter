import os, sys
sys.path.insert(0, "src")
import pytest

from freqtrade_alpaca_adapter import Alpaca, assert_paper_only, install
from freqtrade_alpaca_adapter.alpaca_exchange import PAPER_TRADER_URL, PaperOnlyError
from freqtrade.exchange import Exchange


def test_paper_guard_accepts_paper():
    assert_paper_only([{"urls": {"trader": PAPER_TRADER_URL}}])


def test_paper_guard_rejects_live(monkeypatch):
    with pytest.raises(PaperOnlyError):
        assert_paper_only([{"urls": {"trader": "https://api.alpaca.markets"}}])


def test_paper_guard_rejects_live_env(monkeypatch):
    monkeypatch.setenv("ALPACA_LIVE_TRADING", "1")
    with pytest.raises(PaperOnlyError):
        assert_paper_only([{"urls": {"trader": PAPER_TRADER_URL}}])


def test_install_registers_for_resolver():
    assert install()
    import freqtrade.exchange as exchanges
    found = getattr(exchanges, "Alpaca")
    assert found is Alpaca and issubclass(found, Exchange)


def test_ccxt_alpaca_validates_in_freqtrade():
    from freqtrade.exchange.exchange_utils import validate_exchange

    valid, *_ = validate_exchange("alpaca")
    assert valid is True
