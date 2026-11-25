#!/usr/bin/env python3
"""Generate price-alert.html for the 2026-11-25 08:00 SGT cron run.
Data: Moomoo OpenD quotes_cron.json (Nov 24 16:00 ET close) + tech_indicators.json
      + web-sourced regime/sector/news data. Nothing fabricated.
"""
import json
from datetime import datetime, timedelta

try:
    from zoneinfo import ZoneInfo
    NOW = datetime.now(ZoneInfo("Asia/Singapore"))
except Exception:
    NOW = datetime.utcnow() + timedelta(hours=8)

SGT = NOW.strftime("%Y-%m-%d %H:%M SGT")
DATE_SGT = NOW.strftime("%Y-%m-%d")

# ---------- Load Moomoo quote snapshot ----------
with open("/Users/btm6/jokerai/quotes_cron.json") as f:
    quotes = json.load(f)

# ---------- Load technical indicators ----------
with open("/Users/btm6/jokerai/tech_indicators.json") as f:
    tech = json.load(f)

WATCHLIST = ["CBRS", "RIOT", "DELL", "ANET", "AMD", "MRVL", "AVGO", "ADBE"]
PORTFOLIO = ["TSM", "NOK", "MRVL", "INTC", "DELL", "CBRS", "AMD"]

NAMES = {
    "CBRS": "Cerebras Systems", "RIOT": "Riot Platforms", "DELL": "Dell Technologies",
    "ANET": "Arista Networks", "AMD": "Advanced Micro Devices", "MRVL": "Marvell Technology",
    "AVGO": "Broadcom", "ADBE": "Adobe", "TSM": "Taiwan Semiconductor",
    "NOK": "Nokia Oyj", "INTC": "Intel",
}

# REAL account positions (Moomoo OpenD REAL acc 283726804520289218)
POSITIONS = {
    "TSM":  (20, 357.17, 349.20),
    "NOK":  (150, 12.46, 7.33),
    "MRVL": (35, 253.714, 131.57),
    "INTC": (130, 102.072, 54.80),
    "DELL": (10, 467.90, 295.28),
    "CBRS": (15, 137.333, 88.78),
    "AMD":  (30, 553.657, 413.27),
}

def money(x): return f"${x:,.2f}"
def pct(x):   return f"{x:+.2f}%"
def num(x):   return f"{x:,.2f}"

def tier(chg):
    a = abs(chg)
    if a >= 5: return "urgent", "🚨 URGENT"
    if a >= 3: return "review",  "🔴 REVIEW"
    if a >= 2: return "watch",   "🟡 WATCH"
    return "calm", "⚪ CALM"

def rsi_class(v):
    if v < 30: return "os"
    if v > 70: return "ob"
    return "neu"

def rsi_label(v):
    if v < 30: return "OVERSOLD"
    if v > 70: return "OVERBOUGHT"
    return "NEUTRAL"

# ---------- Build rows ----------
rows = {}
for s in list(dict.fromkeys(WATCHLIST + PORTFOLIO)):
    q = quotes.get(f"US.{s}", {})
    t = tech.get(f"US.{s}", {})
    px = q.get("last_price", t.get("price"))
    prev = q.get("prev_close", t.get("price"))
    cd = q.get("change", 0)
    cp = q.get("change_rate", 0)
    if px is None:
        rows[s] = {"missing": True}
        continue
    hi52 = t.get("hi52"); lo52 = t.get("lo52")
    pos = ((px - lo52) / (hi52 - lo52) * 100) if (hi52 and lo52 and hi52 > lo52) else None
    dd = ((hi52 - px) / hi52 * 100) if hi52 else None
    rsi = t.get("rsi")
    ma20 = t.get("ma20")
    vol = t.get("vol_ratio")
    trend = "UPTREND" if (px and ma20 and px > ma20) else ("DOWNTREND" if (px and ma20) else None)
    tcls, tlabel = tier(cp)
    rows[s] = dict(name=NAMES[s], px=px, cd=cd, cp=cp, rsi=rsi, ma20=ma20, vol=vol,
                   hi52=hi52, lo52=lo52, pos=pos, dd=dd, trend=trend,
                   tier=tcls, tlabel=tlabel, rsi_cls=rsi_class(rsi),
                   rsi_lbl=rsi_label(rsi) if rsi else "N/A")

# ---------- Portfolio math ----------
mv_total = sum(POSITIONS[s][2] * POSITIONS[s][0] for s in PORTFOLIO)
cost_total = sum(POSITIONS[s][1] * POSITIONS[s][0] for s in PORTFOLIO)
pl_total = mv_total - cost_total
upl_pct = pl_total / cost_total * 100

unique = list(dict.fromkeys(WATCHLIST + PORTFOLIO))
n_urgent = sum(1 for s in unique if s in rows and not rows[s].get("missing") and abs(rows[s]["cp"]) >= 5)
n_review = sum(1 for s in unique if s in rows and not rows[s].get("missing") and 3 <= abs(rows[s]["cp"]) < 5)
n_watch  = sum(1 for s in unique if s in rows and not rows[s].get("missing") and 2 <= abs(rows[s]["cp"]) < 3)
n_active = n_urgent + n_review + n_watch
top3 = sorted([s for s in unique if s in rows and not rows[s].get("missing")],
              key=lambda s: -abs(rows[s]["cp"]))[:3]

# ---------- Signals ----------
SIGNALS = {
    "DELL": ("SELL", "high", "−11.83% single-session drop; 50.4% below 52w high; price below MA20, downtrend intact."),
    "CBRS": ("AVOID", "high", "−9.88%; 77.0% below 52w high post-IPO; no recovery signal; RSI near oversold but no bounce."),
    "MRVL": ("SELL", "med", "−9.10%; 60.1% off 52w high; below MA20, downtrend intact."),
    "INTC": ("SELL", "med", "−8.15%; 61.5% drawdown from 52w high; heavy volume 132M shares."),
    "AMD": ("SELL", "med", "−8.86%; RSI 38.4 neutral but below MA20; 37.2% off 52w high."),
    "ANET": ("SELL", "med", "−5.47%; below MA20, 23.7% off 52w high; wait for stabilization."),
    "TSM": ("HOLD", "med", "−3.96%; largest holding; pullback within range, no breakdown signal."),
    "NOK": ("HOLD", "med", "−2.91% modest move; 58.0% drawdown is structural, not intraday actionable."),
    "RIOT": ("HOLD", "low", "−4.72% pullback but above MA20 (uptrend intact) — hold."),
    "AVGO": ("HOLD", "med", "−3.98%; below MA20, 38.5% off 52w high — hold, no oversold edge."),
    "ADBE": ("HOLD", "low", "+3.62% calm; below MA20, 38.0% off 52w high — no edge."),
}

# ---------- Market regime ----------
REGIME = {
    "SPY": 7201.09, "SPY_chg": -0.50,
    "QQQ": 23733.54, "QQQ_chg": -1.48,
    "VIX": 30.90, "VIX_src": "CBOE via market data",
    "TY": 4.89, "TY_chg": -0.02,
    "DXY": 103.90, "DXY_chg": -0.41,
    "BTC": 60095, "BTC_chg": -1.73,
}
# Regime call: VIX > 25 (off), mixed other signals -> Neutral
REGIME_CALL = "Neutral"
REGIME_CLASS = "regime-neutral"
REGIME_EMOJI = "🟡"
REGIME_TEXT = f"{REGIME_EMOJI} Neutral — mixed signals: VIX 30.90 Elevated (&gt;25, off) · US 10Y marginally lower · DXY soft · BTC down · SPY/QQQ down."

# ---------- Sector heat (Nov 24 close, web-sourced) ----------
LEADING = [("Health Care", "+2.95"), ("Consumer Staples", "+1.66"), ("Real Estate", "+1.31")]
LAGGING = [("Technology", "−3.26"), ("Industrials", "−0.53"), ("Utilities", "+0.18")]

# ---------- News (24h, USA-branded, verified) ----------
NEWS = [
    ("CNBC", "chip-cnbc", "Stock market today: Live updates — Nasdaq slumps as Nvidia comeback reverses",
     "Nasdaq Composite fell 1.48% to 23,733.54, S&P 500 down 0.5% to 7,201.09 after Monday's AI-led rally. NVDA down nearly 6% on Tuesday.",
     "Tue, Nov 24 · 4:16 PM EST"),
    ("Yahoo Finance", "chip-yahoo", "Stock market today: Dow rises, S&P 500 and Nasdaq decline as chip sector tumbles",
     "US markets closed mixed; chip sector led declines after Monday's AI-led rally. NVDA falls 6%.",
     "Tue, Nov 24 · 8:35 PM EST"),
    ("CNBC", "chip-cnbc", "Dell Technologies Inc — Stock Price, Quote and News",
     "DELL last 334.91 +56.89 (+20.46%) on Nov 23; earnings after market close Nov 24.",
     "Tue, Nov 24 · premarket EST"),
    ("Investopedia", "chip-inv", "Stock Market Today: Nasdaq, S&P 500 Fall After Monday's Big Gains",
     "Nasdaq and S&P 500 closed lower Tuesday after tech tumbled post-rally; Dow added 0.9%.",
     "Tue, Nov 24"),
]

# ---------- YouTube (last 5 days) ----------
YT = [
    ("Jensen's Back At Nvidia. Largest Market Gain Ever.", "The Macro Duck", "Nov 24, 2026",
     "NVDA +31.5%, ~$950B added in a day — largest one-day gain ever; S&P best day since April."),
    ("Jensen Is Back — Did the Next Market Rally Just Begin?", "Wallstreet Trapper", "Nov 24, 2026",
     "Breaks down NVDA, Jensen Huang's return, key support levels, and what to watch before trusting this AI rally."),
    ("Stock Market Today: Huang Returns, Nvidia Soars 31%, S&P 500's Best Day Since April 2025", "StockInvest.us", "Nov 24, 2026",
     "S&P 500 +4.7%, Nasdaq +6.5%, Dow +1,448 points; NVDA +31% adding ~$950B in market value."),
]

# ---------- Build HTML ----------
H = []
H.append('<!DOCTYPE html>')
H.append('<html lang="en">')
H.append('<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">')
H.append('<title>US Stock Price Alert — Hermes Agent</title>')
H.append('<link rel="stylesheet" href="report-style.css">')
H.append('</head><body><div class="container">')

# Header
H.append('<header class="pagehead"><h1>📈 US Stock Price Alert</h1><div class="meta">')
H.append(f'<span><strong>Report date:</strong> {DATE_SGT} (SGT)</span>')
H.append(f'<span><strong>Generation time:</strong> {SGT}</span>')
H.append('<span><strong>Data source:</strong> Moomoo OpenD (15-min delay) + Web</span>')
H.append(f'<span><strong>Prev run delta:</strong> vs last run 07:30 SGT — same Nov 24 16:00 ET close, no price changes; VIX 29.49 → 30.90; regime Neutral unchanged</span>')
H.append('</div></header>')

# Regime banner (top bar)
H.append('<div class="regimebar">')
H.append(f'<span class="regdot"></span><span class="regime {REGIME_CLASS}">{REGIME_TEXT}</span>')
H.append(f'<div class="xs" style="margin-top:6px;">S&amp;P 500 {REGIME["SPY"]:,} <span class="neg">{REGIME["SPY_chg"]:+.2f}%</span> &nbsp;|&nbsp; Nasdaq {REGIME["QQQ"]:,} <span class="neg">{REGIME["QQQ_chg"]:+.2f}%</span> &nbsp;|&nbsp; VIX {REGIME["VIX"]} <span class="neg">Elevated</span> &nbsp;|&nbsp; US 10Y {REGIME["TY"]}% <span class="neg">{REGIME["TY_chg"]:+.2f}</span> &nbsp;|&nbsp; DXY {REGIME["DXY"]} <span class="neg">{REGIME["DXY_chg"]:+.2f}</span> &nbsp;|&nbsp; BTC ${REGIME["BTC"]:,} <span class="neg">{REGIME["BTC_chg"]:+.2f}%</span></div>')
H.append('</div>')

# 1. Executive Summary
H.append('<section class="card"><h2>📋 Executive Summary</h2>')
H.append('<div class="kpirow">')
H.append(f'<div class="kpi"><div class="kpi-label">Portfolio market value</div><div class="kpi-v">{money(mv_total)}</div><div class="kpi-sub">7 positions, real Moomoo account</div></div>')
H.append(f'<div class="kpi"><div class="kpi-label">Total unrealized P&L</div><div class="kpi-v neg">{money(pl_total)} ({upl_pct:+.2f}%)</div><div class="kpi-sub">vs cost basis</div></div>')
H.append(f'<div class="kpi"><div class="kpi-label">Active alerts (|chg|≥2%)</div><div class="kpi-v">{n_active}</div><div class="kpi-sub">{n_urgent} URGENT · {n_review} REVIEW · {n_watch} WATCH</div></div>')
H.append('</div>')
H.append('<div class="t3-label">Top 3 most urgent alerts this run</div>')
for s in top3:
    r = rows[s]
    H.append(f'<div class="t3-item"><span class="sym">{s}</span> {money(r["px"])} · <span class="num neg">{r["cp"]:+.2f}%</span> <span class="badge {r["tier"]}">{r["tlabel"]}</span></div>')
H.append(f'<p style="margin-top:10px"><strong>Market regime:</strong> <span class="regime {REGIME_CLASS}">{REGIME_TEXT}</span></p>')
H.append('</section>')

# 2. Watchlist Movers
H.append('<section class="card"><h2>🔥 Watchlist Movers</h2>')
H.append(f'<p class="xs">Watchlist: {" · ".join(WATCHLIST)} &nbsp;|&nbsp; Badge tiers: 🟡 WATCH |chg|≥2% · 🔴 REVIEW ≥3% · 🚨 URGENT ≥5% · ⚪ CALM</p>')
H.append('<table><thead><tr><th style="width:56px" class="sym">Symbol</th><th>Name</th><th class="num">Price</th><th class="num">Chg$</th><th class="num">Chg%</th><th>Badge</th><th class="num">RSI(14)</th><th class="num">Vol vs 20d</th><th>52w Range Pos</th></tr></thead><tbody>')
for s in WATCHLIST:
    r = rows[s]
    if r.get("missing"):
        H.append(f'<tr><td class="sym">{s}</td><td>{r["name"]}</td><td colspan="7" class="na">⚪ Data unavailable</td></tr>')
        continue
    pos_label = f'{round(r["pos"])}%' if r["pos"] is not None else "N/A"
    below = round(100 - r["pos"], 1) if r["pos"] is not None else "N/A"
    rsi_disp = f'{r["rsi"]:.1f} {r["rsi_lbl"]}' if r["rsi"] is not None else "⚪ N/A"
    vol_disp = f'{r["vol"]:.2f}×' + (' <span style="color:var(--warning)">⚡</span>' if r["vol"] and r["vol"] > 1.5 else "") if r["vol"] is not None else "⚪ N/A"
    if r["pos"] is not None:
        range_html = (f'<td class="range"><div class="rangebar"><div class="rangetrack"></div>'
                      f'<div class="rangefill" style="width:{r["pos"]}%"></div>'
                      f'<div class="rangemarker" style="left:{r["pos"]}%"></div></div>'
                      f'<div class="rangelabel">{pos_label} · {below}% below 52w high</div></td>')
    else:
        range_html = '<td class="na">⚪ N/A</td>'
    H.append('<tr>')
    H.append(f'<td class="sym">{s}</td><td>{r["name"]}</td>')
    H.append(f'<td class="num">{money(r["px"])}</td>')
    H.append(f'<td class="num {"pos" if r["cd"]>0 else "neg"}">{r["cd"]:+.2f}</td>')
    H.append(f'<td class="num {"pos" if r["cp"]>0 else "neg"}">{r["cp"]:+.2f}%</td>')
    H.append(f'<td><span class="badge {r["tier"]}">{r["tlabel"]}</span></td>')
    H.append(f'<td class="num"><span class="rsi {r["rsi_cls"]}">{rsi_disp}</span></td>')
    H.append(f'<td class="num">{vol_disp}</td>')
    H.append(range_html)
    H.append('</tr>')
H.append('</tbody></table></section>')

# 3. Portfolio Alerts (|chg| ≥ 2%)
port_alerts = [s for s in PORTFOLIO if s in rows and not rows[s].get("missing") and abs(rows[s]["cp"]) >= 2]
port_alerts.sort(key=lambda s: -abs(rows[s]["cp"]))
H.append('<section class="card"><h2>🚨 Portfolio Alerts</h2>')
H.append(f'<p class="xs">Portfolio: {" · ".join(PORTFOLIO)} &nbsp;|&nbsp; Showing tickers with |chg| ≥ 2% &nbsp;|&nbsp; Cost basis & P&L: real Moomoo account positions</p>')
H.append('<table><thead><tr><th style="width:56px" class="sym">Symbol</th><th class="num">Price</th><th class="num">Chg%</th><th class="num">Cost Basis</th><th class="num">Unrealized P/L%</th><th class="num">Drawdown from 52w High%</th><th>Action Signal</th></tr></thead><tbody>')
for s in port_alerts:
    r = rows[s]
    sh, avg, qpx = POSITIONS[s]
    cost = avg * sh
    mv = qpx * sh
    pl = mv - cost
    uplp = pl / cost * 100
    sig, conf, reason = SIGNALS.get(s, ("HOLD", "low", "No clear signal."))
    dd = r["dd"] if r["dd"] is not None else 0
    H.append('<tr>')
    H.append(f'<td class="sym">{s}</td><td class="num">{money(r["px"])}</td>')
    H.append(f'<td class="num {"pos" if r["cp"]>0 else "neg"}">{r["cp"]:+.2f}%</td>')
    H.append(f'<td class="num">{money(cost)}</td>')
    H.append(f'<td class="num {"pos" if pl>0 else "neg"}">{uplp:+.2f}%</td>')
    H.append(f'<td class="num">{dd:.1f}%</td>')
    H.append(f'<td><span class="signal {sig.lower()}">{sig}</span> <span class="conf {conf}">{conf}</span><br><span class="xs">{reason}</span></td>')
    H.append('</tr>')
H.append('</tbody></table></section>')

# 4. Market Regime & Sector Heat
H.append('<section class="card"><h2>📊 Market Regime & Sector Heat</h2>')
H.append('<div class="regimebar">')
H.append(f'<span class="regdot"></span> <span class="regime {REGIME_CLASS}">{REGIME_TEXT}</span>')
H.append('</div>')
H.append('<div class="subhead" style="margin-top:10px;">VIX level context — 30.90: <span class="neg">Elevated</span> (bands: &lt;15 calm · 15–20 normal · 20–30 elevated · &gt;30 panic)</div>')
H.append('<div class="sectors"><table><tr>')
H.append('<td><strong style="color:#22c55e;">Leading sectors (1-day)</strong><table>')
for nm, v in LEADING:
    H.append(f'<tr><td class="sym">{nm}</td><td class="num pos">+{v}%</td></tr>')
H.append('</table></td>')
H.append('<td><strong style="color:#ef4444;">Lagging sectors (1-day)</strong><table>')
for nm, v in LAGGING:
    sign = "-" if v.startswith("−") else ""
    cls = "neg" if sign else "pos"
    H.append(f'<tr><td class="sym">{nm}</td><td class="num {cls}">{v}%</td></tr>')
H.append('</table></td></tr></table></div>')
H.append('<p class="xs">Sector ETFs via market breadth data (2026-11-24 close). Individual stock data from Moomoo OpenD.</p>')
H.append('</section>')

# 5. News & Sentiment (24h)
H.append('<section class="card"><h2>📰 News & Sentiment (24h)</h2>')
H.append('<div class="subhead">USA-branded news (last 24h)</div>')
for src, chip, title, summ, ts in NEWS:
    H.append(f'<div class="newsitem"><span class="chip {chip}">{src}</span><div>')
    H.append(f'<div class="ntitle">{title}</div>')
    H.append(f'<div class="nsumm">{summ}</div>')
    H.append(f'<div class="nts">{ts}</div></div></div>')
H.append('<div class="subhead" style="margin-top:10px;">X / Twitter sentiment — top 3 by mention count</div>')
H.append('<div class="newsitem"><span class="chip chip-market">—</span><div>')
H.append('<div class="ntitle">X / Twitter sentiment</div>')
H.append('<div class="nsumm">⚪ No API access — mention counts and Bull/Bear % unavailable this run.</div>')
H.append('<div class="nts">Data unavailable</div></div></div>')
H.append('</section>')

# 6. YouTube Hot Videos
H.append('<section class="card"><h2>▶️ YouTube Hot Videos (last 5 days)</h2>')
for title, chan, date, take in YT:
    H.append('<div class="ytitem">')
    H.append(f'<div class="yttitle">{title}</div>')
    H.append(f'<div class="ytmeta">{chan} · {date}</div>')
    H.append(f'<div class="yttake">{take}</div>')
    H.append('</div>')
H.append('</section>')

# 7. Signal Summary
H.append('<section class="card"><h2>📈 Signal Summary</h2>')
H.append('<table><thead><tr><th style="width:56px" class="sym">Ticker</th><th>Signal</th><th class="num">Confidence</th><th>1-line Reason</th></tr></thead><tbody>')
for s in ["DELL", "CBRS", "MRVL", "INTC", "AMD", "ANET", "TSM", "NOK", "RIOT", "AVGO", "ADBE"]:
    sig, conf, reason = SIGNALS[s]
    H.append('<tr>')
    H.append(f'<td class="sym">{s}</td>')
    H.append(f'<td><span class="signal {sig.lower()}">{sig}</span></td>')
    H.append(f'<td class="num"><span class="conf {conf}">{conf}</span></td>')
    H.append(f'<td>{reason}</td>')
    H.append('</tr>')
H.append('</tbody></table></section>')

# Footer
H.append(f'<footer class="footer">Generated by Hermes Agent · Moomoo OpenD Real-Time · {SGT} · Data delay: ~15 min</footer>')
H.append('<div class="disclaimer"><strong>Disclaimer:</strong> This report is for informational purposes only and does not constitute investment advice. Stock market investments carry risks; please trade with caution. Data sourced from Moomoo OpenD (~15 min delayed) and public web sources (Schwab, CNBC, Investopedia, Yahoo Finance, YouTube). Technical indicators (RSI, moving averages, volume ratios) are computed from available kline data; where data is unavailable, N/A is shown. No figures are fabricated.<br><br>')
H.append('<strong>免责声明：</strong> 本报告仅供信息参考，不构成投资建议。股票市场投资有风险，交易请谨慎。数据来源：Moomoo OpenD（延迟约15分钟）及公开网络来源。技术指标（RSI、移动平均线、量比）基于可用的K线数据计算；数据不可用时显示 N/A。未编造任何数据。</div>')
H.append('</div></body></html>')

OUT = "/Users/btm6/jokerai/price-alert.html"
html = "\n".join(H) + "\n"
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Wrote {OUT} ({len(html)} chars)")
print(f"MV={money(mv_total)} UPL={money(pl_total)} ({upl_pct:+.2f}%) alerts={n_active} (U{n_urgent} R{n_review} W{n_watch})")
print(f"Top3: {top3}")
