"""
Signal backtest: are simple bullish/bearish calls right after 30/60/90 days?
Mirrors Tyger AI's prediction scoring, using 5 years of real market data.
Outputs: signal_backtest.xlsx and hit_rate_30d.png
"""
import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
from openpyxl.drawing.image import Image

TICKERS = ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "SPY"]
HORIZONS = {"30d": 21, "60d": 42, "90d": 63}  # trading days ≈ calendar days

results = []

for ticker in TICKERS:
    # 1. Download 5 years of daily closing prices
    close = yf.Ticker(ticker).history(period="5y")["Close"]
    df = pd.DataFrame({"close": close})

    # 2. Signal: bullish if price is above its 50-day moving average
    df["ma50"] = df["close"].rolling(50).mean()
    df["signal"] = (df["close"] > df["ma50"]).map({True: "bullish", False: "bearish"})

    # 3. Future returns at each horizon
    for name, days in HORIZONS.items():
        df[f"ret_{name}"] = df["close"].shift(-days) / df["close"] - 1

    df = df.dropna()  # drop days without a full 50-day average or future price

    # 4. Score each signal like the app does: was the call correct?
    for signal, group in df.groupby("signal"):
        row = {"ticker": ticker, "signal": signal, "days": len(group)}
        for name in HORIZONS:
            ret = group[f"ret_{name}"]
            correct = (ret > 0) if signal == "bullish" else (ret < 0)
            row[f"hit_rate_{name}_pct"] = round(correct.mean() * 100, 1)
            row[f"avg_return_{name}_pct"] = round(ret.mean() * 100, 2)
        results.append(row)

summary = pd.DataFrame(results)
print(summary.to_string(index=False))

# 5. Chart: 30-day hit rate, bullish vs bearish, per ticker
chart = summary.pivot(index="ticker", columns="signal", values="hit_rate_30d_pct")
ax = chart.plot(kind="bar", figsize=(9, 5))
ax.axhline(50, linestyle="--", linewidth=1, color="gray")  # coin-flip line
ax.set_ylabel("Hit rate after 30 days (%)")
ax.set_title("50-day moving-average signal: 30-day hit rate")
plt.tight_layout()
plt.savefig("hit_rate_30d.png", dpi=150)

# 6. Excel: summary sheet, chart sheet, method notes
with pd.ExcelWriter("signal_backtest.xlsx", engine="openpyxl") as writer:
    summary.to_excel(writer, sheet_name="Summary", index=False)
    pd.DataFrame({"Method": [
        "Data: 5 years of daily closing prices from Yahoo Finance.",
        "Signal: bullish if close > 50-day moving average, else bearish.",
        "Scoring: bullish is correct if price rose; bearish is correct if price fell.",
        "Horizons: 21 / 42 / 63 trading days (~30 / 60 / 90 calendar days).",
        "Mirrors the 30/60/90-day prediction scoring in the Tyger AI app.",
    ]}).to_excel(writer, sheet_name="Method", index=False)
    chart_sheet = writer.book.create_sheet("Chart")
    chart_sheet.add_image(Image("hit_rate_30d.png"), "A1")

print("Saved signal_backtest.xlsx and hit_rate_30d.png")