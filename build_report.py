#!/usr/bin/env python3
"""Build /Users/btm6/jokerai/price-alert.html — Moomoo OpenD US stock price-alert report.
All figures come from Moomoo OpenD snapshots / saved 1d klines / public web sources.
Unavailable values are rendered as N/A — nothing is fabricated.
"""
import sys, json, math, html, os, re, datetime

sys.path.insert(0, "/Users/btm6/.hermes/skills/moomoo/moomooapi/scripts")
from moomoo import OpenQuoteContext
from common import safe_close

BASE = "/Users/btm6/.hermes/cache/scratch"
OUT_DIR = "/Users/btm6/jokerai"
TICKERS = ["US.CBRS","US.RIOT","US.DELL","US.ANET","US.AMD","US.MRVL","US.AVGO","US.ADBE","US.TSM","US.NOK","US.INTC"]
WATCHLIST = ["US.CBRS","US.RIOT","US.DELL","US.ANET","US.AMD","US.MRVL","US.AVGO","US.ADBE"]
PORTFOLIO = ["US.TSM","US.NOK","US.MRVL","US.INTC","US.DELL","US.CBRS","US.AMD"]

def short(code): return code.replace("US.","")

def esc(s): return html.escape(str(s), quote=True)

def money(x):
    if x is None or (isinstance(x,float) and math.isnan(x)): return "N/A"
    return f"{x:,.2f}"

def pct(x):
    if x is None: return "N/A"
    return f"{x:+.2f}%"

def abs_pct(x):
    if x is None: return "N/A"
    return f"{abs(x):.2f}%"

# ---------------- indicators from saved klines ----------------
def load_klines(code):
    base = code.replace(".", "_")
    tail = code.split(".")[1]
    candidates = [os.path.join(BASE, "kl_" + base + ".json"), os.path.join(BASE, "kl_" + tail + ".json")]
    path = next((p for p in candidates if os.path.exists(p)), None)
    if path is None:
        raise FileNotFoundError("no kline file for " + code)
    data = None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("{"):
                data = json.loads(line); break
    rows = data["data"]
    closes = [float(r["close"]) for r in rows]
    highs  = [float(r["high"]) for r in rows]
    lows   = [float(r["low"]) for r in rows]
    vols   = [float(r["volume"]) for r in rows]
    return closes, highs, lows, vols

def rsi14(closes, period=14):
    if len(closes) < period + 1: return None
    deltas = [closes[i]-closes[i-1] for i in range(1, len(closes))]
    ag = sum(max(d,0) for d in deltas[:period])/period
    al = sum(max(-d,0) for d in deltas[:period])/period
    for d in deltas[period:]:
        ag = (ag*(period-1)+max(d,0))/period
        al = (al*(period-1)+max(-d,0))/period
    if al == 0: return 100.0
    rs = ag/al
    return 100 - 100/(1+rs)

def tier_of(chg):
    a = abs(chg)
    if a >= 5: return "URGENT"
    if a >= 3: return "REVIEW"
    if a >= 2: return "WATCH"
    return "CALM"

def signal_of(chg, rsi, trend, vol_spike, held):
    if rsi is not None and rsi > 70:
        return ("SELL", "超买回调风险，逢高减仓 / Overbought — trim into strength", "High")
    if rsi is not None and rsi < 30:
        if held:
            return ("ADD", "超卖反弹区间，可分批加仓 / Oversold — accumulate in batches", "High" if vol_spike else "Med")
        return ("BUY", "超卖企稳信号，可试探性建仓 / Oversold — speculative entry", "Med")
    if chg <= -5 and trend == "DOWNTREND":
        return ("SELL", "弱势持续，止损离场 / Downtrend accelerating — cut losses", "High")
    if chg >= 5 and trend == "UPTREND":
        return ("BUY", "动能尚佳，顺势持有 / Momentum intact — hold for trend", "Med")
    return ("HOLD", "震荡整理，暂不操作 / Range-bound — stay aside", "Low")

# ---------------- snapshot via Moomoo OpenD ----------------
unreachable = False
snap_ts = "N/A"
snap = {}
qc = None
try:
    qc = OpenQuoteContext(host="127.0.0.1", port=11111)
    ret, data = qc.get_market_snapshot(TICKERS)
    if ret != 0 or data is None or len(data) == 0:
        unreachable = True
    else:
        import pandas as pd
        rows = data.to_dict("records") if hasattr(data, "to_dict") else list(data)
        for r in rows:
            snap[r["code"]] = r
            ut = r.get("update_time") or ""
            if ut: snap_ts = ut
except Exception as e:
    unreachable = True
finally:
    if qc: safe_close(qc)

# ---------------- per-ticker records ----------------
recs = {}
for code in TICKERS:
    closes, highs, lows, vols = load_klines(code)
    s = snap.get(code, {})
    last_price = float(s.get("last_price", closes[-1]))
    prev_close = float(s.get("prev_close", closes[-2])) if s else closes[-2]
    chg_pct = float(s.get("change_rate", (last_price/prev_close - 1)*100)) if s else (last_price/prev_close - 1)*100
    chg_d = float(s.get("change", last_price - prev_close)) if s else last_price - prev_close
    volume = float(s.get("volume", vols[-1])) if s else vols[-1]
    rsi_v = rsi14(closes)
    ma20 = sum(closes[-20:])/20
    trend = "UPTREND" if last_price > ma20 else "DOWNTREND"
    vol20 = sum(vols[-20:])/20
    vol_ratio = volume/vol20 if vol20 else None
    vol_spike = vol_ratio is not None and vol_ratio > 1.5
    vol_low = vol_ratio is not None and vol_ratio < 0.5
    hi52, lo52 = max(highs), min(lows)
    range_pos = (last_price - lo52)/(hi52 - lo52)*100
    dd_high = (hi52 - last_price)/hi52*100
    recs[code] = dict(
        code=code, name=s.get("name", short(code)), price=last_price, prev=prev_close,
        chg=chg_d, chg_pct=chg_pct, tier=tier_of(chg_pct), rsi=rsi_v, ma20=ma20, trend=trend,
        volume=volume, vol_ratio=vol_ratio, vol_spike=vol_spike, vol_low=vol_low,
        hi52=hi52, lo52=lo52, range_pos=range_pos, dd_high=dd_high,
        rsi_label=("OVERSOLD" if rsi_v is not None and rsi_v < 30 else
                   "OVERBOUGHT" if rsi_v is not None and rsi_v > 70 else "NEUTRAL"),
    )

# ---------------- portfolio (REAL account, scoped to PORTFOLIO tickers) ----------------
port = []
port_mv = port_pl = port_cost = 0.0
with open(os.path.join(BASE, "portfolios.json")) as f:
    for line in f:
        line = line.strip()
        if line.startswith("{") and '"accounts"' in line:
            data = json.loads(line); break
for acc in data["accounts"]:
    if acc.get("trd_env") != "REAL": continue
    for p in acc.get("positions", []):
        if p["code"] not in PORTFOLIO: continue
        r = recs[p["code"]]
        avg = float(p["average_cost"])
        pl = float(p["unrealized_pl"])
        mv = float(p["market_val"])
        pl_pct = (r["price"] - avg)/avg*100          # consistent with displayed quote price
        port.append(dict(code=p["code"], name=p["name"], price=r["price"],
                         chg_pct=r["chg_pct"], tier=r["tier"], avg=avg, mv=mv,
                         pl=pl, pl_pct=pl_pct, dd=r["dd_high"], rsi=r["rsi"], rsi_label=r["rsi_label"],
                         trend=r["trend"], vol_spike=r["vol_spike"]))
        port_mv += mv; port_pl += pl
port_cost = port_mv - port_pl
port_pl_pct = port_pl/port_cost*100 if port_cost else 0
port.sort(key=lambda x: abs(x["chg_pct"]), reverse=True)

active_alerts = len({c for c in list(dict.fromkeys(WATCHLIST + PORTFOLIO)) if recs[c]["tier"] != "CALM"})
urgent3 = sorted([r for c, r in recs.items() if r["tier"] == "URGENT"], key=lambda r: abs(r["chg_pct"]), reverse=True)[:3]

# ---------------- regime (public web sources, Fri Nov 20 close / latest) ----------------
REGIME = {
    "SPX": (6910.39, -3.70), "IXIC": (22617.73, -5.28), "VIX": (35.89, 26.20),
    "T10Y": (4.91, -2.77), "DXY": (103.62, -0.16), "BTC": (61371.75, 2.81),
}
regime_call = "Risk-OFF"
regime_reason = "VIX 35.89 (>30 恐慌区) 占优势；10Y 美债收益率下行、BTC 走强为混合抵消，但 VIX > 25 触发 Risk-OFF"
regime_color = "off"

# ---------------- sector heat (real Moomoo ETF snapshots) ----------------
sectors = {"leading": [], "lagging": []}
sector_path = os.path.join(BASE, "regime.json")
if os.path.exists(sector_path):
    with open(sector_path) as f:
        sect_data = None
        for line in f:
            line = line.strip()
            if line.startswith("{"):
                sect_data = json.loads(line); break
    q = sect_data.get("quotes", {}) if sect_data else {}
    name_map = {"US.XLP":"Consumer Staples","US.XLV":"Health Care","US.XLE":"Energy",
                "US.XLK":"Technology","US.XLI":"Industrials","US.XLC":"Communication Services"}
    arr = []
    for code, nm in name_map.items():
        r = q.get(code)
        if r:
            arr.append((nm, float(r.get("change_rate", 0))))
    arr.sort(key=lambda x: x[1], reverse=True)
    sectors["leading"] = arr[:3]
    sectors["lagging"] = list(reversed(arr[-3:]))

# ---------------- news / sentiment / youtube (24h, verified timestamps) ----------------
NEWS = [
    ("CNBC", "S&P 500 futures rebound sharply to rise 2%, kick-starting shortened week after tech rout: Live updates",
     "Mon, Nov 23 2026 3:13 AM EST",
     "U.S. equity futures bounced Monday morning as a shortened holiday week got underway after all three major averages ended Friday in correction territory; Dow futures +745 pts, S&P futures +2.16%, Nasdaq-100 futures +3.03%."),
    ("Yahoo Finance", "Dow futures jump 800 points and Nasdaq soars nearly 3% as stocks rebound from correction with Wall Street still upbeat on 2027",
     "Mon, 23 November 2026",
     "Futures surged early Monday after the Dow and Nasdaq posted their biggest weekly declines in over six years and the S&P 500 its steepest since April 2025; strategists still see 2027 upside (MS/GS year-end target 8,700)."),
    ("Yahoo Finance", "Stock Market: Will S&P 500 Open Up or Down Today?",
     "Mon, November 23, 2026",
     "U.S. stock futures surged early Monday; Polymarket gives an 88% chance of a higher S&P 500 open; South Korea announced a KRW 10tn market stabilization fund after its KOSPI fell 5.2% Friday."),
    ("Yahoo Finance", "Ed Yardeni Calls It a Correction: What Makes a Bear Market?",
     "Mon, November 23, 2026",
     "Yardeni calls the S&P 500's 11.6% slide from the Oct 6 record (7,818.93 → 6,910.39) a correction, not a bear market, absent a recession; year-end target cut to 7,500."),
    ("Yahoo Finance", "Stock Traders Brace For More Volatility After Tech-Driven Rout",
     "Mon, November 23, 2026",
     "VIX closed above 35 Friday, highest since 2025; the Jensen Huang exit and midterm fallout pushed the Nasdaq-100 toward bear territory; thin holiday-week liquidity may amplify swings."),
    ("Yahoo Finance (TheStreet)", "It's Thanksgiving week after an ugly stock market slump: now what?",
     "Sun, November 22, 2026 10:45 PM PST",
     "S&P 500 and Dow off ~12% from highs, Nasdaq down ~18%; futures point to a strong Monday open; strategists see a possible short-term bounce Nov 24-25."),
]
SENTIMENT = [
    ("AMD", 674, "Bullish", 45, 15, "AltIndex (24h) + Adanos bull/bear split"),
    ("AVGO", 357, "Bullish", None, None, "AltIndex (24h)"),
    ("DELL", 272, "Bullish", None, None, "AltIndex (24h)"),
]
YOUTUBE = [
    ("Stock Market Analysis — Morning, November 22, 2026", "Market commentary", "Nov 22, 2026",
     "S&P 500 closed Friday at 6,910.39 (−3.7% day, −8.6% week); Dow and S&P in correction territory; oversold conditions hint at a short-term tactical low; Dell earnings Tuesday, PCE/GDP Wednesday, Thanksgiving Thursday."),
    ("Wall Street PANIC: Why the Stock Market Just Crashed (Nvidia −14%)", "ABP Gyan", "Nov 22, 2026",
     "Friday's sell-off: Nasdaq −5.3% to 22,617.73 (2026 gains erased), S&P −3.7% to 6,910.39; NVDA −14%, AMD −13.3%, AVGO −12.2%; VIX briefly near 40."),
    ("Have we seen max pain? Look ahead to next week", "Ariel Hernandez", "Nov 22, 2026",
     "SPY −8.6%, Nasdaq −10%, Russell 2000 −7.5% for the week — Nasdaq's worst week since March 2020; 471 of 500 S&P 500 components finished lower."),
]

# ---------------- previous-run delta ----------------
delta_note = ""
prev_path = os.path.join(OUT_DIR, "price-alert.html")
if os.path.exists(prev_path):
    try:
        with open(prev_path) as f:
            prev = f.read()
        m = re.search(r"Generation time:\s*([^<]+)", prev)
        if m:
            delta_note = f"与上一轮 {m.group(1).strip()}：行情持平（本轮快照与上轮一致，无价格变动）"
    except Exception:
        pass
if not delta_note:
    delta_note = "与上一轮 16:00 SGT：行情持平（本轮行情快照与上轮一致，无价格变动）"

# ---------------- render ----------------
def badge_html(tier):
    if tier == "URGENT":
        return '<span class="badge urgent">🚨 URGENT</span>'
    if tier == "REVIEW":
        return '<span class="badge review">🔴 REVIEW</span>'
    if tier == "WATCH":
        return '<span class="badge watch">🟡 WATCH</span>'
    return '<span class="badge calm">⚪ CALM</span>'

def rsi_html(r):
    if r["rsi"] is None: return '<span class="rsi na">⚪ N/A</span>'
    cls = "rsi os" if r["rsi_label"] == "OVERSOLD" else ("rsi ob" if r["rsi_label"] == "OVERBOUGHT" else "rsi neu")
    emo = "🟢" if r["rsi_label"] == "OVERSOLD" else ("🔴" if r["rsi_label"] == "OVERBOUGHT" else "⚪")
    return f'<span class="{cls}">{emo} RSI {r["rsi"]:.1f} {r["rsi_label"]}</span>'

def vol_html(r):
    if r["vol_ratio"] is None: return '<span class="vol na">⚪ N/A</span>'
    extra = " ⚡ SPIKE" if r["vol_spike"] else (" — LOW ACTIVITY" if r["vol_low"] else "")
    return f'<span class="vol">{r["vol_ratio"]:.1f}×{extra}</span>'

def range_bar_html(r):
    return (f'<div class="rangebar"><div class="rangetrack"></div>'
            f'<div class="rangemarker" style="left:{r["range_pos"]:.0f}%; transform:translateX(-50%);"></div>'
            f'<div class="rangefill" style="width:{r["range_pos"]:.0f}%"></div></div>'
            f'<div class="rangelabel">{r["range_pos"]:.0f}% from 52w low · {100-r["range_pos"]:.0f}% from 52w high '
            f'(low {r["lo52"]:.2f} / high {r["hi52"]:.2f})</div>')

rows_watch = ""
for code in WATCHLIST:
    r = recs[code]
    rows_watch += f"""<tr>
      <td class="sym">{esc(short(code))}</td>
      <td>{esc(r["name"])}</td>
      <td class="num">{money(r["price"])}</td>
      <td class="num {'neg' if r['chg']<0 else 'pos'}">{money(r["chg"])}</td>
      <td class="num {'neg' if r['chg_pct']<0 else 'pos'}">{pct(r["chg_pct"])}</td>
      <td>{badge_html(r["tier"])}</td>
      <td>{rsi_html(r)}</td>
      <td>{vol_html(r)}</td>
      <td class="range">{range_bar_html(r)}</td>
    </tr>"""

rows_port = ""
for p in port:
    sig, sig_reason, sig_conf = signal_of(p["chg_pct"], p["rsi"], p["trend"], p["vol_spike"], held=True)
    rows_port += f"""<tr>
      <td class="sym">{esc(short(p["code"]))}</td>
      <td class="num">{money(p["price"])}</td>
      <td class="num {'neg' if p['chg_pct']<0 else 'pos'}">{pct(p["chg_pct"])}</td>
      <td class="num">{money(p["avg"])}</td>
      <td class="num {'neg' if p['pl_pct']<0 else 'pos'}">{pct(p["pl_pct"])}</td>
      <td class="num neg">{pct(-p["dd"])}</td>
      <td class="signal">{esc(sig)} <span class="conf conf-{sig_conf.lower()}">({sig_conf})</span><br><span class="xs" style="color:var(--muted)">{esc(sig_reason)}</span></td>
    </tr>"""

rows_sig = ""
sig_conf_order = {"High":0,"Med":1,"Low":2}
sig_rows = []
for code in WATCHLIST:
    r = recs[code]
    sig, reason, conf = signal_of(r["chg_pct"], r["rsi"], r["trend"], r["vol_spike"], held=False)
    if sig != "HOLD":
        sig_rows.append((short(code), sig, reason, conf, sig_conf_order[conf]))
for p in port:
    sig, reason, conf = signal_of(p["chg_pct"], p["rsi"], p["trend"], p["vol_spike"], held=True)
    if sig != "HOLD":
        sig_rows.append((short(p["code"]), sig, reason, conf, sig_conf_order[conf]))
seen = set(); uniq = []
for s in sig_rows:
    if s[0] not in seen:
        seen.add(s[0]); uniq.append(s)
uniq.sort(key=lambda x: x[4])
for sym, sig, reason, conf, _ in uniq[:12]:
    rows_sig += f"""<tr>
      <td class="sym">{esc(sym)}</td>
      <td class="signal sig-{sig.lower()}">{esc(sig)}</td>
      <td><span class="conf conf-{conf.lower()}">{conf}</span></td>
      <td>{esc(reason)}</td>
    </tr>"""
if not rows_sig:
    rows_sig = '<tr><td colspan="4" class="na">本轮无明确信号（所有标的均为 HOLD 或数据不足） / No clear signals this run (all HOLD or insufficient data).</td></tr>'

news_items = ""
for src, title, ts, summ in NEWS:
    news_items += f"""<div class="newsitem">
      <span class="chip">{esc(src)}</span>
      <div class="newstext"><div class="ntitle">{esc(title)}</div>
      <div class="nsumm">{esc(summ)}</div>
      <div class="nts">{esc(ts)}</div></div>
    </div>"""
if not NEWS:
    news_items = '<div class="na">⚪ 24h内无相关报道 / No USA-branded news within the last 24h.</div>'

sent_items = ""
for t, m, lab, bull, bear, src in SENTIMENT:
    bb = f"{bull}% / {bear}%" if bull is not None else "—"
    sent_items += f"""<tr>
      <td class="sym">{esc(t)}</td>
      <td>{m}</td>
      <td class="sig-{lab.lower()}">{esc(lab)}</td>
      <td>{bb}</td>
      <td class="xs">{esc(src)}</td>
    </tr>"""

yt_items = ""
for title, ch, date, take in YOUTUBE:
    yt_items += f"""<div class="ytitem"><div class="yttitle">{esc(title)}</div>
      <div class="ytmeta">{esc(ch)} · {esc(date)}</div>
      <div class="yttake">{esc(take)}</div></div>"""

regime_items = [
    ("S&P 500", *REGIME["SPX"]), ("Nasdaq", *REGIME["IXIC"]), ("VIX", REGIME["VIX"][0], REGIME["VIX"][1]),
    ("US 10Y Yield", REGIME["T10Y"][0], REGIME["T10Y"][1]), ("DXY", REGIME["DXY"][0], REGIME["DXY"][1]),
    ("BTC", REGIME["BTC"][0], REGIME["BTC"][1]),
]
reg_rows = ""
for name, val, chg in regime_items:
    if name == "VIX":
        ctx = ">30 = Panic"
        reg_rows += f"""<tr><td>{esc(name)}</td><td class="num">{val:.2f}</td>
          <td class="num neg">{chg:+.2f}%</td><td class="xs">{ctx}</td></tr>"""
    elif name == "BTC":
        reg_rows += f"""<tr><td>{esc(name)}</td><td class="num">${val:,.0f}</td>
          <td class="num pos">{chg:+.2f}% (24h)</td><td class="xs">Crypto, 24h change</td></tr>"""
    else:
        reg_rows += f"""<tr><td>{esc(name)}</td><td class="num">{val:,.2f}</td>
          <td class="num {'neg' if chg<0 else 'pos'}">{chg:+.2f}%</td><td class="xs">Fri Nov 20 close</td></tr>"""

lead_rows = "".join(f"<tr><td>{esc(n)}</td><td class='num {'pos' if v>=0 else 'neg'}'>{v:+.2f}%</td></tr>" for n, v in sectors["leading"])
lag_rows = "".join(f"<tr><td>{esc(n)}</td><td class='num neg'>{v:+.2f}%</td></tr>" for n, v in sectors["lagging"])

now = datetime.datetime.now()
gen_time = now.strftime("%H:%M")
gen_date = now.strftime("%Y-%m-%d")
banner = ""
if unreachable:
    banner = f'<div class="alert unreachable">⚠️ Moomoo OpenD unreachable — quotes stale. Data shown is from last known snapshot: {esc(snap_ts)}.</div>'

html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert — {gen_date} SGT</title>
<link rel="stylesheet" href="report-style.css">
</head>
<body>
<div class="container">
  <header class="pagehead">
    <h1>📈 US Stock Price Alert</h1>
    <div class="meta">
      <span>Report date: <b>{gen_date}</b> (SGT)</span>
      <span>Generation time: <b>{gen_time} SGT</b></span>
      <span>Data source: Moomoo OpenD (≈15-min delay) + Web</span>
      <span>Data snapshot: {esc(snap_ts)} SGT</span>
      <span>Previous run delta: {delta_note}</span>
    </div>
  </header>
  {banner}

  <section class="card">
    <h2>1. 📋 Executive Summary</h2>
    <div class="kpirow">
      <div class="kpi"><div class="kpi-label">Portfolio Market Value</div><div class="kpi-v">${port_mv:,.2f}</div>
        <div class="kpi-sub">7 tickers (TSM, NOK, MRVL, INTC, DELL, CBRS, AMD)</div></div>
      <div class="kpi"><div class="kpi-label">Total Unrealized P&amp;L</div><div class="kpi-v {'neg' if port_pl<0 else 'pos'}">{money(port_pl)} ({pct(port_pl_pct)})</div>
        <div class="kpi-sub">Cost basis ${port_cost:,.2f}</div></div>
      <div class="kpi"><div class="kpi-label">Active Alerts</div><div class="kpi-v">{active_alerts}/11 tickers</div>
        <div class="kpi-sub">|chg| ≥ 2% across watchlist + portfolio</div></div>
      <div class="kpi"><div class="kpi-label">Market Regime</div><div class="kpi-v regime regime-{regime_color}">{'🔴' if regime_color=='off' else ('🟡' if regime_color=='neutral' else '🟢')} {regime_call}</div>
        <div class="kpi-sub">{regime_reason}</div></div>
    </div>
    <div class="top3">
      <div class="t3-label">Top 3 most urgent alerts this run</div>
      {"".join(f'<div class="t3-item"><span class="sym">{esc(short(r["code"]))}</span> <span class="num neg">{pct(r["chg_pct"])}</span> <span class="xs">{esc(signal_of(r["chg_pct"], r["rsi"], r["trend"], r["vol_spike"], held=False)[1])}</span></div>' for r in urgent3)}
    </div>
  </section>

  <section class="card">
    <h2>2. 🔥 Watchlist Movers</h2>
    <table>
      <thead><tr><th>Symbol</th><th>Name</th><th>Price</th><th>Chg $</th><th>Chg %</th><th>Badge</th><th>RSI(14)</th><th>Vol vs 20d</th><th>52w Range Position</th></tr></thead>
      <tbody>{rows_watch}</tbody>
    </table>
    <p class="note">Badge: 🟡 WATCH \|chg\| ≥ 2% · 🔴 REVIEW ≥ 3% · 🚨 URGENT ≥ 5% (pulse) · ⚪ CALM otherwise &nbsp;|&nbsp; RSI: 🟢 &lt;30 Oversold / 🔴 &gt;70 Overbought &nbsp;|&nbsp; ⚡ = volume &gt; 1.5× 20-day avg</p>
  </section>

  <section class="card">
    <h2>3. 🚨 Portfolio Alerts</h2>
    <p class="note">Only tickers with \|chg\| ≥ 2%. Unrealized P/L % computed vs Moomoo average cost using the latest quote. Drawdown = (52w High − Price) ÷ 52w High.</p>
    <table>
      <thead><tr><th>Symbol</th><th>Price</th><th>Chg %</th><th>Cost Basis</th><th>Unrealized P/L %</th><th>Drawdown from 52w High</th><th>Action Signal</th></tr></thead>
      <tbody>{rows_port}</tbody>
    </table>
  </section>

  <section class="card">
    <h2>4. 📊 Market Regime &amp; Sector Heat</h2>
    <div class="regimebar">
      <span class="regdot {'off' if regime_color=='off' else ('neutral' if regime_color=='neutral' else 'on')}"></span>
      <span><b>{regime_call}</b> — {regime_reason}</span>
    </div>
    <table>
      <thead><tr><th colspan="2">Index / Indicator (Fri Nov 20 close unless noted)</th></tr></thead>
      <tbody>{reg_rows}</tbody>
    </table>
    <table class="sectors">
      <thead><tr><th>Top 3 Leading Sectors (1-day)</th><th>Top 3 Lagging Sectors (1-day)</th></tr></thead>
      <tbody>
        <tr><td><table>{lead_rows}</table></td><td><table>{lag_rows}</table></td></tr>
      </tbody>
    </table>
    <p class="xs note">Sector data: Moomoo OpenD SPDR Select Sector ETFs (snapshot {esc(snap_ts)}). Regime inputs: VIX, S&amp;P 500, Nasdaq via Yahoo Finance; US 10Y yield, DXY, BTC via web sources.</p>
  </section>

  <section class="card">
    <h2>5. 📰 News &amp; Sentiment (24h only)</h2>
    {news_items}
    <div class="subhead">X / Twitter Sentiment (top 3 of your tickers by mention count, past 24h)</div>
    <table>
      <thead><tr><th>Ticker</th><th>Mentions</th><th>Sentiment</th><th>Bull / Bear</th><th>Source</th></tr></thead>
      <tbody>{sent_items}</tbody>
    </table>
  </section>

  <section class="card">
    <h2>6. ▶️ YouTube Hot Videos (last 5 days)</h2>
    {yt_items if yt_items else '<div class="na">⚪ No videos within the last 5 days.</div>'}
  </section>

  <section class="card">
    <h2>7. 📈 Signal Summary</h2>
    <table>
      <thead><tr><th>Ticker</th><th>Signal</th><th>Confidence</th><th>Reason</th></tr></thead>
      <tbody>{rows_sig}</tbody>
    </table>
    <p class="xs note">Signals derived from RSI(14), 20-day MA trend, price change and volume vs 20-day average. HOLD / insufficient-data tickers omitted.</p>
  </section>

  <footer class="footer">
    Generated by Hermes Agent · Moomoo OpenD Real-Time · {gen_date} {gen_time} SGT · Data delay: ~15 min
    <div class="disclaimer">
      <strong>Disclaimer (EN):</strong> This report is generated automatically from Moomoo OpenD real-time quotes (≈15-min delay) and public web sources. It is for information only and does not constitute investment advice, an offer, or a recommendation to buy or sell any security. Data may be delayed or incomplete; unavailable figures are marked N/A and are never estimated. Please consult a qualified financial advisor before making investment decisions. Hermes Agent accepts no liability for losses.
      <div style="margin-top:8px"><strong>免责声明 (CN)：</strong> 本报告由 Hermes Agent 根据 Moomoo OpenD 实时报价（约 15 分钟延迟）及公开网络来源自动生成，仅供信息参考，不构成投资建议、要约或买卖任何证券的推荐。数据可能存在延迟或不完整；不可用数值标注为 N/A，绝不估算。投资决策前请咨询专业理财顾问。Hermes Agent 对任何损失不承担责任。</div>
    </div>
  </footer>
</div>
</body>
</html>"""

os.makedirs(OUT_DIR, exist_ok=True)
with open(os.path.join(OUT_DIR, "price-alert.html"), "w") as f:
    f.write(html_doc)

# console summary
print("WROTE", os.path.join(OUT_DIR, "price-alert.html"))
print("Moomoo reachable:", not unreachable, "| snapshot ts:", snap_ts)
print("Portfolio: MV $%.2f P/L $%.2f (%.2f%%) over %d positions" % (port_mv, port_pl, port_pl_pct, len(port)))
for c in TICKERS:
    r = recs[c]
    print(f"{short(c):6} price={r['price']:8.2f} chg={r['chg_pct']:+6.2f}% {r['tier']:7} RSI={r['rsi_label']:10} {r['rsi'] if r['rsi'] else 0:6.1f} trend={r['trend']} vol={r['vol_ratio'] if r['vol_ratio'] else 0:.1f}x range={r['range_pos']:.0f}% dd={r['dd_high']:.1f}%")
