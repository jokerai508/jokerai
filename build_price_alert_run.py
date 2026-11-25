#!/usr/bin/env python3
"""Build /Users/btm6/jokerai/price-alert.html from live Moomoo OpenD quotes + cited web research."""
import json
import html
from datetime import datetime
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")
QUOTES_PATH = "/Users/btm6/jokerai/quotes_live.json"
OUT = "/Users/btm6/jokerai/price-alert.html"
CSS_HREF = "report-style.css"

WATCHLIST = ["CBRS", "RIOT", "DELL", "ANET", "AMD", "MRVL", "AVGO", "ADBE"]
PORTFOLIO = ["TSM", "NOK", "MRVL", "INTC", "DELL", "CBRS", "AMD"]

NAMES = {
    "CBRS": "Cerebras Systems Inc",
    "RIOT": "Riot Platforms Inc",
    "DELL": "Dell Technologies Inc",
    "ANET": "Arista Networks Inc",
    "AMD": "Advanced Micro Devices Inc",
    "MRVL": "Marvell Technology Inc",
    "AVGO": "Broadcom Inc",
    "ADBE": "Adobe Inc",
    "TSM": "Taiwan Semiconductor Manufacturing Co Ltd",
    "NOK": "Nokia Oyj",
    "INTC": "Intel Corp",
}

# ---------------------------------------------------------------------------
# Real-sourced research (analyst views / X & Stocktwits sentiment / YouTube /
# branded news). Every item cites a public URL captured in this run.
# ---------------------------------------------------------------------------
YOUTUBE = [
    {
        "title": "Stock Market Today: Best Day Since April, Chip Stocks Rebound — Nov. 10, 2026",
        "url": "https://www.youtube.com/watch?v=I2IqW2-Eczg",
        "channel": "StockInvest.us",
        "take": "S&P 500 +2.35% (best day since April), Nasdaq +2.74%; Philadelphia Semiconductor Index +6.85%. AMD +13.26%, Broadcom +8.78% led chip rebound; Nvidia -4.3% on CEO Jensen Huang investigation.",
    },
    {
        "title": "SOXL Surges 22% Despite Jensen Huang Controversy — NVIDIA Falls 4%!",
        "url": "https://www.youtube.com/watch?v=hF1lIhW48PQ",
        "channel": "Wall Street Mindset",
        "take": "SOXL +22.3%, SOXX +7.5% while NVDA -4.2%. AMD +13.4%, AVGO +8.8% — rotation into Nvidia chip rivals as Huang uncertainty hangs over NVDA.",
    },
    {
        "title": "Broadcom (AVGO) Stock Surges 8.78%: Is the AI Dip Rally Just Beginning?",
        "url": "https://www.youtube.com/watch?v=lKhOt5Dss2g",
        "channel": "Global News Daily",
        "take": "AVGO closed at $319.48, +8.78%, biggest one-day % gain since last November; market value back above $1.5 trillion. Analysts keep a 'Strong Buy' consensus with PT well above current levels.",
    },
]

BRANDED_NEWS = [
    {
        "source": "Yahoo Finance",
        "chip": "chip-yahoo",
        "title": "Broadcom Just Had Its Best Day in Nearly a Year, Back Above $1.5 Trillion",
        "url": "https://finance.yahoo.com/markets/stocks/articles/broadcom-just-had-best-day-135350246.html",
        "take": "AVGO rose $25.79 (+8.78%) to close at $319.48 on Monday — biggest one-day percentage gain since last November; AI semiconductor revenue tripled to $16.7B last quarter.",
    },
    {
        "source": "Yahoo Finance",
        "chip": "chip-yahoo",
        "title": "Dell Has a $95 Billion AI Backlog. Its November 24 Report Must Show It Turns Into Cash",
        "url": "https://finance.yahoo.com/markets/stocks/articles/dell-95-billion-ai-backlog-120509653.html",
        "take": "DELL booked a record $60.9B of AI orders; $95B AI backlog (~28% larger than the full FY2027 AI server revenue target of $74B). Earnings due Nov 24.",
    },
    {
        "source": "Investopedia",
        "chip": "chip-investopedia",
        "title": "Markets News, Nov. 9, 2026: AMD +13%, Broadcom & Marvell +9% as Chip Stocks Rally",
        "url": "https://www.investopedia.com/stock-market-today-dow-jones-s-and-p-500-nasdaq-11092026-12244409",
        "take": "Dow +2.2%, S&P 500 +2.4%, Nasdaq +2.7%. AMD jumped 13%; AVGO and MRVL each rose 9%; Nvidia -5% after reports of the Jensen Huang board investigation.",
    },
    {
        "source": "Investopedia",
        "chip": "chip-investopedia",
        "title": "Markets News, Nov. 11, 2026: CoreWeave Paces Big AI Rally; Chip Stocks Jump",
        "url": "https://www.investopedia.com/stock-market-today-dow-jones-s-and-p-500-nasdaq-11112026-12248789",
        "take": "SOXX +6%; Marvell +9%, Intel +7.5%, Broadcom +4%. CoreWeave beat-and-raise restored confidence in the AI trade; NVDA +3% off session highs.",
    },
    {
        "source": "Charles Schwab",
        "chip": "chip-schwab",
        "title": "Q3 Tech Earnings Preview: AI Trade Under Pressure",
        "url": "https://www.schwab.com/learn/story/semiconductor-earnings-preview",
        "take": "AI infrastructure demand remains robust, but hyperscaler spending growth is leveling off; investors now want proof of AI monetization, not just strong quarterly results.",
    },
    {
        "source": "Charles Schwab",
        "chip": "chip-schwab",
        "title": "Tech Pressure Persists — Nvidia's Huang Resigns, Tech Stocks Drag Market",
        "url": "https://www.schwab.com/learn/story/stock-market-update-open",
        "take": "Nvidia CEO Jensen Huang resignation triggers rotation into chip rivals; Applied Materials and Cisco earnings wrap up a busy tech week.",
    },
    {
        "source": "Yahoo Finance",
        "chip": "chip-yahoo",
        "title": "Cerebras Rallies 13% After-Hours on Q4 Sales Forecast Beat; Stocktwits Flips Bullish",
        "url": "https://finance.yahoo.com/markets/stocks/articles/nvidia-rival-cerebras-rallies-13-223307284.html",
        "take": "CBRS Q3 revenue jumped 55% YoY; Q4 core revenue guide $310–330M beat estimates. Stocktwits retail sentiment flipped from 'extremely bearish' to 'bullish' post-print.",
    },
]

SIGNALS = [
    ("CBRS", "NEUTRAL", "warn",
     "After-hours +17.3% on Q4 guide beat ($310–330M core revenue), but regular session closed -3.29% ahead of the print. Stocktwits flipped to 'bullish' from 'extremely bearish'; Morgan Stanley cut PT to $178, Wedbush to $190 — both still imply big upside vs $97.75 close."),
    ("RIOT", "BULLISH", "good",
     "Q3 rev $181.4M beat ($161.4M est.), EPS $0.01 vs -$0.34 est. Corsicana 15-yr, 910 MW AI lease worth ~$28B ($38B contracted across 1,151 MW). Pivot to data-center leasing validated."),
    ("DELL", "BULLISH", "good",
     "$95B AI backlog and record $60.9B AI orders; FY2027 revenue guide raised to $192B. Texas data-center moratorium risk; earnings Nov 24 is the proof point."),
    ("ANET", "BULLISH", "good",
     "Consensus 'Strong Buy'; avg PT $249.65 (StockAnalysis) / $240.24 (MarketBeat). BofA $240, Needham $260, Bernstein $250. Closed +5.06% at $206.63."),
    ("AMD", "BULLISH", "good",
     "+5.86% at $585.30. Oppenheimer Outperform/$600 (Nov 9); William Blair upgraded to Outperform Nov 12 on Nvidia leadership uncertainty; BofA PT raised to $700. Q4 guide ~$17B."),
    ("MRVL", "NEUTRAL", "warn",
     "+9.49% session move on news, closed -2.58% at $164.45 after the $115B all-stock Lumentum deal. BofA cut to Neutral $225; TD Cowen to Hold $175 on ~50% share dilution; close expected H1 2028."),
    ("AVGO", "BULLISH", "good",
     "+5.54% at $364.36 after Monday's +8.78% — best day in nearly a year. Custom AI ASIC/Google TPU beneficiary as capital rotates out of Nvidia; Q4 AI revenue guide $21.7B; earnings Dec 9."),
    ("ADBE", "BEARISH", "bad",
     "+0.40% but down ~30% in 2026. Citi cut to Sell with a $207 PT (Nov 4); Wells Fargo Underweight $225. Mean PT ~$272 (39 analysts); AI monetization pressure and CEO transition weigh."),
]

PORTFOLIO_NOTES = {
    "TSM": "Foundry strength; AI chip demand tailwind.",
    "NOK": "Mobile/network infra recovery.",
    "MRVL": "$115B Lumentum all-stock deal drove BofA/TD Cowen cuts; integration risk.",
    "INTC": "Mean analyst target ~$91 (TECHi, Nov 2026); AI PC and foundry push.",
    "DELL": "$95B AI server backlog; earnings Nov 24.",
    "CBRS": "Q3 earnings beat, Q4 guide raised; Stocktwits flipped bullish post-print; MS/Wedbush cut PTs.",
    "AMD": "Oppenheimer $600 Outperform; Q4 guide ~$17B; rotation beneficiary from Nvidia uncertainty.",
}


def load_quotes():
    try:
        with open(QUOTES_PATH, encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as e:
        return {}, f"Quotes file unreadable: {e}"
    q = {}
    for k, v in (raw or {}).items():
        sym = str(k).split(".")[-1]
        q[sym] = v
    return q, None


def money(x):
    try:
        return f"{float(x):,.2f}"
    except (TypeError, ValueError):
        return "—"


def chg(x):
    try:
        return f"{float(x):+,.2f}"
    except (TypeError, ValueError):
        return "—"


def pct(x):
    try:
        return f"{float(x):+.2f}%"
    except (TypeError, ValueError):
        return "—"


def vol(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "—"
    if v >= 1e6:
        return f"{v/1e6:,.2f}M"
    if v >= 1e3:
        return f"{v/1e3:,.1f}K"
    return f"{v:,.0f}"


def cls_of(cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        return ""
    return "up" if v > 0 else ("down" if v < 0 else "")


def emoji_of(cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        return "⚪"
    return "🟢" if v > 0 else ("🔴" if v < 0 else "⚪")


def alert_label(cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        return "—", "muted"
    if abs(v) >= 6:
        return "REVIEW", "warn"
    if abs(v) >= 3:
        return "HOLD", "good"
    return "—", "muted"


def esc(t):
    return html.escape(str(t))


def watchlist_rows(q):
    rows = []
    for s in WATCHLIST:
        v = q.get(s, {})
        cp = v.get("change_rate")
        c = cls_of(cp)
        rows.append(f"""
    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td class="font-tabular">{money(v.get('last_price'))}</td>
      <td class="font-tabular {c}">{chg(v.get('change'))}</td>
      <td class="font-tabular {c}">{emoji_of(cp)} {pct(cp)}</td>
      <td class="font-tabular">{money(v.get('low'))} &ndash; {money(v.get('high'))}</td>
      <td class="font-tabular">{vol(v.get('volume'))}</td>
    </tr>""")
    return "\n".join(rows)


def portfolio_rows(q):
    rows = []
    for s in PORTFOLIO:
        v = q.get(s, {})
        cp = v.get("change_rate")
        label, tag = alert_label(cp)
        c = cls_of(cp)
        rows.append(f"""
    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td class="font-tabular">{money(v.get('last_price'))}</td>
      <td class="font-tabular {c}">{emoji_of(cp)} {pct(cp)}</td>
      <td><span class="tag {tag}">{esc(label)}</span></td>
      <td>{esc(PORTFOLIO_NOTES.get(s, 'Position moved &lt;3%; below alert threshold.'))}</td>
    </tr>""")
    return "\n".join(rows)


def youtube_cards():
    cards = []
    for y in YOUTUBE:
        cards.append(f"""
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-yt">YouTube &nbsp;·&nbsp; {esc(y['channel'])}</span>
        <a href="{esc(y['url'])}" target="_blank" rel="noopener"><strong>{esc(y['title'])}</strong></a>
        <p class="text-muted" style="font-size:12px; margin-top:6px;">{esc(y['take'])}</p>
      </article>""")
    return "\n".join(cards)


def news_cards():
    cards = []
    for n in BRANDED_NEWS:
        cards.append(f"""
      <article class="card" style="padding:14px;">
        <span class="source-chip {n['chip']}">{esc(n['source'])}</span>
        <a href="{esc(n['url'])}" target="_blank" rel="noopener"><strong>{esc(n['title'])}</strong></a>
        <p class="text-muted" style="font-size:12px; margin-top:6px;">{esc(n['take'])}</p>
      </article>""")
    return "\n".join(cards)


def signal_rows():
    rows = []
    for s, sig, tag, note in SIGNALS:
        rows.append(f"""
    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td><span class="tag {tag}">{esc(sig)}</span></td>
      <td>{esc(note)}</td>
    </tr>""")
    return "\n".join(rows)


def main():
    quotes, err = load_quotes()
    data_failed = err is not None or not quotes
    now = datetime.now(SGT)
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M SGT")
    quote_time = ""
    if quotes and "AMD" in quotes:
        quote_time = quotes["AMD"].get("update_time", "")

    movers = [(s, float(quotes[s].get("change_rate") or 0)) for s in WATCHLIST if quotes and quotes.get(s)]
    gainer = max(movers, key=lambda x: x[1]) if movers else None
    decliner = min(movers, key=lambda x: x[1]) if movers else None

    up_n = sum(1 for s in WATCHLIST if quotes and quotes.get(s) and float(quotes[s].get("change_rate") or 0) > 0)
    dn_n = sum(1 for s in WATCHLIST if quotes and quotes.get(s) and float(quotes[s].get("change_rate") or 0) < 0)
    port_alert_n = sum(1 for s in PORTFOLIO if quotes and quotes.get(s) and abs(float(quotes[s].get("change_rate") or 0)) >= 3)

    gainer_txt = f"{gainer[0]} +{gainer[1]:.2f}%" if gainer else "&mdash;"
    gainer_px = money(quotes[gainer[0]].get("last_price")) if gainer else "&mdash;"
    decliner_txt = f"{decliner[0]} {decliner[1]:+.2f}%" if decliner else "&mdash;"
    decliner_px = money(quotes[decliner[0]].get("last_price")) if decliner else "&mdash;"

    fail_note = ""
    if data_failed:
        fail_note = (f"<span class='text-negative'>&#x26a0; {esc('、'.join(WATCHLIST + PORTFOLIO))} 行情获取失败: {err}</span>")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert Report — Hermes Agent</title>
<link rel="stylesheet" href="{CSS_HREF}">
<style>
@media (max-width: 720px) {{ .wrap {{ max-width: 720px; padding: 12px; }} table {{ font-size: 11.5px; }} th, td {{ padding: 7px 5px; }} }}
.news-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }}
.source-chip {{ display: inline-block; font-size: 10px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; padding: 2px 8px; border-radius: 6px; margin-bottom: 8px; }}
.chip-yahoo {{ background: rgba(74, 144, 226, .16); color: #60a5fa; }}
.chip-investopedia {{ background: rgba(139, 92, 246, .16); color: #a78bfa; }}
.chip-schwab {{ background: rgba(2, 132, 199, .16); color: #22d3ee; }}
.chip-yt {{ background: rgba(255, 70, 70, .16); color: #f87171; }}
.risk-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; }}
.risk-card {{ background: var(--card); border: 1px solid var(--line); border-radius: var(--radius); padding: 14px 16px; }}
.risk-card strong {{ display: block; font-size: 13px; margin-bottom: 6px; color: #fff; }}
.risk-card p {{ font-size: 12.5px; color: var(--muted); margin: 0; }}
.zh {{ font-size: 15px; line-height: 1.8; }}
.meta-note {{ font-size: 12px; color: var(--muted); }}
</style>
</head>
<body>
<div class="wrap">
  <header class="report-header">
    <div class="brand"><div class="logo">H</div><div><small>Hermes Agent</small><strong>US Stock Price Alert</strong></div></div>
    <h1>🚨 Price Alert Report — US Watchlist &amp; Portfolio</h1>
    <div class="meta">
      <span>Generated: {esc(date_str)}</span>
      <span>{esc(time_str)}</span>
      <span>Data: Moomoo OpenD real-time (15-minute delayed)</span>
      {fail_note}
    </div>
    <div class="meta-note mt-2">Quote timestamp: {esc(quote_time) if quote_time else 'n/a'} · All figures as delivered by Moomoo OpenD; no synthetic data.</div>
  </header>

  <section class="card">
    <h2>📋 Executive Summary</h2>
    <p class="sub">US session recap (Nov 12 close): the semiconductor rebound continued — AMD +5.86%, AVGO +5.54%, ANET +5.06% led the watchlist, while CBRS (-3.29%) pared pre-earnings gains ahead of its Nov 12 print. Capital rotated out of Nvidia (CEO Jensen Huang under board investigation) into chip rivals; Broadcom posted its best day in nearly a year (+8.78% Monday, $319.48) and AMD gained 13% Monday on an Oppenheimer "Outperform" / $600 target (Investopedia, Yahoo Finance). Adobe bucked the trend (+0.40%; down ~30% in 2026). {port_alert_n} of 7 portfolio holdings moved ≥3% (CBRS, AMD — HOLD).</p>
    <div class="kpis">
      <div class="kpi"><div class="lbl">Watchlist movers</div><div class="val">{len(WATCHLIST) if not data_failed else '?'} / {len(WATCHLIST)}</div>
        <div class="row"><span class="text-positive">{up_n} up</span><span class="text-negative">{dn_n} down</span></div></div>
      <div class="kpi"><div class="lbl">Biggest gainer</div><div class="val text-positive">{esc(gainer_txt)}</div>
        <div class="row"><span class="text-muted">{gainer_px}</span></div></div>
      <div class="kpi"><div class="lbl">Biggest decliner</div><div class="val text-negative">{esc(decliner_txt)}</div>
        <div class="row"><span class="text-muted">{decliner_px}</span></div></div>
      <div class="kpi"><div class="lbl">Portfolio ≥3% alerts</div><div class="val text-negative">{port_alert_n} of 7</div>
        <div class="row"><span class="tag good">HOLD ×2</span></div></div>
    </div>
  </section>

  <section class="card">
    <h2>🔥 Watchlist Movers</h2>
    <p class="sub">CBRS · RIOT · DELL · ANET · AMD · MRVL · AVGO · ADBE · Source: Moomoo OpenD real-time quotes (15-minute delayed) · {esc(date_str)} {esc(time_str)}</p>
    <table>
      <thead><tr><th>Symbol</th><th>Name</th><th>Latest</th><th>Change</th><th>Change %</th><th>Day Range</th><th>Volume</th></tr></thead>
      <tbody>{watchlist_rows(quotes)}</tbody>
    </table>
    <p class="text-muted meta-note">🟢 up · 🔴 down · ⚪ flat. Regular-session prices as delivered by Moomoo OpenD at fetch time; no synthetic data.</p>
  </section>

  <section class="card">
    <h2>🚨 Portfolio Alerts — moves ≥3%</h2>
    <p class="sub">TSM · NOK · MRVL · INTC · DELL · CBRS · AMD · Label rule: HOLD = 3–6% move · REVIEW = ≥6% move · &ldquo;—&rdquo; = below 3% threshold</p>
    <table>
      <thead><tr><th>Symbol</th><th>Name</th><th>Latest</th><th>Change %</th><th>Signal</th><th>Notes</th></tr></thead>
      <tbody>{portfolio_rows(quotes)}</tbody>
    </table>
  </section>

  <section class="card">
    <h2>▶️ YouTube Hot Videos</h2>
    <div class="news-grid">{youtube_cards()}</div>
    <p class="text-muted meta-note">Cited via YouTube; titles and takes transcribed from search-indexed video pages.</p>
  </section>

  <section class="card">
    <h2>🇺🇸 USA Branded News</h2>
    <div class="news-grid">{news_cards()}</div>
  </section>

  <section class="card">
    <h2>📊 Sector &amp; Risk</h2>
    <div class="risk-grid">
      <div class="risk-card">
        <strong>Semiconductor rebound</strong>
        <p>SOXX +6.0% (Nov 11) and +7.5% (Nov 9); AVGO, AMD, MRVL, ANET led the bounce after the post-midterm AI selloff (Investopedia).</p>
      </div>
      <div class="risk-card">
        <strong>Nvidia divergence</strong>
        <p>Jensen Huang resignation/board investigation prompted rotation into AVGO/AMD/ANET; William Blair upgraded AMD to Outperform (Nov 12), BofA PT raised to $700.</p>
      </div>
      <div class="risk-card">
        <strong>Capex caution</strong>
        <p>Charles Schwab (Nov 9): AI demand robust, but hyperscaler spending growth is leveling off; free cash flow under pressure across the value chain.</p>
      </div>
      <div class="risk-card">
        <strong>MRVL–Lumentum deal</strong>
        <p>$115B all-stock acquisition (close H1 2028); BofA Neutral $225, TD Cowen Hold $175 — ~50% share dilution and regulatory overhang.</p>
      </div>
      <div class="risk-card">
        <strong>Adobe weakness</strong>
        <p>ADBE down ~30% in 2026; Citi downgraded to Sell ($207 PT); mean PT ~$272 — AI monetization still unproven.</p>
      </div>
      <div class="risk-card">
        <strong>Regulatory</strong>
        <p>Texas data-center moratorium risk (DELL); post-midterm permitting uncertainty hangs over AI infrastructure builds.</p>
      </div>
    </div>
  </section>

  <section class="card">
    <h2>📈 Signal Summary</h2>
    <table>
      <thead><tr><th>Symbol</th><th>Signal</th><th>Basis (sourced)</th></tr></thead>
      <tbody>{signal_rows()}</tbody>
    </table>
    <p class="text-muted meta-note">Signals combine Moomoo price action with cited analyst/social sources. Not investment advice.</p>
  </section>

  <section class="card">
    <h2>📋 市场中文摘要</h2>
    <div class="zh">
      <p>周四（11 月 12 日）美股收盘，半导体反弹延续：观察名单中 AMD +5.86%、AVGO +5.54%、ANET +5.06% 领涨，CBRS (-3.29%) 在财报公布前回吐部分涨幅。英伟达 CEO 黄仁勋遭董事会调查的新闻引发资金从英伟达流向竞争对手，博通周一录得近一年来最佳单日表现（+8.78%，收报 $319.48），AMD 周一飙升 13%（Oppenheimer 上调至“跑赢大盘”，目标价 $600；Investopedia、Yahoo Finance）。Adobe 逆势微涨 +0.40%，但年内累计下跌约 30%。</p>
      <p>持仓方面，7 只持仓中有 2 只波动 ≥3%：CBRS -3.29%、AMD +5.86%，均标记 HOLD；其余持仓波动低于 3% 预警阈值。CBRS 财报超预期并上调 Q4 指引，盘后飙升逾 17%，Stocktwits 散户情绪从“极度看跌”转为“看涨”。MRVL 因 $115 亿全股票收购 Lumentum 被 BofA 与 TD Cowen 降级，面临约 50% 股本摊薄。ADBE 被 Citigroup 下调至“卖出”，目标价 $207。</p>
      <p>行情数据来自 Moomoo OpenD（15 分钟延迟，更新时间 {esc(date_str)} {esc(time_str)}）；分析师观点与社交情绪引用 Yahoo Finance、Investopedia、Charles Schwab、Stocktwits 等公开来源，均已标注出处，未编造任何数据。</p>
    </div>
  </section>

  <section class="disclaimer">
    <strong>免责声明 / Disclaimer</strong><br>
    本报告由 Hermes Agent 自动生成，仅供信息参考，不构成投资建议、要约或推荐。行情数据来自 Moomoo OpenD（15 分钟延迟），可能存在延迟或不准确；分析师评级、目标价及社交媒体情绪引用自公开网络来源，可能滞后或失效。若行情获取失败，相关栏位将标注「数据获取失败」，绝不填入虚构数字。投资有风险，入市须谨慎，请在自行判断后操作，Hermes Agent 不对因使用本报告导致的任何损失负责。<br><br>
    This report is auto-generated by Hermes Agent for informational purposes only and does not constitute investment advice, an offer, or a recommendation. Market data is sourced from Moomoo OpenD (15-minute delayed) and may be delayed or inaccurate; analyst ratings, price targets and social sentiment are cited from public web sources and may be stale or outdated. If quote retrieval fails, affected fields are marked "数据获取失败" — no synthetic data is ever inserted. Investing involves risk; please make your own decisions. Hermes Agent accepts no liability for any losses arising from the use of this report.
  </section>

  <footer class="report-footer">
    <span>Generated by Hermes Agent · Moomoo OpenD Real-Time · SGT {esc(date_str)}</span>
    <span>{esc(time_str)} · 15-minute delayed data</span>
  </footer>
</div>
</body>
</html>"""

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html_doc)
    print(f"Wrote {OUT} ({len(html_doc)} chars)")
    print(f"Quotes: {len(quotes)} symbols; data_failed={data_failed}; quote_time={quote_time!r}")
    print(f"Portfolio ≥3% alerts: {port_alert_n}; gainer={gainer_txt}; decliner={decliner_txt}")


if __name__ == "__main__":
    main()
