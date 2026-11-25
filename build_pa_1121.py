#!/usr/bin/env python3
import json
from datetime import datetime
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")
now = datetime.now(SGT)
gen_time = now.strftime("%H:%M SGT")
gen_date = now.strftime("%Y-%m-%d")

quotes = json.load(open("quotes_cron.json"))
tech   = json.load(open("tech_indicators.json"))
pf     = json.load(open("pf_positions.json"))
sectors= json.load(open("sectors_cron.json"))

def q(s): return quotes.get("US."+s)
def t(s): return tech.get("US."+s)

def badge(pct):
    a = abs(pct or 0)
    if a >= 5: return ('badge-urgent','🚨 URGENT')
    if a >= 3: return ('badge-review','🔴 REVIEW')
    if a >= 2: return ('badge-watch','🟡 WATCH')
    return ('badge-calm','⚪ CALM')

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

def pct_cls(v): return "down" if (v or 0) < 0 else "up"

def pos52(s):
    tt, qq = t(s), q(s)
    if not tt or tt.get("error") or not qq or qq.get("last_price") is None: return (None,None,None)
    price, hi, lo = float(qq["last_price"]), float(tt["hi52"]), float(tt["lo52"])
    if hi <= lo: return (None,None,None)
    return (price-lo)/(hi-lo)*100, (hi-price)/hi*100, (price-lo)/lo*100

def bar52(s):
    pos, hi_pct, lo_pct = pos52(s)
    if pos is None: return '<span class="na">N/A</span>'
    w = max(1, min(100, pos))
    return (f'<div class="bar"><div class="fill" style="width:{w:.0f}%"></div></div>'
            f'<div class="na" style="margin-top:2px;font-size:11px">{hi_pct:.1f}% off high · {lo_pct:.1f}% above low</div>')

# ---- Watchlist movers ----
WATCH = ["CBRS","RIOT","DELL","ANET","AMD","MRVL","AVGO","ADBE"]
wl_rows = []
for s in WATCH:
    qq, tt = q(s), t(s)
    if not qq or qq.get("error") or qq.get("last_price") is None:
        wl_rows.append(f'<tr><td class="sym">{s}</td><td colspan="7" class="na">⚪ Data unavailable for {s}</td></tr>')
        continue
    p = float(qq["last_price"]); chg = float(qq["change"]); pc_ = float(qq["change_rate"])
    bcls, btxt = badge(pc_)
    trend = ""
    ma = tt.get("ma20") if tt and not tt.get("error") else None
    if ma: trend = "UPTREND" if p >= ma else "DOWNTREND"
    wl_rows.append(
        f'<tr><td class="sym">{s}</td><td>{qq.get("name","")}</td>'
        f'<td>${p:,.2f}</td><td class="{pct_cls(chg)}">{chg:+,.2f}</td>'
        f'<td class="{pct_cls(pc_)}"><b>{pc_:+.2f}%</b></td>'
        f'<td><span class="badge {bcls}">{btxt}</span></td>'
        f'<td>{rsi_html(tt.get("rsi") if tt and not tt.get("error") else None)}</td>'
        f'<td>{vol_html(tt.get("vol_ratio") if tt and not tt.get("error") else None)}</td>'
        f'<td style="min-width:110px">{bar52(s)}<div class="na" style="margin-top:2px;font-size:11px">{trend}</div></td></tr>')
watchlist_table = "\n".join(wl_rows)

# ---- Portfolio alerts (|chg| >= 2) ----
PORTF = ["TSM","NOK","MRVL","INTC","DELL","CBRS","AMD"]
pfmap = {p["sym"]: p for p in pf["positions"]}
ACTIONS = {
 "AMD":("ADD","signal-add","Smallest loss (−21%), up 114-128% YTD, retail+Cramer defense; near $402-428 support."),
 "TSM":("HOLD","signal-hold","RSI 28.7 oversold, 3.4% above 52w low; broad risk-off, no company-specific negative."),
 "DELL":("HOLD","signal-hold","RSI 28.7 oversold; pre-earnings (Nov 24) — hold until results; AI-server demand intact."),
 "MRVL":("HOLD","signal-hold","Deepest loss (−50.9%), RSI 28.4 oversold, below MA20; Lumentum deal a mid-term positive."),
 "INTC":("AVOID","signal-avoid","−48% unrealized, RSI 28.9 but deep downtrend, no 24h catalyst; 63% below 52w high."),
 "NOK":("AVOID","signal-avoid","−44.7% unrealized, 60.6% below 52w high; telecom weak, weakest relative performer."),
}
port_rows = []
for s in PORTF:
    qq = q(s)
    if not qq or qq.get("error") or qq.get("last_price") is None:
        port_rows.append(f'<tr><td class="sym">{s}</td><td colspan="6" class="na">⚪ Data unavailable for {s}</td></tr>')
        continue
    pc_ = float(qq["change_rate"])
    if abs(pc_) < 2: continue  # only |chg|>=2
    p = float(qq["last_price"])
    pp = pfmap.get(s)
    cost = pp["cost"] if pp else None
    upl  = pp["unrealized_pl"] if pp else None
    uplp = pp["pl_pct"] if pp else None
    _, hi_pct, _ = pos52(s)
    act, cls, reason = ACTIONS.get(s, ("HOLD","signal-hold","No clear 24h catalyst."))
    port_rows.append(
        f'<tr><td class="sym">{s}</td><td>${p:,.2f}</td>'
        f'<td class="{pct_cls(pc_)}"><b>{pc_:+.2f}%</b></td>'
        f'<td>${cost:,.2f}</td>'
        f'<td class="{pct_cls(uplp)}">{upl:+,.0f} ({uplp:+.1f}%)</td>'
        f'<td class="down">−{hi_pct:.1f}%</td>'
        f'<td><span class="signal {cls}">{act}</span><span class="reason">{reason}</span></td></tr>')
portfolio_table = "\n".join(port_rows) if port_rows else '<tr><td class="na">No portfolio alerts (|chg|&lt;2%)</td></tr>'

# ---- Portfolio totals (tracked 7) ----
tracked = [p for p in pf["positions"] if p["watch"]]
t_mv   = sum(p["market_val"] for p in tracked)
t_pl   = sum(p["unrealized_pl"] for p in tracked)
t_cost = sum(p["qty"]*p["cost"] for p in tracked)
t_plp  = t_pl/t_cost*100
a_mv   = pf["total_market_val"]; a_pl = pf["total_unrealized_pl"]; a_plp = pf["total_pl_pct"]

# ---- Active alerts count ----
active = [s for s in set(WATCH+PORTF) if q(s) and not q(s).get("error") and abs(q(s).get("change_rate") or 0) >= 2]
n_urgent = [s for s in set(WATCH+PORTF) if q(s) and not q(s).get("error") and abs(q(s).get("change_rate") or 0) >= 5]
active.sort(key=lambda s: -abs(q(s)["change_rate"]))
n_active = len(active)

# ---- Regime ----
rg = [
 ("S&P 500","7,022.20","−2.14%","down"),
 ("Nasdaq","23,009.80","−3.64%","down"),
 ("VIX","32.06","+12.72%","down"),
 ("US 10Y","4.94%","−2.22%",""),
 ("DXY","103.63","−0.25%",""),
 ("BTC","$61,430","−0.98%","down"),
]
rg_html = "".join(
  f'<div class="rg-item"><div class="rg-v">{l}</div><div class="rg-d">{v}</div>'
  f'<div class="{d}" style="font-size:12px">{c}</div></div>' for l,v,c,d in rg)

lead = sectors[:3]; lag = sectors[-3:][::-1]
def sector_row(x):
    c = "up" if x["pct"]>=0 else "down"
    return f'<div class="rg-item"><div class="rg-v">{x["sector"]}</div><div class="rg-d {c}">{x["pct"]:+.2f}%</div><div class="na" style="font-size:11px">${x["last"]:,.2f}</div></div>'
lead_html = "".join(sector_row(x) for x in lead)
lag_html  = "".join(sector_row(x) for x in lag)

# ---- News ----
news = [
 ("CNBC","Tech wreck drags Anthropic into the red on its second day of trading","ANT −6%+ premarket; Nasdaq futures red; Bitcoin hit a 4-month low amid the tech sell-off.","Nov 20"),
 ("CNBC","SoftBank suffers worst day in over two years as AI sell-off hits Asian tech","SoftBank −14.48%; TSMC −4.76% in Taiwan; SK Hynix & Samsung −6-7%.","Nov 20"),
 ("Schwab","Market snapshot: tech pressure persists","S&P −2.02%, Nasdaq −2.25%, VIX 31.30 +10.06%, DXY 103.63 (19-mo high), 10Y 4.96%.","Nov 20"),
 ("Yahoo Finance","What Goes Up (ANT), Must Come Down","Anthropic −12% unwinding IPO gains; another ugly sell-off on the tech-heavy Nasdaq (−2.06%).","Nov 20"),
 ("Investopedia","⚪ No dated item within last 24h","Freshest article was Nov 19 (Dow −1,100, 6th straight S&P down day) — outside the 24h window.","—"),
]
news_html = ""
for src, title, summ, ts in news:
    news_html += (f'<div class="news-item"><span class="chip">{src}</span><div class="news-body">'
                  f'<div class="news-title">{title}</div><div class="news-sum">{summ}</div>'
                  f'<div class="news-ts">{ts}, 2026 · USA-branded</div></div></div>')

sent = [
 ("AMD","Mixed — retail bullish (Stocktwits “bullish”, Cramer called the report a “hitjob”) vs institutional bearish (Hunterbrook short); price −11% intraday.","⚪ N/A (no verified quantified feed)"),
 ("AVGO","Bearish — −11.8% (worst of tracked set), “dragging partners lower”; no 24h positive catalyst.","⚪ N/A"),
 ("MRVL","Bearish — −10.2%, sector rout + Lumentum 10G fiber deal; deep drawdown from 52w high.","⚪ N/A"),
]
sent_html = "".join(
  f'<div class="news-item"><span class="chip" style="min-width:52px">{s}</span><div class="news-body">'
  f'<div class="news-sum">{d}</div><div class="news-ts">Bull/Bear %: {b}</div></div></div>'
  for s,d,b in sent)

# ---- YouTube ----
yt = [
 ("The Day AI Stocks Crashed — lost $2.3 trillion (animated)","RichRiot","Nov 18, 2026","~$2.3T erased from the Nasdaq-100 in one session (Nov 5); Nvidia alone −$450B; chip index bounced +4.6% the next day."),
 ("Nasdaq Just Entered Correction Territory — AI Sell-Off Explained","Trading Ninjas Pro","Nov 17, 2026","SOX −5.3% in a day; SemiAnalysis cut 2028/2030 AI-chip spend forecasts; fresh US curbs on advanced AI chip exports to China."),
 ("Why the US Stock Market Crashed on Nov 5 ($750B)","Networth Lab","Nov 19, 2026","Dow −3.44%, Nasdaq −5.52% into correction; midterm elections + data-center regulation fears drove the drop."),
]
yt_html = "".join(
  f'<li><b>{title}</b> — {chan} · {date}<span class="yt-take">{take}</span></li>'
  for title,chan,date,take in yt)

# ---- Signal summary ----
signals = [
 ("AMD","ADD","signal-add","Med","Smallest portfolio loss (−21%), up 114-128% YTD, retail+Cramer defense; RSI 39 not yet oversold, near $402-428 support."),
 ("TSM","HOLD","signal-hold","Med","RSI 28.7 oversold, 3.4% above 52w low; broad risk-off but no company-specific negative."),
 ("DELL","HOLD","signal-hold","Med","RSI 28.7 oversold; pre-earnings (Nov 24) — hold until results; AI-server demand intact."),
 ("MRVL","HOLD","signal-hold","Low","Deepest loss (−50.9%), RSI 28.4 oversold, below MA20; Lumentum 10G deal mid-term positive."),
 ("CBRS","HOLD","signal-hold","Low","Calm (+1.0%) vs selloff; RSI 36, −35.8% unrealized; small high-beta IPO — wait for stabilization."),
 ("INTC","AVOID","signal-avoid","Med","−48% unrealized, RSI 28.9 but deep downtrend, no 24h catalyst; 63% below 52w high."),
 ("NOK","AVOID","signal-avoid","Low","−44.7% unrealized, 60.6% below 52w high; telecom weak; weakest relative performer."),
]
sig_html = "".join(
  f'<tr><td class="sym">{s}</td><td><span class="signal {c}">{a}</span><span class="conf">{cf}</span></td>'
  f'<td style="font-size:12.5px">{r}</td></tr>' for s,a,c,cf,r in signals)

# ---- Top 3 urgent ----
top3 = active[:3]
top3_html = "".join(
  f'<div class="top3">· <b>{s}</b> — ${float(q(s)["last_price"]):,.2f} ({float(q(s)["change_rate"]):+.2f}%) 🚨 URGENT</div>'
  for s in top3)

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alerts — {gen_date}</title>
<link rel="stylesheet" href="report-style.css">
</head>
<body>
<div class="wrap">

<header class="meta">
  <div class="meta-row"><span class="label">Report date</span><span class="value">{gen_date} (SGT)</span></div>
  <div class="meta-row"><span class="label">Generation time</span><span class="value">{gen_time}</span></div>
  <div class="meta-row"><span class="label">Data source</span><span class="value">Moomoo OpenD (15-min delay) + Web</span></div>
  <div class="meta-row"><span class="label">Quote snapshot</span><span class="value">Nov 20 intraday (~13:01 ET)</span></div>
  <div class="meta-row"><span class="label">vs last run 01:19 SGT</span><span class="value">VIX 32.06 (was 32.98, −0.92) · quotes unchanged (same session) · {n_active} alerts all 🚨</span></div>
</header>

<div class="regime-bar regime-off">
  <span class="regime-dot">🔴</span><b>RISK-OFF</b>
  <div class="regime-line" style="margin-top:6px">VIX 32.06 (&gt;30 = panic) · Nasdaq −3.64% · DXY 103.63 firm near 19-mo high · BTC $61.4k at 4-mo low · 10Y 4.94% easing (flight to bonds). Capital rotating out of AI/semis into defensives &amp; Treasuries.</div>
</div>

<section class="card">
  <h2>📋 Executive Summary</h2>
  <div class="kpi-row">
    <div class="kpi"><div class="kpi-v down">${t_mv:,.0f}</div><div class="kpi-l">Portfolio MV (7 tracked)</div></div>
    <div class="kpi"><div class="kpi-v down">${t_pl:,.0f}</div><div class="kpi-l">Unrealized P/L ({t_plp:+.1f}%)</div></div>
    <div class="kpi"><div class="kpi-v down">{n_active}</div><div class="kpi-l">Active alerts (all 🚨)</div></div>
  </div>
  <p class="note">Full account (13 open positions): ${a_mv:,.0f} MV · ${a_pl:,.0f} unrealized ({a_plp:+.1f}%). Tracked 7: TSM, NOK, MRVL, INTC, DELL, CBRS, AMD.</p>
  <p class="sub" style="margin-top:8px">Top 3 most urgent this run:</p>
  {top3_html}
  <p class="regime-line">🔴 <b>Market regime: RISK-OFF</b> — 7th straight S&amp;P 500 down day; S&amp;P −2.14% (7,022), Nasdaq −3.64% (23,010) in correction; VIX 32.06 a 7-month high.</p>
</section>

<section class="card">
  <h2>🔥 Watchlist Movers</h2>
  <table>
    <thead><tr><th>Sym</th><th>Name</th><th>Price</th><th>Chg$</th><th>Chg%</th><th>Badge</th><th>RSI(14)</th><th>Vol</th><th>52w Range</th></tr></thead>
    <tbody>
    {watchlist_table}
    </tbody>
  </table>
  <p class="note">RSI &lt;30 = oversold 🟢, &gt;70 = overbought 🔴. Vol = today ÷ 20-day avg (⚡ = &gt;1.5× spike). Bar = price position between 52w low→high.</p>
</section>

<section class="card">
  <h2>🚨 Portfolio Alerts <span class="na" style="font-size:12px">(only |chg| ≥ 2%)</span></h2>
  <table>
    <thead><tr><th>Sym</th><th>Price</th><th>Chg%</th><th>Cost</th><th>Unrealized P/L</th><th>DD from 52w High</th><th>Action</th></tr></thead>
    <tbody>
    {portfolio_table}
    </tbody>
  </table>
  <p class="note">CBRS (+1.00%) is below the 2% alert threshold this run — shown as CALM, not listed here. Drawdown = (52wHigh − Price) ÷ 52wHigh.</p>
</section>

<section class="card">
  <h2>📊 Market Regime &amp; Sector Heat</h2>
  <div class="regime-grid">{rg_html}</div>
  <p class="note"><b>VIX 32.06 → PANIC</b> (calm &lt;15 · normal 15-20 · elevated 20-30 · panic &gt;30).</p>
  <p class="sub" style="margin-top:10px">Top 3 leading sectors (1-day, GICS ETF):</p>
  <div class="regime-grid">{lead_html}</div>
  <p class="sub" style="margin-top:10px">Top 3 lagging sectors (1-day, GICS ETF):</p>
  <div class="regime-grid">{lag_html}</div>
  <p class="note">Source: Moomoo OpenD real-time ETF snapshot (Nov 20). Technology (XLK) is the sole heavy decliner.</p>
</section>

<section class="card">
  <h2>📰 News &amp; Sentiment <span class="na" style="font-size:12px">(last 24h)</span></h2>
  <div class="news">{news_html}</div>
  <p class="sub" style="margin-top:12px">X / Twitter — top 3 tickers by mention (Bull/Bear read):</p>
  <div class="news">{sent_html}</div>
  <p class="note">Quantified Bull/Bear % not available from a verified feed — directional read only (no fabricated figures).</p>
</section>

<section class="card">
  <h2>▶️ YouTube Hot Videos <span class="na" style="font-size:12px">(last 5 days)</span></h2>
  <ol class="yt">{yt_html}</ol>
</section>

<section class="card">
  <h2>📈 Signal Summary</h2>
  <table>
    <thead><tr><th>Ticker</th><th>Signal</th><th>Reason</th></tr></thead>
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
</html>
"""

open("price-alert.html","w").write(html)
print(f"WROTE price-alert.html ({len(html)} bytes) · gen_time={gen_time} · active_alerts={n_active} · urgent={len(n_urgent)}")
print(f"Tracked MV=${t_mv:,.2f}  P/L=${t_pl:,.2f} ({t_plp:+.2f}%)  |  Full MV=${a_mv:,.2f} P/L={a_plp:+.2f}%")
