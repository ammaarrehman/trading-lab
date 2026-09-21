# trading-lab

A small, deliberately cautious experiment: does a simple deterministic
mean-reversion strategy have positive expectancy? The answer "no" is an
acceptable outcome — the point is to find out cheaply.

This repo contains **no trading code**. Nothing here places orders.

## Backtest

`backtest.py` is a **fast-pass rejection screen**, not a validation. It uses
today's mega-cap tickers (hindsight-selected) and Yahoo Finance data, so it
can show a strategy is bad but cannot show one is good.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pandas numpy yfinance
python3 backtest.py --self-test     # offline; RSI, lookahead, random-walk checks
```

Strategy parameters (`P` in `backtest.py`) are frozen. Proposed changes go in
`docs/proposals.md` and are never applied in place.

## Layout

- `artifacts/` — raw Robinhood MCP capability probe (source of truth) and summary
- `docs/results/` — backtest outputs
- `docs/proposals.md` — parameter change ideas, not applied
