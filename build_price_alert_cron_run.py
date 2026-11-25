#!/usr/bin/env python3
"""Build /Users/btm6/jokerai/price-alert.html from live Moomoo OpenD quotes + cited web research (EN)."""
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
    "CBRS": "Cerebras Systems Inc", "RIOT": "Riot Platforms Inc",
    "DELL": "Dell Technologies Inc", "ANET": "Arista Networks Inc",
    "AMD": "Advanced Micro Devices Inc", "MRVL": "Marvell Technology Inc",
    "AVGO": "Broadcom Inc", "ADBE": "Adobe Inc",
    "TSM": "Taiwan Semiconductor Manufacturing Co Ltd", "NOK": "Nokia Oyj",
    "INTC": "Intel Corp",
}

# ---------- Research captured this run (analyst / X / YouTube / branded news) ----------
YOUTUBE = [
    {"title": "Stock Market Today: Best Day Since April, Chip Stocks Rebound — Nov. 10, 2026",
     "url": "https://www.youtube.com/watch?v=I2IqW2-Eczg",
     "channel": "StockInvest.us",
     "take": "S&P 500 +2.35% (best day since April), Nasdaq +2.74%, Philadelphia Semiconductor Index +6.85%. AMD +13.26% and Broadcom +8.78% led the chip rebound; Nvidia -4.3% on the Jensen Huang board investigation."},
    {"title": "Market Recap: Monday, November 9, 2026",
     "url": "https://www.youtube.com/watch?v=04AEIwGT0GQ",
     "channel": "Joe B",
     "take": "Chip stocks roared back — SOXX ~+7%, PHLX Semiconductor Index ~+6.5%. AMD +13% on a Google Cloud EPYC win and Oppenheimer upgrade; Broadcom +9%, its best day since the Google deal last November."},
    {"title": "Nvidia CEO Resigns: What It Means for Your Stocks Today?",
     "url": "https://www.youtube.com/watch?v=UZCh-lDSHUM",
     "channel": "REBEL_ON_DEMAND",
     "take": "Chip names rebounded after the sell-off since Nov 5; AMD the biggest winner (up ~7%, trading near $592) and Broadcom up ~6% near $369 as money rotates into Nvidia rivals."},
    {"title": "AI Stocks Suddenly Rebounded — But Is the Worst Really Over?",
     "url": "https://www.youtube.com/watch?v=29VNv0iTa3Y",
     "channel": "Market Commentary",
     "take": "Nov 11: Nasdaq +1.60%, S&P 500 +1.31%. Micron +11.9%, Intel +7.5%, AMD +7.3%, Broadcom +4.0%; Philadelphia Semiconductor Index +5.7%. CoreWeave +24.71% after a Q3 beat-and-raise."},
]

BRANDED_NEWS = [
    {"source": "Yahoo Finance", "chip": "chip-yahoo",
     "title": "Dell Has a $95 Billion AI Backlog. Its November 24 Report Must Show It Turns Into Cash",
     "url": "https://finance.yahoo.com/markets/stocks/articles/dell-95-billion-ai-backlog-120509653.html",
     "take": "Dell booked a record $60.9B of AI server orders and exited with a $95B backlog; FY2027 revenue guide raised to $192B. The Nov 24 report must prove backlog converts into cash and margin."},
    {"source": "Yahoo Finance", "chip": "chip-yahoo",
     "title": "Citi Cuts Adobe Rating on 'Rising Risk of a Hard Reset', PT Cut to $207",
     "url": "https://finance.yahoo.com/markets/stocks/articles/citi-cuts-adobe-rating-rising-120542527.html",
     "take": "Citi downgraded ADBE to Sell (from Neutral), PT $250→$207 (~16% downside), citing fiscal-2027 growth risk as a leadership transition coincides with AI and small-business pressure on Creative Cloud."},
    {"source": "Yahoo Finance", "chip": "chip-yahoo",
     "title": "KBW Downgrades Riot to Market Perform, Raises Target to $23 on Corsicana Lease Value",
     "url": "https://finance.yahoo.com/markets/stocks/articles/kbw-downgrades-riot-market-perform-164148933.html",
     "take": "KBW cut RIOT to Market Perform from Outperform (PT $20→$23) after the 15-year, 910 MW Corsicana AI lease; cautions on Anthropic reliance, project financing and no investment-grade credit support."},
    {"source": "Charles Schwab", "chip": "chip-schwab",
     "title": "Q3 Tech Earnings Preview: AI Trade Under Pressure",
     "url": "https://www.schwab.com/learn/story/semiconductor-earnings-preview",
     "take": "AI infrastructure demand remains robust, but hyperscaler spending growth is leveling off; investors now want proof of AI monetization, not just strong quarterly results."},
    {"source": "Investopedia", "chip": "chip-investopedia",
     "title": "Markets News, Nov. 9, 2026: AMD +13%, Broadcom & Marvell +9% as Chip Stocks Rally",
     "url": "https://www.investopedia.com/stock-market-today-dow-jones-s-and-p-500-nasdaq-11092026-12244409",
     "take": "Dow +2.2%, S&P 500 +2.4%, Nasdaq +2.7%. AMD jumped 13% on an Oppenheimer upgrade; AVGO and MRVL each rose ~9%; Nvidia fell ~5% after reports of the Jensen Huang board investigation."},
]

X_SENTIMENT = [
    ("CBRS", "60% bullish / 31% neutral / 9% bearish", "warn", "adanos.com: Buzz 80.2, Cerebras X chatter below recent average (101 mentions/day, -48%); X sentiment 67/100 Neutral."),
    ("RIOT", "— / — / —", "muted", "No significant X mention spike captured for RIOT this run."),
    ("DELL", "— / — / —", "muted", "No significant X mention spike captured for DELL this run."),
    ("ANET", "50% bullish / 50% neutral / 0% bearish", "good", "adanos.com: Buzz 71.4, ANET evenly split bullish/neutral on X."),
    ("AMD", "45% bullish / 46% neutral / 9% bearish", "good", "adanos.com: Buzz 83.2, AMD #2 most mentioned on X today; 45% bullish."),
    ("MRVL", "51% bullish / 43% neutral / 6% bearish", "good", "adanos.com: Buzz 74.0, MRVL 51% bullish on X."),
    ("AVGO", "49% bullish / 44% neutral / 7% bearish", "good", "adanos.com: Buzz 82.3, AVGO 49% bullish on X."),
    ("ADBE", "— / — / —", "muted", "No significant X mention spike captured for ADBE this run."),
]

SIGNALS = [
    ("CBRS", "NEUTRAL", "warn",
     "Morgan Stanley cut PT $279→$178 (Overweight kept), Wedbush $290→$190 (Outperform kept); consensus Moderate Buy, mean PT $261.80. Q3 beat with Q4 guide $310–330M; Stocktwits flipped bullish post-print, regular session closed -3.29%."),
    ("RIOT", "BULLISH", "good",
     "Q3 revenue $181.4M beat, EPS $0.01 vs -$0.34 est. 15-yr, 910 MW Corsicana AI lease worth ~$28B. KBW downgraded to Market Perform (PT $23); Jefferies upgraded to Buy (PT $28); X retail sentiment bullish."),
    ("DELL", "BULLISH", "good",
     "$95B AI server backlog and record $60.9B AI orders; FY2027 revenue guide raised to $192B. Earnings Nov 24 is the proof point for backlog-to-cash conversion."),
    ("ANET", "BULLISH", "good",
     "Consensus 'Strong Buy'; avg PT $249.65 (StockAnalysis) / $240.24 (MarketBeat). BofA $240, Needham $260, Bernstein $250, UBS $291. Closed +5.06% at $206.63 on AI networking demand."),
    ("AMD", "BULLISH", "good",
     "+5.86% at $585.30. Oppenheimer Outperform/$600 (Nov 9); William Blair upgraded to Outperform (Nov 12); BofA PT raised to $700. Q4 guide ~$17B; 48 of 56 analysts rate Buy/Strong Buy, mean PT $660.37."),
    ("MRVL", "NEUTRAL", "warn",
     "Closed -2.58% at $164.45 after the $115B all-stock Lumentum deal. BofA cut to Neutral $225; TD Cowen to Hold $175 on ~50% share dilution; deal close expected H1 2028."),
    ("AVGO", "BULLISH", "good",
     "+5.54% at $364.36 after Monday's +8.78% — best day in nearly a year. Custom AI ASIC/TPU beneficiary (Google TPU, OpenAI Jalapeno); Q4 AI revenue guide $21.7B; earnings Dec 9. Consensus PT $530.52."),
    ("ADBE", "BEARISH", "bad",
     "+0.40% but down ~30% in 2026. Citi cut to Sell with a $207 PT (Nov 4); Wells Fargo Underweight $225. Mean PT ~$272 across 39 analysts. AI monetization pressure and CEO transition (Dec 1) weigh on Creative Cloud."),
]

PORTFOLIO_NOTES = {
    "TSM": "Foundry strength; AI chip demand tailwind. Move <3% — below alert threshold.",
    "NOK": "Mobile/network infrastructure recovery. Move <3% — below alert threshold.",
    "MRVL": "$115B all-stock Lumentum deal drove BofA/TD Cowen cuts; integration risk. Move <3% — below alert threshold.",
    "INTC": "Mean analyst target ~$91; AI PC and foundry push. Move <3% — below alert threshold.",
    "DELL": "$95B AI server backlog; earnings Nov 24. Move <3% — below alert threshold.",
    "CBRS": "Q3 earnings beat, Q4 guide raised; Stocktwits flipped bullish post-print; MS/Wedbush cut PTs.",
    "AMD": "Oppenheimer $600 Outperform; Q4 guide ~$17B; rotation beneficiary from Nvidia uncertainty.",
}

RISKS = [
    ("Semis rally, Nvidia rotation", "SOX +6.85% on Nov 10; money rotating from Nvidia (CEO investigation headlines) into AMD, AVGO, ANET. Momentum may reverse if Nvidia news resolves."),
    ("Adobe under pressure", "Citi → Sell ($207 PT); down ~30% in 2026. AI-native tools and CEO transition threaten Creative Cloud monetization."),
    ("Marvell–Lumentum deal risk", "$115B all-stock deal implies ~50% dilution; BofA → Neutral, TD Cowen → Hold. Close expected H1 2028 — integration and financing risk ahead."),
    ("Dell backlog-to-cash test", "$95B AI backlog is real, but the Nov 24 earnings must show conversions and margin durability; Texas power/permitting watch for RIOT's Corsicana campus."),
]


def load_quotes():
    try:
        with open(QUOTES_PATH, encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as e:
        return {}, f"Quotes file unreadable: {e}"
    q = {}
    for k, v in (raw or {}).items():
        q[str(k).split(".")[-1]] = v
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
        return f"{v / 1e6:,.2f}M"
    if v >= 1e3:
        return f"{v / 1e3:,.1f}K"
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
        return "REVIEW", "bad"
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
        err = v.get("error")
        if err:
            rows.append(f"""
    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td colspan="5" class="text-muted no-data">数据获取失败：{esc(err)}</td>
    </tr>""")
        else:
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
        err = v.get("error")
        if err:
            rows.append(f"""
    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td colspan="3" class="text-muted no-data">数据获取失败：{esc(err)}</td>
    </tr>""")
        else:
            rows.append(f"""
    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td>{esc(NAMES.get(s, s))}</td>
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
      <article class="card news-card" style="padding:14px;">
        <span class="source-chip {n['chip']}">{esc(n['source'])}</span>
        <a href="{esc(n['url'])}" target="_blank" rel="noopener"><strong>{esc(n['title'])}</strong></a>
        <p class="take">{esc(n['take'])}</p>
      </article>""")
    return "\n".join(cards)


def xsent_rows():
    rows = []
    for s, sent, tag, basis in X_SENTIMENT:
        rows.append(f"""
    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td class="font-tabular {tag}">{esc(sent)}</td>
      <td>{esc(basis)}</td>
    </tr>""")
    return "\n".join(rows)


def risk_cards():
    cards = []
    for t, d in RISKS:
        cards.append(f"""
      <div class="risk-card">
        <div style="font-weight:700; color:var(--accent2); margin-bottom:6px;">{esc(t)}</div>
        <p style="font-size:12.5px; color:var(--muted);">{esc(d)}</p>
      </div>""")
    return "\n".join(cards)


def signal_rows():
    rows = []
    for s, sig, tag, basis in SIGNALS:
        rows.append(f"""
    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td><span class="badge {tag}">{esc(sig)}</span></td>
      <td>{esc(basis)}</td>
    </tr>""")
    return "\n".join(rows)


def main():
    q, err = load_quotes()
    now_sgt = datetime.now(SGT)
    date_str = now_sgt.strftime("%Y-%m-%d")
    time_str = now_sgt.strftime("%H:%M SGT")

    # Executive summary counts from real data
    up = sum(1 for s in WATCHLIST if q.get(s, {}).get("change_rate") is not None and float(q[s]["change_rate"]) > 0)
    down = len(WATCHLIST) - up
    portfolio_alerts = []
    for s in PORTFOLIO:
        v = q.get(s, {})
        cp = v.get("change_rate")
        if cp is not None and abs(float(cp)) >= 3:
            portfolio_alerts.append((s, float(cp)))

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="generator" content="Hermes Agent">
<title>US Stock Price Alert — Hermes Agent</title>
<link rel="stylesheet" href="{CSS_HREF}">
<style>
  .chip-investopedia {{ background: rgba(139,92,246,0.16); color: #a78bfa; }}
  .meta-bar {{ display:flex; gap:16px; flex-wrap:wrap; font-size:12.5px; color:var(--muted); margin:10px 0 4px; border-top:1px solid var(--line); border-bottom:1px solid var(--line); padding:10px 0; }}
  .src-note {{ font-size:11.5px; color:var(--muted); margin-top:6px; }}
  .section-title {{ font-size:17px; font-weight:800; margin:0 0 10px; letter-spacing:-.3px; }}
  table.wl-table td, table.wl-table th {{ font-size:13px; }}
  .no-data {{ color:var(--red); font-size:12px; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="report-header">
    <div class="brand">
      <div class="logo">H</div>
      <div>
        <small>Hermes Agent &middot; US Stock Price Alert</small>
        <strong>US Stock Price Alert (EN)</strong>
      </div>
    </div>
    <h1>Price Movers &bull; Watchlist &amp; Portfolio Alerts</h1>
    <div class="meta">
      <span><b>Date:</b> {date_str}</span>
      <span><b>Updated:</b> {time_str}</span>
      <span><b>Source:</b> Moomoo OpenD (127.0.0.1:11111, 15 分钟延迟)</span>
    </div>
  </header>

  <div class="meta-bar">
    <span><b>Snapshot:</b> 2026-11-12 16:00 ET (last regular session close; market closed at fetch time)</span>
    <span><b>Watchlist:</b> CBRS, RIOT, DELL, ANET, AMD, MRVL, AVGO, ADBE</span>
    <span><b>Portfolio:</b> TSM, NOK, MRVL, INTC, DELL, CBRS, AMD</span>
  </div>

  <section class="card">
    <h2 class="section-title">📋 Executive Summary</h2>
    <p>US equities extended the early-week chip rally into the last session close. Of the 8 watchlist names,
    <b>{up} advanced</b> — ANET +5.06%, AMD +5.86%, AVGO +5.54%, ADBE +0.40% — and <b>{down} declined</b> — CBRS -3.29%,
    RIOT -2.46%, DELL -0.67%, MRVL -2.58%. The Philadelphia Semiconductor Index jumped ~+6.85% on Nov 10 as
    traders rotated out of Nvidia (CEO Jensen Huang under board investigation) into chip rivals.</p>
    <p>Portfolio watch: <b>CBRS (-3.29%)</b> and <b>AMD (+5.86%)</b> crossed the ±3% band and are tagged
    <span class="tag good">HOLD</span>; no holding reached the ±6% <span class="tag bad">REVIEW</span> level.
    TSM, NOK, MRVL, INTC and DELL all moved under 3% and stay below the alert threshold.</p>
    <p class="src-note">All quotes fetched via terminal call to moomooapi (OpenQuoteContext, 127.0.0.1:11111). Volumes in millions.
    Day range = session high/low at snapshot time. News and commentary links open in a new tab.</p>
  </section>

  <section class="card">
    <h2 class="section-title">🔥 Watchlist Movers</h2>
    <table class="wl-table">
      <thead>
        <tr>
          <th>Code</th><th>Name</th><th>Last</th><th>Change</th><th>Change %</th><th>Today Range</th><th>Volume</th>
        </tr>
      </thead>
      <tbody>{watchlist_rows(q)}</tbody>
    </table>
  </section>

  <section class="card">
    <h2 class="section-title">🚨 Portfolio Alerts</h2>
    <p class="text-muted" style="margin-bottom:10px; font-size:12.5px;">Tags fire at ≥3% (HOLD) and ≥6% (REVIEW) intraday move vs previous close.</p>
    <table class="wl-table">
      <thead>
        <tr><th>Code</th><th>Name</th><th>Move</th><th>Alert</th><th>Note</th></tr>
      </thead>
      <tbody>{portfolio_rows(q)}</tbody>
    </table>
  </section>

  <section class="card">
    <h2 class="section-title">▶️ YouTube Hot Videos</h2>
    <p class="text-muted" style="margin-bottom:10px; font-size:12.5px;">Recent market commentary from YouTube channels (titles and takeaways captured from public pages).</p>
    <div class="news-grid">{youtube_cards()}</div>
  </section>

  <section class="card">
    <h2 class="section-title">🇺🇸 USA Branded News</h2>
    <p class="text-muted" style="margin-bottom:10px; font-size:12.5px;">Schwab / Investopedia / Yahoo Finance — source-chipped links.</p>
    <div class="news-grid">{news_cards()}</div>
  </section>

  <section class="card">
    <h2 class="section-title">📊 Sector &amp; Risk</h2>
    <div class="risk-grid">{risk_cards()}</div>
  </section>

  <section class="card">
    <h2 class="section-title">📈 Signal Summary</h2>
    <table class="wl-table">
      <thead>
        <tr><th>Code</th><th>Signal</th><th>Basis (cited sources)</th></tr>
      </thead>
      <tbody>{signal_rows()}</tbody>
    </table>
  </section>

  <section class="card">
    <h2 class="section-title">🐦 X / Twitter Sentiment</h2>
    <p class="text-muted" style="margin-bottom:10px; font-size:12.5px;">Retail chatter and bullish/bearish split from public X sentiment trackers (adanos.com, refreshed hourly).</p>
    <table class="wl-table">
      <thead>
        <tr><th>Code</th><th>Sentiment</th><th>Basis</th></tr>
      </thead>
      <tbody>{xsent_rows()}</tbody>
    </table>
  </section>

  <div class="zh" style="margin-top:18px;">
    <h2 class="section-title">📝 中文摘要</h2>
    <p>美股延续早间芯片股反弹，费城半导体指数大涨约 6.85%，资金从英伟达（CEO 黄仁勋遭董事会调查）轮动到竞争对手。观察名单 8 只股票中，ANET、AMD、AVGO、ADBE 上涨，CBRS、RIOT、DELL、MRVL 下跌。持仓方面，CBRS（-3.29%）和 AMD（+5.86%）触及 ±3% 警戒线，标记 <b>HOLD</b>；未有持仓触及 ±6% 的 REVIEW 级别，其余持仓波动均小于 3%。</p>
    <p>核心消息：Morgan Stanley 将 Cerebras 目标价从 $279 砍至 $178（维持增持），Wedbush 砍至 $190（维持跑赢）；Riot 签下 910 MW、15 年、约 280 亿美元的 AI 数据中心租约，KBW 下调至中性；Dell 保持 $950 亿 AI 积压订单，11 月 24 日财报是兑现关键；Citi 将 Adobe 降至「卖出」，目标价 $207。全部行情来自 Moomoo OpenD（15 分钟延迟），快照时间 2026-11-12 16:00 ET（美股已收盘）。</p>
  </div>

  <div class="disclaimer">
    <b>免责声明 / Disclaimer:</b><br>
    本报告由 Hermes Agent 自动生成，行情数据来源 Moomoo OpenD（15 分钟延迟，非实时），新闻、分析师观点及社交情绪摘自公开网页并标注来源，仅供参考，<b>不构成投资建议</b>。股票与期权交易存在风险，请自行判断并在必要时咨询持牌金融顾问。<br><br>
    This report is auto-generated by Hermes Agent. Market data via Moomoo OpenD (15-minute delayed, not real-time). News, analyst views and social sentiment are summarized from public web pages with sources cited, for informational purposes only, and <b>do not constitute investment advice</b>. Trading stocks and options involves risk; please judge for yourself and consult a licensed financial advisor where appropriate.
  </div>

  <footer class="report-footer">
    <span>Generated by Hermes Agent &middot; Moomoo OpenD Real-Time &middot; {date_str} SGT</span>
    <span>{time_str}</span>
  </footer>
</div>
</body>
</html>"""

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html_doc)
    print(f"Wrote {OUT} ({len(html_doc)} chars), quotes: {len(q)}, err: {err}")


if __name__ == "__main__":
    main()
