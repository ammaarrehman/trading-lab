#!/usr/bin/env python3
"""Render the README charts (light + dark) from a fresh backtest run.

    python3 make_charts.py      # writes docs/img/*.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import backtest as bt

THEMES = {
    "light": dict(bg="#fcfcfb", ink="#0b0b0b", ink2="#52514e", grid="#e4e3df",
                  series="#2a78d6", bench="#8a8984"),
    "dark": dict(bg="#1a1a19", ink="#ffffff", ink2="#c3c2b7", grid="#34332f",
                 series="#3987e5", bench="#8a8984"),
}


def style(ax, th):
    ax.set_facecolor(th["bg"])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(th["grid"])
    ax.tick_params(colors=th["ink2"], length=0, labelsize=10)
    ax.grid(axis="y", color=th["grid"], linewidth=0.8)
    ax.set_axisbelow(True)


def equity_chart(eq, spy_eq, th, path):
    fig, ax = plt.subplots(figsize=(9, 4.2), facecolor=th["bg"])
    style(ax, th)
    ax.plot(spy_eq.index, spy_eq.values, color=th["bench"], linewidth=2)
    ax.plot(eq.index, eq.values, color=th["series"], linewidth=2)
    for s, c, name in ((spy_eq, th["bench"], "SPY buy & hold"),
                       (eq, th["series"], "Strategy (10bp slippage)")):
        ax.annotate(f"{name}  ${s.iloc[-1]:,.0f}", (s.index[-1], s.iloc[-1]),
                    xytext=(8, 0), textcoords="offset points", va="center",
                    color=th["ink"], fontsize=10)
    ax.yaxis.set_major_formatter(lambda v, _: f"${v:,.0f}")
    ax.set_title("$250 invested, 2015–2026", loc="left", color=th["ink"],
                 fontsize=13, fontweight="bold", pad=12)
    fig.subplots_adjust(left=0.08, right=0.74, top=0.86, bottom=0.1)
    fig.savefig(path, dpi=160, facecolor=th["bg"])
    plt.close(fig)


def slippage_chart(rows, th, path):
    fig, ax = plt.subplots(figsize=(9, 3.8), facecolor=th["bg"])
    style(ax, th)
    labels = [f"{b} bp" for b, _ in rows]
    vals = [r * 100 for _, r in rows]
    bars = ax.bar(labels, vals, width=0.55, color=th["series"])
    ax.axhline(0, color=th["ink2"], linewidth=1)
    ax.set_ylim(min(vals) - 18, max(vals) + 15)
    for b, v in zip(bars, vals):
        ax.annotate(f"{v:+.0f}%", (b.get_x() + b.get_width() / 2, v),
                    xytext=(0, 6 if v >= 0 else -14), textcoords="offset points",
                    ha="center", color=th["ink"], fontsize=10)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_title("Total return vs. slippage per side — edge gone by 25 bp",
                 loc="left", color=th["ink"], fontsize=13, fontweight="bold",
                 pad=12)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.85, bottom=0.1)
    fig.savefig(path, dpi=160, facecolor=th["bg"])
    plt.close(fig)


def main():
    tk = [t.strip() for t in bt.DEFAULT_TICKERS.split(",")]
    data, spy = bt.fetch(tk, "2015-01-01", None)
    m = bt.metrics(bt.run_backtest(data, spy, start="2015-01-01"), spy)
    eq = m["eq"]
    sp = spy.loc[eq.index[0]:eq.index[-1], "close"]
    spy_eq = sp / sp.iloc[0] * bt.P["starting_equity"]
    rows = [(b, bt.metrics(bt.run_backtest(data, spy, start="2015-01-01",
                                           slippage_bps=b), spy)["total"])
            for b in (5, 10, 25, 50)]
    for name, th in THEMES.items():
        equity_chart(eq, spy_eq, th, f"docs/img/equity-{name}.png")
        slippage_chart(rows, th, f"docs/img/slippage-{name}.png")
    print(f"{len(data)} tickers; charts written to docs/img/")


if __name__ == "__main__":
    main()
