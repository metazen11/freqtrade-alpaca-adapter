"""Upgrade-safety pin: the adapter may only depend on these public FT/ccxt names.
If a Freqtrade upgrade renames/removes one, this test fails in CI before users do.
"""
import sys
sys.path.insert(0, "src")


def test_public_surface_present():
    import ccxt
    from freqtrade.exchange import Exchange
    from freqtrade.exchange.exchange_utils import validate_exchange
    from freqtrade.resolvers.exchange_resolver import ExchangeResolver

    a = ccxt.alpaca()
    for name in ("fetch_ohlcv", "fetch_ticker", "fetch_balance", "create_market_buy_order",
                 "create_market_sell_order", "fetch_order", "cancel_order", "fetch_my_trades",
                 "load_markets"):
        assert callable(getattr(a, name)), name
    valid, *_ = validate_exchange("alpaca")
    assert valid is True
    assert callable(ExchangeResolver.load_exchange)


def test_adapter_imports_no_private_ft_internals():
    import ast, pathlib
    src = pathlib.Path("src/freqtrade_alpaca_adapter/alpaca_exchange.py").read_text()
    tree = ast.parse(src)
    imports = []
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            imports.append(n.module or "")
        elif isinstance(n, ast.Import):
            imports += [a.name for a in n.names]
    assert imports == ["os", "freqtrade.exchange"], imports
