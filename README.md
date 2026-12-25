# freqtrade-alpaca-adapter

Upgrade-safe [Freqtrade](https://www.freqtrade.io/) Alpaca adapter.
Freqtrade ships upstream `ccxt.alpaca` (crypto spot); this package registers a
thin `Alpaca(Exchange)` subclass into `freqtrade.exchange` at interpreter
startup, so `ExchangeResolver` finds it with **zero edits to Freqtrade** and
`pip install --upgrade freqtrade` cannot conflict with it.

Paper-only by construction: the adapter refuses to start unless the Alpaca
trader URLs are the paper endpoint and `ALPACA_LIVE_TRADING` is unset.

## Use

Put this repo root on `PYTHONPATH` (provides `sitecustomize.py`) and set:

```bash
PYTHONPATH=/path/to/freqtrade-alpaca-adapter FT_ALPACA_ADAPTER=1 \
  freqtrade trade --config config.paper.json
```

`config.paper.json`: `exchange.name = "alpaca"`, ccxt_config/async urls trader
+ `data` = `https://paper-api.alpaca.markets`, keys from env
(`ALPACA_API_KEY(ALPACA_KEY_ID)` / secret), `trading_mode = "spot"`.

Equities/options are out of scope: CCXT Alpaca is crypto-only. Spot only
(`fetchPositions` is unsupported upstream).

## Tests

```bash
ft/.venv/bin/python -m pytest tests/ -q   # mock only, no keys, no network orders
```

## FT box (paper) deployment delta

On a box already running Freqtrade with this config shape (e.g. the
`mzvolmom_opt_wideroi_alpaca_dryrun` bot), the only changes are:

1. Clone this repo on the box; launch with
   `PYTHONPATH=<repo>:<repo>/src FT_ALPACA_ADAPTER=1`.
2. `dry_run: false` + `stake_amount` capped (Alpaca crypto minimum is $10
   notional) + keys injected by the launcher from box env.
3. Verify log line `Using resolved exchange 'Alpaca'...` and
   `git -C ft status` clean (no core edits, ever).

See `examples/paper-box.json` (keys always empty in git).
