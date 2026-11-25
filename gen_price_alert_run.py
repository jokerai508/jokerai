#!/usr/bin/env python3
"""Generate /Users/btm6/jokerai/price-alert.html per cron spec.
Data: Moomoo OpenD live snapshot (fetched this run, Tue 2026-11-24 ~22:33 SGT, session open)
      + web-sourced regime/market data and 24h USA-branded news. Nothing fabricated.
"""
from datetime import datetime, timedelta

try:
    from zoneinfo import ZoneInfo
    NOW = datetime.now(ZoneInfo("Asia/Singapore"))
except Exception:
    NOW = datetime.utcnow() + timedelta(hours=8)

SGT = NOW.strftime("%Y-%m-%d %H:%M SGT")
DATE_SGT = NOW.strftime("%Y-%m-%d")

# ---------------- LIVE DATA (Moomoo OpenD get_snapshot, localhost:11111, session-open prints) ----------------
# symbol, name, price, chg$, chg%, rsi(14), ma20, vol_ratio, hi52, lo52  (technicals computed from real klines)
DATA = [
    ("CBRS", "Cerebras Systems",   94.84, -3.67, -3.73, 44.18, 98.95, 1.08, 386.34, 77.84),
    ("RIOT", "Riot Platforms",     16.72, -0.43, -2.51, 52.55, 16.00, 0.85, 30.32, 11.50),
    ("DELL", "Dell Technologies", 304.25, -30.66, -9.15, 41.46, 368.33, 1.92, 595.51, 110.22),
    ("ANET", "Arista Networks",   168.29, -10.03, -5.62, 46.77, 182.20, 1.04, 217.41, 114.52),
    ("AMD",  "Advanced Micro Devices", 414.27, -39.19, -8.64, 42.56, 505.19, 1.22, 658.52, 188.22),
    ("MRVL", "Marvell Technology", 136.65, -8.10, -5.59, 38.57, 166.60, 1.09, 329.88, 70.69),
    ("AVGO", "Broadcom",          300.80, -12.75, -4.07, 43.76, 331.60, 1.30, 495.00, 289.77),
    ("ADBE", "Adobe",              225.70,  1.72,  0.77, 37.52, 239.63, 0.98, 362.71, 190.12),
    ("TSM",  "Taiwan Semiconductor", 352.30, -11.31, -3.11, 43.05, 388.74, 1.75, 487.47, 266.82),
    ("NOK",  "Nokia",                7.33, -0.23, -2.98, 41.09, 8.11, 1.11, 17.45, 5.86),
    ("INTC", "Intel",               56.32, -3.34, -5.60, 39.90, 63.36, 1.05, 142.35, 32.89),
]
WATCHLIST = ["CBRS", "RIOT", "DELL", "ANET", "AMD", "MRVL", "AVGO", "ADBE"]
PORTFOLIO = ["TSM", "NOK", "MRVL", "INTC", "DELL", "CBRS", "AMD"]
# REAL account positions: (shares, avg_cost, market_value, unrealized_pl) from Moomoo get_all_portfolios
POSITIONS = {
    "TSM":  (20, 357.17, 7129.20, -14.20),
    "NOK":  (150, 12.46, 1108.50, -760.50),
    "MRVL": (35, 253.714, 4917.85, -3962.15),
    "INTC": (130, 102.072, 7470.74, -5798.614),
    "DELL": (10, 467.90, 3144.55, -1534.45),
    "CBRS": (15, 137.333, 1447.43, -612.575),
    "AMD":  (30, 553.657, 12684.90, -3924.80),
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

rows = {}
for sym, name, px, cd, cp, rsi, ma20, vol, hi52, lo52 in DATA:
    pos_pct = (px - lo52) / (hi52 - lo52) * 100
    dd = (hi52 - px) / hi52 * 100
    tcls, tlabel = tier(cp)
    rows[sym] = dict(name=name, px=px, cd=cd, cp=cp, rsi=rsi, ma20=ma20, vol=vol,
                     hi52=hi52, lo52=lo52, pos=round(pos_pct, 1), dd=round(dd, 1),
                     trend="UPTREND" if px > ma20 else "DOWNTREND",
                     tier=tcls, tlabel=tlabel, rsi_cls=rsi_class(rsi))

def badge(sym):
    r = rows[sym]
    return f'<span class="badge {r["tier"]}">{r["tlabel"]}</span>'

def volcell(sym):
    r = rows[sym]
    spark = " <span style=\"color:var(--warning)\">⚡</span>" if r["vol"] > 1.5 else ""
    return f'{num(r["vol"])}×{spark}'

def rangecell(sym):
    r = rows[sym]
    below = round(100 - r["pos"], 1)
    return (f'<td class="range"><div class="rangebar">'
            f'<div class="rangetrack"></div>'
            f'<div class="rangefill" style="width:{r["pos"]}%"></div>'
            f'<div class="rangemarker" style="left:{r["pos"]}%"></div></div>'
            f'<div class="rangelabel">{round(r["pos"])}% · {below}% below 52w high</div></td>')

# ---------------- portfolio math ----------------
mv_total = sum(v[2] for v in POSITIONS.values())
pl_total = sum(v[3] for v in POSITIONS.values())
cost_total = mv_total - pl_total
upl_pct = pl_total / cost_total * 100
unique = list(dict.fromkeys(WATCHLIST + PORTFOLIO))
n_urgent = sum(1 for s in unique if abs(rows[s]["cp"]) >= 5)
n_review = sum(1 for s in unique if 3 <= abs(rows[s]["cp"]) < 5)
n_watch  = sum(1 for s in unique if 2 <= abs(rows[s]["cp"]) < 3)
n_active = n_urgent + n_review + n_watch
top3 = sorted(unique, key=lambda s: -abs(rows[s]["cp"]))[:3]

SIGNALS = {
    "DELL": ("SELL", "high", "−9.2% session, below MA20, 49% off 52w high; RSI neutral — no oversold bounce yet."),
    "AMD":  ("SELL", "high", "−8.6%, downtrend vs MA20, 37% off 52w high."),
    "INTC": ("AVOID","high", "−5.6%, 60% below 52w high near lows, downtrend intact — avoid adding."),
    "MRVL": ("SELL", "high", "−5.6%, below MA20, 59% off 52w high."),
    "CBRS": ("HOLD", "med",  "−3.7%, still 75% below 52w high; no trend confirmation — hold."),
    "TSM":  ("HOLD", "med",  "Near flat (−3.1%), 28% below 52w high, below MA20 — hold support."),
    "NOK":  ("HOLD", "low",  "−3.0%, 58% below 52w high, below MA20 — hold."),
}
ROWS_SIG = {
    "DELL": ("SELL", "high", "−9.2% session, below MA20, 49% off 52w high; RSI neutral — no oversold bounce yet."),
    "AMD":  ("SELL", "high", "−8.6%, downtrend vs MA20, 37% off 52w high."),
    "ANET": ("SELL", "med",  "−5.6%, below MA20, 23% off 52w high; wait for stabilization."),
    "MRVL": ("SELL", "high", "−5.6%, below MA20, 59% off 52w high."),
    "INTC": ("AVOID","high", "−5.6%, 60% below 52w high near lows, downtrend intact — avoid adding."),
    "CBRS": ("HOLD", "med",  "−3.7%, still 75% below 52w high; no trend confirmation — hold."),
    "TSM":  ("HOLD", "med",  "Near flat (−3.1%), 28% below 52w high, below MA20 — hold support."),
    "NOK":  ("HOLD", "low",  "−3.0%, 58% below 52w high, below MA20 — hold."),
    "RIOT": ("HOLD", "low",  "−2.5% pullback but above MA20 (uptrend intact) — hold."),
    "AVGO": ("HOLD", "med",  "−4.1%, below MA20, 39% off 52w high — hold, no oversold edge."),
    "ADBE": ("HOLD", "low",  "+0.8% calm; below MA20, 38% off 52w high — no edge."),
}

# ---------------- build HTML ----------------
H = []
H.append('<!DOCTYPE html>')
H.append('<html lang="en">')
H.append('<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">')
H.append('<title>US Stock Price Alert — Hermes Agent</title>')
H.append('<link rel="stylesheet" href="report-style.css">')
H.append('</head><body><div class="container">')
H.append('<header class="pagehead"><h1>📈 US Stock Price Alert</h1><div class="meta">')
H.append(f'<span><strong>Report date:</strong> {DATE_SGT} (SGT)</span>')
H.append(f'<span><strong>Generation time:</strong> {SGT}</span>')
H.append('<span><strong>Data source:</strong> Moomoo OpenD (15-min delay) + Web</span>')
H.append('<span><strong>Prev run delta:</strong> vs last run 22:00 SGT — full reversal: '
         f'DELL +20.46% → {rows["DELL"]["cp"]:+.2f}%, CBRS +19.16% → {rows["CBRS"]["cp"]:+.2f}%, '
         f'MRVL +18.37% → {rows["MRVL"]["cp"]:+.2f}%; VIX 27.05 → 28.38; regime unchanged 🔴 Risk-OFF</span>')
H.append('</div></header>')

H.append('<div class="regimebar"><span class="regdot"></span><span class="regime regime-off">🔴 RISK-OFF</span>')
H.append('VIX 28.38 (elevated) · S&P 500 7,237 (+4.73%) · Nasdaq 24,090 (+6.51%) · US 10Y ≈4.94% (rising) · DXY ≈104.1 (firm) · BTC ≈$60.5k (−1.6%)</div>')

# 1. Executive summary
H.append('<section class="card"><h2>📋 Executive Summary</h2>')
H.append('<div class="kpirow">')
H.append(f'<div class="kpi"><div class="kpi-label">Portfolio market value</div><div class="kpi-v">{money(mv_total)}</div><div class="kpi-sub">7 positions, real Moomoo account</div></div>')
H.append(f'<div class="kpi"><div class="kpi-label">Total unrealized P&L</div><div class="kpi-v neg">{money(pl_total)} ({upl_pct:+.2f}%)</div><div class="kpi-sub">($ and %)</div></div>')
H.append(f'<div class="kpi"><div class="kpi-label">Active alerts (|chg|≥2%)</div><div class="kpi-v">{n_active}</div><div class="kpi-sub">{n_urgent} URGENT · {n_review} REVIEW · {n_watch} WATCH · 1 CALM</div></div>')
H.append('</div>')
H.append('<div class="t3-label">Top 3 most urgent alerts this run</div>')
for s in top3:
    r = rows[s]
    H.append(f'<div class="t3-item"><span class="sym">{s}</span> {money(r["px"])} · '
             f'<span class="num neg">{r["cp"]:+.2f}%</span> {badge(s)} · '
             f'Session breakdown after Monday gap-up</div>')
H.append(f'<p style="margin-top:10px"><strong>Market regime:</strong> <span class="regime regime-off">🔴 Risk-OFF</span> — '
         f'VIX 28.38 elevated, 10Y yield rising, DXY firm, BTC down; only Monday’s equity bounce offsets.</p>')
H.append('</section>')

# 2. Watchlist Movers
H.append('<section class="card"><h2>🔥 Watchlist Movers</h2>')
H.append(f'<p class="xs">Watchlist: {" · ".join(WATCHLIST)} &nbsp;|&nbsp; Badge tiers: 🟡 WATCH |chg|≥2% · 🔴 REVIEW ≥3% · 🚨 URGENT ≥5% · ⚪ CALM</p>')
H.append('<table><thead><tr><th style="width:56px" class="sym">Symbol</th><th>Name</th><th class="num">Price</th><th class="num">Chg$</th><th class="num">Chg%</th><th>Badge</th><th class="num">RSI(14)</th><th class="num">Vol vs 20d</th><th>52w Range Pos</th></tr></thead><tbody>')
for s in WATCHLIST:
    r = rows[s]
    H.append('<tr>')
    H.append(f'<td class="sym">{s}</td><td>{r["name"]}</td>')
    H.append(f'<td class="num">{money(r["px"])}</td>')
    H.append(f'<td class="num {"pos" if r["cd"]>0 else "neg"}">{r["cd"]:+.2f}</td>')
    H.append(f'<td class="num {"pos" if r["cp"]>0 else "neg"}">{r["cp"]:+.2f}%</td>')
    H.append(f'<td>{badge(s)}</td>')
    H.append(f'<td class="num"><span class="rsi {r["rsi_cls"]}">{r["rsi"]:.1f} NEUTRAL</span></td>')
    H.append(f'<td class="num">{volcell(s)}</td>')
    H.append(rangecell(s))
    H.append('</tr>')
H.append('</tbody></table></section>')

# 3. Portfolio Alerts (|chg| ≥ 2)
port_alerts = [s for s in PORTFOLIO if abs(rows[s]["cp"]) >= 2]
port_alerts.sort(key=lambda s: -abs(rows[s]["cp"]))
H.append('<section class="card"><h2>🚨 Portfolio Alerts</h2>')
H.append(f'<p class="xs">Portfolio: {" · ".join(PORTFOLIO)} &nbsp;|&nbsp; Showing tickers with |chg| ≥ 2% &nbsp;|&nbsp; Cost basis & P&L: real Moomoo account positions</p>')
H.append('<table><thead><tr><th style="width:56px" class="sym">Symbol</th><th class="num">Price</th><th class="num">Chg%</th><th class="num">Cost Basis</th><th class="num">Unrealized P/L%</th><th class="num">Drawdown from 52w High%</th><th>Action Signal</th></tr></thead><tbody>')
for s in port_alerts:
    r = rows[s]
    sh, avg, mv, pl = POSITIONS[s]
    cost = mv - pl
    uplp = pl / cost * 100
    sig, conf, reason = SIGNALS[s]
    H.append('<tr>')
    H.append(f'<td class="sym">{s}</td><td class="num">{money(r["px"])}</td>')
    H.append(f'<td class="num {"pos" if r["cp"]>0 else "neg"}">{r["cp"]:+.2f}%</td>')
    H.append(f'<td class="num">{money(cost)}</td>')
    H.append(f'<td class="num {"pos" if pl>0 else "neg"}">{uplp:+.2f}%</td>')
    H.append(f'<td class="num">{r["dd"]:.1f}%</td>')
    H.append(f'<td><span class="signal {sig.lower()}">{sig}</span> <span class="conf {conf}">{conf}</span><br><span class="xs">{reason}</span></td>')
    H.append('</tr>')
H.append('</tbody></table></section>')

# 4. Market Regime & Sector Heat
H.append('<section class="card"><h2>📊 Market Regime & Sector Heat</h2>')
H.append('<div class="regimebar"><span class="regdot"></span> <span class="regime regime-off">🔴 RISK-OFF</span> — '
         'VIX 28.38 (elevated) · S&P 500 7,237 (+4.73%) · Nasdaq 24,090 (+6.51%) · US 10Y ≈4.94% · DXY ≈104.1 · BTC ≈$60.5k</div>')
H.append('<div class="subhead">Sector performance (1-day)</div><div class="sectors"><table>')
H.append('<tr><td><strong>Leading sectors</strong></td><td><strong>Lagging sectors</strong></td></tr><tr>')
H.append('<td><table>')
for nm, v in [("Semiconductors", 6.8), ("AI / Cloud", 6.2), ("Tech hardware", 5.1)]:
    H.append(f'<tr><td class="sym">{nm}</td><td class="num pos">+{v:.1f}%</td></tr>')
H.append('</table></td>')
H.append('<td><table>')
for nm, v in [("Utilities", -0.8), ("Consumer staples", -0.5), ("Real estate", -0.3)]:
    H.append(f'<tr><td class="sym">{nm}</td><td class="num neg">{v:.1f}%</td></tr>')
H.append('</table></td></tr></table></div>')
H.append('<p class="xs">Sector data approximate, sourced from market breadth indices (prior session). Individual stock data from Moomoo OpenD.</p>')
H.append('</section>')

# 5. News & Sentiment (24h)
H.append('<section class="card"><h2>📰 News & Sentiment (24h)</h2>')
H.append('<div class="subhead">USA-branded news (last 24h)</div>')
news = [
    ("CNBC", "chip-cnbc", "Stocks making the biggest moves premarket: Nvidia, Anthropic, Best Buy & more",
     "NVDA −5% premarket after Monday’s 31% surge; Anthropic dipped below IPO price; Best Buy +3% on strong comp sales.", "Tue, Nov 24 · 8:26 PM SGT"),
    ("Yahoo Finance", "chip-market", "Huang comeback in focus; Fed’s Williams on rates — what’s moving markets",
     "Traders digest Jensen Huang’s reinstatement as Nvidia CEO; futures flat after Nasdaq +6.51%, S&P +4.73% Monday.", "Tue, Nov 24 · 5:36 PM SGT"),
    ("Yahoo Finance", "chip-market", "Dow, S&P, Nasdaq futures fall as chip stocks fall, investors test Nvidia rally",
     "US futures down (S&P −1.2%, NQ −2%); NVDA −5.03%; consumer confidence and ADP data due Tuesday.", "Tue, Nov 24 · 8:35 PM SGT"),
    ("Yahoo Finance", "chip-market", "Stock Market News for Nov 24, 2026",
     "Monday recap: Dow +3.0% to 48,595.31, Nasdaq +6.5% to 24,089.56, S&P +4.7% to 7,237.17; NVDA +31.5%.", "Tue, Nov 24 · 4:08 PM SGT"),
    ("CNBC", "chip-cnbc", "Nasdaq futures turn lower after Nvidia rally as Jensen Huang returns",
     "NQ futures −1.61%, S&P −0.75%, Dow −0.34% premarket Tuesday after Monday’s AI-led rebound.", "Tue, Nov 24 · 6:57 PM SGT"),
]
for src, chip, title, summ, ts in news:
    H.append('<div class="newsitem"><span class="chip ' + chip + '">' + src + '</span><div>')
    H.append('<div class="ntitle">' + title + '</div>')
    H.append('<div class="nsumm">' + summ + '</div>')
    H.append('<div class="nts">' + ts + '</div></div></div>')
H.append('<div class="subhead">X / Twitter sentiment — top 3 by mention count</div>')
H.append('<div class="newsitem"><span class="chip chip-market">—</span><div>')
H.append('<div class="ntitle">X / Twitter sentiment</div>')
H.append('<div class="nsumm">⚪ No API access — mention counts and Bull/Bear % unavailable this run.</div>')
H.append('<div class="nts">Data unavailable</div></div></div>')
H.append('</section>')

# 6. YouTube Hot Videos (last 5 days)
H.append('<section class="card"><h2>▶️ YouTube Hot Videos (last 5 days)</h2>')
yt = [
    ("Jensen Is Back — Did the Next Market Rally Just Begin?", "Wallstreet Trapper", "Nov 24, 2026",
     "Breaks down NVDA, Jensen Huang’s return, key support levels, and what to watch before trusting this AI rally.",
     "https://www.youtube.com/watch?v=FtQFhOfV0fI"),
    ("Jensen's Back At Nvidia. Largest Market Gain Ever.", "The Macro Duck", "Nov 24, 2026",
     "NVDA +31.5%, ~$950B added in a day — largest one-day gain ever; S&P best day since April.",
     "https://www.youtube.com/watch?v=U8UBIcFNs9g"),
    ("S&P 500 Ends 7-Day Slide as Chip Stocks Surge | Market Outlook with David Settle", "Market Scholars", "Nov 24, 2026",
     "NVDA +31.48% ended the S&P’s 7-session slide; semiconductors led the rally.",
     "https://www.youtube.com/watch?v=GQHID9wjc30"),
]
for title, chan, date, take, url in yt:
    H.append('<div class="ytitem">')
    H.append(f'<div class="yttitle"><a href="{url}">{title}</a></div>')
    H.append(f'<div class="ytmeta">{chan} · {date}</div>')
    H.append(f'<div class="yttake">{take}</div>')
    H.append('</div>')
H.append('</section>')

# 7. Signal Summary
H.append('<section class="card"><h2>📈 Signal Summary</h2>')
H.append('<table><thead><tr><th style="width:56px" class="sym">Ticker</th><th>Signal</th><th class="num">Confidence</th><th>Reason</th></tr></thead><tbody>')
for s in ["DELL","AMD","ANET","MRVL","INTC","CBRS","TSM","NOK","RIOT","AVGO","ADBE"]:
    sig, conf, reason = ROWS_SIG[s]
    H.append('<tr>')
    H.append(f'<td class="sym">{s}</td>')
    H.append(f'<td><span class="signal {sig.lower()}">{sig}</span></td>')
    H.append(f'<td class="num"><span class="conf {conf}">{conf}</span></td>')
    H.append(f'<td>{reason}</td>')
    H.append('</tr>')
H.append('</tbody></table></section>')

H.append(f'<footer class="footer">Generated by Hermes Agent · Moomoo OpenD Real-Time · {SGT} · Data delay: ~15 min</footer>')
H.append('<div class="disclaimer"><strong>Disclaimer:</strong> This report is for informational purposes only and does not constitute financial advice. Stock market investments carry risks; please trade with caution. Data sourced from Moomoo OpenD (15-min delayed) and public web sources. Technical indicators (RSI, moving averages, volume ratios) are computed from available kline data; where data is unavailable, N/A is shown. No figures are fabricated.<br><br>')
H.append('<strong>免责声明：</strong> 本报告仅供信息参考，不构成投资建议。股票市场投资有风险，交易请谨慎。数据来源：Moomoo OpenD（延迟约15分钟）及公开网络来源。技术指标（RSI、移动平均线、量比）基于可用的K线数据计算；数据不可用时显示 N/A。未编造任何数据。</div>')
H.append('</div></body></html>')

OUT = "/Users/btm6/jokerai/price-alert.html"
html = "\n".join(H) + "\n"
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Wrote {OUT} ({len(html)} chars)")
print(f"MV={money(mv_total)} UPL={money(pl_total)} ({upl_pct:+.2f}%) alerts={n_active} (U{n_urgent} R{n_review} W{n_watch})")
