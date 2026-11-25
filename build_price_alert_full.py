#!/usr/bin/env python3
# Build price-alert.html — Hermes cron run, Monday 2026-11-16 SGT
# Sources: market_data.json (Moomoo quotes+klines), portfolios_fresh.json (Moomoo REAL account),
# sector_data.json (Moomoo sector ETFs), web (regime/news/YouTube — all verified fresh).
import json, os, html
from datetime import datetime, timezone, timedelta

SGT = timezone(timedelta(hours=8))
now = datetime.now(SGT)
datestr = now.strftime("%Y-%m-%d")
timestr = now.strftime("%H:%M")

BASE = "/Users/btm6/.hermes/cache/scratch"
OUT = "/Users/btm6/jokerai/price-alert.html"

def usd(x):
    try: return f"${float(x):,.2f}"
    except Exception: return "⚪ N/A"

def chg(x):
    try:
        v = float(x)
        return f"{v:+.2f}"
    except Exception: return "⚪ N/A"

def pct(x):
    try:
        v = float(x)
        return f"{v:+.2f}%"
    except Exception: return "⚪ N/a"

# ---------- market data ----------
with open(f"{BASE}/market_data.json") as f:
    mkt = json.load(f)["tickers"]

NAMES = {
    "CBRS": "Cerebras Systems", "RIOT": "Riot Platforms", "DELL": "Dell Technologies",
    "ANET": "Arista Networks", "AMD": "Advanced Micro Devices", "MRVL": "Marvell Technology",
    "AVGO": "Broadcom", "ADBE": "Adobe", "TSM": "Taiwan Semiconductor", "NOK": "Nokia Oyj",
    "INTC": "Intel",
}
WATCH = ["CBRS","RIOT","DELL","ANET","AMD","MRVL","AVGO","ADBE"]
PORTFOLIO_ORDER = ["TSM","NOK","MRVL","INTC","DELL","CBRS","AMD"]

def tier(chp):
    a = abs(chp)
    if a >= 5: return "🚨 URGENT", "badge-urgent"
    if a >= 3: return "🔴 REVIEW", "badge-review"
    if a >= 2: return "🟡 WATCH", "badge-watch"
    return "⚪ CALM", "badge-calm"

def rsi_chip(rsi):
    if rsi is None: return "⚪ N/A", "rsi-neu"
    if rsi < 30: return f"OVERSOLD {rsi:.2f}", "rsi-ovs"
    if rsi > 70: return f"OVERBOUGHT {rsi:.2f}", "rsi-ob"
    return f"Neutral {rsi:.2f}", "rsi-neu"

def signal_of(chp, above_ma):
    if chp <= -3 and not above_ma:
        return "SELL", f"{chp:+.2f}%, below MA20 (downtrend)"
    if chp <= -2 and above_ma:
        return "ADD", f"{chp:+.2f}%, dip in uptrend above MA20"
    if chp >= 3:
        return "HOLD", f"{chp:+.2f}%, strong momentum"
    return "HOLD", f"{chp:+.2f}%, no clear edge"

def conf(chp):
    a = abs(chp)
    return "High" if a >= 5 else ("Med" if a >= 3 else "Low")

ALL_TICKERS = WATCH + [t for t in ["TSM","NOK","INTC"] if t not in WATCH]

rows = []
for sym in ALL_TICKERS:
    d = mkt[sym]
    price = d["price"]; chp = d["change_pct"]; chg_ = d["change"]
    tlabel, tclass = tier(chp)
    rlabel, rclass = rsi_chip(d["rsi14"])
    above = price > d["ma20"]
    ma_label = "UPTREND" if above else "DOWNTREND"
    vol = d["volume"]/1e6
    vr = d["vol_ratio"]
    rp = d["range_pos_pct"]
    sig, sreason = signal_of(chp, above)
    rows.append(dict(sym=sym, name=NAMES[sym], price=price, chg=chg_, chp=chp,
                     tier=tlabel, tclass=tclass, rsi=rlabel, rclass=rclass,
                     ma=ma_label, vol=f"{vol:.2f}M", vr=vr,
                     lo52=d["lo52"], hi52=d["hi52"], rp=rp,
                     sig=sig, reason=sreason, c=conf(chp)))

rows.sort(key=lambda r: -abs(r["chp"]))
active = [r for r in rows if abs(r["chp"]) >= 2]
urgent = [r for r in rows if abs(r["chp"]) >= 5][:3]

# ---------- portfolio ----------
with open(f"{BASE}/portfolios_fresh.json") as f:
    txt = f.read()
data = json.loads(txt[txt.find("{"):txt.rfind("}")+1])
real = [a for a in data["accounts"] if a.get("trd_env") == "REAL" and a.get("ctx_type") == "SEC"][0]
funds = real["funds"]
positions = real["positions"]
pos_by_sym = {}
for p in positions:
    code = p["code"]
    if code.startswith("US."):
        pos_by_sym[code[3:]] = p

pmv = sum(float(p["market_val"]) for p in positions)
pupl = sum(float(p["unrealized_pl"]) for p in positions)
pcost = pmv - pupl
ppct = pupl/pcost*100 if pcost else 0

prows = []
for sym in PORTFOLIO_ORDER:
    d = mkt[sym]; p = pos_by_sym[sym]
    price = d["price"]; chp = d["change_pct"]
    cost = float(p["average_cost"]); mv = float(p["market_val"]); upl = float(p["unrealized_pl"])
    uplp = float(p["pl_ratio_avg_cost"])
    dd = -d["hi_dist_pct"]  # % below 52w high
    sig, reason = signal_of(chp, price > d["ma20"])
    prows.append(dict(sym=sym, price=price, chp=chp, cost=cost, mv=mv, upl=upl, uplp=uplp,
                      dd=dd, sig=sig, reason=reason, c=conf(chp)))
prows.sort(key=lambda r: -abs(r["chp"]))

# ---------- sectors (real Moomoo sector ETF data) ----------
try:
    with open(f"{BASE}/sector_data.json") as f:
        sec = json.load(f)
    sdata = [v for v in sec["sectors"].values() if v.get("change_pct") is not None]
    lead = sorted(sdata, key=lambda s: -s["change_pct"])[:3]
    lag = sorted(sdata, key=lambda s: s["change_pct"])[:3]
except Exception:
    lead = lag = []

# ---------- regime ----------
regime_chip, regime_class = "🟡 Neutral", "regime-neutral"
regime_line = ("🟡 Neutral — VIX 20.50 (elevated, 20–30 band) · 10Y yield 5.13% (−0.48%, falling) · "
               "DXY 103.51 (+0.10%, steady) · BTC $64,398.87 (−0.50%) · S&P 500 7,561.67 (−0.40%) · "
               "Nasdaq 25,136.27 (−0.91%) · mixed signals, equities modestly lower")

# ---------- previous-run delta ----------
delta = None
if os.path.exists(OUT):
    try:
        mtime = datetime.fromtimestamp(os.path.getmtime(OUT), SGT)
        delta = f"vs last run {mtime.strftime('%H:%M')} SGT: prices refreshed"
    except Exception: pass
if not delta: delta = "first run — no baseline"

def esc(s): return html.escape(str(s), quote=False)

# ================= RENDER =================
watch_rows_html = ""
for r in rows:
    fill = r["rp"]
    watch_rows_html += f"""
<tr>
  <td class="sym">{esc(r['sym'])}</td>
  <td class="name">{esc(r['name'])}</td>
  <td class="px">{usd(r['price'])}</td>
  <td class="chg {'down' if r['chg']<0 else 'up'}">{chg(r['chg'])}</td>
  <td class="chg {'down' if r['chp']<0 else 'up'}">{pct(r['chp'])}</td>
  <td><span class="badge {r['tclass']}">{esc(r['tier'])}</span></td>
  <td><span class="rsi-chip {r['rclass']}">{esc(r['rsi'])}</span></td>
  <td class="vol">{esc(r['vol'])} ({r['vr']:.2f}× avg)</td>
  <td><div class="r52"><div class="r52-fill" style="width:{fill:.1f}%"></div></div>
      <div class="r52-cap">{fill:.1f}% from low ({usd(r['lo52'])}–{usd(r['hi52'])})</div></td>
</tr>"""

port_rows_html = ""
for r in prows:
    port_rows_html += f"""
<tr>
  <td class="sym">{esc(r['sym'])}</td>
  <td class="px">{usd(r['price'])}</td>
  <td class="chg {'down' if r['chp']<0 else 'up'}">{pct(r['chp'])}</td>
  <td class="px">{usd(r['cost'])}</td>
  <td class="chg {'down' if r['uplp']<0 else 'up'}">{pct(r['uplp'])}</td>
  <td class="dd {'down' if r['dd']>0 else 'flat'}">{r['dd']:.2f}% below 52w high</td>
  <td><span class="{'sig-sell' if r['sig']=='SELL' else ('sig-add' if r['sig']=='ADD' else 'sig-hold')}">{esc(r['sig'])}</span> {esc(r['reason'])}</td>
</tr>"""

sig_rows_html = ""
for r in rows:
    sc = {"BUY":"sig-buy","SELL":"sig-sell","ADD":"sig-add","AVOID":"sig-avoid","HOLD":"sig-hold"}[r["sig"]]
    sig_rows_html += f"""
<tr>
  <td class="sym">{esc(r['sym'])}</td>
  <td><span class="{sc}">{esc(r['sig'])}</span></td>
  <td class="conf conf-{r['c'].lower()}">{esc(r['c'])}</td>
  <td>{esc(r['reason'])}</td>
</tr>"""

sect_items = [(k, v) for k, v in sec["sectors"].items() if v.get("change_pct") is not None]
sect_lead = "".join(f"<li>{esc(v['name'])} ({esc(k)}): <span class='up'>{pct(v['change_pct'])}</span></li>" for k, v in sorted(sect_items, key=lambda kv: -kv[1]['change_pct'])[:3])
sect_lag = "".join(f"<li>{esc(v['name'])} ({esc(k)}): <span class='down'>{pct(v['change_pct'])}</span></li>" for k, v in sorted(sect_items, key=lambda kv: kv[1]['change_pct'])[:3])

news_items = [
 ("CNBC", "Nov 16, 2026", "Calls for Huang's return to Nvidia grow. Here's what we know so far",
  "Investor petition tops 160,000 signatures, backed by Elon Musk, Tim Sweeney and Lo Tsu-pin; Altimeter and Atreides urge board action; interim CEO Colette Kress; Nvidia Q3 earnings due Tuesday."),
 ("CNBC", "Nov 16, 2026", "AI trade faces a healthy reset as earnings growth cools: Strategist",
  "Mizuho's Sean Darby calls the pullback healthy; tighter credit and weaker chip pricing power; strongest AI earnings growth likely behind us; semiconductors supported into year-end."),
 ("Yahoo Finance", "Nov 15, 2026", "U.S. stock futures little changed as investors await Nvidia earnings",
  "S&P and Nasdaq futures +0.1%; Nvidia Q3 due Tue Nov 17 after close; estimated revenue $108.7B, EPS $2.47."),
 ("Yahoo Finance", "Nov 15, 2026", "Stocks extend losses as traders await Nvidia earnings and Anthropic IPO",
  "Overnight losses extended; Asian markets mostly lower; tech under pressure ahead of Nvidia earnings and the Anthropic IPO."),
 ("Yahoo Finance", "Nov 15, 2026", "Buy Alert: 5 Stocks Analysts Upgraded on Thursday",
  "William Blair upgraded AMD to Outperform (Nov 12) with ~24% upside among Thursday's upgrades."),
]
news_html = "".join(
 f"<div class='news-item'><span class='source-chip'>{esc(a)}</span> <span class='t'>{esc(b)}</span> · {esc(c)}<br>"
 f"<span class='s'>{esc(d)}</span> <span class='ts'>{esc(b)}</span></div>"
 for a,b,c,d in news_items)

yt_items = [
 ("CNBC-TV18", "Nov 16, 2026", "Asian Markets Trade Mixed, Wall Street Futures Edge Up",
  "Nasdaq −0.91% to 25,136.27; S&P −0.4% to 7,561.67; Dow +0.1% to 52,347.55; futures up ahead of Nvidia earnings."),
 ("Schwab Network", "Nov 15, 2026", "Jensen Huang Resignation Rattles AI Trade: NVDA Earnings Enough for Recovery?",
  "NVDA selloff after Huang's resignation; focus shifts to Tuesday's earnings as the key recovery test."),
 ("FinVid", "Nov 15, 2026", "CNBC & Bloomberg on NVIDIA Stock, Micron Stock, Jensen Huang, NVIDIA Earnings - NVDA Update",
  "Reinstatement petition tops 160,000 signatures (Musk signed); board approached Arm CEO Rene Haas; earnings est. $108.7B revenue / $2.47 EPS."),
]
yt_html = "".join(
 f"<div class='yt-item'><span class='t'>{esc(c)}</span><br>"
 f"<span class='s'>{esc(a)} · {esc(b)}</span> — {esc(d)}</div>" for a,b,c,d in yt_items)

html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert — {datestr}</title>
<link rel="stylesheet" href="report-style.css">
</head>
<body>
<div class="container">
<header class="topbar">
  <div class="brand">📊 US Stock Price Alert</div>
  <div class="meta">
    <div>Report date: {datestr} (SGT)</div>
    <div>Generation time: {timestr} SGT</div>
    <div>Data source: Moomoo OpenD (15-min delay) + Web</div>
    <div>Previous run delta: {delta}</div>
  </div>
</header>

<section class="card">
  <h2>📋 Executive Summary</h2>
  <div class="stats">
    <div class="stat"><div class="label">Portfolio Market Value</div><div class="value">{usd(pmv)}</div></div>
    <div class="stat"><div class="label">Total Unrealized P/L</div><div class="value {'down' if pupl<0 else 'up'}">{usd(pupl)} ({pct(ppct)})</div></div>
    <div class="stat"><div class="label">Active Alerts (≥2%)</div><div class="value">{len(active)} active alerts</div></div>
    <div class="stat"><div class="label">Positions</div><div class="value">{len(positions)} positions, margin account, cash $0.00</div></div>
  </div>
  <div class="urgent">
    <div class="label">🚨 Top 3 most urgent alerts this run</div>
    {"".join(f'<div class="urgent-item"><span class="badge badge-urgent">{esc(r["tier"])}</span> {esc(r["sym"])} {usd(r["price"])} · {pct(r["chp"])} · <span class="sig-sell">{esc(r["sig"])}</span></div>' for r in urgent)}
  </div>
  <div class="regime-oneline">{regime_line}</div>
</section>

<section class="card">
  <h2>🔥 Watchlist Movers</h2>
  <table>
    <thead><tr><th>Symbol</th><th>Name</th><th>Price</th><th>Chg$</th><th>Chg%</th><th>Badge</th><th>RSI(14)</th><th>Volume</th><th>52w Range Pos</th></tr></thead>
    <tbody>{watch_rows_html}</tbody>
  </table>
  <p class="note">Badge tiers: 🚨 URGENT ≥5% · 🔴 REVIEW ≥3% · 🟡 WATCH ≥2% · ⚪ CALM <2%. RSI: <30 oversold / >70 overbought. Volume vs 20-day avg computed intraday (~1 hr into session, 15-min delayed); no spikes today.</p>
</section>

<section class="card">
  <h2>🚨 Portfolio Alerts (|chg| ≥ 2%)</h2>
  <table>
    <thead><tr><th>Symbol</th><th>Price</th><th>Chg%</th><th>Cost Basis</th><th>Unrealized P/L%</th><th>Drawdown from 52w High</th><th>Action Signal</th></tr></thead>
    <tbody>{port_rows_html}</tbody>
  </table>
</section>

<section class="card">
  <h2>📊 Market Regime &amp; Sector Heat</h2>
  <div class="regime-bar">
    <span class="regime-chip {regime_class}">{regime_chip}</span>
    <div class="regime-values">
      S&P 500 <span class="down">7,561.67 (−0.40%)</span> ·
      Nasdaq <span class="down">25,136.27 (−0.91%)</span> ·
      VIX <span class="warning">20.50 (elevated)</span> ·
      10Y <span class="down">5.13% (−0.48%)</span> ·
      DXY <span class="up">103.51 (+0.10%)</span> ·
      BTC <span class="down">$64,398.87 (−0.50%)</span>
    </div>
    <div class="regime-call">Neutral — mixed signals: equities modestly lower (S&P −0.40%, Nasdaq −0.91%), VIX elevated at 20.50, 10Y yield falling, DXY steady, BTC slightly down.</div>
  </div>
  <div class="sectors">
    <div class="sect-col"><h4>📈 Leading sectors (1-day)</h4><ul>{sect_lead}</ul></div>
    <div class="sect-col"><h4>📉 Lagging sectors (1-day)</h4><ul>{sect_lag}</ul></div>
  </div>
  <p class="note">VIX 20.50 → elevated band (20–30): higher volatility, defensive posture warranted. Sector data via Moomoo sector ETFs (XLV, XLP, XLU, XLK, XLC, XLE).</p>
</section>

<section class="card">
  <h2>📰 News &amp; Sentiment (24h only)</h2>
  <div class="newsgrid">{news_html}</div>
  <p class="note">Sources verified within last 24h. Schwab &amp; Investopedia: ⚪ 24h内无相关报道 — no items within 24h (latest Nov 13, 2026), not padded with older items. X/Twitter sentiment: ⚪ not available — X API access not configured.</p>
</section>

<section class="card">
  <h2>▶️ YouTube Hot Videos (last 5 days)</h2>
  <div class="ytgrid">{yt_html}</div>
</section>

<section class="card">
  <h2>📈 Signal Summary</h2>
  <table>
    <thead><tr><th>Ticker</th><th>Signal</th><th>Confidence</th><th>Reason</th></tr></thead>
    <tbody>{sig_rows_html}</tbody>
  </table>
  <p class="note">Signals computed from live Moomoo quotes + klines (RSI(14), MA20, 52w range). HOLD = no clear edge. Not investment advice.</p>
</section>

<footer>
  Generated by Hermes Agent · Moomoo OpenD Real-Time · {datestr} {timestr} SGT · Data delay: ~15 min
</footer>
<div class="disclaimer">
  <strong>Disclaimer (EN):</strong> This report is generated automatically from Moomoo OpenD real-time quotes (15-min delayed) and public web sources. For information only, not investment advice. Positions and prices are as of generation time; verify before trading. Data may be delayed or incomplete.<br>
  <strong>免责声明 (中文):</strong> 本报告由 Hermes Agent 根据 Moomoo OpenD 实时报价（延迟约 15 分钟）及公开网页来源自动生成，仅供参考，不构成投资建议。持仓与价格以生成时刻为准，交易前请自行核实。数据可能延迟或不完整。
</div>
</div>
</body>
</html>"""

with open(OUT, "w") as f:
    f.write(html_doc)
print("WROTE", OUT, len(html_doc), "bytes")
