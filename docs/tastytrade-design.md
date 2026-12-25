# P6 design: Tastytrade adapter (next broker, same interface)

Status: design only. No code until P6 is prioritized in Macro (MZ_LABS-336).

## Verified starting facts (2026-12-25)

- CCXT has **no** tastytrade exchange (`'tastytrade' in ccxt.exchanges == False`
  in ft/.venv ccxt 4.5.78). Unlike Alpaca, there is nothing to adopt.
- This repo's host already has a read-only Tastytrade feed:
  `app/io/tastytrade_feed.py` (DXLink bars/quotes behind a MarketFeed contract,
  OAuth `scope=read`). Options execution there is deliberately separate.

## Shape (mirrors the Alpaca adapter, one new client)

`Tastytrade(Exchange)` FT subclass registered the same sitecustomize way,
wrapping a small sync+async CCXT-shaped client (`fetch_ohlcv`, `load_markets`,
`fetch_ticker`, `fetch_balance`, `create_order`, `cancel_order`,
`fetch_order`, `fetch_positions`) implemented over Tastytrade REST
(`api.tastytrade.com`) + DXLink bars for OHLCV. Fail-closed like Alpaca:
sandbox endpoint guard, missing-token refusal, unimplemented method raises.

## Scope splits (do not stretch)

- **P6a equities spot:** symbols/streamer instruments -> markets; orders via
  REST; balance from account metrics. Paper/sandbox account first.
- **P6b options:** OCC symbol mapping (e.g. `SPY  251219C00650000`),
  chain/greeks via DXLink quotes; multi-leg orders are out of Freqtrade's
  single-pair model — quote/monitor only until a separate design gate.
- **Auth gate:** OAuth scope must widen from read to trade. That is an
  explicit owner decision + credential rotation plan, not a code detail.

## Acceptance sketch

Contract tests with mocked REST/DXLink payloads (no network, no keys),
resolver-load test like Alpaca's, one sandbox paper equity order filled and
reconciled, `ft/` diff empty. Options execution explicitly non-goal for P6a.
