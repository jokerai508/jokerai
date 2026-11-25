#!/usr/bin/env python3
"""Fresh fetch for price-alert 02:00 SGT run: snapshots + daily kline technicals."""
import sys, os, json
SCRIPTS = "/Users/btm6/.hermes/skills/moomoo/moomooapi/scripts"
sys.path.insert(0, SCRIPTS)
from common import (create_quote_context, check_ret, safe_close, is_empty,
                    safe_get, safe_float, safe_int, KLType, SubType, AuType, Session)

WATCH = ["US.CBRS","US.RIOT","US.DELL","US.ANET","US.AMD","US.MRVL","US.AVGO","US.ADBE","US.TSM","US.NOK","US.INTC"]

def rsi(closes, period=14):
    if len(closes) < period+1:
        return None
    gains=[]; losses=[]
    for i in range(1,len(closes)):
        ch=closes[i]-closes[i-1]
        gains.append(max(ch,0)); losses.append(max(-ch,0))
    ag=sum(gains[:period])/period; al=sum(losses[:period])/period
    for i in range(period,len(gains)):
        ag=(ag*(period-1)+gains[i])/period
        al=(al*(period-1)+losses[i])/period
    if al==0: return 100.0
    rs=ag/al
    return 100.0 - 100.0/(1.0+rs)

def compute_tech(kl, last_price, last_vol):
    closes=[r["close"] for r in kl]
    highs=[r["high"] for r in kl]
    lows=[r["low"] for r in kl]
    vols=[r["volume"] for r in kl]
    out={}
    out["rsi14"]=round(rsi(closes),1) if closes else None
    out["ma20"]=round(sum(closes[-20:])/min(len(closes[-20:]),20),2) if len(closes)>=20 else None
    out["avg_vol20"]=int(sum(vols[-20:])/min(len(vols[-20:]),20)) if len(vols)>=20 else None
    # 52w ~ last 252 bars
    w=252
    out["hi52"]=max(highs[-w:]) if highs else None
    out["lo52"]=min(lows[-w:]) if lows else None
    if out["ma20"] and last_price:
        out["vs_ma20"] = "UP" if last_price>out["ma20"] else "DOWN"
        out["ma20_dist"] = round((last_price-out["ma20"])/out["ma20"]*100,1)
    else:
        out["vs_ma20"]=None; out["ma20_dist"]=None
    if out["avg_vol20"] and last_vol:
        out["vol_ratio"]=round(last_vol/out["avg_vol20"],2)
    else:
        out["vol_ratio"]=None
    if out["hi52"] and out["lo52"] and last_price:
        out["dd_high"]=round((out["hi52"]-last_price)/out["hi52"]*100,1)
        out["up_low"]=round((last_price-out["lo52"])/out["lo52"]*100,1)
        rng=out["hi52"]-out["lo52"]
        out["pos_pct"]=round((last_price-out["lo52"])/rng*100,1) if rng>0 else None
    else:
        out["dd_high"]=None; out["up_low"]=None; out["pos_pct"]=None
    return out

ctx=create_quote_context()
res={}
try:
    # snapshot for all tickers at once
    ret,data=ctx.get_market_snapshot(WATCH)
    check_ret(ret,data,ctx,"snapshot")
    snap={}
    if not is_empty(data):
        for i in range(len(data)):
            row=data.iloc[i] if hasattr(data,"iloc") else data[i]
            code=safe_get(row,"code",default="N/A")
            snap[code]={
                "name":safe_get(row,"name",default=""),
                "last":safe_float(safe_get(row,"last_price",0)),
                "prev_close":safe_float(safe_get(row,"prev_close_price",0)),
                "open":safe_float(safe_get(row,"open_price",0)),
                "high":safe_float(safe_get(row,"high_price",0)),
                "low":safe_float(safe_get(row,"low_price",0)),
                "volume":safe_int(safe_get(row,"volume",0)),
                "turnover":safe_float(safe_get(row,"turnover",0)),
                "upd":safe_get(row,"update_time",default=""),
                "hi52_snap":safe_float(safe_get(row,"high_52week",0)) or None,
                "lo52_snap":safe_float(safe_get(row,"low_52week",0)) or None,
            }
    # kline per ticker
    for code in WATCH:
        entry={"snap":snap.get(code)}
        try:
            start="2025-07-01"
            ret,kd,pk=ctx.request_history_kline(code,start=start,end="2026-11-23",
                ktype=KLType.K_DAY,autype=AuType.QFQ,max_count=300)
            check_ret(ret,kd,ctx,"kline "+code)
            kl=[]
            if not is_empty(kd):
                for i in range(len(kd)):
                    row=kd.iloc[i] if hasattr(kd,"iloc") else kd[i]
                    kl.append({"close":safe_float(safe_get(row,"close",0)),
                               "high":safe_float(safe_get(row,"high",0)),
                               "low":safe_float(safe_get(row,"low",0)),
                               "volume":safe_int(safe_get(row,"volume",0))})
            last=snap.get(code,{}).get("last",0)
            lv=snap.get(code,{}).get("volume",0)
            entry["tech"]=compute_tech(kl,last,lv) if kl else None
            entry["bars"]=len(kl)
        except Exception as e:
            entry["tech"]=None; entry["kerr"]=str(e)
        res[code]=entry
    print(json.dumps(res,ensure_ascii=False))
except Exception as e:
    print(json.dumps({"error":str(e),"partial":res},ensure_ascii=False))
    sys.exit(1)
finally:
    safe_close(ctx)
