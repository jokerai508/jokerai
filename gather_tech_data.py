#!/usr/bin/env python3
"""Gather kline data + compute technical indicators for all watchlist/portfolio tickers via Moomoo OpenD."""
import json
import sys
import os
sys.path.insert(0, "/Users/btm6/.hermes/skills/moomoo/moomooapi")
from moomoo import OpenQuoteContext, KLType, AuType, SubType, Session, RET_OK

TICKERS = ["US.CBRS", "US.RIOT", "US.DELL", "US.ANET", "US.AMD",
           "US.MRVL", "US.AVGO", "US.ADBE", "US.TSM", "US.NOK", "US.INTC"]

def rsi(closes, period=14):
    if len(closes) < period + 1:
        return None
    deltas = [closes[i] - closes[i-1] for i in range(1, len(closes))]
    gains = [max(d, 0) for d in deltas]
    losses = [max(-d, 0) for d in deltas]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    rsi_val = 100 - (100 / (1 + rs))
    for i in range(period, len(deltas)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_loss == 0:
            rsi_val = 100.0
        else:
            rs = avg_gain / avg_loss
            rsi_val = 100 - (100 / (1 + rs))
    return round(rsi_val, 1)

def sma(values, period):
    if len(values) < period:
        return None
    return sum(values[-period:]) / period

ctx = None
results = {}
try:
    ctx = OpenQuoteContext(host="127.0.0.1", port=11111)
    for code in TICKERS:
        sub_type = SubType.K_DAY
        ret, msg = ctx.subscribe([code], [sub_type])
        if ret != RET_OK:
            results[code] = {"error": f"subscribe failed: {msg}"}
            continue
        ret, data = ctx.get_cur_kline(code, 260, KLType.K_DAY, AuType.QFQ)
        if ret != RET_OK or data is None or len(data) == 0:
            results[code] = {"error": f"get_cur_kline failed: ret={ret}"}
            continue
        rows = []
        for i in range(len(data)):
            row = data.iloc[i]
            rows.append({
                "time": str(row.get("time_key", "")),
                "open": float(row.get("open", 0) or 0),
                "high": float(row.get("high", 0) or 0),
                "low": float(row.get("low", 0) or 0),
                "close": float(row.get("close", 0) or 0),
                "volume": int(row.get("volume", 0) or 0),
            })
        if len(rows) < 15:
            results[code] = {"error": f"insufficient kline data: {len(rows)} bars"}
            continue
        closes = [r["close"] for r in rows]
        volumes = [r["volume"] for r in rows]
        highs = [r["high"] for r in rows]
        lows = [r["low"] for r in rows]
        latest = rows[-1]
        price = latest["close"]
        # 52-week range: use all available data (up to ~260 days = 1 year)
        period_high = max(highs)
        period_low = min(lows)
        # MA20
        ma20 = sma(closes, 20)
        # Volume 20-day avg
        vol_avg20 = sma(volumes, 20)
        # RSI 14
        rsi14 = rsi(closes, 14)
        # 52w range position %
        if period_high > period_low:
            dist_from_high = (period_high - price) / period_high * 100
            dist_from_low = (price - period_low) / (period_high - period_low) * 100
        else:
            dist_from_high = None
            dist_from_low = None
        results[code] = {
            "code": code,
            "price": price,
            "ma20": round(ma20, 2) if ma20 else None,
            "rsi14": rsi14,
            "volume": latest["volume"],
            "vol_avg20": round(vol_avg20, 0) if vol_avg20 else None,
            "vol_ratio": round(latest["volume"] / vol_avg20, 2) if vol_avg20 and vol_avg20 > 0 else None,
            "period_high": round(period_high, 2),
            "period_low": round(period_low, 2),
            "dist_from_high_pct": round(dist_from_high, 2) if dist_from_high is not None else None,
            "dist_from_low_pct": round(dist_from_low, 2) if dist_from_low is not None else None,
            "bars": len(rows),
        }
finally:
    try:
        ctx.close()
    except Exception:
        pass

# Map short symbol
out = {}
for code, v in results.items():
    sym = code.split(".")[-1]
    out[sym] = v

with open("/Users/btm6/jokerai/tech_data.json", "w") as f:
    json.dump(out, f, indent=2)

print(json.dumps(out, indent=2))
print(f"\nProcessed {len(out)} tickers")
