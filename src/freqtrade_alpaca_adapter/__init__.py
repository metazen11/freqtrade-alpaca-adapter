"""Register Alpaca into freqtrade.exchange so ExchangeResolver finds it."""
from .alpaca_exchange import Alpaca, PaperOnlyError, assert_paper_only

__all__ = ["Alpaca", "PaperOnlyError", "assert_paper_only", "install"]


def install() -> bool:
    """setattr registration mirroring ExchangeResolver._load_exchange's lookup."""
    import freqtrade.exchange as exchanges

    exchanges.Alpaca = Alpaca
    return True
