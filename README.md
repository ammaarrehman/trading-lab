# trading-lab

[![self-tests](https://github.com/ammaarrehman/trading-lab/actions/workflows/self-tests.yml/badge.svg)](https://github.com/ammaarrehman/trading-lab/actions/workflows/self-tests.yml)

**Does a simple mean-reversion strategy have an edge worth trading with an AI agent?**
I set the pass/fail rules before looking at any data, built a backtest designed to
catch its own bugs, and ran it. **The answer was no, so the project stopped
before any money traded.** That was the intended outcome if the strategy failed.

> Status: **Concluded — four experiments, every strategy rejected, $0 lost.** No live trading code exists in this repo.

| Experiment | What was tested | Result |
|---|---|---|
| [Stock mean reversion](#experiment-1-stock-mean-reversion-rejected) | RSI(2) dip-buying on 50 large caps, 2015–2026 | **Rejected** — edge gone by 0.25% cost per trade |
| [Crypto trend filter](#experiment-2-crypto-trend-filter-rejected) | BTC/ETH above 200-day average, 2015–2026 | **Rejected** — didn't beat just holding Bitcoin |
| [Kalshi 15-minute markets](#experiment-3-kalshi-15-minute-bitcoin-markets-all-rejected) | 3 popular bot strategies, 8,623 real markets | **Rejected** — all three lose money after fees |
| [Monthly dual momentum](#experiment-4-monthly-dual-momentum-rejected) | A published ETF strategy, tested after its publication date | **Rejected** — worked before the book came out, lagged SPY after |

Every experiment's pass/fail rules were in git **before** its results existed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/method-dark.svg">
  <img alt="How every experiment was run: 1 write the rules, 2 commit to git, 3 build and self-test, 4 download data and run once, 5 verdict by the rules" src="docs/img/method-light.svg">
</picture>

### Proof the rules came first

Git records when each file was committed, so the order is visible in the history:

| | Rules committed | Engine committed | Results committed |
|---|---|---|---|
| Stock mean reversion | [`4fee93e`](https://github.com/ammaarrehman/trading-lab/commit/4fee93ec367250f9b8471a3c2c2d31dc4df772ec) Sep 20, 22:40 (decision table in `CLAUDE.md`) | [`f907d18`](https://github.com/ammaarrehman/trading-lab/commit/f907d1862a48a6fc3d58042ac7e8abe380da777d) 22:41 | [`0a9afb7`](https://github.com/ammaarrehman/trading-lab/commit/0a9afb76ce6dc92cca41a5d70bfbec0cb5c890a0) 22:48 |
| Crypto trend filter | [`ddb0b41`](https://github.com/ammaarrehman/trading-lab/commit/ddb0b417e42154f80cb6434d90e5ee1fa9f33f89) 00:44 | [`fbc8894`](https://github.com/ammaarrehman/trading-lab/commit/fbc88943fcf7543766dbce2f715856d81f529b89) 00:45 | [`b9651a6`](https://github.com/ammaarrehman/trading-lab/commit/b9651a682fca907b567da6cfebd22c4b76235c4b) 00:45 |
| Dual momentum | [`03613d7`](https://github.com/ammaarrehman/trading-lab/commit/03613d7340073008bdf18d5505b138214765763c) 03:16 | [`f2874d2`](https://github.com/ammaarrehman/trading-lab/commit/f2874d2d02764e8d9f911424c17aafc079a9f244) 03:17 | [`5b86549`](https://github.com/ammaarrehman/trading-lab/commit/5b8654913826659a0446efed18403f67e69884ef) 03:18 |
| Kalshi 15-minute | [`df46bc9`](https://github.com/ammaarrehman/trading-lab/commit/df46bc97acf895a0664d2e42e35d1b76aa6a2a4e) 01:13 | [`fcb192a`](https://github.com/ammaarrehman/trading-lab/commit/fcb192a43be148d893e02930546cde1099241d7c) 01:14 | [`f476564`](https://github.com/ammaarrehman/trading-lab/commit/f47656460d937654d8538fe2b50e3def3283eae0) 01:52 |

Times are US Eastern; experiments 2–4 ran on Sep 21, 2026. Between the Kalshi
engine and its results, two commits changed only the downloader ([`29ef0cf`](https://github.com/ammaarrehman/trading-lab/commit/29ef0cf90ddaae4a8a1402f89da10c438014c8bd),
[`7281b2d`](https://github.com/ammaarrehman/trading-lab/commit/7281b2db4862652c7d2a0423f1f938d65b8236d2)); no strategy or rule
changed. For experiment 1, the rules were settled in earlier planning sessions and
first entered git with the project itself.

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

## Experiment 1: stock mean reversion (rejected)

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

## Experiment 2: crypto trend filter (rejected)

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

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/crypto-dark.png">
  <img alt="Log-scale chart: $250 held in Bitcoin grows to about $79,000; with the 200-day trend filter it grows to about $30,600" src="docs/img/crypto-light.png">
</picture>

**Verdict: rejected** ([full output](docs/results/crypto-trend-2026-09-21.txt)).
On Bitcoin the filter didn't beat simply holding. It fell short on Sharpe, didn't
reduce the drawdown enough (the bar was ≤ 60% of holding's), failed at 2% costs,
and only 1 of 3 neighboring averages agreed. On Ethereum it did better
(Sharpe 0.84 vs 0.64) but still missed the drawdown bar.

The 150-day average happened to beat holding on Bitcoin. Switching to it now
would be exactly the after-the-fact tuning this project exists to avoid, so it
stays a footnote.

## Experiment 3: Kalshi 15-minute Bitcoin markets (all rejected)

Every 15 minutes, Kalshi opens a contract that pays $1 if Bitcoin ends the window
higher than it started. Online, AI "bots" trading these markets are popular, so I
tested the three strategies people most often describe, using **real minute-by-minute
Kalshi quotes for all 8,623 markets from Jun 22 to Sep 20, 2026**. Kalshi's public
API provides these read-only, with no account needed. Each trade buys at the ask,
sells at the bid, and pays Kalshi's taker fee.

[Rules committed before downloading any data](docs/preregistration-kalshi15m.md) ·
[full output](docs/results/kalshi15m-2026-09-21.txt)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/kalshi-dark.png">
  <img alt="Profit per contract after fees: buy the leader -0.92 cents (82% win rate), late snipe -2.19 cents (92% win rate), buy cheap and sell up 15 cents -4.53 cents (32% win rate)" src="docs/img/kalshi-light.png">
</picture>

| Strategy | Trades | Won | Before fees | After fees | Verdict |
|---|---|---|---|---|---|
| **Buy the leader** (minute 10, hold) | 8,315 | 82% | −0.03¢ | −0.92¢ | Rejected |
| **Late snipe** (buy 90–97¢ at minute 13) | 1,485 | 92% | −1.80¢ | −2.19¢ | Rejected |
| **Buy cheap, sell +15¢** (≤30¢ at minute 5) | 3,934 | 32% | −2.96¢ | −4.53¢ | Rejected |

What the data says:
- **A high win rate isn't a profit.** The late snipe won 92% of the time and still
  lost money. Paying 93¢ to win 7¢ means a single loss erases about 13 wins.
- **Prices were already fair.** Even before fees, none of the three strategies had
  an edge, so the market had priced in what these rules look at.
- **This matches an independent measurement.** A separate team measured
  buy-the-leader on 6,298 Kalshi windows and found a gross edge of about +0.67¢
  against a ~1.55¢ fee, roughly −0.9¢ net ([source](https://www.botforkalshi.com/blog/kalshi-bitcoin-bot)).
  This test got −0.92¢.
- **Buying both sides for under $1** (the "arbitrage" often shown) can't happen on
  one Kalshi order book: YES ask + NO ask = $1 + the spread. The profitable
  version spans two platforms and needs sub-second speed. Polymarket has since added
  fees of about 3% on 15-minute markets aimed at those bots.

Pre-registration also caught a data trap. Kalshi serves markets older than about two
months from a separate archive. A naive download would have silently tested only
the recent half of the window.

## Experiment 4: monthly dual momentum (rejected)

Every earlier strategy died on trading costs, so the last candidate trades about once a
month. Rather than invent rules, I tested a **published** strategy exactly as written:
Gary Antonacci's *Global Equities Momentum* (from the 2014 book *Dual Momentum Investing*).
At each month's end, if US stocks' 12-month return beats short-term Treasuries, hold
whichever of US (SPY) or international (EFA) stocks is stronger; otherwise hold bonds (AGG).

Copying published rules leaves nothing to tune. It also means **2015–2026 is genuine
out-of-sample data**: it all comes after the book. 2004–2014 checks that the code
reproduces the published results. [Rules committed first](docs/preregistration-dual-momentum.md) ·
[full output](docs/results/dual-momentum-2026-09-21.txt)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/momentum-dark.png">
  <img alt="Log-scale chart 2004-2026: dual momentum leads SPY until the 2014 publication date, then falls behind; $250 ends at about $1,466 versus $2,572 for SPY" src="docs/img/momentum-light.png">
</picture>

| | 2004–2014 (book's era) | | 2015–2026 (after publication) | |
|---|---|---|---|---|
| | **Dual momentum** | SPY | **Dual momentum** | SPY |
| Annual return | **11.1%** | 7.9% | 5.4% | **13.7%** |
| Sharpe | **0.81** | 0.49 | 0.42 | **0.85** |
| Max drawdown | **−22.8%** | −55.4% | −38.1% | **−32.0%** |
| Switches | 13 | — | 24 | — |

**Verdict: rejected.** The code reproduces the published edge: before 2015 the
strategy beat SPY and avoided most of the 2008 crash. After publication, it earned
less than half of SPY's return, and its worst drawdown was *deeper* than SPY's. The
strategy rode the whole 2020 crash, switched to bonds at the bottom and missed the
rebound. In 2022 it moved to bonds in June, and the "safe" bond fund fell 13% that year. Every robustness check agreed.

This is the most common way published strategies die: an edge that's real in the
research period and then fades once people know about it. Only an out-of-sample test
shows that.

## Safety design

The account holds real money, so the setup assumed any AI involved could make mistakes:

- **The AI never placed, changed or cancelled an order.** All authenticated Robinhood
  probes were run by me, not the model.
- **A later audit found a gap in the guardrail.** The client-side block list named the
  Robinhood tools under one prefix, but the desktop connector exposed them under a
  different one, so the rules would not have matched. Nothing was ever called, and the
  fix was structural: the Robinhood connector was disconnected, since no remaining
  step needed it. Lesson: test that a permission rule actually blocks something;
  don't assume it does.
- Strategy parameters could not change after results were seen.
- The raw platform schema was treated as the source of truth over any model's claims.
- The planned architecture (never built) kept the only order credential in a separate
  deterministic process. The LLM could only accept, reject or rank candidates that the
  rules had already produced.

## What I took away

- **Writing the pass/fail rules first is what makes a result believable.** Without them, the 150-day crypto average or a 5bp cost assumption would have been easy to reach for.
- **Finding a dead strategy cheaply is a success.** This cost $0 in trading losses and caught the failure before any automation was built.
- **Costs dominate short-horizon strategies.** Going from 5bp to 25bp slippage turned +53% into −41%, and on Kalshi, fees turned roughly break-even into a steady loss.
- **A published edge isn't a current edge.** Dual momentum reproduced its book-era results, then lagged the market for 11 years after publication.
- **A 92% win rate can still lose money.** What matters is how much you win compared with how much you lose.
- **Guardrails need testing too.** A block list that looked right didn't match the real tool names.
- **Cross-checking two models found bugs that each model missed on its own**, but the lookahead and invariant tests are what made the engine trustworthy.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 backtest.py --self-test        # offline, seconds
python3 backtest.py                    # downloads data, full run
python3 backtest.py --slippage-sweep

python3 crypto_trend.py --self-test && python3 crypto_trend.py
python3 kalshi15m.py --self-test
python3 kalshi15m.py --fetch && python3 kalshi15m.py   # ~30 min download
python3 dual_momentum.py --self-test && python3 dual_momentum.py

python3 make_charts.py && python3 make_charts.py --crypto \
  && python3 make_charts.py --kalshi && python3 make_charts.py --momentum
```

## Layout

- `backtest.py` — stock mean-reversion engine, self-tests, reporting
- `crypto_trend.py` — crypto trend-filter test, self-tests
- `kalshi15m.py` — Kalshi 15-minute markets test: downloader, strategies, self-tests
- `dual_momentum.py` — monthly dual momentum test, self-tests
- `make_charts.py` — renders the README charts
- `artifacts/` — raw Robinhood MCP schema dump (source of truth), checksum, capability notes
- `docs/preregistration-*.md` — rules written before each follow-up test
- `docs/results/` — test outputs
- `docs/proposals.md` — research on what others run, and candidate next versions (not applied)
- `CLAUDE.md` — the working rules given to the AI coding assistant (a snapshot from the start of the project; its status section is out of date by design)

Not investment advice. This is an experiment, and its conclusion is negative.
