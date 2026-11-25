#!/usr/bin/env python3
"""Fetch Moomoo real-time quotes + technical indicators for price-alert report."""
import sys, json
sys.path.insert(0, "/Users/btm6/.hermes/skills/moomoo/moomooapi")
from moomoo import OpenQuoteContext, SubType, KLType, AuType, Session, RET_OK

WATCHLIST = ["CBRS","RIOT","DELL","ANET","AMD","MRVL","AVGO","ADBE"]
PORTFOLIO = ["TSM","NOK","MRVL","INTC","DELL","CBRS","AMD"]
ALL = []
for t in WATCHLIST + PORTFOLIO:
    if t not in ALL:
        ALL.append(t)
CODES = ["US." + t for t in ALL]

def rsi(closes, period=14):
    if len(closes) < period + 1:
        return None
    gains = []; losses = []
    for i in range(1, len(closes)):
        ch = closes[i] - closes[i-1]
        gains.append(max(ch, 0.0)); losses.append(max(-ch, 0.0))
    avg_g = sum(gains[:period]) / period
    avg_l = sum(losses[:period]) / period
    rs = avg_g / avg_l if avg_l > 0 else float('inf')
    cur = 100 - 100 / (1 + rs)
    for i in range(period, len(gains)):
        avg_g = (avg_g * (period - 1) + gains[i]) / period
        avg_l = (avg_l * (period - 1) + losses[i]) / period
        rs = avg_g / avg_l if avg_l > 0 else float('inf')
        cur = 100 - 100 / (1 + rs)
    return round(cur, 2)

def f(v):
    try:
        x = float(v)
        if x != x:  # NaN
            return None
        return x
    except Exception:
        return None

ctx = OpenQuoteContext(host="127.0.0.1", port=11111)
out = {}
try:
    ret, msg = ctx.subscribe(CODES, [SubType.QUOTE])
    if ret == RET_OK:
        ret, qdata = ctx.get_stock_quote(CODES)
        if ret == RET_OK and qdata is not None and len(qdata) > 0:
            for i in range(len(qdata)):
                r = qdata.iloc[i]
                code = str(r["code"])
                out[code] = {
                    "last_price": f(r["last_price"]),
                    "prev_close": f(r["prev_close_price"]),
                    "volume": int(f(r["volume"])) if f(r["volume"]) is not None else 0,
                    "open_price": f(r["open_price"]) if "open_price" in r else None,
                    "high_price": f(r["high_price"]) if "high_price" in r else None,
                    "low_price": f(r["low_price"]) if "low_price" in r else None,
                }
    for t in ALL:
        code = "US." + t
        try:
            ret, data, _ = ctx.request_history_kline(code, start="2026-05-01", end="2026-11-21",
                ktype=KLType.K_DAY, autype=AuType.NONE, max_count=400, session=Session.RTH)
            if ret != RET_OK or data is None or len(data) == 0:
                out.setdefault(code, {})["kline_error"] = f"ret={ret}"
                continue
            rows = []
            for i in range(len(data)):
                r = data.iloc[i]
                rows.append({"close": f(r["close"]), "high": f(r["high"]), "low": f(r["low"]), "volume": int(f(r["volume"])) if f(r["volume"]) is not None else 0})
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
            out.setdefault(code, {}).update({
                "price_px": px, "rsi": r14, "ma20": ma20, "vol_now": vols[-1], "vol20": vol20,
                "vol_ratio": vol_ratio, "hi52": hi52, "lo52": lo52, "hi52_pct": hi52_pct,
                "lo52_pct": lo52_pct, "pos": pos, "bars": len(rows)
            })
        except Exception as e:
            out.setdefault(code, {})["kline_error"] = str(e)
finally:
    ctx.close()

print(json.dumps(out, indent=2))
with open("/Users/btm6/jokerai/pa_data.json", "w") as fh:
    json.dump(out, fh, indent=2)
