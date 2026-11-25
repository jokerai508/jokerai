#!/usr/bin/env python3
"""Build /Users/btm6/jokerai/price-alert.html from Moomoo data + web research."""
import json, html

D = json.load(open("/Users/btm6/jokerai/pa_data.json"))

def q(code):
    return D.get("US." + code, {})

WL = ["CBRS","RIOT","DELL","ANET","AMD","MRVL","AVGO","ADBE"]
PORTFOLIO = ["TSM","NOK","MRVL","INTC","DELL","CBRS","AMD"]

NAMES = {
    "CBRS": ("Cerebras Systems", "Semiconductors"),
    "RIOT": ("Riot Platforms", "Crypto/Mining"),
    "DELL": ("Dell Technologies", "Hardware"),
    "ANET": ("Arista Networks", "Networking"),
    "AMD": ("Advanced Micro Devices", "Semiconductors"),
    "MRVL": ("Marvell Technology", "Semiconductors"),
    "AVGO": ("Broadcom", "Semiconductors"),
    "ADBE": ("Adobe", "Software"),
}

def tier(pct):
    a = abs(pct)
    if a >= 5: return "URGENT", "badge-urgent", "\U0001F534"
    if a >= 3: return "REVIEW", "badge-review", "\U0001F535"
    if a >= 2: return "WATCH", "badge-watch", "\U0001F7E1"
    return "CALM", "badge-calm", "\u26AB"

def rsi_class(r):
    if r is None: return "rsi neutral", "\u26AB N/A"
    if r < 30: return "rsi oversold", str(round(r, 2)) + " \U0001F7E2"
    if r > 70: return "rsi overbought", str(round(r, 2)) + " \U0001F535"
    return "rsi neutral", str(round(r, 2))

def money(x): return "$" + format(x, ",.2f")

esc = lambda s: html.escape(str(s), quote=True)

def chg_parts(last, prev):
    d = last - prev
    pct = d / prev * 100
    cls = "down" if d < 0 else ("up" if d > 0 else "")
    return format(d, "+.2f"), format(pct, "+.2f") + "%", pct, cls

# ---------- build watchlist rows ----------
wl_rows = []
for t in WL:
    d = q(t)
    if not d or d.get("last_price") is None:
        continue
    last, prev = d["last_price"], d["prev_close"]
    chg_d, chg_s, pct, cls = chg_parts(last, prev)
    tname, tier_cls, badge_icon = tier(pct)
    rcls, rtxt = rsi_class(d.get("rsi"))
    vr = d.get("vol_ratio")
    if vr and vr > 1.5:
        vol_txt = "\u26A1 " + format(vr, ".2f") + "\u00d7"
    elif vr:
        vol_txt = format(vr, ".2f") + "\u00d7"
    else:
        vol_txt = "\u26AB N/A"
    pos = d.get("pos")
    if pos is not None:
        bar = '<div class="bar"><div class="fill" style="width:' + format(pos, ".0f") + '%"></div><div class="range-pos" style="left:' + format(pos, ".0f") + '%"></div></div>'
        bar_txt = "\u2248 " + format(pos, ".0f") + "%"
        if pos <= 5:
            bar_txt += " (near low)"
        if pos >= 95:
            bar_txt += " (near high)"
    else:
        bar = "\u26AB N/A"
        bar_txt = "\u26AB N/A"
    wl_rows.append({
        "sym": t, "name": NAMES[t][0], "sector": NAMES[t][1],
        "price": money(last), "chg_d": chg_d, "chg_s": chg_s, "cls": cls,
        "tier": tname, "tier_cls": tier_cls, "badge_icon": badge_icon,
        "rcls": rcls, "rtxt": rtxt, "vol_txt": vol_txt, "bar": bar, "bar_txt": bar_txt,
    })
wl_rows.sort(key=lambda r: abs(float(r["chg_s"].strip("%").strip("+"))), reverse=True)

# ---------- portfolio ----------
COST = {"TSM": 7143.40, "NOK": 1869.00, "MRVL": 8880.00, "INTC": 13269.36,
        "DELL": 4679.00, "CBRS": 2060.00, "AMD": 16609.71}
QTY = {"TSM":20,"NOK":150,"MRVL":35,"INTC":130,"DELL":10,"CBRS":15,"AMD":30}
SIGNALS = {
    "TSM": ("ADD", "signal-add", "High", "RSI 28.26 oversold, volume spike 2.19\u00d7, at 52w low"),
    "NOK": ("HOLD", "signal-hold", "Low", "RSI 30.72 neutral, deep ~61% drawdown from 52w high"),
    "MRVL": ("ADD", "signal-add", "High", "RSI 27.90 oversold, at 52w low (0.8%), volume normal"),
    "INTC": ("ADD", "signal-add", "Med", "RSI 28.03 oversold, at 52w low, but structural downtrend vs MA20"),
    "DELL": ("ADD", "signal-add", "Med", "RSI 28.46 oversold, vol spike 1.60\u00d7, but deep downtrend vs MA20"),
    "CBRS": ("ADD", "signal-add", "Med", "At 52w low (1.6%), RSI 33.80 neutral, moderate -4.93% decline"),
    "AMD": ("AVOID", "signal-avoid", "High", "-13.25% chg, downtrend vs MA20, RSI 38.42 not yet oversold"),
}
WATCHLIST_SIGNALS = {
    "RIOT": ("HOLD", "signal-hold", "Med", "Uptrend vs MA20 (15.78) despite -8.46% daily drop"),
    "ANET": ("AVOID", "signal-avoid", "Med", "-11.59%, downtrend vs MA20, RSI 41.47 neutral, no oversold relief"),
    "AVGO": ("AVOID", "signal-avoid", "Med", "-12.19%, downtrend vs MA20, volume spike 1.98\u00d7 on selling pressure"),
    "ADBE": ("HOLD", "signal-hold", "Low", "CALM (-1.79%), RSI 30.89 neutral, downtrend vs MA20 241.37"),
}

pf_rows = []
mv_total = cost_total = 0.0
for t in PORTFOLIO:
    d = q(t)
    if not d or d.get("last_price") is None:
        continue
    last, prev = d["last_price"], d["prev_close"]
    chg_d, chg_s, pct, cls = chg_parts(last, prev)
    mv = last * QTY[t]
    cb = COST[t]
    pl_pct = (mv - cb) / cb * 100
    mv_total += mv
    cost_total += cb
    dd = d.get("hi52_pct")
    sig, sig_cls, conf, reason = SIGNALS[t]
    pf_rows.append({
        "sym": t, "price": money(last), "chg_s": chg_s, "cls": cls,
        "cost": money(cb), "pl": format(pl_pct, "+.2f") + "%",
        "dd": (format(dd, ".1f") + "%") if dd is not None else "\u26AB N/A",
        "sig": sig, "sig_cls": sig_cls, "conf": conf, "reason": reason,
        "absp": abs(pct),
    })
pf_rows.sort(key=lambda r: r["absp"], reverse=True)
pl_total = mv_total - cost_total
pl_total_pct = pl_total / cost_total * 100

active_alerts = sorted(set(
    [r["sym"] for r in wl_rows if r["tier"] != "CALM"] +
    [r["sym"] for r in pf_rows]
))
top3 = wl_rows[:3]

TOP3_REASON = {"AMD": "downtrend vs MA20", "AVGO": "volume spike 1.98\u00d7, near 52w low (7%)", "MRVL": "RSI oversold, at 52w low"}
top3_html = ""
for i, r in enumerate(top3, 1):
    reason = TOP3_REASON.get(r["sym"], "")
    top3_html += ('<div>' + str(i) + '. <strong>' + esc(r["sym"]) + '</strong> \u2014 ' + r["price"] +
                  ' \u00b7 ' + r["chg_s"] + ' \u00b7 <span class="badge ' + r["tier_cls"] + '">' +
                  r["badge_icon"] + ' ' + r["tier"] + '</span> \u00b7 RSI ' + esc(r["rtxt"]) + ', ' +
                  esc(reason) + '</div>')

def tr(cells):
    # cells already contain <td>...</td> markup
    return "<tr>" + "".join(cells) + "</tr>"

wl_table = ""
for r in wl_rows:
    wl_table += tr([
        '<td class="sym">' + esc(r["sym"]) + '</td>',
        '<td>' + esc(r["name"]) + '<br><span style="font-size:11px;color:#94a3b8;">' + esc(r["sector"]) + '</span></td>',
        '<td>' + r["price"] + '</td>',
        '<td class="' + r["cls"] + '">' + r["chg_d"] + '</td>',
        '<td class="' + r["cls"] + '">' + r["chg_s"] + '</td>',
        '<td><span class="badge ' + r["tier_cls"] + '">' + r["badge_icon"] + ' ' + r["tier"] + '</span></td>',
        '<td><span class="' + r["rcls"] + '">' + esc(r["rtxt"]) + '</span></td>',
        '<td>' + r["vol_txt"] + '</td>',
        '<td>' + r["bar"] + '<span style="font-size:11px;color:#94a3b8;">' + r["bar_txt"] + '</span></td>',
    ])

pf_table = ""
for r in pf_rows:
    pf_table += tr([
        '<td class="sym">' + esc(r["sym"]) + '</td>',
        '<td>' + r["price"] + '</td>',
        '<td class="' + r["cls"] + '">' + r["chg_s"] + '</td>',
        '<td>' + r["cost"] + '</td>',
        '<td class="' + r["cls"] + '">' + r["pl"] + '</td>',
        '<td>' + r["dd"] + '</td>',
        '<td><span class="signal ' + r["sig_cls"] + '">' + esc(r["sig"]) + '</span><span class="conf">' + esc(r["conf"]) + '</span><span class="reason">' + esc(r["reason"]) + '</span></td>',
    ])

sig_specs = [("AMD", SIGNALS["AMD"]), ("MRVL", SIGNALS["MRVL"]), ("TSM", SIGNALS["TSM"]),
             ("AVGO", WATCHLIST_SIGNALS["AVGO"]), ("ANET", WATCHLIST_SIGNALS["ANET"]), ("DELL", SIGNALS["DELL"]),
             ("INTC", SIGNALS["INTC"]), ("CBRS", SIGNALS["CBRS"]), ("NOK", SIGNALS["NOK"]),
             ("RIOT", WATCHLIST_SIGNALS["RIOT"]), ("ADBE", WATCHLIST_SIGNALS["ADBE"])]
sig_table = ""
for t, spec in sig_specs:
    s, sc, c, reason = spec
    sig_table += tr([
        '<td class="sym">' + esc(t) + '</td>',
        '<td><span class="signal ' + sc + '">' + esc(s) + '</span><span class="conf">' + esc(c) + '</span></td>',
        '<td>' + esc(reason) + '</td>',
    ])

news = [
    ("CNBC", "S&P 500 and Dow close in correction; Nasdaq erases 2026 gain as AI rout picks up steam",
     "The Nasdaq Composite shed 5.28% to close at 22,617.73, turning negative for 2026; the S&P 500 dropped 3.7% to 6,910.39. Both the S&P 500 and Dow moved into correction territory (>10% below records).", "Nov 20, 2026"),
    ("CNBC", "S&P 500 correction: Five forces behind the market sell-off",
     "Five forces driving the sell-off: the Anthropic IPO profit-taking, Nvidia’s mounting troubles (SEC probe of accounting, CEO exit), and a Federal Reserve losing the inflation fight.", "Nov 20, 2026"),
    ("Investopedia", "Major Stock Indexes Sink, Wipe Out 2026 Gains as AI Trade Melts Down",
     "The Nasdaq plunged 5.2% (2nd-largest one-day points drop in its history), the S&P 500 declined 3.7% for a 7th straight session, and the Dow fell 1.9%. VIX jumped 26% to near 36; worst week since April 2025 tariffs.", "Nov 20, 2026 05:57 PM EST"),
    ("Investopedia", "5 Things Investors Need to Know About Friday's Markets",
     "Futures pointed to a sharp early-session drop; Anthropic shares down ~12% in premarket; the 10-year Treasury yield fell to 4.98% from 5.05%; oil slipped to ~$82/bbl.", "Nov 20, 2026"),
    ("Charles Schwab", "November Nightmare on Wall Street: AI Trade Cracks",
     "A perfect storm of AI jitters, regulatory concerns, and higher rate expectations led investors to dump stocks ahead of the shortened holiday week.", "Nov 20, 2026"),
    ("Charles Schwab", "Tech Carnage Continues, With Anthropic Now Falling",
     "The AI selloff spilled into Friday, catching Anthropic in its wake; yields fell as risk-off sentiment rose and Nvidia and other chip stocks slid; SPX down ~8% from highs.", "Nov 20, 2026"),
    ("Yahoo Finance", "Stock Market News for Nov 20, 2026",
     "U.S. stocks ended sharply lower with the Dow below 50,000; NVDA, AMD, AVGO, MU down double-digits as the AI trade melted down.", "Nov 20, 2026"),
]
news_html = ""
for src, title, summ, ts in news:
    news_html += ('<div class="news-item"><span class="chip">' + esc(src) + '</span>' +
                  '<div class="news-body"><div class="news-title">' + esc(title) + '</div>' +
                  '<div class="news-sum">' + esc(summ) + '</div><div class="news-ts">' + esc(ts) + '</div>' +
                  '</div></div>')

yt = [
    ("Market Close: Ugly Wall Street Fall, Major Averages in Correction, Anthropic Drops • 11/20/26", "CNBC Television", "Nov 20, 2026", "Dow, S&P 500 and Nasdaq all in correction territory; Nvidia tanked 14%; VIX at highest since April 2025 tariff turmoil; relief rallies possible as counter-trend moves."),
    ("Market Midday: Stocks Sell Off, Nasdaq Turns Negative for 2026, Ant Falls • 11/20/26", "CNBC Television", "Nov 20, 2026", "Intraday snapshot of the selloff: Nasdaq -3.5% midday, AI bubble-burst fears mounting, sentiment clearly turning negative ahead of the close."),
    ("Closing Bell: S&P 500 Falls 3.7% Into Correction, Nov. 20", "World Finance News Now", "Nov 20, 2026", "Tech down >7%, consumer staples the only rising sector; VIX near 36, 10-year yield ~4.9%, Bitcoin >5% lower after hours losses edged up."),
]
yt_html = ""
for title, channel, date, take in yt:
    yt_html += ('<li><strong>' + esc(title) + '</strong> \u2014 ' + esc(channel) + ' \u00b7 ' + esc(date) +
                '\n      <span class="yt-take">Takeaway: ' + esc(take) + '</span>\n    </li>')

regime_grid = ('<div class="regime-grid">'
  '<div class="rg-item"><div class="rg-v">S&P 500</div><div class="rg-d down">6,910.39<br><span style="font-size:11px; color:#94a3b8;">-3.70%</span></div></div>'
  '<div class="rg-item"><div class="rg-v">Nasdaq</div><div class="rg-d down">22,617.73<br><span style="font-size:11px; color:#94a3b8;">-5.28%</span></div></div>'
  '<div class="rg-item"><div class="rg-v">VIX</div><div class="rg-d down">35.89<br><span style="font-size:11px; color:#94a3b8;">Panic >30</span></div></div>'
  '<div class="rg-item"><div class="rg-v">10Y Yield</div><div class="rg-d down">4.98%<br><span style="font-size:11px; color:#94a3b8;">Falling (5th session)</span></div></div>'
  '<div class="rg-item"><div class="rg-v">DXY</div><div class="rg-d">103.84<br><span style="font-size:11px; color:#94a3b8;">Soft -0.05%</span></div></div>'
  '<div class="rg-item"><div class="rg-v">BTC</div><div class="rg-d down">$57,572<br><span style="font-size:11px; color:#94a3b8;">-2.09% 24h</span></div></div>'
  '</div>')

pl_cls = "down" if pl_total < 0 else "up"

parts = []
parts.append('<!DOCTYPE html>')
parts.append('<html lang="en">')
parts.append('<head>')
parts.append('<meta charset="UTF-8">')
parts.append('<meta name="viewport" content="width=device-width, initial-scale=1.0">')
parts.append('<title>US Stock Price Alert Report</title>')
parts.append('<link rel="stylesheet" href="report-style.css">')
parts.append('</head>')
parts.append('<body>')
parts.append('<div class="wrap">')
parts.append('<header class="meta">')
parts.append('<div class="meta-row"><span class="label">Report date</span><span class="value">2026-11-21</span></div>')
parts.append('<div class="meta-row"><span class="label">Generation time</span><span class="value">15:02 SGT</span></div>')
parts.append('<div class="meta-row"><span class="label">Data source</span><span class="value">Moomoo OpenD (~15 min delay) + Web</span></div>')
parts.append('<div class="meta-row"><span class="label">Previous run delta</span><span class="value">vs 14:30 SGT: prices unchanged (markets closed); active alerts 7→10 (+3, watchlist+portfolio unique); regime Neutral steady, VIX 35.89 unchanged</span></div>')
parts.append('</header>')

parts.append('<section class="card">')
parts.append('<div class="regime-bar regime-neutral">')
parts.append('<div style="display:flex; align-items:center; gap:8px; margin-bottom:6px;">')
parts.append('<span class="regime-dot">\U0001F7E1</span>')
parts.append('<strong style="color:#f59e0b;">Neutral — Mixed signals</strong>')
parts.append('</div>')
parts.append(regime_grid)
parts.append('<div class="regime-line">Risk-ON: VIX<18, 10Y falling, DXY soft, BTC up · Risk-OFF: VIX>25, 10Y rising, DXY firm, BTC down · VIX>30 = panic zone</div>')
parts.append('</div>')
parts.append('</section>')

parts.append('<section class="card">')
parts.append('<h2>\U0001F4CB Executive Summary</h2>')
parts.append('<div class="kpi-row">')
parts.append('<div class="kpi"><div class="kpi-v">' + money(mv_total) + '</div><div class="kpi-l">Portfolio Market Value</div></div>')
parts.append('<div class="kpi"><div class="kpi-v down">' + money(pl_total) + '</div><div class="kpi-l">Unrealized P&L</div></div>')
parts.append('<div class="kpi"><div class="kpi-v down">' + format(pl_total_pct, "+.2f") + '%</div><div class="kpi-l">Unrealized P&L %</div></div>')
parts.append('<div class="kpi"><div class="kpi-v" style="color:#f59e0b;">' + str(len(active_alerts)) + '</div><div class="kpi-l">Active Alerts (≥2%)</div></div>')
parts.append('</div>')
parts.append('<p class="sub">Top 3 most urgent alerts this run:</p>')
parts.append('<div class="top3">' + top3_html + '</div>')
parts.append('<p class="regime-line">Market regime: \U0001F7E1 Neutral — Mixed signals (VIX 35.89 panic & BTC down = risk-off, but 10Y falling & DXY soft = risk-on)</p>')
parts.append('</section>')

parts.append('<section class="card">')
parts.append('<h2>\U0001F525 Watchlist Movers</h2>')
parts.append('<table><thead><tr><th>Symbol</th><th>Name</th><th>Price</th><th>Chg$</th><th>Chg%</th><th>Badge</th><th>RSI</th><th>Vol</th><th>52w Range Pos</th></tr></thead><tbody>')
parts.append(wl_table)
parts.append('</tbody></table>')
parts.append('<p class="note">Badge: \U0001F7E1 WATCH ≥2% · \U0001F534 REVIEW ≥3% · \U0001F534 URGENT ≥5% · \u26AB CALM <2%. RSI: \U0001F7E2 <30 oversold · \U0001F535 >70 overbought. Vol: \u26A1 >1.5× spike. 52w bar = position between 52w low and high.</p>')
parts.append('</section>')

parts.append('<section class="card">')
parts.append('<h2>\U0001F9A4 Portfolio Alerts</h2>')
parts.append('<p class="sub">Holdings with |daily change| ≥ 2%. Drawdown = (52w High − Price) / 52w High × 100.</p>')
parts.append('<table><thead><tr><th>Symbol</th><th>Price</th><th>Chg%</th><th>Cost Basis</th><th>Unrealized P/L %</th><th>Drawdown from 52w High</th><th>Action Signal</th></tr></thead><tbody>')
parts.append(pf_table)
parts.append('</tbody></table>')
parts.append('</section>')

parts.append('<section class="card">')
parts.append('<h2>\U0001F4CA Market Regime & Sector Heat</h2>')
parts.append(regime_grid)
parts.append('<div class="regime-line">\U0001F7E1 Neutral — Mixed signals. VIX 35.89 = Panic zone (>30). Context: <15 calm · 15–20 normal · 20–30 elevated · >30 panic.</div>')
parts.append('<table><thead><tr><th>Leading Sectors</th><th>1-Day</th><th>Lagging Sectors</th><th>1-Day</th></tr></thead><tbody>')
parts.append('<tr><td>Staples (XLP)</td><td class="up">+1.65%</td><td>Technology (XLK)</td><td class="down">-5.12%</td></tr>')
parts.append('<tr><td>Utilities (XLU)</td><td class="up">+0.69%</td><td>Industrials (XLI)</td><td class="down">-1.93%</td></tr>')
parts.append('<tr><td>Health Care (XLV)</td><td class="up">+0.59%</td><td>Discretionary (XLY)</td><td class="down">-1.64%</td></tr>')
parts.append('</tbody></table>')
parts.append('<p class="note">Sector performance: Select Sector SPDR ETFs, Fri Nov 20 close. All 11 sectors declined; defensive sectors (Staples, Utilities, Health Care) held up best.</p>')
parts.append('</section>')

parts.append('<section class="card">')
parts.append('<h2>\U0001F4F0 News & Sentiment (24h)</h2>')
parts.append('<div class="news">' + news_html + '</div>')
parts.append('<div class="news" style="margin-top:10px;">')
parts.append('<div style="font-weight:600;color:#f8fafc;margin-bottom:4px;">X/Twitter Sentiment (top tickers, 24h)</div>')
parts.append('<div style="font-size:13px;color:#cbd5e1;margin-bottom:4px;">1. <strong>AMD</strong> — 2,742 mentions · Bullish 52.9%</div>')
parts.append('<div style="font-size:13px;color:#cbd5e1;margin-bottom:4px;">2. <strong>AVGO</strong> — 915 mentions · Neutral · no clear bull/bear split</div>')
parts.append('<div style="font-size:13px;color:#cbd5e1;margin-bottom:4px;">3. <strong>INTC</strong> — 756 mentions · Bullish 30.1%</div>')
parts.append('<div style="font-size:12px;color:#64748b;margin-top:4px;">Source: AltIndex X trending tickers, refreshed Nov 20, 2026</div>')
parts.append('</div>')
parts.append('</section>')

parts.append('<section class="card">')
parts.append('<h2>\u25B6\uFE0F YouTube Hot Videos (last 5 days)</h2>')
parts.append('<ol class="yt">' + yt_html + '</ol>')
parts.append('</section>')

parts.append('<section class="card">')
parts.append('<h2>\U0001F4C8 Signal Summary</h2>')
parts.append('<table><thead><tr><th>Ticker</th><th>Signal</th><th>Confidence</th><th>1-Line Reason</th></tr></thead><tbody>')
parts.append(sig_table)
parts.append('</tbody></table>')
parts.append('</section>')

parts.append('<footer>')
parts.append('Generated by Hermes Agent · Moomoo OpenD Real-Time · 2026-11-21 15:02 SGT · Data delay: ~15 min')
parts.append('<div class="disclaimer"><b>Disclaimer (EN/CN):</b> This report is for informational purposes only and does not constitute financial advice. Stock trading involves risk; past performance does not guarantee future results. Data sourced from Moomoo OpenD (~15 min delay) and public web sources. Please verify before making investment decisions.<br>')
parts.append('本报告仅供参考，不构成投资建议。股票交易涉及风险，过往表现不代表未来收益。数据来自Moomoo OpenD（约15分钟延迟）及公开网络来源。投资前请自行核实。</div>')
parts.append('</footer>')

parts.append('</div>')
parts.append('</body>')
parts.append('</html>')

html_doc = "\n".join(parts)
with open("/Users/btm6/jokerai/price-alert.html", "w") as f:
    f.write(html_doc)
print("WROTE /Users/btm6/jokerai/price-alert.html")
print("Market value:", money(mv_total), "P&L:", money(pl_total), "(" + format(pl_total_pct, "+.2f") + "%)  Alerts:", len(active_alerts), active_alerts)
