# PYTHONPATH injection point. Env-gated, lazy: unset FT_ALPACA_ADAPTER=1 -> no-op.
import os

if os.environ.get("FT_ALPACA_ADAPTER") == "1":
    try:
        from freqtrade_alpaca_adapter import install

        install()
    except Exception as exc:  # never break unrelated interpreters on PYTHONPATH
        import sys

        print(f"[freqtrade-alpaca-adapter] disabled: {exc}", file=sys.stderr)
