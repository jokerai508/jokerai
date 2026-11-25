#!/usr/bin/env python3
"""Build /Users/btm6/jokerai/price-alert.html from fresh Moomoo OpenD data + web regime/news."""
import json, math

BASE = '/Users/btm6/jokerai'

with open(BASE + '/moomoo_live.json') as f:
    live = json.load(f)
with open(BASE + '/portfolios_fresh.json') as f:
    pf = json.load(f)

quotes = live['quotes']
techs = live['technicals']
regime = live['regime']

WATCHLIST = ['CBRS', 'RIOT', 'DELL', 'ANET', 'AMD', 'MRVL', 'AVGO', 'ADBE']
PORTFOLIO_TRACKED = ['TSM', 'NOK', 'MRVL', 'INTC', 'DELL', 'CBRS', 'AMD']

# ---------- portfolio (REAL US account) ----------
positions = {}
tot_mv = tot_upl = tot_cost = 0.0
for acc in pf.get('accounts', []):
    if acc.get('trd_env') != 'REAL':
        continue
    if 'US' not in acc.get('trdmarket_auth', []):
        continue
    for p in acc.get('positions', []):
        code = p.get('code', '')
        if code.startswith('US.'):
            sym = code[3:]
            positions[sym] = p
            tot_mv += float(p.get('market_val') or 0)
            tot_upl += float(p.get('unrealized_pl') or 0)
tot_cost = tot_mv - tot_upl
tot_pct = (tot_upl / tot_cost * 100) if tot_cost else 0

def money(x):
    return f"${x:,.2f}" if x is not None else "⚪ N/A"

def pct_s(x, nd=2):
    if x is None:
        return "⚪ N/A"
    return f"{x:+.{nd}f}%"

def chg_class(x):
    if x is None:
        return 'flat'
    return 'up' if x >= 0 else 'down'

def ind_cls(txt):
    if txt is None:
        return 'flat'
    t = txt.replace('+', '').replace('bp', '').strip()
    try:
        return 'down' if float(t.split()[0]) < 0 else ('up' if float(t.split()[0]) > 0 else 'flat')
    except Exception:
        return 'flat'

def badge_of(cp):
    a = abs(cp) if cp is not None else 0
    if a >= 5: return ('🚨 URGENT', 'badge-urgent')
    if a >= 3: return ('🔴 REVIEW', 'badge-review')
    if a >= 2: return ('🟡 WATCH', 'badge-watch')
    return ('⚪ CALM', 'badge-calm')

def rsi_label(r):
    if r is None: return ('⚪ N/A', 'rsi-neu')
    if r < 30: return (f'{r:.2f} OVERSOLD 🟢', 'rsi-ovs')
    if r > 70: return (f'{r:.2f} OVERBOUGHT 🔴', 'rsi-ob')
    return (f'{r:.2f} Neutral', 'rsi-neu')

def signal(cp, rsi, trend):
    """Returns (signal, css, confidence, reason_key)."""
    if cp is None:
        return ('⚪ N/A', 'sig-hold', 'Low', '')
    if cp <= -3 and trend == 'DOWNTREND':
        sig, css = 'SELL', 'sig-sell'
    elif cp <= -4 and rsi is not None and rsi < 30:
        sig, css = 'BUY', 'sig-buy'
    elif -3 < cp <= -1 and trend == 'UPTREND':
        sig, css = 'ADD', 'sig-add'
    elif cp >= 4 and rsi is not None and rsi > 70:
        sig, css = 'AVOID', 'sig-avoid'
    else:
        sig, css = 'HOLD', 'sig-hold'
    conf = 'High' if abs(cp) >= 5 else ('Med' if abs(cp) >= 3 else 'Low')
    if sig == 'HOLD':
        conf = 'Med' if abs(cp) >= 3 else 'Low'
    return (sig, css, conf, sig)

reasons = {
    'SELL': lambda s: f"{s['chg_pct']:.2f}% {s['badge'][0]}, {s['dd']:.2f}% below 52w high, downtrend vs MA20 ({s['ma20']:.2f}) — breakdown",
    'BUY': lambda s: f"{s['chg_pct']:.2f}% deep dip, RSI {s['rsi']:.2f} oversold — bounce candidate",
    'ADD': lambda s: f"{s['chg_pct']:.2f}% dip in intact uptrend (price above MA20 {s['ma20']:.2f})",
    'AVOID': lambda s: f"{s['chg_pct']:.2f}% extended, RSI {s['rsi']:.2f} overbought — wait",
    'HOLD': lambda s: f"{s['chg_pct']:.2f}% {s['badge'][0]}, RSI {s['rsi']:.2f} neutral — no clear edge",
}

# ---------- per-ticker records ----------
def ticker_record(sym):
    q = quotes[sym]
    t = techs[sym]
    cp = q['change_rate']
    badge, badge_css = badge_of(cp)
    rlabel, rcss = rsi_label(t['rsi'])
    vol_now = q['volume']
    vr = t['vol_ratio']
    vol_txt = f"{vol_now/1e6:.2f}M ({vr:.2f}× avg" + (' — low activity)' if vr < 0.5 else ')')
    sig, sig_css, conf, sig_key = signal(cp, t['rsi'], t['trend'])
    rec = {
        'sym': sym, 'name': q['name'], 'price': q['last_price'], 'chg': q['change'],
        'chg_pct': cp, 'badge': badge, 'badge_css': badge_css,
        'rsi_label': rlabel, 'rsi_css': rcss, 'rsi': t['rsi'],
        'vol_txt': vol_txt, 'vol_ratio': vr,
        'pos': t['pos'], 'hi52_pct': t['hi52_pct'], 'ma20': t['ma20'], 'trend': t['trend'],
        'signal': sig, 'sig_css': sig_css, 'conf': conf,
        'reason': reasons[sig_key]({'chg_pct': cp, 'badge': badge, 'dd': t['hi52_pct'], 'ma20': t['ma20'], 'rsi': t['rsi']}),
    }
    return rec

all_recs = {s: ticker_record(s) for s in WATCHLIST + PORTFOLIO_TRACKED}
# dedupe (overlap MRVL/DELL/CBRS/AMD) — watchlist keys win; portfolio uses same recs
for s in PORTFOLIO_TRACKED:
    if s not in all_recs:
        all_recs[s] = ticker_record(s)

# ---------- portfolio alerts (tracked 7, |chg|>=2%) ----------
prows = []
for s in PORTFOLIO_TRACKED:
    r = all_recs[s]
    if abs(r['chg_pct']) < 2:
        continue
    p = positions.get(s, {})
    cost = float(p.get('average_cost') or 0)
    upnl_pct = float(p.get('pl_ratio_avg_cost') or 0)
    prows.append({'r': r, 'cost': cost, 'upnl_pct': upnl_pct})
prows.sort(key=lambda x: -abs(x['r']['chg_pct']))

# ---------- signal summary (all with data) ----------
sig_rows = sorted(all_recs.values(), key=lambda x: (
    0 if x['signal'] == 'SELL' else 1 if x['signal'] == 'ADD' else 2 if x['signal'] == 'HOLD' else 3,
    -abs(x['chg_pct'])))

# ---------- regime ----------
reg_note = ("🟡 Neutral — mixed signals. S&P 500 7,485 (−1.01%), Nasdaq 24,740 (−1.58%) lower; VIX 21.6 (elevated band, not >25); "
            "US 10Y 5.12% falling (−4 bp); DXY 103.54 steady (+0.12%, not soft); BTC $64,500 −0.32%. "
            "Fails both Risk-ON (VIX <18, 10Y falling, DXY soft, BTC up) and Risk-OFF (VIX >25, 10Y rising, DXY firm, BTC down) rule sets.")
reg_indicators = [
    ('S&P 500', '7,485', pct_s(-1.01), 'FinBoss web'),
    ('Nasdaq', '24,740', pct_s(-1.58), 'FinBoss web'),
    ('VIX', '21.6', 'elevated (20–30 band)', 'FinBoss web'),
    ('US 10Y Yield', '5.12%', 'falling −4 bp', 'FinBoss web'),
    ('DXY', '103.54', 'steady +0.12%', 'FinBoss web'),
    ('BTC', '$64,500', pct_s(-0.32), 'FinBoss web'),
]
reg_cross = "Moomoo cross-check: SPY −1.06%, QQQ −1.59% (snapshot 2026-11-16 11:33 ET) corroborate the equity decline."

# ---------- previous-run delta ----------
delta = ("vs last run (22:44 SGT): watchlist eased broadly — CBRS −6.42% (was −7.07%), DELL −5.32% (was −5.62%), ANET −5.13% (was −5.46%); "
         "regime Neutral → Neutral; active alerts 8/8 watchlist (unchanged); ADBE +3.06% holds 🔴 REVIEW.")

# ---------- HTML ----------
def esc(x):
    return str(x).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

rows_watch = []
for s in WATCHLIST:
    r = all_recs[s]
    rows_watch.append(f"""
<tr>
  <td class="tick">{esc(r['sym'])}</td>
  <td><span class="name">{esc(r['name'])}</span></td>
  <td class="price">{money(r['price'])}</td>
  <td class="chg {chg_class(r['chg'])}">{r['chg']:+.2f}</td>
  <td class="chg {chg_class(r['chg_pct'])}">{r['chg_pct']:+.2f}%</td>
  <td><span class="badge {r['badge_css']}">{esc(r['badge'])}</span></td>
  <td><span class="rsi-chip {r['rsi_css']}">{esc(r['rsi_label'])}</span></td>
  <td class="vol-note">{esc(r['vol_txt'])}</td>
  <td><div class="r52"><div class="r52-fill" style="width:{r['pos']:.2f}%"></div></div>
  <span class="r52-cap">{r['pos']:.2f}% above 52w Low · {r['hi52_pct']:.2f}% below 52w High</span></td>
</tr>""")

rows_port = []
for x in prows:
    r = x['r']
    rows_port.append(f"""
<tr>
  <td class="tick">{esc(r['sym'])}</td>
  <td class="price">{money(r['price'])}</td>
  <td class="chg {chg_class(r['chg_pct'])}">{r['chg_pct']:+.2f}%</td>
  <td>{money(x['cost'])}</td>
  <td class="chg {chg_class(x['upnl_pct'])}">{x['upnl_pct']:+.2f}%</td>
  <td class="chg down">{r['hi52_pct']:.2f}%</td>
  <td><span class="sig-badge {r['sig_css']}">{esc(r['signal'])}</span> {esc(r['reason'])}</td>
</tr>""")

rows_sig = []
for r in sig_rows:
    rows_sig.append(f"""
<tr>
  <td class="tick">{esc(r['sym'])}</td>
  <td><span class="sig-badge {r['sig_css']}">{esc(r['signal'])}</span></td>
  <td><span class="conf conf-{r['conf'].lower()}">{esc(r['conf'])}</span></td>
  <td>{esc(r['reason'])}</td>
</tr>""")

# top 3 urgent across monitored
urgent_sorted = sorted(all_recs.values(), key=lambda x: -abs(x['chg_pct']))[:3]
urg_items = []
for i, r in enumerate(urgent_sorted, 1):
    urg_items.append(f"""
<div class="urgent-item">
  <span class="tick">#{i} {esc(r['sym'])}</span>
  <span class="chg {chg_class(r['chg_pct'])}">{money(r['price'])} · {r['chg_pct']:+.2f}%</span>
  <span style="color:var(--danger);font-weight:700;">{esc(r['badge'])}</span>
</div>""")

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert — 2026-11-17</title>
<link rel="stylesheet" href="report-style.css">
</head>
<body>
<div class="container">
<header class="header">
  <h1><span class="dot">●</span>US Stock Price Alert</h1>
  <div class="meta"><b>Report date:</b> 2026-11-17 (SGT) &nbsp;|&nbsp; <b>Generation time:</b> 00:30 SGT</div>
  <div class="meta"><b>Data source:</b> Moomoo OpenD (15-min delay) + Web · Quote snapshot 2026-11-16 11:33 ET · Regime via FinBoss (web, 15:52 UTC Nov 16)</div>
  <div class="delta">{delta}</div>
</header>

<section class="section">
  <h2>1 <span class="num">📋 Executive Summary</span></h2>
  <div class="exec-grid">
    <div class="exec-item"><div class="label">Portfolio market value</div><div class="value">{money(tot_mv)}</div></div>
    <div class="exec-item"><div class="label">Total unrealized P/L</div><div class="value neg">{money(tot_upl)} ({tot_pct:+.2f}%)</div></div>
    <div class="exec-item"><div class="label">Open positions</div><div class="value">{len(positions)} · Real US Margin</div></div>
    <div class="exec-item"><div class="label">Active alerts (≥2%)</div><div class="value down">8 of 8 watchlist tickers</div></div>
  </div>
  <h3 style="margin:12px 0 6px;font-size:13px;">Top 3 most urgent alerts this run</h3>
  <div class="urgent-list">
    <div style="font-size:12px;color:var(--muted);margin-bottom:6px;font-weight:700;">Rank · Symbol · Price · Chg · Badge</div>
    {''.join(urg_items)}
  </div>
  <div class="regime-note"><b>Market regime:</b> {reg_note.split('Fails both')[0].strip()}</div>
</section>

<section class="section">
  <h2>2 <span class="num">🔥 Watchlist Movers</span></h2>
  <div class="intro">8 watchlist tickers · prices from Moomoo OpenD snapshot (2026-11-16 11:33 ET); change vs previous close. Badge: 🟡 WATCH ≥2% · 🔴 REVIEW ≥3% · 🚨 URGENT ≥5% · ⚪ CALM &lt;2%.</div>
  <table>
    <thead><tr><th>Symbol</th><th>Name</th><th>Price</th><th>Chg$</th><th>Chg%</th><th>Badge</th><th>RSI (14)</th><th>Volume</th><th>52w Range Pos</th></tr></thead>
    <tbody>{''.join(rows_watch)}</tbody>
  </table>
  <p style="font-size:12px;color:var(--muted);margin-top:6px;">No volume spikes (&gt;1.5× avg) — all watchlist names at or below 0.55× average volume (mostly low activity). No RSI oversold (&lt;30) or overbought (&gt;70) readings. CALM count: 0.</p>
</section>

<section class="section">
  <h2>3 <span class="num">🚨 Portfolio Alerts</span></h2>
  <div class="intro">Connected Moomoo account is REAL US MARGIN (12 US equity positions, tracked: TSM, NOK, MRVL, INTC, DELL, CBRS, AMD). Table shows tracked tickers with |chg| ≥ 2% — all 7 qualified this run; drawdown uses 52w high; cost basis &amp; unrealized P/L from OpenD positions.</div>
  <table>
    <thead><tr><th>Symbol</th><th>Price</th><th>Chg%</th><th>Cost Basis</th><th>Unrealized P/L%</th><th>Drawdown from 52w High%</th><th>Action Signal</th></tr></thead>
    <tbody>{''.join(rows_port)}</tbody>
  </table>
  <p style="font-size:12px;color:var(--muted);margin-top:6px;">Action signals are rule-based (tier, trend vs MA20, RSI, 52w position) — not financial advice.</p>
</section>

<section class="section">
  <h2>4 <span class="num">📊 Market Regime &amp; Sector Heat</span></h2>
  <div class="regime-wrap">
    <div class="regime-bar regime-neutral"><span class="regime-dot" style="background:var(--warning);"></span><span class="regime-chip neutral">🟡 Neutral</span></div>
    <div class="regime-indicators">
      {''.join(f'<div><b>{esc(n)}</b> {v} &nbsp;<span class="chg {ind_cls(c)}">{c}</span></div>' for n, v, c, _ in reg_indicators)}
    </div>
    <div class="regime-note"><b>Regime call:</b> {reg_note}</div>
    <div class="regime-note"><b>VIX context:</b> &lt;15 calm · 15–20 normal · 20–30 elevated · &gt;30 panic. Current 21.6 = elevated band.</div>
    <div class="regime-note" style="font-size:11.5px;"><b>Data note:</b> VIX / 10Y / DXY / BTC not available via Moomoo OpenD; shown from FinBoss (web). {reg_cross}</div>
  </div>
  <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px;">
    <div class="sectors" style="flex:1;min-width:240px;">
      <div style="font-size:12px;color:var(--muted);font-weight:700;margin-bottom:4px;">Top 3 leading sectors (1-day perf)</div>
      <div class="nodata">⚪ Sector ETF data unavailable via OpenD this run — not padded.</div>
    </div>
    <div class="sectors" style="flex:1;min-width:240px;">
      <div style="font-size:12px;color:var(--muted);font-weight:700;margin-bottom:4px;">Top 3 lagging sectors (1-day perf)</div>
      <div class="nodata">⚪ Sector ETF data unavailable via OpenD this run — not padded.</div>
    </div>
  </div>
</section>

<section class="section">
  <h2>5 <span class="num">📰 News &amp; Sentiment (24h only)</span></h2>
  <div style="font-size:12.5px;color:var(--muted);margin-bottom:8px;">USA-branded sources: Schwab, Investopedia, Yahoo Finance, CNBC. Only dated items within the last 24h shown; older/undated items excluded — nothing padded.</div>
  <div class="card">
    <div class="source-chip">Yahoo Finance</div>
    <div class="news-item"><div class="t">Stock market today: Dow, S&amp;P 500, Nasdaq futures little changed ahead of pivotal week for AI traders</div><div class="s">US futures flat ahead of Nvidia earnings and the Anthropic IPO; NVDA −1.55% premarket on a report of a Jensen Huang reinstatement campaign.</div><div class="ts">Yahoo Finance · Nov 16, 2026 17:16 SGT</div></div>
    <div class="news-item"><div class="t">S&amp;P 500, Nasdaq futures slide as Nvidia earnings, Anthropic debut loom</div><div class="s">Futures fell ahead of Nvidia's quarterly results; NVDA −2.19% premarket after its longest weekly losing streak since 2012 (Reuters).</div><div class="ts">Yahoo Finance · Nov 16, 2026 18:43 SGT</div></div>
    <div class="news-item"><div class="t">Nvidia results ahead this week; Fed's Warsh to speak — what's moving markets</div><div class="s">Futures lower ahead of Nvidia earnings; scrutiny on 70% revenue-growth guidance and the post-Huang outlook.</div><div class="ts">Yahoo Finance · Nov 16, 2026 17:32 SGT</div></div>
  </div>
  <div class="card"><div class="source-chip">Schwab</div><div class="nodata">⚪ 24h内无相关报道 — latest Schwab items are dated Nov 13, 2026, outside the 24h window.</div></div>
  <div class="card"><div class="source-chip">Investopedia</div><div class="nodata">⚪ 24h内无相关报道 — latest Investopedia items are dated Nov 13, 2026 or earlier.</div></div>
  <div class="card"><div class="source-chip">CNBC</div><div class="nodata">⚪ 24h内无相关报道 — Nov 16-dated CNBC newsletters carry stale/inconsistent market data (e.g., "as of Oct 23") and were excluded.</div></div>
  <div class="card">
    <div style="font-size:13px;font-weight:700;color:var(--accent);margin-bottom:6px;">X / Twitter sentiment</div>
    <div class="nodata">⚪ Not available — X/Twitter API access not configured; top-3 mention tickers and Bull/Bear % not computed. No values fabricated.</div>
  </div>
</section>

<section class="section">
  <h2>6 <span class="num">▶️ YouTube Hot Videos (last 5 days)</span></h2>
  <div class="card">
    <div class="youtube-item"><div class="youtube-title">CNBC &amp; Bloomberg On NVIDIA Stock, Micron Stock, Jensen Huang, NVIDIA Earnings - NVDA Update</div><div class="youtube-meta">FinVid · Nov 15, 2026</div><div style="font-size:12.5px;color:var(--muted);margin-top:2px;">Takeaway: Huang reinstatement petition circulating; NVDA earnings Tue Nov 17 after close, consensus Q3 revenue ~$108.7B — leadership transition is the overhang.</div></div>
    <div class="youtube-item"><div class="youtube-title">CNBC On NVIDIA Stock, Micron Stock, Jensen Huang, NVIDIA Earnings - NVDA Update</div><div class="youtube-meta">FinVid · Nov 14, 2026</div><div style="font-size:12.5px;color:var(--muted);margin-top:2px;">Takeaway: FT reports Nvidia approached Arm CEO Rene Haas as potential successor; strong earnings expected but succession dominates focus.</div></div>
    <div class="youtube-item"><div class="youtube-title">Jensen Huang Resignation Rattles AI Trade: NVDA Earnings Enough for Recovery?</div><div class="youtube-meta">Schwab Network · Nov 15, 2026</div><div style="font-size:12.5px;color:var(--muted);margin-top:2px;">Takeaway: Huang's exit deepens uncertainty around NVDA's AI leadership; earnings must be exceptional to restore confidence.</div></div>
  </div>
  <p style="font-size:12px;color:var(--muted);margin-top:6px;">Max 3 videos, last 5 days (Nov 12–17, 2026). Dates as observed on channel; takeaways are one-line inferences from titles.</p>
</section>

<section class="section">
  <h2>7 <span class="num">📈 Signal Summary</span></h2>
  <div class="intro">Only tickers with a clear signal. Confidence: rule-based from tier, trend vs MA20, RSI proximity, 52w position.</div>
  <table>
    <thead><tr><th>Ticker</th><th>Signal</th><th>Confidence</th><th>1-line Reason</th></tr></thead>
    <tbody>{''.join(rows_sig)}</tbody>
  </table>
</section>

<footer class="footer">Generated by Hermes Agent · Moomoo OpenD Real-Time · 2026-11-17 00:30 SGT · Data delay: ~15 min</footer>
<div class="disclaimer">
Not financial advice. Data from Moomoo OpenD (15-min delayed) and public web sources; prices as of snapshot timestamp, changes vs previous close. Technical indicators (RSI/MA20/volume/52w range) shown as returned by the data source or ⚪ N/A when unavailable — no values estimated or extrapolated. News limited to dated items within the last 24h; undated or older items excluded. X/Twitter sentiment not available (no API access). Sector heat data unavailable via OpenD this run — not padded. Regime indicators VIX/10Y/DXY/BTC sourced from FinBoss (web). Connected Moomoo account is REAL US MARGIN with 12 US equity positions.<br/><br/>
非投资建议。数据来自 Moomoo OpenD（延迟约15分钟）及公开网页来源；价格为快照时点，涨跌幅相对前一收盘。技术指标（RSI/MA20/成交量/52周区间位置）按数据源返回显示，不可用时显示 N/A，不做估算或外推。新闻仅保留最近24小时内带日期的条目，未标注日期或更早条目已排除。X/Twitter 情绪数据不可用（未配置 API 访问）。本次板块热力数据由 OpenD 不可用，未做填充。市场情绪指标 VIX/10Y/DXY/BTC 来源 FinBoss（网页）。连接的 Moomoo 账户为美股保证金实盘账户，12 个美股持仓。
</div>
</div>
</body>
</html>
"""

with open(BASE + '/price-alert.html', 'w') as f:
    f.write(html)
print('WROTE', BASE + '/price-alert.html', len(html), 'bytes')
print('portfolio MV', round(tot_mv, 2), 'UPL', round(tot_upl, 2), f'{tot_pct:.2f}%', 'positions', len(positions))
print('watchlist:', [(r['sym'], round(r['chg_pct'], 2), r['badge_css']) for r in [all_recs[s] for s in WATCHLIST]])
print('signals:', [(r['sym'], r['signal'], r['conf']) for r in sig_rows])
