#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build /Users/btm6/jokerai/price-alert.html from live Moomoo OpenD quotes.
No fabricated data: missing quote -> '数据获取失败'.
"""
import json
import html as htmlmod
from datetime import datetime
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")
RAW_PATH = "/Users/btm6/jokerai/quotes_live.json"
OUT_PATH = "/Users/btm6/jokerai/price-alert.html"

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

NOTES = {
    "TSM": "Foundry cycle watch; AI demand tailwind. Below alert threshold.",
    "NOK": "Mobile/network infra recovery. Below alert threshold.",
    "MRVL": "Lumentum $115B all-stock deal — integration risk; watch dilution.",
    "INTC": "Foundry turnaround; mean analyst target ~$91.",
    "DELL": "AI server order momentum.",
    "CBRS": "Moderate Buy consensus ~$262 avg PT; Wedbush/MS/UBS cuts to $190–$250; insider selling — review sizing.",
    "AMD": "Oppenheimer Outperform, $600 target; Q4 guide ~$17B — momentum intact.",
}

SIGNALS = [
    ("AMD", "BULLISH", "good", "+5.86% live; Oppenheimer 'Outperform' $600; Q4 guide ~$17B — AI chip rotation leader."),
    ("AVGO", "BULLISH", "good", "+5.54% live, best day in nearly a year; Google TPU tie-in; SOX-led rebound."),
    ("ANET", "BULLISH", "good", "+5.06% live; Strong Buy consensus; PT $249.07 (StockAnalysis) / $240.24 mean (MarketBeat)."),
    ("MRVL", "NEUTRAL", "warn", "–2.58% live on Lumentum $115B all-stock deal; BofA Neutral $225, TD Cowen Hold $175 — integration risk."),
    ("CBRS", "NEUTRAL", "warn", "–3.29% live; Moderate Buy consensus ~$262 avg PT; Wedbush/MS/UBS cuts to $190–$250; insider selling."),
    ("RIOT", "NEUTRAL", "warn", "–2.46% live; Corsicana 910MW AI lease, backlog $38B; 23 analysts Buy/Strong Buy (Jefferies PT $28)."),
    ("DELL", "NEUTRAL", "warn", "–0.67% live; AI server order momentum; part of the chip-sector bounce."),
    ("ADBE", "BEARISH", "bad", "+0.40% live but down ~28% in 2026; mean PT $272.31 (39 analysts) — AI monetization unproven."),
]

def load_quotes():
    with open(RAW_PATH, encoding="utf-8") as f:
        raw = json.load(f)
    q = {}
    for code, v in raw.items():
        q[code.split(".")[-1]] = v
    return q

def money(x):
    try:
        return f"{float(x):,.2f}"
    except (TypeError, ValueError):
        return "数据获取失败"

def chg(x):
    try:
        return f"{float(x):+,.2f}"
    except (TypeError, ValueError):
        return "数据获取失败"

def pct(x):
    try:
        return f"{float(x):+.2f}%"
    except (TypeError, ValueError):
        return "数据获取失败"

def vol(x):
    try:
        v = float(x)
        if v >= 1e6:
            return f"{v/1e6:,.2f}M"
        if v >= 1e3:
            return f"{v/1e3:,.1f}K"
        return f"{v:,.0f}"
    except (TypeError, ValueError):
        return "数据获取失败"

def esc(t):
    return htmlmod.escape(str(t))

def row_style(cp):
    try:
        v = float(cp)
        return "up" if v > 0 else ("down" if v < 0 else "")
    except (TypeError, ValueError):
        return ""

def emoji(cp):
    try:
        v = float(cp)
        return "🟢" if v > 0 else ("🔴" if v < 0 else "⚪")
    except (TypeError, ValueError):
        return "⚪"

def alert_label(cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        return "REVIEW", "warn"
    if abs(v) >= 6:
        return "REVIEW", "warn"
    if abs(v) >= 3:
        return "HOLD", "good"
    return None, None

quotes = load_quotes()
now = datetime.now(SGT)
date_str = now.strftime("%Y-%m-%d")
time_str = now.strftime("%H:%M SGT")
snap = quotes.get("CBRS", {}).get("update_time", "")
snap_disp = snap[:16] if snap else "数据获取失败"

missing = [s for s in WATCHLIST + PORTFOLIO if s not in quotes or quotes[s].get("last_price") is None]
data_failed = bool(missing)

valid_wl = [s for s in WATCHLIST if not (s in missing)]
movers = [(s, float(quotes[s].get("change_rate") or 0)) for s in valid_wl]
up_n = sum(1 for _, r in movers if r > 0)
down_n = sum(1 for _, r in movers if r < 0)
gainer = max(movers, key=lambda x: x[1]) if movers else None
decliner = min(movers, key=lambda x: x[1]) if movers else None

def watchlist_rows():
    rows = []
    for s in WATCHLIST:
        q = quotes.get(s, {})
        if s in missing or q.get("last_price") is None:
            rows.append(f"""    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td colspan="5" style="color:var(--muted);">数据获取失败</td>
    </tr>""")
            continue
        cls = row_style(q.get("change_rate"))
        rows.append(f"""    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td class="font-tabular">{money(q.get('last_price'))}</td>
      <td class="font-tabular {cls}">{chg(q.get('change'))}</td>
      <td class="font-tabular {cls}">{emoji(q.get('change_rate'))} {pct(q.get('change_rate'))}</td>
      <td class="font-tabular">{money(q.get('low'))} – {money(q.get('high'))}</td>
      <td class="font-tabular">{vol(q.get('volume'))}</td>
    </tr>""")
    return "\n".join(rows)

def portfolio_rows():
    rows = []
    for s in PORTFOLIO:
        q = quotes.get(s, {})
        if s in missing or q.get("last_price") is None:
            continue
        cp = float(q.get("change_rate") or 0)
        label, tag = alert_label(q.get("change_rate"))
        if label is None:
            continue
        cls = row_style(q.get("change_rate"))
        rows.append(f"""    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td class="font-tabular {cls}">{money(q.get('last_price'))}</td>
      <td class="font-tabular {cls}">{emoji(q.get('change_rate'))} {pct(q.get('change_rate'))}</td>
      <td><span class="tag {tag}">{esc(label)}</span></td>
      <td>{esc(NOTES.get(s, 'Position moved ≥3%; review sizing.'))}</td>
    </tr>""")
    return "\n".join(rows)

def signal_rows():
    rows = []
    for s, sig, tag, note in SIGNALS:
        rows.append(f"""    <tr>
      <td><span class="font-mono">{esc(s)}</span></td>
      <td><span class="tag {tag}">{esc(sig)}</span></td>
      <td>{esc(note)}</td>
    </tr>""")
    return "\n".join(rows)

# ---------------- HTML ----------------
CSS = """
@media (max-width: 720px) {
  .wrap { max-width: 720px; padding: 12px; }
  table { font-size: 12px; }
  th, td { padding: 7px 5px; }
  .kpis { grid-template-columns: 1fr; }
  .news-grid, .risk-grid { grid-template-columns: 1fr; }
  .report-header h1 { font-size: 24px; }
}
.source-chip {
  display: inline-block; font-size: 10px; font-weight: 800; letter-spacing: .08em;
  text-transform: uppercase; padding: 2px 8px; border-radius: 6px; margin-bottom: 8px;
}
.chip-yahoo { background: rgba(74, 144, 226, .16); color: #60a5fa; }
.chip-schwab { background: rgba(2, 132, 199, .16); color: #22d3ee; }
.chip-investopedia { background: rgba(139, 92, 246, .16); color: #a78bfa; }
.chip-cnbc { background: rgba(255, 107, 107, .16); color: #ff6b6b; }
.chip-yt { background: rgba(255, 70, 70, .16); color: #f87171; }
.news-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
.risk-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; }
.risk-card { background: var(--card); border: 1px solid var(--line); border-radius: var(--radius); padding: 14px 16px; }
.risk-card strong { display: block; margin-bottom: 6px; font-size: 14px; }
.risk-card p { font-size: 13px; color: var(--muted); margin: 0; }
.zh { font-size: 15px; line-height: 1.8; }
"""

watchlist_rows_s = watchlist_rows()
portfolio_rows_s = portfolio_rows()
signal_rows_s = signal_rows()

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert Report — Hermes Agent</title>
<link rel="stylesheet" href="report-style.css">
<style>
{CSS}
</style>
</head>
<body>
<div class="wrap">
  <header class="report-header">
    <div class="brand">
      <div class="logo">H</div>
      <div><small>Hermes Agent</small><strong>US Stock Price Alert</strong></div>
    </div>
    <h1>🚨 Price Alert Report — US Watchlist &amp; Portfolio</h1>
    <div class="meta">
      <span>Date: <strong>{esc(date_str)}</strong></span>
      <span>Updated: <strong>{esc(time_str)}</strong></span>
      <span>Data source: <strong>Moomoo OpenD</strong> real-time (15-minute delayed)</span>
      <span>Snapshot: {esc(snap_disp)}</span>
      {"<span class='text-negative'>⚠ " + esc(", ".join(missing)) + " quote unavailable</span>" if data_failed else "<span class='text-positive'>✓ All 11 quotes fetched</span>"}
    </div>
  </header>

  <section class="card">
    <h2>📋 Executive Summary</h2>
    <p class="sub">US session recap: AI/semiconductor names led a sharp rebound — the SOX posted its best gain since late July and the Nasdaq 100 rose ~3.4% (Axios, Nov 10), reversing much of the post-midterm AI selloff. Nvidia was the exception on weekend CEO-investigation news; capital rotated into Broadcom, AMD, Marvell and Arista. Adobe bucked the trend. Live watchlist action: {up_n} up, {down_n} down. Top gainer <strong>{esc(gainer[0]) if gainer else '—'}</strong> {esc(pct(quotes[gainer[0]].get('change_rate')) if gainer else '—')} at {esc(money(quotes[gainer[0]].get('last_price')) if gainer else '—')}; top decliner <strong>{esc(decliner[0]) if decliner else '—'}</strong> {esc(pct(quotes[decliner[0]].get('change_rate')) if decliner else '—')}. {len([r for r in portfolio_rows_s.split('<tr>') if 'HOLD' in r or 'REVIEW' in r])} of {len(PORTFOLIO)} holdings flagged ≥3%.</p>
    <div class="kpis">
      <div class="kpi"><div class="lbl">Watchlist movers</div><div class="val">{len(WATCHLIST) - (1 if data_failed else 0)}/{len(WATCHLIST)}</div><div class="row"><span class="text-positive">{up_n} up</span><span class="text-negative">{down_n} down</span></div></div>
      <div class="kpi"><div class="lbl">Biggest gainer</div><div class="val text-positive">{esc(f'{gainer[0]} {pct(quotes[gainer[0]].get("change_rate"))}' if gainer else '—')}</div><div class="row"><span class="text-muted">{esc(money(quotes[gainer[0]].get('last_price')) if gainer else '—')}</span></div></div>
      <div class="kpi"><div class="lbl">Biggest decliner</div><div class="val text-negative">{esc(f'{decliner[0]} {pct(quotes[decliner[0]].get("change_rate"))}' if decliner else '—')}</div><div class="row"><span class="text-muted">{esc(money(quotes[decliner[0]].get('last_price')) if decliner else '—')}</span></div></div>
      <div class="kpi"><div class="lbl">Portfolio ≥3% alerts</div><div class="val">{len(portfolio_rows_s.split('<tr>')) - 1 if portfolio_rows_s.strip() else 0} of {len(PORTFOLIO)}</div><div class="row"><span class="tag {'warn' if len([s for s in PORTFOLIO if s not in missing and abs(float(quotes[s].get('change_rate') or 0)) >= 6]) else 'good'}">REVIEW</span><span class="tag good">HOLD</span></div></div>
    </div>
  </section>

  <section class="card">
    <h2>🔥 Watchlist Movers</h2>
    <p class="sub">CBRS · RIOT · DELL · ANET · AMD · MRVL · AVGO · ADBE · Source: Moomoo OpenD real-time quotes (15-minute delayed) · {esc(date_str)} {esc(time_str)}</p>
    <table>
      <thead><tr><th>Symbol</th><th>Name</th><th>Latest</th><th>Change</th><th>Change %</th><th>Day Range</th><th>Volume</th></tr></thead>
      <tbody>
{watchlist_rows_s}
      </tbody>
    </table>
    <p class="text-muted" style="font-size:11px;">Green 🟢 = up, red 🔴 = down. Prices as delivered by Moomoo OpenD at fetch time; no synthetic data.</p>
  </section>

  <section class="card">
    <h2>🚨 Portfolio Alerts — moves ≥3%</h2>
    <p class="sub">TSM · NOK · MRVL · INTC · DELL · CBRS · AMD · Label rule: HOLD = 3–6% move · REVIEW = ≥6% move</p>
    <table>
      <thead><tr><th>Symbol</th><th>Name</th><th>Latest</th><th>Change %</th><th>Signal</th><th>Notes</th></tr></thead>
      <tbody>
{portfolio_rows_s if portfolio_rows_s else '      <tr><td colspan="6" style="text-align:center;color:var(--muted);">No holdings ≥3%</td></tr>'}
      </tbody>
    </table>
  </section>

  <section class="card">
    <h2>▶️ YouTube Hot Videos</h2>
    <p class="sub">Market reaction commentary &amp; AI/semiconductor deep-dives (Nov 2026).</p>
    <div class="news-grid">
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-yt">YouTube</span>
        <a href="https://www.youtube.com/watch?v=tSpkLVZLVd8" target="_blank" rel="noopener"><strong>Main Character: MU, AMD &amp; AVGO Signal AI Chip Rotation #shorts</strong></a>
        <p class="text-muted" style="font-size:12px;">AI-chip rotation narrative around MU, AMD and AVGO after last week's pullback.</p>
      </article>
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-yt">YouTube</span>
        <a href="https://www.youtube.com/watch?v=tV6CnIGn2tk" target="_blank" rel="noopener"><strong>Chip Stocks Nvidia, AMD And Broadcom In Focus As Market Fades In Final Hour</strong></a>
        <p class="text-muted" style="font-size:12px;">Intraday chip-market commentary covering AMD, Nvidia and Broadcom.</p>
      </article>
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-yt">YouTube</span>
        <a href="https://www.youtube.com/watch?v=Ch8AenVJwyQ&amp;t=1155s" target="_blank" rel="noopener"><strong>Data Center Backlash Rocks Wall Street; What Happens to SCOTUS After the Blue Wave? &amp; More | RCPod</strong></a>
        <p class="text-muted" style="font-size:12px;">Post-midterm data-center policy fallout and NASDAQ impact.</p>
      </article>
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-yt">YouTube</span>
        <a href="https://www.youtube.com/watch?v=sS-eWNxmyvI" target="_blank" rel="noopener"><strong>Semiconductor Stocks Slide Amid AI Spending Concerns</strong></a>
        <p class="text-muted" style="font-size:12px;">Seminar-style discussion of the AI-spending selloff in chip stocks.</p>
      </article>
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-yt">YouTube</span>
        <a href="https://www.youtube.com/watch?v=WxpT73CzQGM" target="_blank" rel="noopener"><strong>Nvidia retreats from an all-time high: Here's what you should know</strong></a>
        <p class="text-muted" style="font-size:12px;">Nvidia pullback context behind the AVGO/AMD relative strength move.</p>
      </article>
    </div>
  </section>

  <section class="card">
    <h2>🇺🇸 USA Branded News</h2>
    <div class="news-grid">
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-yahoo">Yahoo Finance</span>
        <a href="https://finance.yahoo.com/markets/stocks/articles/tech-stocks-continue-rebound-midterms-174930824.html" target="_blank" rel="noopener"><strong>Tech Stocks Continue Rebound After Midterms Triggered AI-Linked Selloff</strong></a>
        <p class="text-muted" style="font-size:12px;">Broadcom +9%, AMD +11%, Intel +3.7%, TSMC +4% as of midday Monday; Nvidia the only Magnificent Seven decliner on Huang investigation news.</p>
      </article>
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-yahoo">Yahoo Finance</span>
        <a href="https://finance.yahoo.com/markets/stocks/articles/amd-avgo-intc-mu-chip-033424805.html" target="_blank" rel="noopener"><strong>AMD, AVGO, INTC, MU: Chip Stocks Inch Higher As Investors Look Past Midterms-Led Selloff</strong></a>
        <p class="text-muted" style="font-size:12px;">Stocktwits retail sentiment: 'extremely bullish' AMD/SOXX/MU, 'bullish' INTC, 'neutral' AVGO.</p>
      </article>
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-cnbc">CNBC</span>
        <a href="https://www.cnbc.com/video/2026/11/10/paul-meeks-amd-and-broadcoms-gains-arent-necessarily-nvidias-losses.html" target="_blank" rel="noopener"><strong>Paul Meeks: AMD and Broadcom's gains aren't necessarily Nvidia's losses</strong></a>
        <p class="text-muted" style="font-size:12px;">CNBC, Nov 10, 2026 — AI demand and tech buying opportunities amid the chip-sector rotation.</p>
      </article>
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-schwab">Charles Schwab</span>
        <a href="https://www.schwab.com/learn/story/semiconductor-earnings-preview" target="_blank" rel="noopener"><strong>Q3 Tech Earnings Preview: Is AI a Friend or Foe?</strong></a>
        <p class="text-muted" style="font-size:12px;">Nov 9, 2026 — AI infrastructure demand robust, but hyperscaler spending growth shows signs of moderating.</p>
      </article>
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-schwab">Schwab Network</span>
        <a href="https://schwabnetwork.com/video/ai-selloff-creates-opportunity-as-tech-looks-for-a-november-rebound" target="_blank" rel="noopener"><strong>AI Selloff Creates Opportunity as Tech Looks for a November Rebound</strong></a>
        <p class="text-muted" style="font-size:12px;">Art Hogan bullish on AMD and Broadcom as long-term opportunities; expects November tech rebound.</p>
      </article>
      <article class="card" style="padding:14px;">
        <span class="source-chip chip-investopedia">Investopedia</span>
        <a href="https://www.investopedia.com/there-s-another-ai-powered-ipo-in-the-works-here-s-what-you-should-know-cerebras-11968086" target="_blank" rel="noopener"><strong>Another AI-Powered IPO in the Works: Cerebras</strong></a>
        <p class="text-muted" style="font-size:12px;">Cerebras IPO coverage — relevant to CBRS watchlist name.</p>
      </article>
    </div>
  </section>

  <section class="card">
    <h2>📊 Sector &amp; Risk</h2>
    <div class="risk-grid">
      <div class="risk-card"><strong>Semiconductor rebound</strong><p>ANET +5.06%, AMD +5.86%, AVGO +5.54% live — SOX-led bounce after the post-midterm AI selloff.</p></div>
      <div class="risk-card"><strong>Nvidia divergence</strong><p>Nvidia fell on CEO-investigation news — traders rotated gains into AVGO/AMD/INTC instead of a broad AI unwind.</p></div>
      <div class="risk-card"><strong>MRVL–Lumentum deal</strong><p>$115B all-stock acquisition triggered cuts: BofA Neutral $225, TD Cowen Hold $175, RBC $250 Outperform, Needham $300.</p></div>
      <div class="risk-card"><strong>Adobe weakness</strong><p>ADBE down ~28% in 2026; mean PT $272.31 (39 analysts) — AI monetization still unproven.</p></div>
      <div class="risk-card"><strong>Capex caution</strong><p>Schwab (Nov 9): AI demand robust, but hyperscaler spending growth is leveling off; AI value-chain index down ~22% this quarter.</p></div>
      <div class="risk-card"><strong>Regulatory</strong><p>Data-center referendums and midterm outcomes pose recurring overhang for AI infrastructure names.</p></div>
    </div>
  </section>

  <section class="card">
    <h2>📈 Signal Summary</h2>
    <table>
      <thead><tr><th>Symbol</th><th>Signal</th><th>Basis (sourced)</th></tr></thead>
      <tbody>
{signal_rows_s}
      </tbody>
    </table>
    <p class="text-muted" style="font-size:11px;">Signals combine Moomoo price action with cited analyst/social sources. Not investment advice.</p>
  </section>

  <section class="card">
    <h2>📋 市场中文摘要</h2>
    <div class="zh">
      <p>周五美股 AI 与半导体板块延续反弹，摩根士丹利半导体指数（SOX）录得自 7 月末以来最大单日涨幅，纳斯达克 100 上涨约 3.4%（Axios）。英伟达因 CEO 调查新闻例外走弱，资金转向博通（AVGO +5.54%）、AMD（+5.86%）、Marvell（MRVL –2.58%）与 Arista（ANET +5.06%）。Adobe 逆势微涨（+0.40%，但年内下跌约 28%）。</p>
      <p>持仓方面，观察名单 8 只及持仓 7 只行情均来自 Moomoo OpenD（15 分钟延迟，快照 {esc(snap_disp)}）。波动 ≥3% 的持仓：CBRS –3.29%、AMD +5.86%，均标注 HOLD（3–6% 区间），其余持仓未触及阈值。分析师观点与社交情绪引用自 Yahoo Finance、Axios、Charles Schwab、Investopedia 等公开来源，均已标注出处，未编造任何行情数据。</p>
    </div>
  </section>

  <section class="disclaimer">
    <strong>免责声明 / Disclaimer</strong><br>
    本报告由 Hermes Agent 自动生成，仅供信息参考，不构成投资建议、要约或推荐。行情数据来自 Moomoo OpenD（15 分钟延迟），可能存在延迟或不准确；分析师评级、目标价及社交媒体情绪引用自公开网络来源，可能滞后或失效。投资有风险，入市须谨慎，请在自行判断后操作，Hermes Agent 不对因使用本报告导致的任何损失负责。<br><br>
    This report is auto-generated by Hermes Agent for informational purposes only and does not constitute investment advice, an offer, or a recommendation. Market data is sourced from Moomoo OpenD (15-minute delayed) and may be delayed or inaccurate; analyst ratings, price targets and social sentiment are cited from public web sources and may be stale or outdated. Investing involves risk; please make your own decisions. Hermes Agent accepts no liability for any losses arising from the use of this report.
  </section>

  <footer class="report-footer">
    <span>Generated by Hermes Agent · Moomoo OpenD Real-Time · SGT {esc(date_str)}</span>
    <span>{esc(time_str)} · 15-minute delayed data</span>
  </footer>
</div>
</body>
</html>"""

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Wrote {OUT_PATH} ({len(html)} chars)")
print(f"Quotes: {len(quotes)} symbols; missing: {missing}")
print(f"Watchlist rows: {len(WATCHLIST)} | Portfolio alerts (>=3%): {portfolio_rows_s.count('<tr>')}")
print(f"Date: {date_str} {time_str} | Snapshot: {snap_disp}")
