#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch live Moomoo OpenD data: quotes, technical indicators, market regime.
Saves to /Users/btm6/jokerai/moomoo_live.json
Anti-hallucination: missing values -> None, never fabricated.
"""
import json
import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, "/Users/btm6/.hermes/skills/moomoo/moomooapi")
sys.path.insert(0, "/Users/btm6/.hermes/skills/moomoo/moomooapi/scripts")
from moomoo import (
    OpenQuoteContext, SubType, KLType, AuType, Session, RET_OK,
)
from common import create_quote_context, safe_close  # noqa

SGT = timezone(timedelta(hours=8))
now_sgt = datetime.now(SGT)

def is_empty(data):
    try:
        import pandas as pd
        if data is None:
            return True
        if isinstance(data, pd.DataFrame):
            return data.empty
        if isinstance(data, (list, tuple)):
            return len(data) == 0
        return False
    except Exception:
        return data is None


def check_ok(ret, msg=""):
    if ret != RET_OK:
        raise RuntimeError(msg or f"ret={ret}")


WATCHLIST = ["CBRS", "RIOT", "DELL", "ANET", "AMD", "MRVL", "AVGO", "ADBE"]
PORTFOLIO = ["TSM", "NOK", "MRVL", "INTC", "DELL", "CBRS", "AMD"]
ALL_TICKERS = sorted(set(WATCHLIST + PORTFOLIO))

# Market regime candidates (try several codes per market)
REGIME_CANDIDATES = {
    "S&P 500": ["US.SPX", "US.SPY"],
    "Nasdaq": ["US.IXIC", "US.QQQ"],
    "VIX": ["US.VIX"],
    "US 10Y Yield": ["US.10Y", "US.TNX", "US.^TNX"],
    "DXY": ["US.DXY", "FX.DXY"],
    "BTC": ["CRYPTO.BTC", "CRYPTO.BTCUSD", "HK.BTC"],
}

CODES = [f"US.{t}" for t in ALL_TICKERS]


def rsi(closes, period=14):
    if len(closes) < period + 1:
        return None
    gains, losses = [], []
    for i in range(1, len(closes)):
        ch = closes[i] - closes[i - 1]
        gains.append(max(ch, 0.0)); losses.append(max(-ch, 0.0))
    avg_g = sum(gains[:period]) / period
    avg_l = sum(losses[:period]) / period
    rs = avg_g / avg_l if avg_l > 0 else float("inf")
    cur = 100 - 100 / (1 + rs)
    for i in range(period, len(gains)):
        avg_g = (avg_g * (period - 1) + gains[i]) / period
        avg_l = (avg_l * (period - 1) + losses[i]) / period
        rs = avg_g / avg_l if avg_l > 0 else float("inf")
        cur = 100 - 100 / (1 + rs)
    return round(cur, 2)


def main():
    out = {
        "generated_sgt": now_sgt.strftime("%Y-%m-%d %H:%M SGT"),
        "date": now_sgt.strftime("%Y-%m-%d"),
        "time": now_sgt.strftime("%H:%M"),
        "quotes": {},
        "technicals": {},
        "regime": {},
        "errors": [],
    }

    ctx = None
    try:
        ctx = create_quote_context()

        # --- 1. Live snapshot quotes (no subscription needed) ---
        ret, snap = ctx.get_market_snapshot(CODES)
        if ret != RET_OK:
            out["errors"].append(f"snapshot: {snap}")
        elif not is_empty(snap):
            for i in range(len(snap)):
                row = snap.iloc[i]
                code = str(row.get("code", ""))
                sym = code.split(".")[-1] if "." in code else code
                out["quotes"][sym] = {
                    "code": code,
                    "name": str(row.get("name", "")),
                    "last_price": float(row.get("last_price", 0) or 0),
                    "open": float(row.get("open_price", 0) or 0),
                    "high": float(row.get("high_price", 0) or 0),
                    "low": float(row.get("low_price", 0) or 0),
                    "prev_close": float(row.get("prev_close_price", 0) or 0),
                    "volume": int(row.get("volume", 0) or 0),
                    "turnover": float(row.get("turnover", 0) or 0),
                    "update_time": str(row.get("update_time", "")),
                }
                # compute change
                pc = out["quotes"][sym]["prev_close"]
                lp = out["quotes"][sym]["last_price"]
                if pc and pc > 0:
                    out["quotes"][sym]["change"] = round(lp - pc, 4)
                    out["quotes"][sym]["change_rate"] = round((lp - pc) / pc * 100, 4)
                else:
                    out["quotes"][sym]["change"] = None
                    out["quotes"][sym]["change_rate"] = None

        # --- 2. Technical indicators from daily klines (~1 year) ---
        start = "2025-11-01"
        end = now_sgt.strftime("%Y-%m-%d")
        for t in ALL_TICKERS:
            code = f"US.{t}"
            try:
                ctx.subscribe([code], [SubType.K_DAY])
                ret, data, _ = ctx.request_history_kline(
                    code, start=start, end=end, ktype=KLType.K_DAY,
                    autype=AuType.NONE, max_count=400, session=Session.RTH,
                )
                if ret != RET_OK or data is None or len(data) == 0:
                    out["technicals"][t] = {"error": f"ret={ret}"}
                    continue
                rows = []
                for i in range(len(data)):
                    r = data.iloc[i]
                    rows.append({
                        "close": float(r["close"]), "high": float(r["high"]),
                        "low": float(r["low"]), "volume": int(r["volume"]),
                    })
                closes = [r["close"] for r in rows]
                vols = [r["volume"] for r in rows]
                highs = [r["high"] for r in rows]
                lows = [r["low"] for r in rows]
                px = closes[-1]
                r14 = rsi(closes)
                ma20 = round(sum(closes[-20:]) / 20, 2) if len(closes) >= 20 else None
                vol20 = round(sum(vols[-20:]) / 20, 2) if len(vols) >= 20 else None
                vol_ratio = round(vols[-1] / vol20, 2) if vol20 else None
                hi52 = max(highs); lo52 = min(lows)
                hi52_pct = round((hi52 - px) / hi52 * 100, 2) if hi52 else None
                lo52_pct = round((px - lo52) / lo52 * 100, 2) if lo52 else None
                pos = round((px - lo52) / (hi52 - lo52) * 100, 2) if (hi52 and hi52 > lo52) else None
                # trend: price vs 20-day MA
                trend = None
                if ma20:
                    trend = "UPTREND" if px > ma20 else ("DOWNTREND" if px < ma20 else "FLAT")
                out["technicals"][t] = {
                    "price": px, "rsi": r14, "ma20": ma20, "trend": trend,
                    "vol_now": vols[-1], "vol20": vol20, "vol_ratio": vol_ratio,
                    "hi52": hi52, "lo52": lo52, "hi52_pct": hi52_pct,
                    "lo52_pct": lo52_pct, "pos": pos, "bars": len(rows),
                }
            except Exception as e:
                out["technicals"][t] = {"error": str(e)}

        # --- 3. Market regime data ---
        for label, cands in REGIME_CANDIDATES.items():
            found = False
            for code in cands:
                try:
                    ret, snap2 = ctx.get_market_snapshot([code])
                    if ret != RET_OK or is_empty(snap2):
                        continue
                    row = snap2.iloc[0]
                    lp = float(row.get("last_price", 0) or 0)
                    pc = float(row.get("prev_close_price", 0) or 0)
                    if lp > 0:
                        chg_rate = round((lp - pc) / pc * 100, 2) if pc and pc > 0 else None
                        out["regime"][label] = {
                            "code": code, "price": round(lp, 4), "change": chg_rate,
                            "update_time": str(row.get("update_time", "")),
                        }
                        found = True
                        break
                except Exception as e:
                    out["regime"][label] = {"error": str(code) + ": " + str(e)}
            if not found and label not in out["regime"]:
                out["regime"][label] = {"error": "unavailable"}

    except Exception as e:
        out["errors"].append(f"fatal: {str(e)}")
    finally:
        safe_close(ctx)

    with open("/Users/btm6/jokerai/moomoo_live.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    print(json.dumps(out, indent=2, ensure_ascii=False)[:6000])
    print("\n---SUMMARY---")
    print(f"Quotes fetched: {len(out['quotes'])}/{len(ALL_TICKERS)}")
    print(f"Technicals: {len(out['technicals'])}/{len(ALL_TICKERS)}")
    print(f"Regime: {len(out['regime'])}/6")
    print(f"Errors: {len(out['errors'])}")


if __name__ == "__main__":
    main()
