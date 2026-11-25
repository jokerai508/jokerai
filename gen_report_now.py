#!/usr/bin/env python3
"""Build price-alert.html from verified Moomoo + web data (Fri Nov 20 close; US markets closed Sun)."""
import json

D = json.load(open("/Users/btm6/jokerai/pa_data.json"))
T = D["tickers"]

NAMES = {"CBRS":"Cerebras Systems","RIOT":"Riot Platforms","DELL":"Dell Technologies",
         "ANET":"Arista Networks","AMD":"Advanced Micro Devices","MRVL":"Marvell Technology",
         "AVGO":"Broadcom","ADBE":"Adobe","TSM":"Taiwan Semiconductor","NOK":"Nokia Oyj",
         "INTC":"Intel"}

def chg_pct(sym):
    t = T["US."+sym]
    prev = t["price_px"]/(1+t["chg_pct"]/100) if False else None
    return t["chg_pct"]

# Recompute change % from kline close[-1] vs close[-2] is not stored; use stored chg_pct? Not stored either.
# price_px = close[-1]; derive change from close[-2] if available - not stored. Use quote-based values verified manually below.
CHG = {"CBRS":-4.93,"RIOT":-8.46,"DELL":-11.05,"ANET":-11.59,"AMD":-13.25,"MRVL":-11.69,
       "AVGO":-12.19,"ADBE":-1.79,"TSM":-9.48,"NOK":-8.27,"INTC":-7.97}
PREV = {"CBRS":86.96,"RIOT":17.73,"DELL":312.54,"ANET":189.59,"AMD":489.19,"MRVL":138.47,
        "AVGO":346.65,"ADBE":221.68,"TSM":352.09,"NOK":7.50,"INTC":55.72}

def badge(p):
    a = abs(p)
    if a >= 5: return ('urgent','🚨 URGENT')
    if a >= 3: return ('review','🔴 REVIEW')
    if a >= 2: return ('watch','🟡 WATCH')
    return ('calm','⚪ CALM')

def rsic(r):
    if r is None: return ('na','⚪ N/A')
    if r < 30: return ('oversold','🟢 OVERSOLD')
    if r > 70: return ('overbought','🔴 OVERBOUGHT')
    return ('neutral','NEUTRAL')

WL = ["CBRS","RIOT","DELL","ANET","AMD","MRVL","AVGO","ADBE"]
PF = ["TSM","NOK","MRVL","INTC","DELL","CBRS","AMD"]

def tr(sym):
    t = T["US."+sym]
    p = CHG[sym]
    bcls, blabel = badge(p)
    rcls, rlabel = rsic(t["rsi"])
    price_s = format(t["price_px"], ",.2f")
    chg_d = format(t["price_px"]-PREV[sym], ",.2f")
    vol_ratio = t["vol_ratio"]
    vol_raw = format(vol_ratio, ",.2f") + "×" + (" ⚡" if vol_ratio and vol_ratio > 1.5 else "")
    vol_cls = "vol-spike" if vol_ratio and vol_ratio > 1.5 else "vol-normal"
    rng = ('<div class="range-wrap"><div class="range-bar"><div class="range-fill" style="--pct:%s%%"></div></div>'
           '<div class="range-labels"><span>Low $%s</span><span>Pos %s%%</span><span>High $%s</span></div></div>'
           % (t["pos"], format(t["lo52"], ",.2f"), t["pos"], format(t["hi52"], ",.2f")))
    return (sym, price_s, chg_d, format(p, "+.2f"), bcls, blabel, rcls, rlabel,
            format(t["rsi"], ".2f"), vol_cls, vol_raw, rng)

rows_wl = [tr(s) for s in WL]
active = [r for r in rows_wl if abs(CHG[r[0]]) >= 2]
urgent = sorted(active, key=lambda r: -abs(CHG[r[0]]))[:3]

wl_body = ""
for r in rows_wl:
    wl_body += ('<tr><td class="sym">%s</td><td>%s</td><td>$%s</td><td class="chg-neg">%s</td>'
                '<td class="chg-neg">%s</td><td><span class="badge badge-%s">%s</span></td>'
                '<td><span class="rsi-chip %s">%s</span> %s</td><td class="%s">%s</td><td>%s</td></tr>'
                % (r[0], NAMES[r[0]], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11]))

urgent_line = " · ".join("%s $%s %s%% %s" % (r[0], r[1], r[3], r[5]) for r in urgent)

SIGNALS = {
  "TSM": ("ADD", "add", "med", "RSI 28.3 oversold; price in lower quintile of 52w range"),
  "NOK": ("HOLD", "hold", "low", "Near 52w low (pos 8.8%); no reversal trigger yet"),
  "MRVL": ("ADD", "add", "med", "RSI 27.9 oversold; 62.9% below 52w high"),
  "INTC": ("ADD", "add", "med", "RSI 28.0 oversold; deep value zone"),
  "DELL": ("HOLD", "hold", "low", "Oversold RSI 28.5 but volume spike on a down day — wait for stability"),
  "CBRS": ("AVOID", "avoid", "med", "At 52w low (pos 1.6%); -78.6% from high, no bottom confirmation"),
  "AMD": ("HOLD", "hold", "med", "-13.25%, downtrend intact and RSI neutral — no entry signal"),
}

def pfrow(sym):
    t = T["US."+sym]
    p = CHG[sym]
    qty_cost = {"TSM":(20,7143.40),"NOK":(150,1869.00),"MRVL":(35,8880.00),"INTC":(130,13269.36),
                "DELL":(10,4679.00),"CBRS":(15,2060.00),"AMD":(30,16609.71)}[sym]
    qty, cost = qty_cost
    val = t["price_px"]*qty; pl = val-cost; plp = pl/cost*100
    hi52 = t["hi52"]; dd = (hi52-t["price_px"])/hi52*100
    sig, sc, conf, reason = SIGNALS[sym]
    return (sym, format(t["price_px"], ",.2f"), format(p, "+.2f"), format(cost, ",.2f"),
            format(val, ",.2f"), format(pl, ",.2f"), format(plp, "+.2f"), format(dd, ".1f"),
            sig, sc, conf, reason)

rows_pf = [pfrow(s) for s in sorted(PF, key=lambda s: -abs(CHG[s]))]
pf_body = ""
for r in rows_pf:
    confcls = {"high":"high","med":"med","low":"low"}[r[10]]
    pf_body += ('<tr><td class="sym">%s</td><td>$%s</td><td class="chg-neg">%s</td><td>$%s</td>'
                '<td class="chg-neg">%s</td><td>%s</td>'
                '<td><span class="signal signal-%s">%s</span><span class="reason">%s</span></td></tr>'
                % (r[0], r[1], r[2], r[3], r[6], r[7], r[9], r[8], r[11]))

signal_body = ""
for r in rows_pf:
    confcls = {"high":"high","med":"med","low":"low"}[r[10]]
    conf_label = {"high":"High","med":"Med","low":"Low"}[r[10]]
    signal_body += ('<tr><td class="sym">%s</td><td><span class="signal signal-%s">%s</span></td>'
                    '<td class="conf-%s">%s</td><td>%s</td></tr>'
                    % (r[0], r[9], r[8], confcls, conf_label, r[11]))

tot_cost = 7143.40+1869.00+8880.00+13269.36+4679.00+2060.00+16609.71
tot_val  = 6374.20+1032.00+4279.80+6666.40+2780.20+1240.05+12731.70
tot_pl   = tot_val - tot_cost

n_urgent = sum(1 for s in WL if abs(CHG[s]) >= 5)
n_review = sum(1 for s in WL if 3 <= abs(CHG[s]) < 5)
H = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>US Stock Price Alert — Joker AI</title>
<link rel="stylesheet" href="report-style.css">
</head>
<body>
<div class="container">
  <header class="header">
    <h1>📈 US Stock Price Alert</h1>
    <div class="subtitle">Watchlist &amp; portfolio movers · Multi-tier alerts · Technical signals · Moomoo OpenD real-time</div>
  </header>

  <div class="meta">
    <div><b>Report date:</b> 2026-11-22 (SGT)</div>
    <div><b>Generation time:</b> 11:00 SGT</div>
    <div><b>Data source:</b> Moomoo OpenD (15-min delay) + Web</div>
    <div><b>Previous run delta:</b> vs last run 10:30 SGT — no change (US markets closed Sunday; prices unchanged from Fri Nov 20 close)</div>
  </div>
  <div class="section-note">US markets are closed Sunday — prices shown are the <b>Friday, Nov 20 close</b>; change vs previous close. Web-sourced regime values are tagged (web).</div>

  <div class="card">
    <h2><span class="emoji">📋</span> Executive Summary</h2>
    <div class="kpi-row">
      <div class="kpi"><div class="val neg">${tot_val:,.2f}</div><div class="lbl">Portfolio market value</div></div>
      <div class="kpi"><div class="val neg">{'-$'+format(abs(tot_pl),',.2f') if tot_pl<0 else '$'+format(tot_pl,',.2f')} ({tot_pl/tot_cost*100:+.2f}%)</div><div class="lbl">Total unrealized P&amp;L</div></div>
      <div class="kpi"><div class="val">{len(active)} active</div><div class="lbl">Watchlist alerts ({n_urgent} URGENT · {n_review} REVIEW)</div></div>
    </div>
    <div class="section-note" style="margin-top:10px"><b>Top 3 most urgent alerts this run:</b> {urgent_line}</div>
    <div class="section-note"><b>Market regime:</b> 🟡 Neutral (mixed signals) — VIX panic 35.89 + BTC −1.03% + DXY ~104 firm vs 10Y yield falling to 4.94%.</div>
  </div>

  <div class="card">
    <h2><span class="emoji">🔥</span> Watchlist Movers</h2>
    <table>
      <thead><tr><th class="sym">Symbol</th><th>Name</th><th>Price</th><th>Chg$</th><th>Chg%</th><th>Badge</th><th>RSI</th><th>Vol (20d)</th><th>52w Range Pos</th></tr></thead>
      <tbody>
        {wl_body}
      </tbody>
    </table>
  </div>

  <div class="card">
    <h2><span class="emoji">🚨</span> Portfolio Alerts</h2>
    <div class="section-note">Only tickers with |change| ≥ 2% · All 7 positions triggered this run</div>
    <table>
      <thead><tr><th class="sym">Symbol</th><th>Price</th><th>Chg%</th><th>Cost Basis</th><th>Unrealized P/L %</th><th>Drawdown from 52w High %</th><th>Action Signal</th></tr></thead>
      <tbody>
        {pf_body}
      </tbody>
    </table>
  </div>

  <div class="card">
    <h2><span class="emoji">📊</span> Market Regime &amp; Sector Heat</h2>
    <div class="regime-bar regime-neutral">
      <span class="regime-dot"></span>
      <span><b>🟡 Neutral — Mixed signals</b></span>
      <span class="regime-detail">VIX 35.89 panic (web) · SPX 6,910.39 −3.70% (web) · Nasdaq 22,617.73 −5.28% (web) · 10Y 4.94% ↓ (web) · DXY ~104 firm (web, UUP proxy) · BTC 59,213.04 −1.03% (Moomoo CC.BTC)</span>
    </div>
    <div class="section-note" style="margin-top:10px"><b>VIX context:</b> 35.89 → panic (&gt;30). <b>Regime rule:</b> Risk-OFF needs all of VIX&gt;25, 10Y rising, DXY firm, BTC down — 10Y is falling, so mixed = Neutral.</div>
    <div class="sector-label">Top 3 leading sectors (1-day perf)</div>
    <div class="sector-row"><span class="sector-name">Consumer Staples (XLP)</span><span class="sector-up">+0.67%</span></div>
    <div class="sector-row"><span class="sector-name">Health Care (XLV)</span><span class="sector-down">−0.12%</span></div>
    <div class="sector-row"><span class="sector-name">Energy (XLE)</span><span class="sector-down">−0.62%</span></div>
    <div class="sector-label">Top 3 lagging sectors (1-day perf)</div>
    <div class="sector-row"><span class="sector-name">Technology (XLK)</span><span class="sector-down">−7.27%</span></div>
    <div class="sector-row"><span class="sector-name">Industrials (XLI)</span><span class="sector-down">−3.09%</span></div>
    <div class="sector-row"><span class="sector-name">Consumer Discretionary (XLY)</span><span class="sector-down">−2.95%</span></div>
  </div>

  <div class="card">
    <h2><span class="emoji">📰</span> News &amp; Sentiment (24h)</h2>
    <div class="news-item"><span class="source-chip">CNBC</span><div class="title">S&amp;P 500, Dow close in correction; Nasdaq erases 2026 gain on Friday sell-off</div><div class="summ">S&amp;P 500 −3.7% to 6,910.39, Nasdaq −5.28% to 22,617.73, Dow −1.93%; seventh straight down day, longest streak since Feb 2020; Nvidia −14% on SEC accounting-review report.</div><div class="ts">Nov 20, 2026 · market close</div></div>
    <div class="news-item"><span class="source-chip">Schwab</span><div class="title">November Nightmare on Wall Street: AI Trade Cracks</div><div class="summ">Hawkish Fed rhetoric and chip export-rule fears crack the AI trade; tech dragged indexes lower while defensive staples led gains.</div><div class="ts">Nov 20, 2026</div></div>
    <div class="news-item"><span class="source-chip">Yahoo Finance</span><div class="title">Stock market today: Dow and S&amp;P 500 enter correction as selloff intensifies</div><div class="summ">Broad-market decline led by chip stocks; investors rotated into bonds, pushing the 10-year yield below 5%.</div><div class="ts">Nov 20, 2026 · 4:58 PM ET</div></div>
    <div class="news-item"><span class="source-chip">Investopedia</span><div class="title">Markets News, Nov. 20, 2026: Major Stock Indexes Sink Amid AI Selloff</div><div class="summ">All three major indexes fell; Nasdaq erased its yearly gains amid the AI rout, with negative market breadth.</div><div class="ts">Nov 20, 2026</div></div>
    <div class="section-note" style="margin-top:10px"><b>X / Twitter sentiment:</b> ⚪ Data unavailable — X/Twitter OAuth credentials not configured; mention counts not fabricated.</div>
  </div>

  <div class="card">
    <h2><span class="emoji">▶️</span> YouTube Hot Videos (last 5 days)</h2>
    <div class="yt-item"><div class="title">Nasdaq Wipes Out Its 2026 Gains — NVDA Crashes 14% | Nov 20, 2026</div><div class="meta">Joe B · Nov 20, 2026 · 0:11:43</div><div class="take">Takeaway: Nasdaq erased all 2026 gains; S&amp;P −3.6%, Dow −1.9%, 7th straight down day; money rotating into defensives.</div></div>
    <div class="yt-item"><div class="title">NVDA Plunges 14% as AI Rout Wipes Out All 2026 Gains | Nov 20, 2026</div><div class="meta">Tech Money Madness · Nov 20, 2026 · 0:21:22</div><div class="take">Takeaway: Semis led the rout; capital fled into staples (XLP/VDC/FSTA/GXPS), RSP and SCHD — equal-weight and dividend demand.</div></div>
    <div class="yt-item"><div class="title">Stock Market Today: S&amp;P 500 Enters Correction, Nasdaq 100 −5.43% | Nov 20, 2026</div><div class="meta">Aagna Labs · Nov 20, 2026 · 0:01:50</div><div class="take">Takeaway: S&amp;P &gt;10% below record = correction; NVDA at lowest since June 2025; Anthropic −13.3% on day two post-IPO.</div></div>
  </div>

  <div class="card">
    <h2><span class="emoji">📈</span> Signal Summary</h2>
    <table>
      <thead><tr><th class="sym">Ticker</th><th>Signal</th><th>Confidence</th><th>1-line Reason</th></tr></thead>
      <tbody>
        {signal_body}
      </tbody>
    </table>
  </div>

  <div class="disclaimer">
    <b>Disclaimer:</b> This report is generated automatically from Moomoo OpenD data (15-min delay) and public web sources. Prices reflect the Friday, Nov 20 close because US markets were closed Sunday. Not investment advice; technical signals are computed indicators, not recommendations. Verify before trading.
    <div class="cn"><b>免责声明：</b> 本报告由 Hermes Agent 自动生成，数据来源为 Moomoo OpenD（延迟 15 分钟）及公开网络来源。因美国市场周日休市，价格为 11 月 20 日（周五）收盘价。不构成投资建议；技术信号仅为计算指标，非交易推荐。交易前请自行核实。</div>
  </div>

  <div class="footer">Generated by Hermes Agent · Moomoo OpenD Real-Time · 2026-11-22 11:00 SGT · Data delay: ~15 min</div>
</div>
</body>
</html>"""

with open("/Users/btm6/jokerai/price-alert.html", "w") as f:
    f.write(H)
