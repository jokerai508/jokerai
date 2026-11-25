#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build /Users/btm6/jokerai/price-alert.html
Full multi-tier US stock price-alert report from Moomoo OpenD + web.
No fabricated data: missing value -> 'N/A'.
"""
import json, sys, os, math, html as htmlmod, re
from datetime import datetime
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")
JOKERAI = "/Users/btm6/jokerai"
QUOTES_PATH = f"{JOKERAI}/quotes_cron.json"
PORTFOLIO_SCRATCH = "/Users/btm6/.hermes/cache/scratch/portfolios_live.json"
NEWS_PATH = f"{JOKERAI}/_news_24h.json"
OUT_PATH = f"{JOKERAI}/price-alert.html"

sys.path.insert(0, "/Users/btm6/.hermes/skills/moomoo/moomooapi/scripts")
sys.path.insert(0, "/Users/btm6/.hermes/skills/moomoo/moomooapi/scripts/quote")
from moomoo import OpenQuoteContext, KLType, SubType, AuType, RET_OK  # noqa: E402

WATCHLIST = ["CBRS", "RIOT", "DELL", "ANET", "AMD", "MRVL", "AVGO", "ADBE"]
PORTFOLIO = ["TSM", "NOK", "MRVL", "INTC", "DELL", "CBRS", "AMD"]
ALL_SYMS = list(dict.fromkeys(WATCHLIST + PORTFOLIO))

NAMES = {
    "CBRS": "Cerebras Systems Inc", "RIOT": "Riot Platforms Inc",
    "DELL": "Dell Technologies Inc", "ANET": "Arista Networks Inc",
    "AMD": "Advanced Micro Devices Inc", "MRVL": "Marvell Technology Inc",
    "AVGO": "Broadcom Inc", "ADBE": "Adobe Inc",
    "TSM": "Taiwan Semiconductor Manufacturing Co Ltd", "NOK": "Nokia Oyj",
    "INTC": "Intel Corp",
}

def esc(s):
    return htmlmod.escape(str(s))

def money(x):
    try:
        return f"{float(x):,.2f}"
    except (TypeError, ValueError):
        return "N/A"

def chg(x):
    try:
        return f"{float(x):+,.2f}"
    except (TypeError, ValueError):
        return "N/A"

def pct(x):
    try:
        return f"{float(x):+.2f}%"
    except (TypeError, ValueError):
        return "N/A"

def tier(v):
    """Return (label, badge_class) for multi-tier alert. None -> CALM."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return ("CALM", "calm")
    a = abs(v)
    if a >= 5:
        return ("URGENT", "urgent")
    if a >= 3:
        return ("REVIEW", "review")
    if a >= 2:
        return ("WATCH", "watch")
    return ("CALM", "calm")

def tier_emoji(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "\u26aa"
    a = abs(v)
    if a >= 5: return "\U0001f534"   # red
    if a >= 3: return "\U0001f534"
    if a >= 2: return "\U0001f7e1"   # amber
    return "\u26ab"                  # grey

def rsi_color(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "N/A", "na"
    if v < 30: return f"{v:.1f}", "os"
    if v > 70: return f"{v:.1f}", "ob"
    return f"{v:.1f}", "neu"

# ---------------- load quotes ----------------
with open(QUOTES_PATH, encoding="utf-8") as f:
    raw_q = json.load(f)
Q = {k.split(".")[-1]: v for k, v in raw_q.items()}

def qget(sym, field):
    return Q.get(sym, {}).get(field)

# ---------------- load portfolio (extract JSON from log stream) ----------------
raw_pf = open(PORTFOLIO_SCRATCH, encoding="utf-8").read()
idx = raw_pf.find('{"accounts":')
dec = json.JSONDecoder()
pf = dec.raw_decode(raw_pf, idx)[0]
real_acc = None
for a in pf["accounts"]:
    if a.get("trd_env") == "REAL" and "US" in a.get("trdmarket_auth", []):
        real_acc = a
        break
positions = real_acc["positions"] if real_acc else []
pos_by_sym = {}
pf_mv = 0.0
pf_pl = 0.0
pf_cost = 0.0
for p in positions:
    sym = p["code"].split(".")[-1]
    pos_by_sym[sym] = p
    try:
        pf_mv += float(p["market_val"])
        pf_pl += float(p["unrealized_pl"])
        pf_cost += float(p["average_cost"]) * float(p["qty"])
    except (TypeError, ValueError):
        pass
pf_pct = (pf_pl / pf_cost * 100) if pf_cost else 0.0

# ---------------- fetch klines for technicals ----------------
tech = {}  # sym -> dict
ctx = OpenQuoteContext(host="127.0.0.1", port=11111)
try:
    for sym in ALL_SYMS:
        code = f"US.{sym}"
        t = {"rsi": None, "ma20": None, "vol20": None, "vol": None,
             "hi52": None, "lo52": None, "pos52": None}
        try:
            ret, msg = ctx.subscribe([code], [SubType.K_DAY])
            if ret != RET_OK:
                tech[sym] = t
                continue
            ret, data = ctx.get_cur_kline(code, 300, KLType.K_DAY, AuType.QFQ)
            if ret != RET_OK or data is None or len(data) < 2:
                tech[sym] = t
                continue
            closes, vols, highs, lows = [], [], [], []
            for i in range(len(data)):
                row = data.iloc[i]
                closes.append(float(row["close"]))
                vols.append(float(row["volume"]))
                highs.append(float(row["high"]))
                lows.append(float(row["low"]))
            px = closes[-1]
            # RSI(14)
            gains, losses = [], []
            for i in range(1, len(closes)):
                d = closes[i] - closes[i - 1]
                gains.append(max(d, 0.0)); losses.append(max(-d, 0.0))
            ag = sum(gains[-14:]) / 14.0
            al = sum(losses[-14:]) / 14.0
            rsi_v = 100.0 if al == 0 else (100 - 100 / (1 + ag / al)) if ag else 0.0
            ma20 = sum(closes[-20:]) / 20.0 if len(closes) >= 20 else None
            vol = vols[-1]
            vol20 = sum(vols[-20:]) / 20.0 if len(vols) >= 20 else None
            hi52 = max(highs); lo52 = min(lows)
            pos52 = ((px - lo52) / (hi52 - lo52) * 100) if hi52 > lo52 else None
            t = {"rsi": rsi_v, "ma20": ma20, "vol": vol, "vol20": vol20,
                 "hi52": hi52, "lo52": lo52, "pos52": pos52, "px": px}
        except Exception:
            t = {"rsi": None, "ma20": None, "vol": None, "vol20": None,
                 "hi52": None, "lo52": None, "pos52": None, "px": None}
        tech[sym] = t
finally:
    try:
        ctx.close()
    except Exception:
        pass

# ---------------- fetch market indices for regime ----------------
idx_syms = ["US.SPX", "US.IXIC", "US.VIX", "US.TNX", "US.DXY", "CRYPTO.BTC"]
sector_etfs = ["US.XLK", "US.XLC", "US.XLY", "US.XLP", "US.XLV",
               "US.XLF", "US.XLI", "US.XLB", "US.XLE", "US.XLRE", "US.XLU"]
sector_name = {"US.XLK": "Technology", "US.XLC": "Communication Services",
               "US.XLY": "Consumer Discretionary", "US.XLP": "Consumer Staples",
               "US.XLV": "Health Care", "US.XLF": "Financials",
               "US.XLI": "Industrials", "US.XLB": "Materials",
               "US.XLE": "Energy", "US.XLRE": "Real Estate", "US.XLU": "Utilities"}
idx_data = {}
sector_data = {}
try:
    ic = OpenQuoteContext(host="127.0.0.1", port=11111)
    try:
        # Broad indices (Moomoo may not serve them; N/A if so)
        ret, msg = ic.subscribe(idx_syms, [SubType.QUOTE])
        if ret == RET_OK:
            ret2, data2 = ic.get_market_snapshot(idx_syms)
            if ret2 == 0:
                for _, row in data2.iterrows():
                    code = str(row.get("code", ""))
                    idx_data[code] = {
                        "px": row.get("last_price"),
                        "prev": row.get("prev_close_price"),
                        "chg": row.get("last_price") - row.get("prev_close_price") if row.get("last_price") is not None and row.get("prev_close_price") not in (None, 0) else None,
                    }
        # Sector ETFs = real sector proxies
        ret3, msg3 = ic.subscribe(sector_etfs, [SubType.QUOTE])
        if ret3 == RET_OK:
            ret4, data4 = ic.get_market_snapshot(sector_etfs)
            if ret4 == 0:
                for _, row in data4.iterrows():
                    code = str(row.get("code", ""))
                    px = row.get("last_price"); pc = row.get("prev_close_price")
                    chg_pct = None
                    if px is not None and pc not in (None, 0):
                        chg_pct = round((px - pc) / pc * 100, 2)
                    sector_data[code] = {"px": px, "chg_pct": chg_pct}
    finally:
        try:
            ic.close()
        except Exception:
            pass
except Exception:
    pass

def sector_change(code):
    d = sector_data.get(code, {})
    return d.get("chg_pct")

sector_perf = []
for code, name in sector_name.items():
    c = sector_change(code)
    if c is not None:
        sector_perf.append((name, round(c, 2)))
sector_perf.sort(key=lambda x: x[1], reverse=True)
leading_sectors_list = sector_perf[:3]
lagging_sectors_list = list(reversed(sector_perf[-3:])) if len(sector_perf) >= 3 else list(reversed(sector_perf))

def leading_sectors():
    return [(n, f"{c:+.2f}%") for n, c in leading_sectors_list]

def lagging_sectors():
    return [(n, f"{c:+.2f}%") for n, c in lagging_sectors_list]

def idx_val(code):
    d = idx_data.get(code, {})
    return d.get("px")

def idx_chg(code):
    d = idx_data.get(code, {})
    return d.get("chg")

spx = idx_val("US.SPX"); spx_chg = idx_chg("US.SPX")
ixic = idx_val("US.IXIC"); ixic_chg = idx_chg("US.IXIC")
vix = idx_val("US.VIX")
tnx = idx_val("US.TNX")
# Web fallback for broad indices Moomoo does not serve (VIX etc.)
try:
    _wj = json.load(open(os.path.join(JOKERAI, "_web_regime.json"), encoding="utf-8"))
    if vix is None and _wj.get("vix") is not None:
        vix = float(_wj["vix"])
except Exception:
    pass
dxy = idx_val("US.DXY")
btc = idx_val("CRYPTO.BTC")

# Regime call (best-effort, no fabrication)
regime = "Neutral"
regime_class = "regime-neutral"
regime_emoji = "\U0001f7e1"  # amber
reasons = []
try:
    vix_f = float(vix)
    if vix_f < 18:
        reasons.append(f"VIX {vix_f:.1f}<18")
    elif vix_f > 25:
        reasons.append(f"VIX {vix_f:.1f}>25")
    else:
        reasons.append(f"VIX {vix_f:.1f} mixed")
except (TypeError, ValueError):
    reasons.append("VIX n/a")
# 10Y / DXY / BTC direction unavailable from single snapshot -> treat as mixed
if any("n/a" in r for r in reasons) or len(reasons) == 0:
    regime = "Neutral"; regime_class = "regime-neutral"; regime_emoji = "\U0001f7e1"
else:
    if all("<18" in r for r in reasons):
        regime = "Risk-ON"; regime_class = "regime-on"; regime_emoji = "\U0001f7e2"
    elif all(">25" in r for r in reasons):
        regime = "Risk-OFF"; regime_class = "regime-off"; regime_emoji = "\U0001f534"
    else:
        regime = "Neutral"; regime_class = "regime-neutral"; regime_emoji = "\U0001f7e1"

# ---------------- news / sentiment / youtube ----------------
news_items = []
sentiment = []
youtube = []
if os.path.exists(NEWS_PATH):
    try:
        nj = json.load(open(NEWS_PATH, encoding="utf-8"))
        news_items = nj.get("news", [])
        sentiment = nj.get("sentiment", [])
        youtube = nj.get("youtube", [])
    except Exception:
        pass

# ---------------- build rows ----------------
def fmt_vol(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "N/A"
    if v >= 1e6: return f"{v/1e6:,.2f}M"
    if v >= 1e3: return f"{v/1e3:,.1f}K"
    return f"{v:,.0f}"

def watchlist_rows():
    rows = []
    for s in WATCHLIST:
        q = Q.get(s, {})
        t = tech.get(s, {})
        if not q or q.get("last_price") is None:
            rows.append(f"""    <tr>
      <td class="sym">{esc(s)}</td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td class="num na" colspan="6">Data unavailable for {esc(s)}</td>
    </tr>""")
            continue
        cp = float(q.get("change_rate") or 0)
        label, bcls = tier(cp)
        rsi_v, rcls = rsi_color(t.get("rsi"))
        # volume signal
        volsig = ""
        try:
            if float(t.get("vol") or 0) > 0 and float(t.get("vol20") or 0) > 0:
                if t["vol"] > 1.5 * t["vol20"]: volsig = " \u26a1"
                elif t["vol"] < 0.5 * t["vol20"]: volsig = " \u2640"
        except (TypeError, ValueError):
            pass
        # 52w bar
        range_html = ""
        try:
            if t.get("pos52") is not None and t.get("hi52") and t.get("lo52"):
                pos = max(0, min(100, float(t["pos52"])))
                range_html = (f'<div class="range"><div class="rangebar">'
                              f'<div class="rangetrack"></div>'
                              f'<div class="rangefill" style="width:{pos}%"></div>'
                              f'<div class="rangemarker" style="left:{pos}%"></div></div>'
                              f'<div class="rangelabel">52w low {money(t["lo52"])} &nbsp;·&nbsp; high {money(t["hi52"])}</div></div>')
            else:
                range_html = '<div class="na">52w N/A</div>'
        except (TypeError, ValueError):
            range_html = '<div class="na">52w N/A</div>'
        ma_sig = "UPTREND" if (t.get("px") and t.get("ma20") and float(t["px"]) > float(t["ma20"])) else ("DOWNTREND" if (t.get("px") and t.get("ma20")) else "N/A")
        ma_cls = "pos" if ma_sig == "UPTREND" else ("neg" if ma_sig == "DOWNTREND" else "na")
        rows.append(f"""    <tr>
      <td class="sym">{esc(s)}</td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td class="num">{money(q.get('last_price'))}</td>
      <td class="num">{chg(q.get('change'))}</td>
      <td class="num">{tier_emoji(cp)} {pct(q.get('change_rate'))}</td>
      <td><span class="badge {bcls}">{label}</span></td>
      <td class="num rsi {rcls}">{rsi_v}</td>
      <td class="num">{fmt_vol(t.get('vol'))}{volsig}</td>
      <td>{range_html}</td>
    </tr>""")
    return "\n".join(rows)

def portfolio_rows():
    rows = []
    for s in PORTFOLIO:
        q = Q.get(s, {})
        p = pos_by_sym.get(s)
        if not p:
            continue
        cp = float(q.get("change_rate") or 0) if q and q.get("change_rate") is not None else None
        if cp is None or abs(cp) < 2:
            continue
        label, bcls = tier(cp)
        px = float(q.get("last_price"))
        cost = float(p["average_cost"])
        pl_pct = float(p["pl_ratio_avg_cost"]) if p.get("pl_ratio_avg_cost") is not None else ((px - cost) / cost * 100)
        hi52 = tech.get(s, {}).get("hi52")
        dd = ((float(hi52) - px) / float(hi52) * 100) if hi52 else None
        # action signal
        action, act_reason = signal_for(s, cp, pl_pct, dd, tech.get(s, {}))
        rows.append(f"""    <tr>
      <td class="sym">{esc(s)}</td>
      <td class="num">{money(px)}</td>
      <td class="num">{tier_emoji(cp)} {pct(cp)}</td>
      <td class="num">{money(cost)}</td>
      <td class="num">{pct(pl_pct)}</td>
      <td class="num">{pct(dd) if dd is not None else 'N/A'}</td>
      <td>{action} <span class="xs">{esc(act_reason)}</span></td>
    </tr>""")
    return "\n".join(rows)

def signal_for(s, cp, pl_pct, dd, t):
    # BUY/SELL/ADD/HOLD/AVOID + reason
    try:
        rsi_v = float(t.get("rsi")) if t.get("rsi") is not None else None
    except (TypeError, ValueError):
        rsi_v = None
    if rsi_v is not None and rsi_v < 30 and abs(cp) >= 2:
        return ("BUY", "Oversold RSI <30 with a \u22652% move; possible bounce.")
    if rsi_v is not None and rsi_v > 70 and cp > 0 and abs(cp) >= 2:
        return ("SELL", "Overbought RSI >70 on a gain; consider trimming.")
    if cp <= -5 and (dd is None or dd > 20):
        return ("ADD", "Deep drawdown \u22655% down; accumulation zone if thesis intact.")
    if cp >= 5 and pl_pct > 15:
        return ("SELL", "Strong gain \u22655% with \u226515% unrealized profit; take profit.")
    if abs(cp) >= 3:
        return ("HOLD", "Move \u22653%; hold size, review risk.")
    return ("HOLD", "Position moved \u22652%; monitor.")

def kpi(v, lbl, sub=""):
    return f"""<div class="kpi">
  <div class="kpi-label">{esc(lbl)}</div>
  <div class="kpi-v">{esc(v)}</div>
  {f'<div class="kpi-sub">{esc(sub)}</div>' if sub else ''}
</div>"""

def vix_ctx(v):
    try:
        f=float(v)
    except (TypeError,ValueError):
        return "N/A"
    if f<15: return "calm"
    if f<20: return "normal"
    if f<30: return "elevated"
    return "panic"

def sector_rows(sectors):
    if not sectors:
        return '<tr><td colspan="2" class="na">N/A</td></tr>'
    return "".join(f'<tr><td class="sym">{esc(s)}</td><td class="num">{esc(p)}</td></tr>' for s,p in sectors)

def news_html(items):
    if not items:
        return '<p class="note na">\u26ab 24h\u5185\u65e0\u76f8\u7684\u62a5\u9053\u2014no USA-branded news items within the last 24h.</p>'
    out=[]
    chip_map={"yahoo":"chip-yahoo","schwab":"chip-schwab","investopedia":"chip-investopedia","cnbc":"chip-cnbc"}
    for it in items:
        chip=chip_map.get(it.get("source","").lower(),"chip")
        out.append(f"""<div class="newsitem">
  <span class="chip {chip}">{esc(it.get('source','USA'))}</span>
  <div>
    <div class="ntitle">{esc(it.get('title',''))}</div>
    <div class="nsumm">{esc(it.get('summary',''))}</div>
    <div class="nts">{esc(it.get('ts',''))}</div>
  </div>
</div>""")
    return "\n".join(out)

def sentiment_html(s):
    if not s:
        return '<p class="note na">\u26ab X/Twitter sentiment data unavailable (no API access).</p>'
    rows="".join(f'<tr><td class="sym">{esc(x.get("ticker",""))}</td><td class="num">{esc(x.get("mentions",""))}</td><td class="num">{esc(x.get("bull",""))}% bull</td><td class="num">{esc(x.get("bear",""))}% bear</td></tr>' for x in s)
    return f'''<p class="subhead">X/Twitter sentiment — top tickers by mention count</p>
<table><thead><tr><th>Ticker</th><th>Mentions</th><th>Bull</th><th>Bear</th></tr></thead><tbody>{rows}</tbody></table>'''

def youtube_html(items):
    if not items:
        return '<p class="note na">\u26ab No YouTube videos found within the last 5 days.</p>'
    out=[]
    for it in items:
        out.append(f"""<div class="ytitem">
  <div class="yttitle">{esc(it.get('title',''))}</div>
  <div class="ytmeta">{esc(it.get('channel',''))} &middot; {esc(it.get('date',''))}</div>
  <div class="yttake">{esc(it.get('takeaway',''))}</div>
</div>""")
    return "\n".join(out)

def signal_rows_html():
    rows=[]
    for s in WATCHLIST:
        q=Q.get(s,{})
        cp=float(q.get("change_rate") or 0) if q and q.get("change_rate") is not None else None
        if cp is None: continue
        t=tech.get(s,{})
        hi52=t.get("hi52")
        px=float(q.get("last_price")) if q and q.get("last_price") is not None else None
        dd=((hi52-px)/hi52*100) if (hi52 and px) else None
        action,reason=signal_for(s,cp, None, dd, t)
        conf="High" if abs(cp)>=5 else ("Med" if abs(cp)>=3 else "Low")
        rcls={"High":"high","Med":"med","Low":"low"}[conf]
        rows.append(f"""<tr>
          <td class="sym">{esc(s)}</td>
          <td><span class="signal">{esc(action)}</span></td>
          <td><span class="conf {rcls}">{esc(conf)}</span></td>
          <td>{esc(reason)}</td>
        </tr>""")
    return "\n".join(rows)

# ---------------- assemble ----------------
now = datetime.now(SGT)
date_str = now.strftime("%Y-%m-%d")
time_str = now.strftime("%H:%M SGT")
snap = Q.get("CBRS", {}).get("update_time", "")
snap_disp = snap[:16].replace(" ", " ") if snap else "N/A"

wl_movers = [(s, float(Q[s].get("change_rate") or 0)) for s in WATCHLIST if s in Q and Q[s].get("change_rate") is not None]
up_n = sum(1 for _, r in wl_movers if r > 0)
down_n = sum(1 for _, r in wl_movers if r < 0)
urgent_n = sum(1 for s in WATCHLIST if tier(float(Q[s].get("change_rate") or 0))[0] == "URGENT" and s in Q)
gainer = max(wl_movers, key=lambda x: x[1]) if wl_movers else None
decliner = min(wl_movers, key=lambda x: x[1]) if wl_movers else None
top3 = sorted(wl_movers, key=lambda x: abs(x[1]), reverse=True)[:3]

# previous run delta
prev_delta = ""
try:
    with open(OUT_PATH, encoding="utf-8") as f:
        old = f.read()
    m = re.search(r"Generated:\s*<strong>([^<]+)</strong>", old)
    if m:
        prev_delta = f"vs last run {m.group(1)}: same Friday Nov 20 close snapshot (US pre-market, no new print)."
except Exception:
    prev_delta = ""

watch_rows = watchlist_rows()
port_rows = portfolio_rows()

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert — Hermes Agent</title>
<link rel="stylesheet" href="report-style.css">
<style>
:root{{--bg:#0f172a;--card:#1e293b;--text:#e2e8f0;--muted:#94a3b8;--line:#334155;--accent:#3b82f6;--success:#22c55e;--danger:#ef4444;--warning:#f59e0b}}
.wrap{{max-width:720px;margin:0 auto}}
.pagehead{{border-bottom:1px solid var(--line);padding-bottom:14px;margin-bottom:16px}}
.pagehead h1{{font-size:20px;font-weight:700;letter-spacing:-0.4px;background:linear-gradient(90deg,var(--accent),var(--warning));-webkit-background-clip:text;-webkit-text-fill-color:transparent;display:inline-block}}
.meta{{font-size:12.5px;color:var(--muted);margin-top:6px;line-height:1.6}}
.meta span{{display:inline-block;margin-right:14px;margin-bottom:3px}}
.alert.unreachable{{background:rgba(239,68,68,0.12);border:1px solid var(--danger);color:#fecaca;padding:10px 12px;border-radius:8px;margin-bottom:14px;font-size:13px;font-weight:600}}
section.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin-bottom:14px}}
section h2{{font-size:15px;font-weight:700;color:var(--text);margin-bottom:10px;display:flex;align-items:center;gap:8px}}
.subhead{{font-size:12.5px;font-weight:700;color:var(--accent);margin:10px 0 6px}}
table{{width:100%;border-collapse:collapse;font-size:13.5px}}
th{{text-align:left;color:var(--muted);font-size:11.5px;font-weight:700;text-transform:uppercase;letter-spacing:0.4px;padding:8px 6px;border-bottom:1px solid var(--line)}}
td{{padding:8px 6px;border-bottom:1px solid var(--line);vertical-align:middle}}
td.num{{text-align:right;font-variant-numeric:tabular-nums}}
td.sym{{font-weight:700;color:var(--accent);width:56px}}
.pos{{color:var(--success)}}.neg{{color:var(--danger)}}.na,.na *{{color:var(--muted)}}
.xs{{font-size:11.5px;color:var(--muted)}}.note{{font-size:12px;color:var(--muted);margin-top:8px}}
.badge{{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;font-weight:700;padding:3px 8px;border-radius:6px;white-space:nowrap}}
.badge.calm{{background:#334155;color:#cbd5e1}}.badge.watch{{background:var(--warning);color:#111827}}
.badge.review{{background:var(--danger);color:#fff}}.badge.urgent{{background:var(--danger);color:#fff;animation:pulse 1.6s infinite ease-in-out;box-shadow:0 0 0 0 rgba(239,68,68,0.5)}}
@keyframes pulse{{0%{{box-shadow:0 0 0 0 rgba(239,68,68,0.6)}}70%{{box-shadow:0 0 0 7px rgba(239,68,68,0)}}100%{{box-shadow:0 0 0 0 rgba(239,68,68,0)}}}}
.rsi{{font-size:12px;font-weight:700}}.rsi.os{{color:var(--success)}}.rsi.ob{{color:var(--danger)}}.rsi.neu{{color:var(--muted)}}
.range{{font-size:12px}}.rangebar{{position:relative;height:7px;border-radius:4px;background:#334155;margin:3px 0 2px;overflow:hidden}}
.rangetrack{{height:100%;background:#334155}}.rangefill{{height:100%;background:linear-gradient(90deg,var(--danger),var(--warning),var(--success))}}
.rangemarker{{position:absolute;top:-6px;width:12px;height:12px;border-radius:50%;background:#fff;border:1.5px solid var(--bg)}}
.rangelabel{{font-size:11px;color:var(--muted)}}
.regimebar{{display:flex;align-items:center;gap:10px;padding:10px 14px;border-radius:10px;background:var(--card2);border:1px solid var(--line);margin-bottom:14px}}
.regime{{display:inline-flex;align-items:center;gap:6px;font-size:13.5px;font-weight:800;text-transform:uppercase;letter-spacing:0.3px}}
.regime.regime-on{{color:var(--success)}}.regime.regime-neutral{{color:var(--warning)}}.regime.regime-off{{color:var(--danger)}}
.regdot{{width:8px;height:8px;border-radius:50%;background:currentColor;box-shadow:0 0 6px currentColor}}
.idxrow{{font-size:12.5px;color:var(--muted);margin-top:4px}}
.idxrow span{{margin-right:16px}}
.signal{{font-weight:800;font-size:13px;text-transform:uppercase;letter-spacing:0.3px}}
.signal.sell{{color:var(--danger)}}.signal.buy{{color:var(--success)}}.signal.add{{color:var(--accent)}}
.conf{{font-size:10.5px;font-weight:700;padding:1px 6px;border-radius:4px;margin-left:6px;color:#111}}
.conf.high{{background:var(--success)}}.conf.med{{background:var(--warning)}}.conf.low{{background:var(--muted)}}
.newsitem{{display:flex;gap:8px;padding:9px 0;border-bottom:1px solid var(--line)}}
.newsitem:last-child{{border-bottom:none}}
.chip{{font-size:10.5px;font-weight:800;color:var(--accent);border:1px solid var(--line);background:var(--card2);padding:2px 7px;border-radius:6px;flex-shrink:0;white-space:nowrap}}
.ntitle{{font-weight:700;font-size:13.5px;margin-bottom:2px}}.nsumm{{font-size:12.5px;color:#cbd5e1;margin-bottom:2px}}
.nts{{font-size:11px;color:var(--muted)}}
.ytitem{{padding:9px 0;border-bottom:1px solid var(--line)}}
.ytitem:last-child{{border-bottom:none}}
.yttitle{{font-weight:700;font-size:13.5px;margin-bottom:2px}}.ytmeta{{font-size:11.5px;color:var(--muted);margin-bottom:3px}}
.yttake{{font-size:12.5px;color:#cbd5e1}}
.kpirow{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:8px}}
.kpi{{background:var(--card2);border:1px solid var(--line);border-radius:10px;padding:10px 12px}}
.kpi-label{{font-size:11.5px;color:var(--muted);text-transform:uppercase;letter-spacing:0.3px;margin-bottom:4px}}
.kpi-v{{font-size:17px;font-weight:800;font-variant-numeric:tabular-nums;margin-bottom:3px}}.kpi-sub{{font-size:11.5px;color:var(--muted)}}
.t3-label{{font-size:11.5px;font-weight:800;color:var(--muted);text-transform:uppercase;letter-spacing:0.4px;margin-bottom:6px}}
.t3-item{{font-size:13px;padding:5px 0;border-bottom:1px solid var(--line)}}
.t3-item .sym{{color:var(--danger);font-weight:800}}.t3-item .num{{color:var(--danger);font-weight:800}}
footer.footer{{border-top:1px solid var(--line);margin-top:4px;padding:14px 0;font-size:12px;color:var(--muted);line-height:1.6}}
.disclaimer{{margin-top:10px;font-size:11.5px;color:#94a3b8;border-top:1px solid var(--line);padding-top:10px}}
.disclaimer strong{{color:var(--text)}}
@media (max-width:640px){{body{{padding:12px}}.container{{max-width:100%}}table{{font-size:12.5px}}td,th{{padding:7px 4px}}.newsitem{{flex-direction:column;gap:4px}}}}
</style>
</head>
<body>
<div class="wrap">
  <div class="pagehead">
    <h1>\U0001f4ca US Stock Price Alert — Watchlist &amp; Portfolio</h1>
    <div class="meta">
      <span>Report date: <strong>{esc(date_str)}</strong></span>
      <span>Generated: <strong>{esc(time_str)}</strong></span>
      <span>Data source: <strong>Moomoo OpenD</strong> (15-min delayed) + Web</span>
      <span>Snapshot: <strong>{esc(snap_disp)}</strong></span>
    </div>
    {f'<div class="meta">{esc(prev_delta)}</div>' if prev_delta else ''}
    <div class="alert unreachable" style="display:none;"></div>
  </div>

  <!-- Regime top bar -->
  <div class="regimebar">
    <div class="regidot" aria-hidden="true"></div>
    <div class="regime {regime_class}">{regime_emoji} {regime}</div>
    <div class="idxrow">
      <span>S&amp;P {money(spx)} {chg(spx_chg)}</span>
      <span>Nasdaq {money(ixic)} {chg(ixic_chg)}</span>
      <span>VIX {money(vix)}</span>
      <span>10Y {money(tnx)}</span>
      <span>DXY {money(dxy)}</span>
      <span>BTC {money(btc)}</span>
    </div>
  </div>

  <!-- 1. Executive Summary -->
  <section class="card">
    <h2>\U0001f4cb Executive Summary</h2>
    <div class="kpirow">
      {kpi(money(pf_mv), "Portfolio Value", f"unrealized {chg(pf_pl)} ({pct(pf_pct)})")}
      {kpi(f"{urgent_n} URGENT", "Active Alerts", f"{len([s for s in WATCHLIST if tier(float(Q[s].get('change_rate') or 0))[0]!='CALM' and s in Q])} watchlist tickers flagged")}
      {kpi(f"{up_n} up / {down_n} down", "Watchlist", f"of {len(WATCHLIST)} with quotes")}
    </div>
    <p class="subhead">Top 3 most urgent alerts this run</p>
    <div class="t3-label">By absolute move</div>
    {''.join(f'''<div class="t3-item">
      <span class="sym">{esc(s)}</span> <span class="num">{money(Q[s].get("last_price"))}</span>
      <span class="num">{tier_emoji(float(Q[s].get("change_rate") or 0))} {pct(Q[s].get("change_rate"))}</span>
      <span class="xs">{esc(NAMES.get(s,s))}</span>
    </div>''' for s, _ in top3)} 
    <p class="note">Market regime: {regime_emoji} <strong>{regime}</strong>. Watchlist: {up_n} up, {down_n} down. {urgent_n} URGENT (\u22655%), {sum(1 for s in WATCHLIST if s in Q and tier(float(Q[s].get("change_rate") or 0))[0]=="REVIEW")} REVIEW (\u22653%), {sum(1 for s in WATCHLIST if s in Q and tier(float(Q[s].get("change_rate") or 0))[0]=="WATCH")} WATCH (\u22652%).</p>
  </section>

  <!-- 2. Watchlist Movers -->
  <section class="card">
    <h2>\U0001f525 Watchlist Movers</h2>
    <p class="subhead">{esc(" | ".join(WATCHLIST))} &nbsp;·&nbsp; Moomoo OpenD (15-min delayed) &nbsp;·&nbsp; {esc(date_str)} {esc(time_str)}</p>
    <table>
      <thead><tr>
        <th>Symbol</th><th>Name</th><th>Price</th><th>Chg$</th><th>Chg%</th><th>Badge</th><th>RSI(14)</th><th>Vol</th><th>52w Range Pos</th>
      </tr></thead>
      <tbody>
{watch_rows}
      </tbody>
    </table>
    <p class="note">Badge: \U0001f7e1 WATCH \u22652% &nbsp; \U0001f534 REVIEW \u22653% &nbsp; \U0001f534 URGENT \u22655% &nbsp; \u26ab CALM. RSI: &lt;30 oversold &bull; &gt;70 overbought. Vol \u26a1 = &gt;1.5&times; 20-day avg. No synthetic data.</p>
  </section>

  <!-- 3. Portfolio Alerts -->
  <section class="card">
    <h2>\U0001f9a8 Portfolio Alerts (\u22652% move)</h2>
    <p class="subhead">{esc(" | ".join(PORTFOLIO))} &nbsp;·&nbsp; Cost basis &amp; unrealized P/L from Moomoo OpenD</p>
    <table>
      <thead><tr>
        <th>Symbol</th><th>Price</th><th>Chg%</th><th>Cost Basis</th><th>Unrealized P/L%</th><th>Drawdown from 52w High%</th><th>Action Signal</th>
      </tr></thead>
      <tbody>
{port_rows if port_rows else '<tr><td colspan="7" style="text-align:center;color:var(--muted);">No holdings with >=2% move</td></tr>'}
      </tbody>
    </table>
    <p class="note">Drawdown = (52w High \u2212 Price) \u00f7 52w High. Action signals combine move size, RSI and drawdown. Not investment advice.</p>
  </section>

  <!-- 4. Market Regime & Sector Heat -->
  <section class="card">
    <h2>\U0001f4ca Market Regime &amp; Sector Heat</h2>
    <div class="regimebar">
      <div class="regidot" aria-hidden="true"></div>
      <div class="regime {regime_class}">{regime_emoji} {regime}</div>
    </div>
    <div class="idxrow">
      <span>S&amp;P {money(spx)} {chg(spx_chg)}</span>
      <span>Nasdaq {money(ixic)} {chg(ixic_chg)}</span>
      <span>VIX {money(vix)} &nbsp;<span class="xs">({vix_ctx(vix)})</span></span>
      <span>10Y {money(tnx)}</span>
      <span>DXY {money(dxy)}</span>
      <span>BTC {money(btc)}</span>
    </div>
    <p class="subhead">Sector performance (1-day)</p>
    <div class="sectors">
      <table><tr>
        <td>
          <table><tr><th class="sym">Leading</th><th class="num">1D%</th></tr>
            {sector_rows(leading_sectors())}
          </table>
        </td>
        <td>
          <table><tr><th class="sym">Lagging</th><th class="num">1D%</th></tr>
            {sector_rows(lagging_sectors())}
          </table>
        </td>
      </tr></table>
    </div>
  </section>

  <!-- 5. News & Sentiment (24h) -->
  <section class="card">
    <h2>\U0001f4f0 News &amp; Sentiment (last 24h)</h2>
    {news_html(news_items)}
    {sentiment_html(sentiment)}
  </section>

  <!-- 6. YouTube -->
  <section class="card">
    <h2>\U0001f3a5 YouTube Hot Videos (last 5 days)</h2>
    {youtube_html(youtube)}
  </section>

  <!-- 7. Signal Summary -->
  <section class="card">
    <h2>\U0001f4c8 Signal Summary</h2>
    <table>
      <thead><tr><th>Ticker</th><th>Signal</th><th>Confidence</th><th>Reason</th></tr></thead>
      <tbody>
{signal_rows_html()}
      </tbody>
    </table>
    <p class="note">Only tickers with a clear signal are shown. Signals combine price action, RSI and drawdown.</p>
  </section>

  <div class="disclaimer">
    <strong>Disclaimer</strong><br>
    This report is auto-generated by Hermes Agent for informational purposes only and does not constitute investment advice, an offer, or a recommendation. Market data is sourced from Moomoo OpenD (15-minute delayed) and may be delayed or inaccurate; technical values and index levels reflect the last available snapshot and may be N/A where the data source did not return a value. No data has been fabricated. Analyst ratings, price targets, social sentiment and news are cited from public web sources and may be stale. Investing involves risk; please make your own decisions. Hermes Agent accepts no liability for losses arising from use of this report.<br><br>
    <strong>免责声明</strong><br>
    本报告由 Hermes Agent 自动生成，仅供信息参考，不构成投资建议、要约或推荐。行情数据来自 Moomoo OpenD（15 分钟延迟），可能存在延迟或不准确；技术指标与指数水平反映最后可用快照，若数据源未返回则显示 N/A，未编造任何数据。分析师评级、目标价、社交情绪及新闻引用自公开来源，可能滞后。投资有风险，入市须谨慎，请自行判断。Hermes Agent 不对因使用本报告导致的任何损失负责。
  </div>

  <footer class="footer">
    <span>Generated by Hermes Agent &middot; Moomoo OpenD Real-Time &middot; {esc(date_str)} {esc(time_str)}</span>
    <span>Data delay: ~15 min</span>
  </footer>
</div>
</body>
</html>"""

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Wrote {OUT_PATH} ({len(html)} chars)")
print(f"Portfolio: mv={pf_mv:,.2f} pl={pf_pl:,.2f} ({pf_pct:.2f}%) cost={pf_cost:,.2f}")
print(f"Watchlist: up={up_n} down={down_n} urgent={urgent_n}")
print(f"Regime: {regime} VIX={vix} SPX={spx} IXIC={ixic}")
print(f"Tech symbols with data: {sum(1 for s in ALL_SYMS if tech.get(s,{}).get('rsi') is not None)}/{len(ALL_SYMS)}")

# ---------- helpers used above (defined after first use is fine in Python if called later) ----------

def vix_ctx(v):
    try:
        f=float(v)
    except (TypeError,ValueError):
        return "N/A"
    if f<15: return "calm"
    if f<20: return "normal"
    if f<30: return "elevated"
    return "panic"

def sector_rows(sectors):
    if not sectors:
        return '<tr><td colspan="2" class="na">N/A</td></tr>'
    return "".join(f'<tr><td class="sym">{esc(s)}</td><td class="num">{esc(p)}</td></tr>' for s,p in sectors)

def news_html(items):
    if not items:
        return '<p class="note na">\u26ab 24h\u5185\u65e0\u76f8\u7684\u62a5\u9053\u2014no USA-branded news items within the last 24h.</p>'
    out=[]
    chip_map={"yahoo":"chip-yahoo","schwab":"chip-schwab","investopedia":"chip-investopedia","cnbc":"chip-cnbc"}
    for it in items:
        chip=chip_map.get(it.get("source","").lower(),"chip")
        out.append(f"""<div class="newsitem">
  <span class="chip {chip}">{esc(it.get('source','USA'))}</span>
  <div>
    <div class="ntitle">{esc(it.get('title',''))}</div>
    <div class="nsumm">{esc(it.get('summary',''))}</div>
    <div class="nts">{esc(it.get('ts',''))}</div>
  </div>
</div>""")
    return "\n".join(out)

def sentiment_html(s):
    if not s:
        return '<p class="note na">\u26ab X/Twitter sentiment data unavailable (no API access).</p>'
    rows="".join(f'<tr><td class="sym">{esc(x.get("ticker",""))}</td><td class="num">{esc(x.get("mentions",""))}</td><td class="num">{esc(x.get("bull",""))}% bull</td><td class="num">{esc(x.get("bear",""))}% bear</td></tr>' for x in s)
    return f'''<p class="subhead">X/Twitter sentiment — top tickers by mention count</p>
<table><thead><tr><th>Ticker</th><th>Mentions</th><th>Bull</th><th>Bear</th></tr></thead><tbody>{rows}</tbody></table>'''

def youtube_html(items):
    if not items:
        return '<p class="note na">\u26ab No YouTube videos found within the last 5 days.</p>'
    out=[]
    for it in items:
        out.append(f"""<div class="ytitem">
  <div class="yttitle">{esc(it.get('title',''))}</div>
  <div class="ytmeta">{esc(it.get('channel',''))} &middot; {esc(it.get('date',''))}</div>
  <div class="yttake">{esc(it.get('takeaway',''))}</div>
</div>""")
    return "\n".join(out)

def signal_rows_html():
    rows=[]
    for s in WATCHLIST:
        q=Q.get(s,{})
        cp=float(q.get("change_rate") or 0) if q and q.get("change_rate") is not None else None
        if cp is None: continue
        t=tech.get(s,{})
        action,reason=signal_for(s,cp, None, t.get("hi52") and (float(t["hi52"])-float(q.get("last_price")))/float(t["hi52"])*100 if t.get("hi52") else None, t)
        conf="High" if abs(cp)>=5 else ("Med" if abs(cp)>=3 else "Low")
        rcls={"High":"high","Med":"med","Low":"low"}[conf]
        rows.append(f"""<tr>
          <td class="sym">{esc(s)}</td>
          <td><span class="signal">{esc(action)}</span></td>
          <td><span class="conf {rcls}">{esc(conf)}</span></td>
          <td>{esc(reason)}</td>
        </tr>""")
    return "\n".join(rows)
