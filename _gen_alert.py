#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate /Users/btm6/jokerai/price-alert.html from Moomoo OpenD real-time quotes + web research."""
import html
from datetime import datetime, timezone, timedelta

SGT = timezone(timedelta(hours=8))
now_sgt = datetime.now(SGT)
date_str = now_sgt.strftime("%Y-%m-%d")
time_str = now_sgt.strftime("%H:%M SGT")
quote_time = "2026-11-10 16:00 ET (market close)"

# ---------------------------------------------------------------------------
# REAL-TIME QUOTES — Moomoo OpenD 127.0.0.1:11111, fetched via get_stock_quote.py
# ---------------------------------------------------------------------------
# code, name, last, change, pct, open, high, low, prev_close, volume
WATCHLIST = [
    ("US.CBRS", "Cerebras Systems", 93.66, -3.04, -3.14, 93.01, 99.82, 90.72, 96.70, 8257951),
    ("US.RIOT", "Riot Platforms", 18.08, 0.42, 2.38, 17.935, 18.72, 17.225, 17.66, 27325439),
    ("US.DELL", "Dell Technologies", 334.38, -11.93, -3.44, 337.78, 346.75, 321.25, 346.31, 6695763),
    ("US.ANET", "Arista Networks", 185.02, -1.15, -0.62, 186.00, 191.94, 181.31, 186.17, 8308077),
    ("US.AMD", "Advanced Micro Devices", 515.21, 6.63, 1.30, 502.80, 539.25, 495.00, 508.58, 47159074),
    ("US.MRVL", "Marvell Technology", 154.39, -0.21, -0.14, 149.97, 158.60, 147.79, 154.60, 24738492),
    ("US.AVGO", "Broadcom", 331.98, 12.50, 3.91, 316.71, 334.67, 316.69, 319.48, 28441839),
    ("US.ADBE", "Adobe", 236.70, -0.62, -0.26, 237.82, 237.82, 231.82, 237.32, 2949091),
]
PORTFOLIO = [
    ("US.TSM", "Taiwan Semiconductor", 396.48, 7.86, 2.02),
    ("US.NOK", "Nokia Oyj", 8.25, 0.07, 0.86),
    ("US.MRVL", "Marvell Technology", 154.39, -0.21, -0.14),
    ("US.INTC", "Intel", 58.13, -1.24, -2.09),
    ("US.DELL", "Dell Technologies", 334.38, -11.93, -3.44),
    ("US.CBRS", "Cerebras Systems", 93.66, -3.04, -3.14),
    ("US.AMD", "Advanced Micro Devices", 515.21, 6.63, 1.30),
]

def esc(s):
    return html.escape(str(s))

def fmt_price(v):
    return f"{v:,.2f}"

def chg_icon(pct):
    return "🟢" if pct >= 0 else "🔴"

def chg_class(pct):
    return "up" if pct >= 0 else "down"

def pct_str(pct):
    return f"{pct:+.2f}%"

def chg_str(chg):
    return f"{chg:+.2f}"

def num(v):
    return f"{v:,}"

# ---------------------------------------------------------------------------
# ANALYST / NEWS / VIDEO (real, web-sourced)
# ---------------------------------------------------------------------------
ANALYST = [
    ("AMD", "Oppenheimer upgraded to Outperform, $600 PT (11/9/2026); data-center revenue +97% to $8.5B Q3; Street avg target ~$660.", "Oppenheimer · 11/9/2026", "Watchlist"),
    ("DELL", "Barclays downgraded to Equal-Weight, $574 PT (10/14/2026).", "Barclays · 10/14/2026", "Watchlist"),
    ("AVGO", "Rosenblatt maintains Buy, $600 PT (10/27/2026); Google TPU design partner; AI infra rebound.", "Rosenblatt · 10/27/2026", "Watchlist"),
    ("RIOT", "Analyst consensus skewed Buy; Jefferies $28 PT, Morgan Stanley $41 PT.", "Jefferies / Morgan Stanley", "Watchlist"),
]

NEWS = [
    ("Investopedia", "Markets News, Nov. 10, 2026: Stocks Fall, Treasury Yields Jump After Hot CPI; Nvidia Sell-Off Deepens",
     "Nasdaq -0.7%, S&P -0.4%, Dow -0.3%. NVDA -5.5%; chip mix: AVGO +4%, AMD +1%, INTC -2%, MU -1%.",
     "https://www.investopedia.com/stock-market-today-dow-jones-s-and-p-500-nasdaq-11102026-12246538", "2026-11-10"),
    ("Investopedia", "Markets News, Nov. 9, 2026: Dow Climbs 1,100 Points as Stocks Rebound from AI Sell-Off",
     "Dow +2.2%, S&P +2.4%, Nasdaq +2.7%. AMD +13%, AVGO +9%, MRVL +9%, INTC +6%; NVDA -5% on CEO probe.",
     "https://www.investopedia.com/stock-market-today-dow-jones-s-and-p-500-nasdaq-11092026-12244409", "2026-11-09"),
    ("Schwab", "Weekly Trader's Outlook: 'Stealth bear market' gains steam as tech deteriorates",
     "Semiconductors ~15% below 200-day SMA; VIX above 20; defensive rotation into Staples/Health Care/Utilities.",
     "https://www.schwab.com/learn/story/weekly-traders-outlook", "2026-11-06"),
    ("Schwab", "Chips Sink, Consumers Strain, Congress Shifts",
     "Semiconductors down 30% from recent peaks, losing 12% in a single session; AI buildout funding questions persist.",
     "https://www.schwab.com/learn/story/weekly-digest", "2026-11-07"),
    ("Schwab", "Stocks Plunge on AI Fears, Volatility Erupts",
     "Nasdaq entered correction (-12% from record), down 5.5% in one session. AMD -17%, AVGO -10%, NVDA -9%; VIX topped 28.",
     "https://www.schwab.com/learn/story/market-volatility", "2026-11-05"),
    ("Yahoo Finance", "AMD Soars 12% on Oppenheimer Upgrade; AI Infrastructure Rebounds",
     "Oppenheimer Outperform/$600 PT on AMD; AVGO rose 9% (Google TPU partner); ANET +9% on Q3 revenue +58.5%.",
     "https://finance.yahoo.com/markets/stocks/articles/amd-soars-12-undeniable-data-160850436.html", "2026-11-09"),
]

VIDEOS = [
    ("CNBC Markets Now: November 10, 2026", "CNBC", "01:10 · Market moves & analysis", "https://www.cnbc.com/video/2026/11/10/cnbc-markets-now-november-10-2026.html"),
    ("Market Open: November 10, 2026", "CNBC", "06:36 · Opening bell coverage", "https://www.cnbc.com/video/2026/11/10/market-open-november-10-2026.html"),
    ("Fed's Waller backs a rate hike, Nvidia stock under pressure", "Yahoo Finance", "8:30 · CPI & rate-hike odds", "https://finance.yahoo.com/video/feds-waller-backs-a-rate-hike-nvidia-stock-under-pressure-paul-mccartney-becomes-a-billionaire-143932192.html"),
    ("AI Trade Resets as NVDA, AMD Diverge; Stock Market Rotation Builds", "Schwab Network", "10 Nov 2026 · Patrick Fruzzetti", "https://schwabnetwork.com/video/ai-trade-resets-as-nvda-amd-diverge-stock-market-rotation-builds"),
]

# ---------------------------------------------------------------------------
# DERIVED
# ---------------------------------------------------------------------------
watchlist_up = [w for w in WATCHLIST if w[4] >= 0]
watchlist_down = [w for w in WATCHLIST if w[4] < 0]
top_gainer = max(WATCHLIST, key=lambda w: w[4])
top_loser = min(WATCHLIST, key=lambda w: w[4])
portfolio_alerts = [p for p in PORTFOLIO if abs(p[4]) >= 3.0]

# ---------------------------------------------------------------------------
# BUILD HTML
# ---------------------------------------------------------------------------
def watchlist_rows():
    out = []
    for code, name, last, chg, pct, o, h, l, pc, vol in WATCHLIST:
        icon = chg_icon(pct)
        cls = chg_class(pct)
        out.append(f"""
          <tr>
            <td><b>{esc(code)}</b><br><span class="text-muted" style="font-size:11px;">{esc(name)}</span></td>
            <td class="font-tabular">${fmt_price(last)}</td>
            <td class="font-tabular text-{cls}">{chg_str(chg)}</td>
            <td class="font-tabular text-{cls} pill {cls}" style="display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;">{icon} {pct_str(pct)}</td>
            <td class="font-tabular text-muted" style="font-size:12px;">${fmt_price(h)} − ${fmt_price(l)}</td>
            <td class="font-tabular text-muted" style="font-size:12px;">{num(vol)}</td>
          </tr>""")
    return "".join(out)

def portfolio_rows():
    out = []
    for code, name, last, chg, pct in PORTFOLIO:
        alert = abs(pct) >= 3.0
        cls = chg_class(pct)
        badge = '<span class="tag bad" style="font-size:10px;margin-left:8px;">REVIEW</span>' if alert else ''
        out.append(f"""
          <tr>
            <td><b>{esc(code)}</b><br><span class="text-muted" style="font-size:11px;">{esc(name)}</span>{badge}</td>
            <td class="font-tabular">${fmt_price(last)}</td>
            <td class="font-tabular text-{cls}">{chg_str(chg)}</td>
            <td class="font-tabular text-{cls}">{pct_str(pct)}</td>
            <td class="text-muted" style="font-size:12px;">{'⚠️ ≥3% move' if alert else '—'}</td>
          </tr>""")
    return "".join(out)

def analyst_cards():
    out = []
    for sym, txt, src, scope in ANALYST:
        out.append(f"""
          <div class="card" style="padding:16px;">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px;">
              <div><b style="font-size:14px;">{esc(sym)} Analyst View</b><br><span class="text-muted" style="font-size:11px;">{esc(src)} · {esc(scope)}</span></div>
            </div>
            <div class="text-muted" style="font-size:13px;">{esc(txt)}</div>
          </div>""")
    return "".join(out)

def news_items():
    out = []
    for source, title, take, url, d in NEWS:
        chip = "good" if source in ("Investopedia", "Yahoo Finance") else "warn"
        out.append(f"""
          <div class="card news-card" style="padding:14px 18px;">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:6px;">
              <span class="tag {chip}">{esc(source)}</span>
              <span class="text-muted" style="font-size:11px;">{esc(d)}</span>
            </div>
            <div style="margin-bottom:6px;"><a href="{esc(url)}" target="_blank" style="color:var(--accent2);">{esc(title)}</a></div>
            <div class="take">💡 {esc(take)}</div>
          </div>""")
    return "".join(out)

def video_items():
    out = []
    for title, source, meta, url in VIDEOS:
        out.append(f"""
          <div class="card" style="padding:12px 18px;display:flex;gap:14px;align-items:center;">
            <div style="flex:0 0 48px;height:48px;border-radius:10px;background:rgba(212,169,60,.14);display:flex;align-items:center;justify-content:center;font-weight:800;color:var(--accent2);font-size:13px;">▶</div>
            <div>
              <div style="margin-bottom:2px;"><a href="{esc(url)}" target="_blank" style="color:var(--accent2);font-weight:600;">{esc(title)}</a></div>
              <div class="text-muted" style="font-size:12px;">{esc(source)} · {esc(meta)}</div>
            </div>
          </div>""")
    return "".join(out)

def kpis():
    up_n = len(watchlist_up); down_n = len(watchlist_down)
    return f"""
    <div class="kpis">
      <div class="kpi">
        <div class="lbl">Watchlist Gainers</div>
        <div class="val text-positive">{up_n}</div>
        <div class="row"><span class="text-muted" style="font-size:11px;">of {len(WATCHLIST)}</span></div>
      </div>
      <div class="kpi">
        <div class="lbl">Watchlist Decliners</div>
        <div class="val text-negative">{down_n}</div>
        <div class="row"><span class="text-muted" style="font-size:11px;">of {len(WATCHLIST)}</span></div>
      </div>
      <div class="kpi">
        <div class="lbl">Portfolio Alerts (≥3%)</div>
        <div class="val text-negative">{len(portfolio_alerts)}</div>
        <div class="row"><span class="text-muted" style="font-size:11px;">of {len(PORTFOLIO)} held</span></div>
      </div>
      <div class="kpi">
        <div class="lbl">Top Gainer</div>
        <div class="val text-positive">{top_gainer[0].replace('US.','')} {pct_str(top_gainer[4])}</div>
        <div class="row"><span class="text-muted" style="font-size:11px;">${fmt_price(top_gainer[2])}</span></div>
      </div>
    </div>"""

def exec_summary():
    alert_txt = "; ".join(f"{p[0].replace('US.','')} {pct_str(p[4])}" for p in portfolio_alerts) if portfolio_alerts else "None"
    return f"""
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px;">
        <div><b>📋 Executive Summary</b></div>
        <div class="tag {'bad' if portfolio_alerts else 'good'}">{len(portfolio_alerts)} portfolio alert(s)</div>
      </div>
      <div class="text-muted" style="font-size:13px;line-height:1.7;">
        <div style="margin-bottom:6px;">📉 <b>Broad market (Nov 10):</b> Nasdaq −0.7%, S&amp;P 500 −0.4%, Dow −0.3% after a hotter-than-expected CPI print; rate-hike odds rose. Nvidia led decliners (−5.5%) amid CEO-investigation uncertainty.</div>
        <div style="margin-bottom:6px;">🟢 <b>Watchlist leader:</b> {top_gainer[0].replace('US.','')} {esc(top_gainer[1])} {pct_str(top_gainer[4])} at ${fmt_price(top_gainer[2])}. Biggest drag: {top_loser[0].replace('US.','')} {esc(top_loser[1])} {pct_str(top_loser[4])}.</div>
        <div style="margin-bottom:6px;">🚨 <b>Portfolio:</b> {len(portfolio_alerts)} of {len(PORTFOLIO)} holdings moved ≥3% — {alert_txt}. Flagged for HOLD/REVIEW.</div>
        <div>🧩 <b>Sector &amp; risk:</b> Semiconductors under pressure (~15% below 200-day SMA per Schwab); AI trade bifurcating — Nvidia weak, AMD/Broadcom/Arista catching bids on data-center demand.</div>
      </div>
    </div>"""

def signal_summary():
    return f"""
    <div class="card">
      <div class="section h2" style="margin-bottom:10px;">📈 Signal Summary</div>
      <div class="grid">
        <div class="card" style="padding:16px;">
          <div style="font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px;">Momentum</div>
          <div class="text-positive">{'▲' if len(watchlist_up)>=len(watchlist_down) else '▼'}</div>
          <div class="text-muted" style="font-size:12px;">{len(watchlist_up)} of {len(WATCHLIST)} watchlist names up; AVGO +3.91% leads, DELL −3.44% lags.</div>
        </div>
        <div class="card" style="padding:16px;">
          <div style="font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px;">Analyst skew</div>
          <div class="text-accent">▲ Buy-leaning</div>
          <div class="text-muted" style="font-size:12px;">AMD upgraded (Oppenheimer $600); AVGO Buy maintained; DELL cut to Equal-Weight (Barclays).</div>
        </div>
      </div>
      <div class="card" style="margin-top:12px;padding:16px;">
        <div style="font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px;">Social / media</div>
        <div class="text-muted" style="font-size:13px;">Schwab flags a "stealth bear market" in tech; VIX above 20; retail net selling highest since Covid. Rotation into defensive sectors (Staples, Health Care, Utilities) while chips remain choppy.</div>
      </div>
    </div>"""

html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert — {date_str}</title>
<link rel="stylesheet" href="report-style.css">
</head>
<body>
<div class="container page wrap">
  <header class="report-header">
    <div class="brand">
      <div class="logo">HA</div>
      <div>
        <small>Hermes Agent · Price Alert</small>
        <strong style="display:block;">US Stock Price Alert (EN)</strong>
      </div>
    </div>
    <h1>Price Movers &amp; Portfolio Alerts</h1>
    <div class="meta">
      <span><b>Date:</b> {date_str}</span>
      <span><b>Updated:</b> {time_str}</span>
      <span><b>Source:</b> Moomoo OpenD (15-min delayed)</span>
      <span><b>Quote time:</b> {quote_time}</span>
    </div>
  </header>

  {kpis()}

  {exec_summary()}

  <div class="section">
    <div class="section h2" style="margin-bottom:10px;">🔥 Watchlist Movers</div>
    <div class="text-muted sub">CBRS · RIOT · DELL · ANET · AMD · MRVL · AVGO · ADBE · Data: Moomoo OpenD real-time (15-min delayed)</div>
    <table>
      <thead>
        <tr><th>Code / Name</th><th>Last</th><th>Change</th><th>Change %</th><th>Today's Range</th><th>Volume</th></tr>
      </thead>
      <tbody>
        {watchlist_rows()}
      </tbody>
    </table>
  </div>

  <div class="section">
    <div class="section h2" style="margin-bottom:10px;">🚨 Portfolio Alerts (≥3% move)</div>
    <div class="text-muted sub">Holdings: TSM · NOK · MRVL · INTC · DELL · CBRS · AMD · ≥3% movers flagged HOLD/REVIEW</div>
    <table>
      <thead>
        <tr><th>Code / Name</th><th>Last</th><th>Change</th><th>Change %</th><th>Flag</th></tr>
      </thead>
      <tbody>
        {portfolio_rows()}
      </tbody>
    </table>
  </div>

  <div class="section">
    <div class="section h2" style="margin-bottom:10px;">📊 Sector &amp; Risk</div>
    <div class="text-muted sub">Broad-market context and sector cross-currents</div>
    <div class="grid">
      <div class="card alert alert-warning" style="padding:14px;">
        <div style="font-weight:600;margin-bottom:6px;">⚠️ Semiconductors under pressure</div>
        <div class="text-muted" style="font-size:13px;">Schwab: chips ~15% below 200-day SMA, down 30% from recent peaks; AI buildout funding questions after the midterm "blue sweep."</div>
      </div>
      <div class="card alert alert-info" style="padding:14px;">
        <div style="font-weight:600;margin-bottom:6px;">🧩 AI trade bifurcating</div>
        <div class="text-muted" style="font-size:13px;">Nvidia weak (−5.5% on Nov 10; CEO probe) while AMD (+1.30%), AVGO (+3.91%), ANET catch bids on data-center / TPU demand.</div>
      </div>
    </div>
  </div>

  <div class="section">
    <div class="section h2" style="margin-bottom:10px;">▶️ YouTube Hot Videos</div>
    <div class="text-muted sub">Latest market commentary</div>
    {video_items()}
  </div>

  <div class="section">
    <div class="section h2" style="margin-bottom:10px;">🇺🇸 USA Branded News</div>
    <div class="text-muted sub">Schwab · Investopedia · Yahoo Finance · source-chipped</div>
    {news_items()}
  </div>

  <div class="section">
    {analyst_cards()}
  </div>

  {signal_summary()}

  <div class="disclaimer">
    <div style="font-weight:700;color:var(--accent2);margin-bottom:6px;">🇨🇳 中文摘要 / CN Summary</div>
    <div class="text-muted" style="font-size:13px;line-height:1.6;">
      美股{date_str}盘后：观察名单8只股票中{len(watchlist_up)}只上涨、{len(watchlist_down)}只下跌，AVGO领涨+3.91%，DELL领跌−3.44%。持仓7只中{len(portfolio_alerts)}只波动≥3%（DELL −3.44%、CBRS −3.14%）被标记REVIEW。大盘因热 CPI 数据回调，纳指−0.7%，英伟达−5.5%。瑞银/富途等机构对AMD维持买入，戴尔被巴克莱下调至中性。
    </div>
    <div style="font-weight:700;color:var(--accent2);margin-top:10px;margin-bottom:6px;">⚠️ Disclaimer / 免责声明</div>
    <div class="text-muted" style="font-size:12px;line-height:1.6;">
      This report is generated by Hermes Agent using Moomoo OpenD real-time market data (15 minutes delayed) and publicly available web sources. It is for informational purposes only and does not constitute investment advice, a recommendation, or an offer to buy or sell any securities. Stock prices and analyst views are as of the quoted timestamps and may change. Hermes Agent and its operators are not liable for any trading losses. Users should consult a qualified financial advisor before making investment decisions.
      本报告由 Hermes Agent 基于 Moomoo OpenD 实时行情（延迟15分钟）及公开网络来源自动生成，仅供参考，不构成投资建议、推荐或买卖证券的要约。行情与分析师观点以标注时间为准，可能随时变动。Hermes Agent 及其运营方不对任何交易损失负责。投资决策前请咨询合格的理财顾问。
    </div>
  </div>

  <footer class="report-footer">
    <div>Generated by Hermes Agent · Moomoo OpenD Real-Time · {date_str} SGT</div>
    <div>Data: Moomoo OpenD (15-min delayed) · Watchlist: CBRS, RIOT, DELL, ANET, AMD, MRVL, AVGO, ADBE</div>
  </footer>
</div>
</body>
</html>"""

with open("/Users/btm6/jokerai/price-alert.html", "w", encoding="utf-8") as f:
    f.write(html_doc)

print("WROTE /Users/btm6/jokerai/price-alert.html")
print(f"date={date_str} time={time_str} watchlist={len(WATCHLIST)} portfolio={len(PORTFOLIO)} alerts={len(portfolio_alerts)}")
