# trading-lab

**Does a simple mean-reversion strategy have an edge worth trading with an AI agent?**
I set the pass/fail rules before looking at any data, built a backtest designed to
catch its own bugs, and ran it. **The answer was no, so the project stopped
before any money traded.** That was the intended outcome if the strategy failed.

> Status: **Concluded — two pre-registered strategies tested, both rejected.** No live trading code exists in this repo.

## Background

In 2026 Robinhood released an MCP server that lets AI agents (like Claude) read
market data and place orders in a dedicated "Agentic" brokerage account. I opened
one with $250 to answer two questions, in order:

1. Does a deterministic, rules-based strategy have positive expectancy?
2. Only if yes: does an LLM filtering its trade candidates improve it?

The second question never came up, because the first answer was no.

## Approach

### 1. Probe the platform before designing anything
I dumped the raw MCP `tools/list` schema (`artifacts/mcp-tools-list.json`,
checksummed in `SHA256SUMS`) and wrote down what it actually supports,
instead of trusting any model's description of it. Findings are in
[`artifacts/CAPABILITIES.md`](artifacts/CAPABILITIES.md). They include:

- `place_equity_order` supports a `ref_id` idempotency key, which makes crash-safe order retry simple
- Fractional shares are **market-order only**, which rules out limit-order entries at a $250 account size
- Stop orders are regular-hours only, so they give no protection against overnight gaps
- The account's settings don't limit which tools the MCP exposes. The only restriction is client-side tool permissions

### 2. Freeze the strategy and the decision rules first
Long-only short-horizon mean reversion on large caps:

| | Rule |
|---|---|
| Regime | SPY > 200-day SMA and ticker > 200-day SMA |
| Entry | RSI(2) < 10, close < 5-day SMA, ATR14/close < 6% |
| Exit | close > 5-day SMA, stop at entry − 2.5×ATR, 10-day time stop, or regime break |
| Sizing | 1% account risk per trade, max 20% per position, max 3 positions, ≥40% cash |

The go/no-go rules were written down **before any results existed**. For example:
*"If the edge disappears at 25bp slippage, stop."* The parameters are frozen in
code. Proposed changes go to [`docs/proposals.md`](docs/proposals.md) and are never applied in place.

### 3. Make the backtest prove it isn't cheating
[`backtest.py`](backtest.py) includes an offline self-test:

- **Lookahead detector:** it multiplies every price after a cutoff date by 1,000,000
  and checks that every decision, entry and equity value *before* the cutoff is
  identical. If future data leaked into past decisions, this fails.
- **Risk invariants:** every simulated fill is checked against the 1% risk, 20% position cap,
  40% cash floor and 3-position limits.
- **RSI correctness** and a random-walk sanity check.

Two AI models (Claude and ChatGPT) reviewed the engine against each other, which
found about a dozen issues before the real run. Examples: indicators with no warm-up
data, position size computed from the previous close instead of the actual fill,
and a NaN RSI that silently passed as a valid entry signal.

The simulated entries are dollar-amount market orders at the next open, matching
Robinhood's fractional-share rules.

## Result

50 large-cap stocks, Jan 2015 – Sep 2026, $250 start
([full output](docs/results/fastpass-2026-09-20.txt)):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/equity-dark.png">
  <img alt="Equity curve: the strategy grows $250 to about $306 while SPY buy-and-hold grows it to about $1,125" src="docs/img/equity-light.png">
</picture>

| | Strategy | SPY buy & hold |
|---|---|---|
| Trades | 1,225 | — |
| Win rate | 61.1% | — |
| Profit factor | 1.10 | — |
| Annual return | 1.7% | ~13.7% |
| Sharpe | 0.31 | 0.82 |
| Max drawdown | −16.5% | −33.7% |

Sensitivity to execution cost ([sweep](docs/results/slippage-2026-09-20.txt)):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/slippage-dark.png">
  <img alt="Total return by slippage: +54% at 5bp, +23% at 10bp, -41% at 25bp, -81% at 50bp" src="docs/img/slippage-light.png">
</picture>

| Slippage per side | Return | Sharpe | Profit factor |
|---|---|---|---|
| 5 bp | +53.5% | 0.62 | 1.23 |
| 10 bp | +22.5% | 0.31 | 1.10 |
| **25 bp** | **−40.9%** | **−0.68** | **0.76** |
| 50 bp | −81.4% | −2.18 | 0.40 |

**Verdict: rejected.** The edge disappears at realistic trading costs, and the Sharpe
is weak even on a universe that flatters it. The universe was today's mega-caps,
chosen with hindsight, which inflates results, and the strategy still failed.
The signal fired often enough (6,475 candidates on 1,650 days), so the problem
wasn't frequency. Per the pre-registered rules, the project stopped here.

(Data note: Yahoo Finance's adjusted prices shift slightly between downloads, so
reruns vary by about half a percentage point of total return. The verdict doesn't change.)

## Follow-up: crypto trend filter (also rejected)

Crypto was the obvious next idea, but Robinhood's crypto costs are higher
(its fee schedule shows about 0.95% of each trade collected via the spread). So
the only reasonable crypto candidate trades rarely: **hold the coin above its
200-day average, cash below**, with 1% cost per trade.

This time the rules and pass/fail criteria were
[committed to GitHub before any crypto data was loaded](docs/preregistration-crypto.md),
and the engine was committed before its first real run. The commit history
shows the order.

| BTC, Apr 2015 – Sep 2026, 1%/side | Trend filter | Buy & hold |
|---|---|---|
| Annual return | 52.1% | 65.3% |
| Sharpe | 1.06 | 1.10 |
| Max drawdown | −71.6% | −83.4% |
| Round trips | 37 | — |

**Verdict: rejected** ([full output](docs/results/crypto-trend-2026-09-21.txt)).
On Bitcoin the filter didn't beat simply holding. It fell short on Sharpe, didn't
reduce the drawdown enough (the bar was ≤ 60% of holding's), failed at 2% costs,
and only 1 of 3 neighboring averages agreed. On Ethereum it did better
(Sharpe 0.84 vs 0.64) but still missed the drawdown bar.

The 150-day average happened to beat holding on Bitcoin. Switching to it now
would be exactly the after-the-fact tuning this project exists to avoid, so it
stays a footnote.

## Safety design

The account holds real money, so the setup assumed any AI involved could make mistakes:

- The AI assistant was **never given order access**. Order, cancel and exercise tools
  are denied at the client, and all authenticated Robinhood probes were run by me, not the model.
- Strategy parameters could not change after results were seen.
- The raw platform schema was treated as the source of truth over any model's claims.
- The planned architecture (never built) kept the only order credential in a separate
  deterministic process. The LLM could only accept, reject or rank candidates that the
  rules had already produced.

## What I took away

- **Writing the pass/fail rules first is what makes a result believable.** Without them, the 150-day crypto average or a 5bp cost assumption would have been easy to reach for.
- **Finding a dead strategy cheaply is a success.** This cost $0 in trading losses and caught the failure before any automation was built.
- **Costs dominate short-horizon strategies.** Going from 5bp to 25bp slippage turned +53% into −41%.
- **Cross-checking two models found bugs that each model missed on its own**, but the lookahead and invariant tests are what made the engine trustworthy.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pandas numpy yfinance
python3 backtest.py --self-test        # offline, seconds
python3 backtest.py                    # downloads data, full run
python3 backtest.py --slippage-sweep
pip install matplotlib && python3 make_charts.py   # README charts
```

## Layout

- `backtest.py` — stock mean-reversion engine, self-tests, reporting
- `crypto_trend.py` — crypto trend-filter test, self-tests
- `make_charts.py` — renders the README charts
- `artifacts/` — raw Robinhood MCP schema dump (source of truth), checksum, capability notes
- `docs/results/` — backtest outputs
- `docs/proposals.md` — research on what others run, and candidate next versions (not applied)
- `CLAUDE.md` — the working rules given to the AI coding assistant

Not investment advice. This is an experiment, and its conclusion is negative.
