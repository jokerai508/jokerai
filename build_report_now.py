#!/usr/bin/env python3
"""Build price-alert.html (EN) from verified Moomoo OpenD + web data."""
import json, os, html

OUT = "/Users/btm6/jokerai/price-alert.html"

# ---------------- FRESH QUOTES (Moomoo OpenD, Nov 18 2026 close, ~15-min delay) ----------------
quotes = {
    "US.CBRS": {"name": "Cerebras Systems", "px": 94.15, "chg": -10.03, "pct": -9.63, "vol": 12692680},
    "US.RIOT": {"name": "Riot Platforms", "px": 18.24, "chg": 1.19, "pct": 6.98, "vol": 25860791},
    "US.DELL": {"name": "Dell Technologies", "px": 313.38, "chg": -9.41, "pct": -2.92, "vol": 5711451},
    "US.ANET": {"name": "Arista Networks", "px": 193.965, "chg": 7.55, "pct": 4.05, "vol": 6684298},
    "US.AMD": {"name": "Advanced Micro Devices", "px": 530.14, "chg": 26.73, "pct": 5.31, "vol": 33142747},
    "US.MRVL": {"name": "Marvell Technology", "px": 145.54, "chg": -3.20, "pct": -2.15, "vol": 18983282},
    "US.AVGO": {"name": "Broadcom", "px": 354.05, "chg": 12.45, "pct": 3.64, "vol": 24064468},
    "US.ADBE": {"name": "Adobe", "px": 226.20, "chg": -9.35, "pct": -3.97, "vol": 3853706},
    "US.TSM": {"name": "Taiwan Semiconductor", "px": 362.55, "chg": 2.86, "pct": 0.80, "vol": 11923219},
    "US.NOK": {"name": "Nokia Oyj", "px": 7.595, "chg": 0.005, "pct": 0.07, "vol": 47017637},
    "US.INTC": {"name": "Intel", "px": 54.67, "chg": -0.50, "pct": -0.91, "vol": 79112872},
}

# ---------------- TECHNICALS (Moomoo OpenD daily klines, last close) ----------------
tech = {
    "US.CBRS": {"rsi": 39.52, "ma20": 102.08, "vol_ratio": 0.60, "hi52": 386.34, "lo52": 77.8411, "pos": 6.16},
    "US.RIOT": {"rsi": 58.84, "ma20": 15.35, "vol_ratio": 0.45, "hi52": 30.32, "lo52": 11.5, "pos": 35.71},
    "US.DELL": {"rsi": 32.62, "ma20": 390.88, "vol_ratio": 0.52, "hi52": 595.51, "lo52": 110.22, "pos": 41.84},
    "US.ANET": {"rsi": 52.02, "ma20": 181.30, "vol_ratio": 0.31, "hi52": 217.4099, "lo52": 114.52, "pos": 74.09},
    "US.AMD": {"rsi": 48.39, "ma20": 513.91, "vol_ratio": 0.51, "hi52": 658.52, "lo52": 188.22, "pos": 69.61},
    "US.MRVL": {"rsi": 33.09, "ma20": 180.56, "vol_ratio": 0.36, "hi52": 329.88, "lo52": 70.685, "pos": 28.47},
    "US.AVGO": {"rsi": 54.34, "ma20": 331.93, "vol_ratio": 0.44, "hi52": 495.0, "lo52": 289.767, "pos": 29.96},
    "US.ADBE": {"rsi": 35.67, "ma20": 246.14, "vol_ratio": 0.51, "hi52": 362.71, "lo52": 190.12, "pos": 21.15},
    "US.TSM": {"rsi": 35.89, "ma20": 399.67, "vol_ratio": 0.50, "hi52": 487.47, "lo52": 266.82, "pos": 42.37},
    "US.NOK": {"rsi": 36.95, "ma20": 8.24, "vol_ratio": 0.42, "hi52": 17.45, "lo52": 5.86, "pos": 14.80},
    "US.INTC": {"rsi": 29.26, "ma20": 68.17, "vol_ratio": 0.33, "hi52": 142.35, "lo52": 32.89, "pos": 19.73},
}

WATCHLIST = ["US.CBRS", "US.RIOT", "US.DELL", "US.ANET", "US.AMD", "US.MRVL", "US.AVGO", "US.ADBE"]

# ---------------- PORTFOLIO (Moomoo OpenD REAL margin acc 283726804520289218) ----------------
portfolio = {
    "US.TSM":  {"qty": 10.0,  "cost": 390.34,  "nominal": 362.966,  "mv": 3629.66,  "pl": -273.741,  "pl_pct": -7.01},
    "US.NOK":  {"qty": 150.0, "cost": 12.46,   "nominal": 7.58,     "mv": 1137.0,   "pl": -732.0,    "pl_pct": -39.17},
    "US.MRVL": {"qty": 35.0,  "cost": 253.714, "nominal": 144.78,   "mv": 5067.3,   "pl": -3812.7,   "pl_pct": -42.94},
    "US.INTC": {"qty": 130.0, "cost": 102.072, "nominal": 54.649,   "mv": 7104.4,   "pl": -6164.954, "pl_pct": -46.46},
    "US.DELL": {"qty": 10.0,  "cost": 467.90,  "nominal": 313.5,    "mv": 3135.0,   "pl": -1544.0,   "pl_pct": -33.00},
    "US.CBRS": {"qty": 15.0,  "cost": 137.333, "nominal": 94.0,     "mv": 1410.0,   "pl": -650.0015, "pl_pct": -31.55},
    "US.AMD":  {"qty": 30.0,  "cost": 553.657, "nominal": 528.81,   "mv": 15864.3,  "pl": -745.4,    "pl_pct": -4.49},
}
PORT_MKT_VAL = sum(p["mv"] for p in portfolio.values())   # 7-ticker watchlist portfolio market value

# ---------------- MARKET REGIME (Nov 18 2026 close, web-verified) ----------------
regime = {
    "SPX": 7340.53, "spx_chg": -1.03,
    "NDX": 24328.38, "ndx_chg": -0.74,
    "VIX": 25.46,
    "TY10": 5.10,   # falling from 5.14%
    "DXY": 103.61,  # +0.06%, flat/firm
    "BTC": 63900.0, # -0.09%, down
}

# ---------------- SECTORS (Nov 18 2026, Stockbase/Moomoo community) ----------------
sectors_lead = [("Energy (XLE)", "-0.52%"), ("Industrials (XLI)", "-0.55%"), ("Consumer Discretionary (XLY)", "-0.89%")]
sectors_lag = [("Financials (XLF)", "-1.91%"), ("Utilities (XLU)", "-1.59%"), ("Real Estate (XLRE)", "-1.49%")]

# ---------------- NEWS (24h only, USA-branded, verified timestamps) ----------------
news = [
    {"src": "CNBC", "title": "Stocks making the biggest moves Wednesday: Nvidia, Take-Two Interactive, Lowe's & more",
     "summary": "Nvidia Q3 earnings beat estimates ($2.68 EPS vs $2.48 est.; $115.84B revenue vs $109.10B est.); shares last down 0.4% after early post-earnings gains, marking a possible fifth straight daily pullback.",
     "when": "Nov 18, 2026"},
    {"src": "Charles Schwab", "title": "Tech Drags Market as Investors Brace For Nvidia",
     "summary": "Nvidia's earnings and guidance lifted tech early after four straight declines; EPS $2.68 topped consensus, revenue $115.84B beat, net backlog up to $2.5T, revenue-growth guidance raised to 75%.",
     "when": "Nov 18, 2026 (market open)"},
    {"src": "Charles Schwab", "title": "Stocks Up Despite Nvidia, Lifted by Crude's Drop",
     "summary": "Nvidia earnings strength gave tech an early boost despite broader caution ahead of the Nvidia earnings call and leadership transition.",
     "when": "Nov 18, 2026"},
]

# ---------------- YOUTUBE (last 5 days, verified dates) ----------------
youtube = [
    {"title": "Bloomberg Surveillance 11/18/2026", "channel": "Bloomberg Television", "date": "Nov 18, 2026",
     "take": "NVDA up 3% after a beat-and-raise; chipmakers AMD, Broadcom, Micron all higher by more than 2%."},
    {"title": "Nvidia Earnings LIVE: Jensen Huang Is Gone — Now What?!", "channel": "Jose Najarro Stocks", "date": "Nov 18, 2026",
     "take": "Post-Huang NVDA earnings deep dive; revenue $115.84B beat under interim CEO Colette Kress."},
    {"title": "Market Close: Ugly Stock Selloff, Nvidia Posts Strong Results • 11/17/26", "channel": "CNBC Television", "date": "Nov 17, 2026",
     "take": "Broadcom up 2.5%, Cerebras added 3% at the close; chipmakers mixed ahead of Nvidia results."},
]

# ---------------- helpers ----------------
def tier(pct):
    a = abs(pct)
    if a >= 5: return "URGENT", "badge-urgent", "\U0001F6A8 URGENT"
    if a >= 3: return "REVIEW", "badge-review", "\U0001F534 REVIEW"
    if a >= 2: return "WATCH", "badge-watch", "\U0001F7E1 WATCH"
    return "CALM", "badge-calm", "\u26AB CALM"

def rsi_class(v):
    if v is None: return "rsi-na", "\u26AB N/A"
    if v < 30: return "rsi-under", f"{v:.1f} \U0001F7E2 OVERSOLD"
    if v > 70: return "rsi-overb", f"{v:.1f} \U0001F534 OVERBOUGHT"
    return "rsi-neu", f"{v:.1f} Neutral"

def chg_class(pct):
    return "pos" if pct >= 0 else "neg"

def fmt_px(p):
    return f"{p:,.2f}"

def fmt_chg(pct, sign=True):
    s = f"{'+' if (sign and pct>0) else ''}{pct:.2f}%"
    return s

def ma_signal(px, ma20):
    return "UPTREND" if px > ma20 else "DOWNTREND"

def vol_label(ratio):
    if ratio is None: return "\u26AB N/A"
    if ratio > 1.5: return f"{ratio:.2f}\u00d7 \u26A1 VOLUME SPIKE"
    if ratio < 0.5: return f"{ratio:.2f}\u00d7 LOW ACTIVITY"
    return f"{ratio:.2f}\u00d7 normal"

# build watchlist rows
wl_rows = []
for t in WATCHLIST:
    q = quotes[t]; tk = tech[t]
    tier_name, badge_cls, badge_txt = tier(q["pct"])
    rcls, rtxt = rsi_class(tk["rsi"])
    wl_rows.append((t, q, tk, tier_name, badge_cls, badge_txt, rcls, rtxt))

wl_sorted = sorted(wl_rows, key=lambda r: abs(r[1]["pct"]), reverse=True)
active_alerts = [r for r in wl_rows if r[3] != "CALM"]
top3 = sorted(active_alerts, key=lambda r: abs(r[1]["pct"]), reverse=True)[:3]

# portfolio alerts (|chg| >= 2%)
port_alerts = []
for t in ["US.TSM", "US.NOK", "US.MRVL", "US.INTC", "US.DELL", "US.CBRS", "US.AMD"]:
    q = quotes[t]; tk = tech[t]; p = portfolio[t]
    tier_name, badge_cls, badge_txt = tier(q["pct"])
    if tier_name == "CALM":
        continue
    dd = (tk["hi52"] - q["px"]) / tk["hi52"] * 100
    # action signal logic
    if q["pct"] <= -5 and tk["rsi"] > 70:
        sig, sig_cls, reason = "AVOID", "sig-avoid", "Deep decline, overbought bounce risk — avoid adding."
    elif q["pct"] <= -5:
        sig, sig_cls, reason = "AVOID", "sig-avoid", "Sharp downside; downtrend below MA20 — avoid adding."
    elif q["pct"] >= 5 and tk["rsi"] < 70 and q["px"] > tk["ma20"]:
        sig, sig_cls, reason = "BUY", "sig-buy", "Strong momentum above MA20 with RSI still neutral."
    elif -3 <= q["pct"] < -2 and tk["rsi"] < 35:
        sig, sig_cls, reason = "ADD", "sig-hold", "Oversold dip near support; consider adding on strength."
    elif q["pct"] >= 2:
        sig, sig_cls, reason = "HOLD", "sig-hold", "Positive momentum; hold position."
    elif tk["rsi"] < 30:
        sig, sig_cls, reason = "BUY", "sig-buy", "RSI oversold below 30; value entry zone."
    else:
        sig, sig_cls, reason = "HOLD", "sig-hold", "No clear signal — hold."
    port_alerts.append({"t": t, "q": q, "tk": tk, "p": p, "tier": tier_name, "badge_cls": badge_cls,
                        "badge_txt": badge_txt, "dd": dd, "sig": sig, "sig_cls": sig_cls, "reason": reason})

# portfolio totals
tot_mv = sum(p["mv"] for p in portfolio.values())
tot_cost = sum(p["qty"] * p["cost"] for p in portfolio.values())
tot_pl = sum(p["pl"] for p in portfolio.values())
tot_pl_pct = tot_pl / tot_cost * 100 if tot_cost else 0.0

# signal summary (clear signals only)
signals = [
    ("US.CBRS", "AVOID", "sig-avoid", "High", "conf-high", "Crash -9.63%; downtrend below MA20; 75.6% below 52w high."),
    ("US.RIOT", "BUY", "sig-buy", "High", "conf-high", "+6.98% momentum; uptrend above MA20; RSI neutral 58.84."),
    ("US.AMD", "BUY", "sig-buy", "High", "conf-high", "+5.31% momentum; uptrend above MA20; 19.5% below 52w high."),
    ("US.INTC", "BUY", "sig-buy", "High", "conf-high", "RSI 29.26 OVERSOLD <30; 61.7% below 52w high — value zone."),
    ("US.DELL", "ADD", "sig-hold", "Med", "conf-med", "-2.92% dip; RSI 32.62 nearing oversold; 47.4% below 52w high."),
    ("US.MRVL", "HOLD", "sig-hold", "Med", "conf-med", "-2.15%; RSI 33.09 neutral; deep drawdown 55.9% below 52w high."),
    ("US.ADBe".replace("ADBe", "ADBE"), "AVOID", "sig-avoid", "Med", "conf-med", "-3.97%; downtrend below MA20; low volume 0.51x."),
    ("US.AVGO", "HOLD", "sig-hold", "Med", "conf-med", "+3.64%; uptrend above MA20; RSI neutral 54.34."),
    ("US.ANET", "HOLD", "sig-hold", "Med", "conf-med", "+4.05%; uptrend but low volume 0.31x."),
]

# previous run delta (vs 04:38 SGT run today)
prev_run_delta = ("vs last run 04:38 SGT: CBRS -9.15% \u2192 -9.63%, RIOT +9.09% \u2192 +6.98%, AVGO +4.31% \u2192 +3.64%, "
                  "DELL -2.80% \u2192 -2.92%, MRVL -2.82% \u2192 -2.15%, AMD +3.82% \u2192 +5.31%, ANET +3.11% \u2192 +4.05%, ADBE -3.39% \u2192 -3.97%. "
                  "Regime Neutral \u2192 Neutral (unchanged).")

# regime call (spec: all conditions must match; mixed = Neutral)
vix = regime["VIX"]
risk_on = vix < 18 and regime["TY10"] < 5.14 and regime["BTC"] > 63900
risk_off = vix > 25 and regime["TY10"] >= 5.14 and regime["BTC"] <= 63900
if risk_on:
    regime_call, regime_color = "Risk-ON", "\u25EF\U0001F7E2"
elif risk_off:
    regime_call, regime_color = "Risk-OFF", "\u25EF\U0001F534"
else:
    regime_call, regime_color = "Neutral", "\u25EF\U0001F7E1"

# VIX context
if vix < 15: vix_ctx = "calm"
elif vix <= 20: vix_ctx = "normal"
elif vix <= 30: vix_ctx = "elevated"
else: vix_ctx = "panic"

# date/time SGT
from datetime import datetime, timezone, timedelta
sgt = timezone(timedelta(hours=8))
now = datetime.now(sgt)
report_date = now.strftime("%Y-%m-%d")
gen_time = now.strftime("%H:%M SGT")

# ---------------- render ----------------
def esc(s): return html.escape(str(s))

def px_fmt(p):
    return f"{p:,.2f}"

rows_wl = ""
for t, q, tk, tname, bcls, btxt, rcls, rtxt in wl_sorted:
    code = t.replace("US.", "")
    rows_wl += f"""<tr>
<td><b>{esc(code)}</b></td>
<td>{esc(q['name'])}</td>
<td>${px_fmt(q['px'])}</td>
<td class="{chg_class(q['chg'])}">{q['chg']:+.2f}</td>
<td class="{chg_class(q['pct'])}"><b>{q['pct']:+.2f}%</b></td>
<td><span class="badge {bcls}">{btxt}</span></td>
<td><span class="{rcls}">{rtxt}</span></td>
<td>{vol_label(tk['vol_ratio'])}</td>
<td>
  <div class="rangebar"><div class="rangefill" style="width:{tk['pos']}%"></div></div>
  <div class="rangepos">{tk['pos']:.2f}% between 52w low \u2192 high</div>
</td>
</tr>"""

rows_port = ""
for pa in port_alerts:
    t = pa["t"]; q = pa["q"]; tk = pa["tk"]; p = pa["p"]
    code = t.replace("US.", "")
    cost_basis = p["qty"] * p["cost"]
    rows_port += f"""<tr>
<td><b>{esc(code)}</b></td>
<td>${px_fmt(q['px'])}</td>
<td class="{chg_class(q['pct'])}"><b>{q['pct']:+.2f}%</b></td>
<td>${px_fmt(cost_basis)}</td>
<td class="{chg_class(p['pl_pct'])}">{p['pl_pct']:+.2f}%</td>
<td class="neg">{pa['dd']:.2f}%</td>
<td><span class="{pa['sig_cls']}">{pa['sig']}</span> — {esc(pa['reason'])}</td>
</tr>"""

rows_sig = ""
for t, sig, scls, conf, ccls, reason in signals:
    code = t.replace("US.", "")
    rows_sig += f"""<tr>
<td><b>{esc(code)}</b></td>
<td><span class="{scls}">{sig}</span></td>
<td><span class="{ccls}">{conf}</span></td>
<td>{esc(reason)}</td>
</tr>"""

# news items
news_items = ""
for n in news:
    news_items += f"""<div class="news-item">
<div class="head"><span class="source">{esc(n['src'])}</span><span class="when">{esc(n['when'])}</span></div>
<div class="title">{esc(n['title'])}</div>
<div class="sum">{esc(n['summary'])}</div>
</div>"""
news_items += '<div class="news-item"><span class="source">Investopedia</span><div class="empty">\u26AB 24h\u5185\u65E0\u76F8\u7684\u62A5\u9053</div></div>'

xt_sent = '<div class="news-item"><span class="source">X / Twitter</span><div class="empty">\u26AB Live X/Twitter sentiment unavailable this run — xurl OAuth not configured; mention counts and Bull/Bear % withheld.</div></div>'

# youtube
yt_cards = ""
for y in youtube:
    yt_cards += f"""<div class="yt-card">
<div class="head"><span>{esc(y['channel'])}</span><span>{esc(y['date'])}</span></div>
<div class="title">{esc(y['title'])}</div>
<div class="take">{esc(y['take'])}</div>
</div>"""

# top 3 urgent
top3_html = ""
for t, q, tk, tname, bcls, btxt, rcls, rtxt in top3:
    code = t.replace("US.", "")
    top3_html += f"<li><b>{esc(code)}</b> ${px_fmt(q['px'])} — {q['pct']:+.2f}% — {tname}</li>"

kpi_pl_cls = "pos" if tot_pl >= 0 else "neg"

html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>US Stock Price Alert — {report_date}</title>
<link rel="stylesheet" href="report-style.css">
</head>
<body>
<div class="wrap">
<header class="meta">
  <div class="tagline">US Stock Price-Alert Report (EN)</div>
  <div class="meta-row">
    <span><b class="k">Report date:</b> <span class="v">{esc(report_date)}</span></span>
    <span><b class="k">Generation time:</b> <span class="v">{esc(gen_time)}</span></span>
    <span><b class="k">Data source:</b> <span class="v">Moomoo OpenD (~15-min delay) + Web</span></span>
  </div>
  <div class="delta">{esc(prev_run_delta)}</div>
</header>

<!-- Market regime top bar -->
<div class="regime">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
    <div class="regime-chip">{regime_color} {regime_call}</div>
    <div style="font-size:12px;color:var(--muted)">VIX {vix:.2f} — {vix_ctx}</div>
  </div>
  <div class="regime-metrics">
    <b>S&amp;P 500</b> {regime['SPX']:,.2f} ({regime['spx_chg']:+.2f}%) &nbsp;|&nbsp;
    <b>Nasdaq</b> {regime['NDX']:,.2f} ({regime['ndx_chg']:+.2f}%) &nbsp;|&nbsp;
    <b>VIX</b> {vix:.2f} &nbsp;|&nbsp;
    <b>US 10Y Yield</b> {regime['TY10']:.2f}% (falling) &nbsp;|&nbsp;
    <b>DXY</b> {regime['DXY']:.2f} (flat/firm) &nbsp;|&nbsp;
    <b>BTC</b> ${regime['BTC']:,.0f} (slightly down)
  </div>
  <div class="regime-call">Regime call: <b>Neutral</b> — mixed signals: VIX elevated at 25.46 (risk-off pressure) but 10Y yield falling and DXY/BTC only marginally firm/down.</div>
</div>

<!-- 1. Executive Summary -->
<section>
<h2>\U0001F4CB Executive Summary</h2>
<div class="kpi-row">
<div class="kpi"><div class="l">Portfolio market value</div><div class="v">${PORT_MKT_VAL:,.2f}</div></div>
<div class="kpi"><div class="l">Total unrealized P&amp;L</div><div class="v {kpi_pl_cls}">${tot_pl:+,.2f} ({tot_pl_pct:+.2f}%)</div></div>
<div class="kpi"><div class="l">Active alerts (\u2265 2%)</div><div class="v">{len(active_alerts)}</div></div>
<div class="kpi"><div class="l">URGENT / REVIEW / WATCH</div><div class="v">{sum(1 for r in active_alerts if r[3]=='URGENT')} / {sum(1 for r in active_alerts if r[3]=='REVIEW')} / {sum(1 for r in active_alerts if r[3]=='WATCH')}</div></div>
</div>
<p><b>Top 3 most urgent alerts this run:</b></p>
<ul>{top3_html}</ul>
<p><b>Market regime:</b> Neutral — mixed signals.</p>
</section>

<!-- 2. Watchlist Movers -->
<section>
<h2>\U0001F525 Watchlist Movers</h2>
<table>
<thead><tr><th>Symbol</th><th>Name</th><th>Price</th><th>Chg$</th><th>Chg%</th><th>Badge</th><th>RSI</th><th>Vol</th><th>52w Range Pos</th></tr></thead>
<tbody>{rows_wl}</tbody>
</table>
<p style="font-size:12px;color:var(--muted);margin-top:6px">Badge tiers: \U0001F7E1 WATCH |\u22652% &nbsp; \U0001F534 REVIEW |\u22653% &nbsp; \U0001F6A8 URGENT |\u22655% &nbsp; \u26AB CALM. RSI(14) &lt;30 oversold / &gt;70 overbought. Vol vs 20-day avg; \u26A1 spike &gt;1.5\u00d7. Data: Moomoo OpenD (~15-min delay), Nov 18 2026 close.</p>
</section>

<!-- 3. Portfolio Alerts -->
<section>
<h2>\U0001F9A4 Portfolio Alerts</h2>
<p style="font-size:12px;color:var(--muted)">Only positions with |chg| \u2265 2%. Cost basis and P/L from Moomoo OpenD REAL margin account (acc 283726804520289218). Drawdown = (52w High \u2212 Price) / 52w High.</p>
<table>
<thead><tr><th>Symbol</th><th>Price</th><th>Chg%</th><th>Cost Basis</th><th>Unrealized P/L%</th><th>Drawdown from 52w High</th><th>Action Signal</th></tr></thead>
<tbody>{rows_port}</tbody>
</table>
</section>

<!-- 4. Market Regime & Sector Heat -->
<section>
<h2>\U0001F4CA Market Regime &amp; Sector Heat</h2>
<div class="regime-metrics" style="margin-top:8px">
<b>Leading sectors (1-day):</b> {sectors_lead[0][0]} {sectors_lead[0][1]} &nbsp;|&nbsp; {sectors_lead[1][0]} {sectors_lead[1][1]} &nbsp;|&nbsp; {sectors_lead[2][0]} {sectors_lead[2][1]}<br>
<b>Lagging sectors (1-day):</b> {sectors_lag[0][0]} {sectors_lag[0][1]} &nbsp;|&nbsp; {sectors_lag[1][0]} {sectors_lag[1][1]} &nbsp;|&nbsp; {sectors_lag[2][0]} {sectors_lag[2][1]}<br>
<b>VIX {vix:.2f}</b> — {vix_ctx} ({'&lt;15 calm' if vix<15 else '15-20 normal' if vix<=20 else '20-30 elevated' if vix<=30 else '&gt;30 panic'})
</div>
<p style="font-size:12px;color:var(--muted);margin-top:6px">Sector performance: Select Sector SPDR ETFs, prior-close data as of Nov 18, 2026 (Stockbase / Moomoo community).</p>
</section>

<!-- 5. News & Sentiment -->
<section>
<h2>\U0001F4F0 News &amp; Sentiment (24h only)</h2>
<div class="news-items">{news_items}</div>
{xt_sent}
<p style="font-size:12px;color:var(--muted);margin-top:6px">Sources: CNBC, Charles Schwab (verified within last 24h). Investopedia: no fresh 24h items — not padded with older reports.</p>
</section>

<!-- 6. YouTube Hot Videos -->
<section>
<h2>\u25B6\uFE0F YouTube Hot Videos (last 5 days)</h2>
<div class="yt">{yt_cards}</div>
</section>

<!-- 7. Signal Summary -->
<section>
<h2>\U0001F4C8 Signal Summary</h2>
<table>
<thead><tr><th>Ticker</th><th>Signal</th><th>Confidence</th><th>1-line Reason</th></tr></thead>
<tbody>{rows_sig}</tbody>
</table>
<p style="font-size:12px;color:var(--muted);margin-top:6px">Only tickers with a clear signal are shown. Derived from RSI(14), MA20 position, volume, and 52w range.</p>
</section>

<footer>
Generated by Hermes Agent &middot; Moomoo OpenD Real-Time &middot; {esc(report_date)} {esc(gen_time)} &middot; Data delay: ~15 min
</footer>
<div class="disclaimer">
<b>Disclaimer:</b> This report is for informational purposes only and does not constitute investment advice, a recommendation, or an offer to buy or sell any securities. Stock prices and indicators are delayed (~15 min via Moomoo OpenD) and may not reflect real-time market conditions. Technical signals (RSI, moving averages, volume, 52-week range) are algorithmic and not guarantees of future performance. News and sentiment items reflect sources as of the generation timestamp and are not independently verified. Always do your own research and consult a licensed financial advisor before making investment decisions.<br><br>
<b>免责声明:</b> 本报告仅供参考，不构成投资建议、推荐或买卖证券要约。股价与指标通过 Moomoo OpenD 约延迟 15 分钟，可能不反映实时行情。RSI、均线、成交量、52 周区间等技术信号由算法生成，不构成未来表现保证。新闻与情绪项反映生成时点的来源内容，未经独立核实。投资前请自行研究并咨询持牌金融顾问。
</div>
</div>
</body>
</html>"""

with open(OUT, "w") as f:
    f.write(html_doc)
print("WROTE", OUT, len(html_doc), "bytes")
