"""
Strategy backtest: does buying below the all-time high pay off after 30/60/90 days?
Tests my own investing rule, using 5 years of real market data.
Outputs: signal_backtest.xlsx and hit_rate_30d.png
"""
import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
from openpyxl.drawing.image import Image

TICKERS = ["NVDA", "MU", "ALAB", "AAPL", "MSFT", "SPY", "INTC", "PTON"]
HORIZONS = {"30d": 21, "60d": 42, "90d": 63}  # trading days ≈ calendar days

results = []

for ticker in TICKERS:
    # 1. Download 5 years of daily closing prices
    close = yf.Ticker(ticker).history(period="5y")["Close"]
    df = pd.DataFrame({"close": close})

    # 2. Signal: is the stock 20%+ below its highest price so far?  # CHANGED
    df["ath"] = df["close"].cummax()                   # highest close so far
    df["pct_below_ath"] = df["close"] / df["ath"] - 1  # e.g. -0.25 = 25% below high
    df["signal"] = (df["pct_below_ath"] <= -0.20).map(
        {True: "20%+ below ATH", False: "near ATH"}
    )

    # 3. Future returns at each horizon
    for name, days in HORIZONS.items():
        df[f"ret_{name}"] = df["close"].shift(-days) / df["close"] - 1

    df = df.dropna()  # drop days without a future price

    # 4. Score each day: a buy is correct if the price went up  # CHANGED
    for signal, group in df.groupby("signal"):
        row = {"ticker": ticker, "signal": signal, "days": len(group)}
        for name in HORIZONS:
            ret = group[f"ret_{name}"]
            correct = ret > 0  # CHANGED
            row[f"hit_rate_{name}_pct"] = round(correct.mean() * 100, 1)
            row[f"avg_return_{name}_pct"] = round(ret.mean() * 100, 2)
        results.append(row)

summary = pd.DataFrame(results)
print(summary.to_string(index=False))

# 5. Chart: 30-day hit rate, below ATH vs near ATH, per ticker
chart = summary.pivot(index="ticker", columns="signal", values="hit_rate_30d_pct")
ax = chart.plot(kind="bar", figsize=(9, 5))
ax.axhline(50, linestyle="--", linewidth=1, color="gray")  # coin-flip line
ax.set_ylabel("Hit rate after 30 days (%)")
ax.set_title("Buying below all-time high: 30-day hit rate")  # CHANGED
plt.tight_layout()
plt.savefig("hit_rate_30d.png", dpi=150)

# 6. Excel: summary sheet, chart sheet, method notes
with pd.ExcelWriter("signal_backtest.xlsx", engine="openpyxl") as writer:
    summary.to_excel(writer, sheet_name="Summary", index=False)
    pd.DataFrame({"Method": [  # CHANGED: describes the new rule
        "Data: 5 years of daily closing prices from Yahoo Finance.",
        "Signal: '20%+ below ATH' if close is at least 20% below its highest close so far.",
        "Scoring: a buy is correct if the price is higher after the horizon.",
        "Horizons: 21 / 42 / 63 trading days (~30 / 60 / 90 calendar days).",
        "Limitation: 'ATH' = highest close within the 5-year window (ALAB since its 2024 IPO).",
    ]}).to_excel(writer, sheet_name="Method", index=False)
    chart_sheet = writer.book.create_sheet("Chart")
    chart_sheet.add_image(Image("hit_rate_30d.png"), "A1")

print("Saved signal_backtest.xlsx and hit_rate_30d.png")