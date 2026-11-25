#!/usr/bin/env python3
import json, os
from datetime import datetime
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")
now = datetime.now(SGT)
gen_date = now.strftime("%Y-%m-%d")
gen_time = now.strftime("%H:%M SGT")

BASE = "/Users/btm6/jokerai"
quotes = json.load(open(f"{BASE}/quotes_cron.json"))
tech  = json.load(open(f"{BASE}/tech_indicators.json"))
pf    = json.load(open(f"{BASE}/pf_positions.json"))
sectors = json.load(open(f"{BASE}/sectors_cron.json"))

def q(sym): return quotes.get("US."+sym)
def t(sym): return tech.get("US."+sym)

# ---------------- helpers ----------------
def badge(pct):
    a = abs(pct or 0)
    if a >= 5: return ('badge-urgent','🚨 URGENT')
    if a >= 3: return ('badge-review','🔴 REVIEW')
    if a >= 2: return ('badge-watch','🟡 WATCH')
    return ('badge-calm','⚪ CALM')

def dircls(v): return "down" if (v or 0) < 0 else "up"
def sgn(v): return "+" if (v or 0) >= 0 else "−"

def rsi_html(r):
    if r is None: return '<span class="rsi neutral">N/A</span>'
    if r < 30: return f'<span class="rsi oversold">{r:.1f} 🟢</span>'
    if r > 70: return f'<span class="rsi overbought">{r:.1f} 🔴</span>'
    return f'<span class="rsi neutral">{r:.1f}</span>'

def vol_html(ratio):
    if ratio is None: return '<span class="na">N/A</span>'
    if ratio >= 1.5: return f'<span class="up">{ratio:.2f}× ⚡</span>'
    if ratio < 0.5:  return f'<span class="na">{ratio:.2f}× low</span>'
    return f'{ratio:.2f}×'

def p52(sym):
    """Return (pos%, hi_off%, lo_above%) using quote price as authoritative."""
    qq, tt = q(sym), t(sym)
    if not qq or qq.get("error") or qq.get("last_price") is None: return (None,None,None)
    if not tt or tt.get("error"): return (None,None,None)
    price = float(qq["last_price"]); hi = float(tt["hi52"]); lo = float(tt["lo52"])
    if hi <= lo: return (None,None,None)
    pos = (price-lo)/(hi-lo)*100
    hio = (hi-price)/hi*100
    loa = (price-lo)/lo*100
    return (pos, hio, loa)

def bar52(sym):
    pos, hio, loa = p52(sym)
    if pos is None: return '<span class="na">N/A</span>'
    w = max(1, min(100, pos))
    return (f'<div class="bar"><div class="fill" style="width:{w:.0f}%"></div></div>'
            f'<div class="na" style="margin-top:2px;font-size:11px">{hio:.1f}% off high · {loa:.1f}% above low</div>')

# ---------------- alert tiers ----------------
WATCH = ["CBRS","RIOT","DELL","ANET","AMD","MRVL","AVGO","ADBE"]
PORTF = ["TSM","NOK","MRVL","INTC","DELL","CBRS","AMD"]

wl_rows = []
for s in WATCH:
    qq, tt = q(s), t(s)
    if not qq or qq.get("error") or qq.get("last_price") is None:
        wl_rows.append(f'<tr><td class="sym">{s}</td><td colspan="7" class="na">⚪ Data unavailable for {s}</td></tr>')
        continue
    p = float(qq["last_price"]); chg = float(qq["change"]); pct = float(qq["change_rate"])
    bcls, btxt = badge(pct)
    ma = tt.get("ma20") if tt and not tt.get("error") else None
    trend = "UPTREND" if (ma and p >= ma) else ("DOWNTREND" if ma else "N/A")
    wl_rows.append(
        f'<tr><td class="sym">{s}</td><td>{qq.get("name","")}</td>'
        f'<td>${p:,.2f}</td><td class="{dircls(chg)}">{sgn(chg)}{abs(chg):,.2f}</td>'
        f'<td class="{dircls(pct)}"><b>{sgn(pct)}{abs(pct):.2f}%</b></td>'
        f'<td><span class="badge {bcls}">{btxt}</span></td>'
        f'<td>{rsi_html(tt.get("rsi") if tt and not tt.get("error") else None)}</td>'
        f'<td>{vol_html(tt.get("vol_ratio") if tt and not tt.get("error") else None)}</td>'
        f'<td style="min-width:110px">{bar52(s)}<div class="na" style="margin-top:2px;font-size:11px">{trend}</div></td></tr>')
watchlist_table = "\n".join(wl_rows)

# ---------------- portfolio ----------------
pfmap = {p["sym"]: p for p in pf["positions"]}
ACTIONS = {
 "AMD":("ADD","signal-add","Smallest portfolio loss (−21%), up sharply YTD; near support — selective add on strength."),
 "TSM":("HOLD","signal-hold","RSI oversold (~29), near 52w low; broad risk-off, no company-specific negative — hold."),
 "DELL":("HOLD","signal-hold","RSI oversold; earnings Nov 24 — hold until results; AI-server demand intact."),
 "MRVL":("HOLD","signal-hold","Deepest loss (−51%), RSI oversold, below MA20; Lumentum 10G deal mid-term positive."),
 "INTC":("AVOID","signal-avoid","−48% unrealized, deep downtrend, ~64% below 52w high; no 24h catalyst."),
 "NOK":("AVOID","signal-avoid","−44.7% unrealized, ~61% below 52w high; weakest relative performer."),
 "CBRS":("HOLD","signal-hold","Calm (−4.9%) vs selloff; small high-beta IPO — wait for stabilization."),
}
port_rows = []
for s in PORTF:
    qq = q(s)
    if not qq or qq.get("error") or qq.get("last_price") is None:
        port_rows.append(f'<tr><td class="sym">{s}</td><td colspan="6" class="na">⚪ Data unavailable for {s}</td></tr>')
        continue
    pct = float(qq["change_rate"])
    if abs(pct) < 2: continue
    p = float(qq["last_price"])
    pp = pfmap.get(s)
    cost = pp["cost"] if pp else None
    upl  = pp["unrealized_pl"] if pp else None
    uplp = pp["pl_pct"] if pp else None
    _, hio, _ = p52(s)
    act, cls, reason = ACTIONS.get(s, ("HOLD","signal-hold","No clear 24h catalyst."))
    port_rows.append(
        f'<tr><td class="sym">{s}</td><td>${p:,.2f}</td>'
        f'<td class="{dircls(pct)}"><b>{sgn(pct)}{abs(pct):.2f}%</b></td>'
        f'<td>${cost:,.2f}</td>'
        f'<td class="{dircls(uplp)}">{upl:+,.0f} ({uplp:+.1f}%)</td>'
        f'<td class="down">−{hio:.1f}%</td>'
        f'<td><span class="signal {cls}">{act}</span><span class="reason">{reason}</span></td></tr>')
portfolio_table = "\n".join(port_rows) if port_rows else '<tr><td class="na">No portfolio alerts (|chg|&lt;2%)</td></tr>'

# ---------------- portfolio totals ----------------
tracked = [p for p in pf["positions"] if p.get("watch")]
t_mv  = sum(p["market_val"] for p in tracked)
t_pl  = sum(p["unrealized_pl"] for p in tracked)
t_cost= sum(p["qty"]*p["cost"] for p in tracked)
t_plp = t_pl/t_cost*100 if t_cost else 0
a_mv  = pf["total_market_val"]; a_pl = pf["total_unrealized_pl"]; a_plp = pf["total_pl_pct"]

# ---------------- active alerts ----------------
allt = list(dict.fromkeys(WATCH+PORTF))
active = [s for s in allt if q(s) and not q(s).get("error") and abs(q(s).get("change_rate") or 0) >= 2]
active.sort(key=lambda s: -abs(q(s)["change_rate"]))
n_active = len(active)
n_urgent = len([s for s in allt if q(s) and not q(s).get("error") and abs(q(s).get("change_rate") or 0) >= 5])
top3 = active[:3]
top3_html = "\n".join(
    f'<div class="top3">· <b>{s}</b> — ${float(q(s)["last_price"]):,.2f} ({sgn(float(q(s)["change_rate"]))}{abs(float(q(s)["change_rate"])):.2f}%) 🚨 URGENT</div>'
    for s in top3)

# ---------------- market regime ----------------
# Verified close of Fri Nov 20, 2026 (Flash Finance / CNBC / Yahoo consensus)
regime = [
    ("S&amp;P 500", "6,910.39", "−3.70%", "down"),
    ("Nasdaq", "22,617.73", "−5.28%", "down"),
    ("VIX", "35.89", "+26.20%", "up"),
    ("US 10Y Yield", "4.91%", "falling", ""),
    ("DXY", "103.84", "firm", ""),
    ("BTC", "$59,074", "−4.57%", "down"),
]
regime_call = "Risk-OFF"
regime_cls = "regime-off"
regime_dot = "🔴"
regime_line = ("VIX 35.89 (panic zone &gt;30) · S&amp;P 500 6,910.39 (−3.70%) · Nasdaq 22,617.73 (−5.28%) · "
               "10Y 4.91% (falling, flight to bonds) · DXY 103.84 (firm) · BTC $59,074 (−4.57%). "
               "One-line call: Risk-off dominates — VIX panic, Nasdaq −5.28%, BTC down; firm DXY and falling 10Y offer no offset.")

rg_html = "".join(
  f'<div class="rg-item"><div class="rg-v">{l}</div><div class="rg-d {d}">{v}</div></div>' for l,v,c,d in regime)

sect = sorted(sectors, key=lambda x: -x["pct"])
lead = sect[:3]; lag = sect[-3:][::-1]
def sector_row(x):
    c = "up" if x["pct"]>=0 else "down"
    return f'<div class="rg-item"><div class="rg-v">{x["sector"]}</div><div class="rg-d {c}">{x["pct"]:+.2f}%</div><div class="na" style="font-size:11px">${x["last"]:,.2f}</div></div>'
lead_html = "".join(sector_row(x) for x in lead)
lag_html  = "".join(sector_row(x) for x in lag)

vix = 35.89
vix_ctx = "PANIC (&gt;30)" if vix>30 else ("elevated (20-30)" if vix>20 else ("normal (15-20)" if vix>=15 else "calm (&lt;15)"))

# ---------------- news (24h only, verified) ----------------
news = [
 ("Schwab","Tech Carnage Continues, With Anthropic Now Falling",
  "AI sell-off spilled into Friday; Anthropic falling post-IPO, Nvidia/chip stocks slid; S&amp;P down six straight sessions; SOX ~30% off peaks.",
  "Nov 20, 2026 · 9:16 a.m. ET"),
 ("Investopedia","Markets news, Nov. 20, 2026: Major stock indexes sink",
  "Nasdaq plunged ~5.2% (~1,200 pts), S&amp;P 500 −3.7% (7th straight session), Dow −1.9%; worst weekly performance since April 2025.",
  "Nov 20, 2026"),
 ("CNBC","Stock market news for Nov. 20, 2026",
  "Nasdaq −5.28% to 22,617.73; S&amp;P −3.7% to 6,910.39; Dow −1.93%; Nasdaq-100 bear market intraday; AMD/Nvidia &gt;13%/~14%; Anthropic −8.5%.",
  "Nov 20, 2026"),
 ("Yahoo Finance","Nasdaq plunges 5% a day after Anthropic debut",
  "Nasdaq −5.3%, S&amp;P −3.7%, VIX ~37; Nvidia −14%, Anthropic −9%; biggest weekly decline since 2020.",
  "Nov 20, 2026"),
]
news_html = ""
for src, title, summ, ts in news:
    news_html += (f'<div class="news-item"><span class="chip">{src}</span><div class="news-body">'
                  f'<div class="news-title">{title}</div><div class="news-sum">{summ}</div>'
                  f'<div class="news-ts">{ts} · USA-branded</div></div></div>')

# X/Twitter sentiment — no verified quantified feed; directional reads only (no fabricated Bull/Bear %)
sent = [
 ("AMD","Bearish — −13.25% (worst watchlist mover); semis rout, no 24h positive catalyst.","⚪ N/A (no verified quantified feed)"),
 ("AVGO","Bearish — −12.19%; dragging partners lower, ~8% off 52w low.","⚪ N/A (no verified quantified feed)"),
 ("MRVL","Bearish — −11.69%; deepest drawdown (~63% off 52w high), sector rout.","⚪ N/A (no verified quantified feed)"),
]
sent_html = "".join(
  f'<div class="news-item"><span class="chip" style="min-width:52px">{s}</span><div class="news-body">'
  f'<div class="news-sum">{d}</div><div class="news-ts">Bull/Bear %: {b}</div></div></div>'
  for s,d,b in sent)

# ---------------- YouTube (last 5 days, verified dates) ----------------
yt = [
 ("Stock Market Crash: Correction Confirmed — S&amp;P 500 Falls for 7th Straight Day","The Wealth Blueprint","Nov 20, 2026",
  "S&amp;P 500 7th straight loss, correction confirmed; Nasdaq wipes out 2026 gains; Nvidia ~11% down, 46% from Oct peak."),
 ("once in 20 year panic‼️","Jeremy Lefebvre","Nov 20, 2026",
  "Panic selling / capitulation; NASDAQ ~10% from highs; leverage being unwound massively."),
 ("This Market Crash Is About To Get Worse! (HOW TO PREPARE)","Ricky Gutierrez","Nov 20, 2026",
  "Nvidia and Micron hit hard; how to manage a portfolio during high uncertainty."),
]
yt_html = "".join(
  f'<li><b>{title}</b> — {chan} · {date}<span class="yt-take">{take}</span></li>'
  for title,chan,date,take in yt)

# ---------------- signal summary ----------------
signals = [
 ("AMD","ADD","signal-add","Med","Smallest portfolio loss (−21%), up sharply YTD; RSI 39 neutral, near support — selective add on strength."),
 ("TSM","HOLD","signal-hold","Med","RSI ~29 oversold, ~3% above 52w low; broad risk-off but no company-specific negative."),
 ("DELL","HOLD","signal-hold","Med","RSI ~29 oversold; pre-earnings (Nov 24) — hold until results; AI-server demand intact."),
 ("MRVL","HOLD","signal-hold","Low","Deepest loss (−51%), RSI ~28 oversold, below MA20; Lumentum 10G deal mid-term positive."),
 ("CBRS","HOLD","signal-hold","Low","Calm (−4.9%) vs selloff; small high-beta IPO — wait for stabilization."),
 ("INTC","AVOID","signal-avoid","Med","−48% unrealized, deep downtrend, ~64% below 52w high; no 24h catalyst."),
 ("NOK","AVOID","signal-avoid","Low","−44.7% unrealized, ~61% below 52w high; weakest relative performer."),
]
sig_html = "".join(
  f'<tr><td class="sym">{s}</td><td><span class="signal {c}">{a}</span><span class="conf">{cf}</span></td>'
  f'<td style="font-size:12.5px">{r}</td></tr>' for s,a,c,cf,r in signals)

# ---------------- previous run delta ----------------
prev_delta = "vs last run 09:00 SGT: quotes unchanged (same Nov 20 close); VIX 39.53→35.89 (panic eased slightly); regime holds Risk-OFF."

# ---------------- build HTML ----------------
html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert — {gen_date}</title>
<link rel="stylesheet" href="report-style.css">
</head>
<body>
<div class="wrap">

<header class="meta">
  <div class="meta-row"><span class="label">Report date:</span><span class="value">{gen_date} (SGT)</span></div>
  <div class="meta-row"><span class="label">Generation time:</span><span class="value">{gen_time}</span></div>
  <div class="meta-row"><span class="label">Data source:</span><span class="value">Moomoo OpenD (~15 min delay) + Web</span></div>
  <div class="meta-row"><span class="label">Quote snapshot:</span><span class="value">Fri Nov 20, 2026 close (16:00 ET)</span></div>
  <div class="meta-row"><span class="label">Previous run delta:</span><span class="value">{prev_delta}</span></div>
</header>

<div class="regime-bar {regime_cls}">
  <span class="regime-dot">{regime_dot}</span>
  <strong>Market Regime: {regime_call}</strong>
  <div class="regime-line">{regime_line}</div>
</div>

<section class="card">
  <h2>📋 Executive Summary</h2>
  <div class="kpi-row">
    <div class="kpi"><div class="kpi-v down">${t_mv:,.0f}</div><div class="kpi-l">Portfolio MV (7 tracked)</div></div>
    <div class="kpi"><div class="kpi-v down">${t_pl:,.0f}</div><div class="kpi-l">Unrealized P/L ({t_plp:+.1f}%)</div></div>
    <div class="kpi"><div class="kpi-v down">{n_active}</div><div class="kpi-l">Active alerts ({n_urgent} 🚨)</div></div>
  </div>
  <p class="note">Full account (13 open positions): ${a_mv:,.0f} MV · ${a_pl:,.0f} unrealized ({a_plp:+.1f}%). Tracked 7: TSM, NOK, MRVL, INTC, DELL, CBRS, AMD.</p>
  <p class="sub" style="margin-top:8px">Top 3 most urgent this run:</p>
  {top3_html}
  <p class="regime-line">{regime_dot} <b>Market regime: {regime_call}</b> — {regime_line.split('One-line call:')[1] if 'One-line call:' in regime_line else ''}</p>
</section>

<section class="card">
  <h2>🔥 Watchlist Movers</h2>
  <table>
    <thead><tr><th>Sym</th><th>Name</th><th>Price</th><th>Chg$</th><th>Chg%</th><th>Badge</th><th>RSI(14)</th><th>Vol</th><th>52w Range</th></tr></thead>
    <tbody>
    {watchlist_table}
    </tbody>
  </table>
  <p class="note">Badge: 🟡&amp;#160;WATCH ≥2% · 🔴&amp;#160;REVIEW ≥3% · 🚨&amp;#160;URGENT ≥5% · ⚪&amp;#160;CALM &lt;2%. RSI &lt;30 = oversold 🟢, &gt;70 = overbought 🔴. Vol = today ÷ 20-day avg (⚡ = &gt;1.5× spike). Bar = price position between 52w low→high.</p>
</section>

<section class="card">
  <h2>🚨 Portfolio Alerts <span class="na" style="font-size:12px">(only |chg| ≥ 2%)</span></h2>
  <table>
    <thead><tr><th>Sym</th><th>Price</th><th>Chg%</th><th>Cost Basis</th><th>Unrealized P/L</th><th>DD from 52w High</th><th>Action</th></tr></thead>
    <tbody>
    {portfolio_table}
    </tbody>
  </table>
  <p class="note">Drawdown = (52wHigh − Price) ÷ 52wHigh. Action Signal: BUY / SELL / ADD / HOLD / AVOID with 1-line reason.</p>
</section>

<section class="card">
  <h2>📊 Market Regime &amp; Sector Heat</h2>
  <div class="regime-grid">{rg_html}</div>
  <p class="note"><b>VIX {vix} → {vix_ctx}</b> (calm &lt;15 · normal 15-20 · elevated 20-30 · panic &gt;30).</p>
  <p class="sub" style="margin-top:10px">Top 3 leading sectors (1-day, GICS ETF):</p>
  <div class="regime-grid">{lead_html}</div>
  <p class="sub" style="margin-top:10px">Top 3 lagging sectors (1-day, GICS ETF):</p>
  <div class="regime-grid">{lag_html}</div>
  <p class="note">Source: Moomoo OpenD ETF snapshot (Nov 20 close). Technology (XLK) is the sole heavy decliner (−5.12%).</p>
</section>

<section class="card">
  <h2>📰 News &amp; Sentiment <span class="na" style="font-size:12px">(last 24h only)</span></h2>
  <div class="news">{news_html}</div>
  <p class="sub" style="margin-top:12px">X / Twitter sentiment — top 3 tickers by mention (directional read; Bull/Bear % not available from a verified quantified feed):</p>
  <div class="news">{sent_html}</div>
  <p class="note">No dated Bull/Bear % figures available from a verified feed — directional read only; no figures fabricated.</p>
</section>

<section class="card">
  <h2>▶️ YouTube Hot Videos <span class="na" style="font-size:12px">(last 5 days)</span></h2>
  <ol class="yt">{yt_html}</ol>
</section>

<section class="card">
  <h2>📈 Signal Summary</h2>
  <table>
    <thead><tr><th>Ticker</th><th>Signal</th><th>Confidence</th><th>1-line Reason</th></tr></thead>
    <tbody>
    {sig_html}
    </tbody>
  </table>
</section>

<footer>
  Generated by Hermes Agent · Moomoo OpenD Real-Time · {gen_date} {gen_time} · Data delay: ~15 min
  <div class="disclaimer">
    <b>Disclaimer (EN):</b> This report is for informational purposes only and is not investment advice, an offer, or a solicitation to buy or sell any security. Data is sourced from Moomoo OpenD (≈15-min delayed) and public web sources; it may be inaccurate or stale. Market data and news reflect the November 20, 2026 trading session. Do your own research and consult a licensed financial adviser before making investment decisions.
    <br><br>
    <b>免责声明（中文）：</b>本报告仅供参考，不构成任何投资建议、要约或买卖任何证券的招揽。数据来源于 Moomoo OpenD（延迟约15分钟）及公开网络来源，可能存在不准确或滞后。市场数据与新闻反映 2026 年 11 月 20 日交易时段。投资有风险，决策前请自行研究并咨询持牌财务顾问。
  </div>
</footer>

</div>
</body>
</html>"""

out_path = f"{BASE}/price-alert.html"
open(out_path,"w").write(html)
print(f"WROTE {out_path} ({len(html)} bytes) · {gen_time} · active={n_active} urgent={n_urgent}")
print(f"Tracked MV=${t_mv:,.2f} P/L=${t_pl:,.2f} ({t_plp:+.2f}%) | Full MV=${a_mv:,.2f} P/L={a_plp:+.2f}%")
