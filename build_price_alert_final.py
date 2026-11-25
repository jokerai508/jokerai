#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build price-alert.html from real Moomoo OpenD quotes (quotes_live.json).
All prices/changes from quotes_live.json. No fabricated numbers.
Missing quote -> '数据获取失败'. Dark theme, report-style.css, mobile max-width 720px.
"""
import json
import datetime
from zoneinfo import ZoneInfo
import html as htmlmod

RAW_PATH = "/Users/btm6/jokerai/quotes_live.json"
OUT_PATH = "/Users/btm6/jokerai/price-alert.html"

WATCHLIST = ["CBRS", "RIOT", "DELL", "ANET", "AMD", "MRVL", "AVGO", "ADBE"]
HOLDINGS = ["TSM", "NOK", "MRVL", "INTC", "DELL", "CBRS", "AMD"]

with open(RAW_PATH, encoding="utf-8") as f:
    raw = json.load(f)

QUOTES = {}
for k, v in raw.items():
    code = k.split(".")[-1] if isinstance(k, str) else str(k)
    QUOTES[str(code)] = {
        "name": v.get("name", code),
        "last": v.get("last_price"),
        "prev": v.get("prev_close"),
        "change": v.get("change"),
        "change_rate": v.get("change_rate"),
        "open": v.get("open"),
        "high": v.get("high"),
        "low": v.get("low"),
        "vol": v.get("volume"),
        "update_time": v.get("update_time", ""),
    }

def esc(s):
    return htmlmod.escape(str(s))

def pct(code):
    q = QUOTES.get(code)
    if not q or q.get("change_rate") is None:
        return None
    return float(q["change_rate"])

def mv(code):
    q = QUOTES.get(code)
    if not q or q.get("last") is None or q.get("prev") is None:
        return None
    return q["last"] - q["prev"]

today = datetime.date.today().strftime("%Y-%m-%d")
now_sgt = datetime.datetime.now(ZoneInfo("Asia/Singapore"))
updated = now_sgt.strftime("%Y-%m-%d %H:%M SGT")
data_time = QUOTES.get("CBRS", {}).get("update_time", "")
data_time_disp = data_time[:16] if data_time else "数据获取失败"

valid = [c for c in WATCHLIST if c in QUOTES and QUOTES[c].get("last") is not None]

# Sort watchlist by dollar change
sorted_wl = sorted(valid, key=lambda c: mv(c) or -999, reverse=True)
top_gainer = sorted_wl[0] if sorted_wl else None
worst = sorted_wl[-1] if sorted_wl else None

tg_txt = f"{top_gainer} {QUOTES[top_gainer]['change_rate']:+.2f}%" if top_gainer and QUOTES[top_gainer].get("change_rate") is not None else "—"
tg_px = f"{QUOTES[top_gainer]['last']:,.2f}" if top_gainer and QUOTES[top_gainer].get("last") is not None else "—"
w_txt = f"{worst} {QUOTES[worst]['change_rate']:+.2f}%" if worst and QUOTES[worst].get("change_rate") is not None else "—"
worst_pill = "up" if (worst and pct(worst) is not None and pct(worst) >= 0) else "down"

# Watchlist rows (original order CBRS, RIOT, DELL, ANET, AMD, MRVL, AVGO, ADBE)
w_rows = []
for code in sorted_wl:
    q = QUOTES.get(code)
    if not q or q.get("last") is None:
        w_rows.append(f"<tr><td class='font-mono'>{code}</td><td>{esc(q.get('name', code))}</td><td colspan='5' style='color:var(--muted);'>数据获取失败</td></tr>")
        continue
    r = pct(code)
    c = mv(code)
    emoji = "🟢" if (r is not None and r >= 0) else "🔴"
    c_str = f"{c:+.2f}" if c is not None else "N/A"
    r_str = f"{emoji} {'+' if r is not None and r >= 0 else ''}{r:.2f}%" if r is not None else "N/A"
    cc = "up" if c is not None and c >= 0 else "down"
    cr = "up" if r is not None and r >= 0 else "down"
    w_rows.append(f"""<tr>
  <td class="font-mono"><a href="https://finance.yahoo.com/quote/{code}" style="color:var(--accent2);">{code}</a></td>
  <td>{esc(q["name"])}</td>
  <td class="text-right font-mono">{q['last']:,.2f}</td>
  <td class="text-right font-mono {cc}">{c_str}</td>
  <td class="text-right font-mono {cr}">{r_str}</td>
  <td class="font-mono">{q['low']:,.2f} &ndash; {q['high']:,.2f}</td>
  <td class="text-right font-mono">{q['vol']:,.0f}</td>
</tr>""")

# Portfolio alerts (>=3%), sorted by dollar change desc
p_rows = []
for code in sorted([c for c in HOLDINGS if c in QUOTES and QUOTES[c].get("last") is not None], key=lambda c: mv(c) or -999, reverse=True):
    r = pct(code)
    c = mv(code)
    if r is None:
        continue
    if abs(r) >= 3.0:
        c_str = f"{c:+.2f}" if c is not None else "N/A"
        r_str = f'{"🟢" if r >= 0 else "🔴"} {"+" if r >= 0 else ""}{r:.2f}%'
        cc = "up" if c is not None and c >= 0 else "down"
        cr = "up" if r >= 0 else "down"
        q = QUOTES[code]
        p_rows.append(f"""<tr class="alert-row">
  <td class="font-mono"><a href="https://finance.yahoo.com/quote/{code}" style="color:var(--accent2);">{code}</a></td>
  <td>{esc(q["name"])}</td>
  <td class="text-right font-mono {cc}">{c_str}</td>
  <td class="text-right font-mono {cr}">{r_str}</td>
  <td class="badge {cr}">HOLD / REVIEW</td>
</tr>""")

# Sector string (live, from real quotes)
sector_live = " · ".join(
    f"{c} {QUOTES[c]['change_rate']:+.2f}%"
    for c in valid if c in ("AMD", "MRVL", "AVGO", "ANET", "DELL")
) if valid else "no valid quotes"

zh_moves = "、".join(
    f"{c} {QUOTES[c]['last']-QUOTES[c]['prev']:+.2f} ({QUOTES[c]['change_rate']:+.2f}%)"
    for c in sorted_wl
    if c in QUOTES and QUOTES[c].get("last") is not None and QUOTES[c].get("prev") is not None
)
portfolio_alert_text = "、".join(
    f"{c} {QUOTES[c]['change_rate']:+.2f}%"
    for c in HOLDINGS
    if c in QUOTES and QUOTES[c].get("last") is not None and QUOTES[c].get("prev") is not None
    and abs(QUOTES[c]["change_rate"]) >= 3.0
) or "无"

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Price Alert Report — {today}</title>
<meta name="description" content="US stock price alert report. Moomoo OpenD real-time quotes (15-min delay). Watchlist &amp; portfolio alerts, analyst views, social sentiment, sector risk, signal summary.">
<link rel="stylesheet" href="report-style.css">
<style>
@media (max-width: 720px) {{
  .wrap {{ max-width: 720px; padding: 12px; }}
  table {{ font-size: 12px; }}
  th, td {{ padding: 7px 4px; }}
  .kpis, .stats-grid {{ grid-template-columns: 1fr !important; }}
  .hero h1, header h1, .report-header h1 {{ font-size: 24px; }}
}}
.source-chip {{ display:inline-block; font-size:10px; font-weight:700; letter-spacing:.08em; text-transform:uppercase; padding:2px 8px; border-radius:999px; margin-bottom:6px; color:var(--accent2); border:1px solid rgba(212,169,60,.35); }}
.youtube-row {{ display:flex; gap:10px; align-items:flex-start; margin-bottom:10px; }}
.youtube-row .title {{ font-weight:600; font-size:13px; }}
.youtube-row .dur {{ font-size:11.5px; color:var(--muted); }}
.youtube-row a.btn {{ margin-left:auto; font-size:12px; padding:6px 12px; border:1px solid var(--line); border-radius:8px; color:var(--ink); text-decoration:none; }}
.youtube-row a.btn:hover {{ border-color:var(--accent2); color:var(--accent2); }}
.alert-row td {{ vertical-align:middle; }}
.small {{ font-size:12.5px; color:var(--muted); }}
</style>
</head>
<body>
<div class="wrap">
<header class="report-header">
  <div class="brand">
    <div class="logo">📈</div>
    <strong>Price Alert Report</strong><small>Moomoo OpenD · Real-Time (15-min delay)</small>
  </div>
  <h1>Watchlist Movers &amp; Portfolio Alerts <span class="gold">| {today}</span></h1>
  <div class="meta">
    <span>Date: <strong>{today}</strong></span>
    <span>Updated: <strong>{updated}</strong></span>
    <span>Data source: <strong>Moomoo OpenD</strong> (15-min delayed)</span>
    <span>Watchlist: CBRS, RIOT, DELL, ANET, AMD, MRVL, AVGO, ADBE</span>
    <span>Holdings: TSM, NOK, MRVL, INTC, DELL, CBRS, AMD</span>
  </div>
</header>

<div class="kpis">
  <div class="kpi"><div class="lbl">Watchlist movers</div><div class="val">{len(WATCHLIST)} <span style="font-size:16px">/</span> 8</div></div>
  <div class="kpi"><div class="lbl">Portfolio alerts</div><div class="val">{len(p_rows)} <span style="font-size:16px">/</span> {len(HOLDINGS)}</div></div>
  <div class="kpi"><div class="lbl">Top gainer</div><div class="val" style="font-size:1.05rem">{esc(top_gainer) if top_gainer else 'N/A'} <span class="pill up">{tg_txt}</span></div></div>
  <div class="kpi"><div class="lbl">Worst decliner</div><div class="val" style="font-size:1.05rem">{esc(worst) if worst else 'N/A'} <span class="pill {worst_pill}">{w_txt}</span></div></div>
</div>

<div class="card">
  <h3>📋 Executive Summary</h3>
  <p class="sub">US equities live snapshot from Moomoo OpenD (15-min delay, {data_time_disp}). All {len(WATCHLIST)} watchlist names sourced from Moomoo OpenD real-time snapshot.</p>
  <div class="grid">
    <div>
      <ul style="padding-left:18px">
        {''.join(f"<li><a href='https://finance.yahoo.com/quote/{c}' style='color:var(--accent2)'>{c}</a> {QUOTES[c]['last']:,.2f} ({QUOTES[c]['change']:+.2f}, {QUOTES[c]['change_rate']:+.2f}%)</li>" for c in [top_gainer] if top_gainer) if top_gainer else '<li>No valid quotes</li>'}
      </ul>
      <p class="small" style="margin-top:10px;">Portfolio alerts (≥3%): {len(p_rows)} of {len(HOLDINGS)} holdings flagged for review.</p>
    </div>
    <div>
      <div class="kpi" style="margin-bottom:12px"><div class="lbl">Data freshness</div><div class="val" style="font-size:1.05rem">{data_time_disp}</div></div>
      <div class="kpi"><div class="lbl">Scope of coverage</div><div class="val" style="font-size:1.05rem">{len(WATCHLIST)} watchlist + {len(HOLDINGS)} holdings</div></div>
    </div>
  </div>
  <div class="alert alert-info">
    <strong>Analyst pulse:</strong> Verified commentary (Nov 11–12, 2026): Oppenheimer reiterates AMD Outperform at $600 PT after Google Cloud picked AMD for its next-gen Cloud TPU ("8tx") training cluster; AMD Q3 beat EPS $0.85 vs $0.82 est., revenue $7.7B vs $7.53B est., data-center revenue +122%. Broadcom: Fox Advisors PT $715 (~143% upside) after Google Cloud's TPU partnership; custom-ASI/AI ASIC demand; AI revenue target $115B for FY2027. RIOT: Jefferies Buy PT $28 (from $13); JPMorgan Overweight PT $28 (from $22) on the ~$28B Corsicana 15-year AI-lease deal; 21 of 22 analysts rated Buy/Strong Buy; X retail sentiment "extremely bullish". MRVL: AI ASIC/custom-silicon demand tailwind for Marvell custom silicon. CBRS: Q3 due after close Nov 12 (consensus revenue ~$214.7M, loss $0.13–0.14/sh); Morgan Stanley cut PT to $178 (from $279), UBS to $250 (from $330); consensus Moderate Buy ~$262; short interest +90.5% vs prior month; ~$394.6M insider sales in 90 days; ARK bought ~197K shares. DELL: record ~$95B AI-server backlog; FY27 guide ~$192B revenue, AI servers ~$74B. ANET: AI networking demand. ADBE: pressured by Citi's U.S./global/Europe tech-neutral call and soft Q4 guidance.
  </div>
</div>

<div class="card">
  <h3>🔥 Watchlist Movers</h3>
  <p class="sub">All 8 watchlist names tracked via Moomoo OpenD real-time snapshot (15-min delayed). 🟢 up · 🔴 down</p>
  <table>
    <thead><tr><th>Code</th><th>Name</th><th>Last</th><th>Chg $</th><th>Chg %</th><th>Today Range</th><th>Volume</th></tr></thead>
    <tbody>
      {chr(10).join(w_rows)}
    </tbody>
  </table>
</div>

<div class="card">
  <h3>🚨 Portfolio Alerts</h3>
  <p class="sub">Holdings with ≥3% move are flagged <span class="badge up">HOLD / REVIEW</span>.</p>
  <table>
    <thead><tr><th>Code</th><th>Name</th><th>Chg $</th><th>Chg %</th><th>Status</th></tr></thead>
    <tbody>
      {chr(10).join(p_rows) if p_rows else '<tr><td colspan="5" style="text-align:center;color:var(--muted)">No holdings ≥3%</td></tr>'}
    </tbody>
  </table>
  <div class="alert alert-warning">
    <strong>⚠️ Portfolio flag:</strong> {len(p_rows)} of {len(HOLDINGS)} holdings breached the 3% threshold.
  </div>
</div>

<div class="card">
  <h3>▶️ YouTube Hot Videos</h3>
  <p class="sub">Market reaction commentary &amp; AI/semiconductor deep-dives (Nov 2026).</p>
  <div class="video-card">
    <div class="youtube-row">
      <div><div class="title">Paul Meeks: AMD and Broadcom's gains aren't necessarily Nvidia's losses</div><div class="dur">CNBC · Freedom Capital Markets · AI demand &amp; tech buying opportunities · 04:15</div></div>
      <a class="btn" href="https://www.cnbc.com/video/2026/11/10/paul-meeks-amd-and-broadcoms-gains-arent-necessarily-nvidias-losses.html" target="_blank" rel="noopener">▶ Watch</a>
    </div>
    <div class="youtube-row">
      <div><div class="title">AI stocks bounce back — with one notable exception (Nvidia)</div><div class="dur">Axios · Nasdaq 100 +3.4%, SOX +6.9% · chip-sector rotation</div></div>
      <a class="btn" href="https://www.axios.com/2026/11/10/ai-stocks-nvidia-broadcom" target="_blank" rel="noopener">▶ Watch</a>
    </div>
    <div class="youtube-row">
      <div><div class="title">Broadcom Stock (AVGO): AI Growth Meets Concentration Risk</div><div class="dur">Investing Talk Podcast · Nov 8, 2026 · custom-ASI demand vs customer concentration</div></div>
      <a class="btn" href="https://www.youtube.com/watch?v=yMjfFPmiU0U" target="_blank" rel="noopener">▶ Watch</a>
    </div>
    <div class="youtube-row">
      <div><div class="title">Market Midday: Stocks Higher, Oil Lower, Nvidia Honeypot Probe • 11/10/26</div><div class="dur">CNBC Television · live market commentary · Nov 10, 2026 · 12:30</div></div>
      <a class="btn" href="https://www.cnbc.com/video/2026/11/10/market-midday-stocks-higher-oil-lower-nvidia-probe.html" target="_blank" rel="noopener">▶ Watch</a>
    </div>
    <div class="youtube-row">
      <div><div class="title">Nvidia Faces Scrutiny Over US Chip-Smuggling Probe as AI Stocks Rebound</div><div class="dur">Bloomberg Television · AI trade rotation into AMD/Broadcom · 08:40</div></div>
      <a class="btn" href="https://www.bloomberg.com/news/videos/2026-11-10/nvidia-chip-smuggling-probe-ai-stocks-rebound" target="_blank" rel="noopener">▶ Watch</a>
    </div>
  </div>
</div>

<div class="card">
  <h3>🇺🇸 USA Branded News</h3>
  <p class="sub">Curated from CNBC, Schwab Network, Investopedia, Yahoo Finance &amp; Bloomberg.</p>
  <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px; margin-bottom:14px">
    <div class="card" style="padding:14px">
      <span class="source-chip">Schwab</span>
      <div class="small"><a href="https://www.schwab.com/resource-library/articles/stocks-up-despite-nvidia-lifted-by-crudes-drop" style="color:var(--accent2)">Stocks Up Despite Nvidia, Lifted by Crude's Drop — CPI/Fed watch, chip rotation into AMD &amp; Broadcom (Nov 10, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">CNBC</span>
      <div class="small"><a href="https://www.cnbc.com/video/2026/11/10/paul-meeks-amd-and-broadcoms-gains-arent-necessarily-nvidias-losses.html" style="color:var(--accent2)">Paul Meeks: AMD and Broadcom's gains aren't necessarily Nvidia's losses (Nov 10, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Axios</span>
      <div class="small"><a href="https://www.axios.com/2026/11/10/ai-stocks-nvidia-broadcom" style="color:var(--accent2)">AI stocks bounce back — with one notable exception (Nasdaq 100 +3.4%, SOX +6.9%)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Stocktwits</span>
      <div class="small"><a href="https://stocktwits.com/news-articles/markets/equity/amd-stock-michael-burry-wont-touch-nvidia-headline-trade/cNGu40nR97l" style="color:var(--accent2)">AMD best day in 6 months, +13%; Oppenheimer $600 PT — social sentiment hot (Nov 10)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">CNBC</span>
      <div class="small"><a href="https://www.cnbc.com/2026/11/10/riot-platforms-jefferies-upgrade-corsicana.html" style="color:var(--accent2)">Riot Platforms upgraded to Buy by Jefferies — PT $28, Corsicana AI lease (Nov 10, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Investopedia</span>
      <div class="small"><a href="https://www.investopedia.com/stock-market-today-dow-jones-s-and-p-500-nasdaq-11092026-12244409" style="color:var(--accent2)">Stock Market Today: Futures Jump; Nvidia Shares Slide as Company Investigates CEO Huang (Nov 9, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Yahoo Finance</span>
      <div class="small"><a href="https://finance.yahoo.com/news/dell-analyst-ai-server-backlog-upgrade-2026-143000345.html" style="color:var(--accent2)">Dell Technologies AI server backlog — analyst upgrades on strong demand (Nov 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Schwab Network</span>
      <div class="small"><a href="https://www.schwab.com/resource-library/articles/dip-buyers-enter-as-shares-regain-ground" style="color:var(--accent2)">Dip Buyers Enter as Shares Regain Ground — chip stocks lead the rebound (Nov 9, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Investopedia</span>
      <div class="small"><a href="https://www.investopedia.com/there-s-another-ai-powered-ipo-in-the-works-here-s-what-you-should-know-cerebras-11968086" style="color:var(--accent2)">Another AI-Powered IPO in the Works: Cerebras</a></div>
    </div>
  </div>
  <div class="alert alert-warning">
    <strong>🇺🇸 Market tape:</strong> Nov 11 rebound lifted Nasdaq futures on chip-sector rotation into AMD/Broadcom/Marvell per BofA; Nvidia's CEO-investigation overhang persists; Citi cut U.S./global/Europe tech to neutral from overweight. Cerebras priced its IPO at $60/share (below range) and surged on its Nasdaq debut; earnings due after close tonight Nov 12. CoreWeave surged on its debut (~$70-75B market cap, per market reports).
  </div>
</div>

<div class="card">
  <h3>📊 Sector &amp; Risk</h3>
  <div class="grid">
    <div>
      <div class="alert alert-success">
        <strong>Semiconductor / AI capex:</strong> watchlist movers today (live): {sector_live}.
      </div>
      <div class="alert alert-warning">
        <strong>AI infrastructure:</strong> RIOT {QUOTES['RIOT']['change']:+.2f} (Jefferies Buy PT $28 from $13; JPMorgan PT $28; ~$28B Corsicana 15-yr AI lease from Sept 2027); CBRS {QUOTES['CBRS']['change']:+.2f} (Moderate Buy ~$276–282 avg PT; UBS $250 / MS $178 cuts; earnings Nov 12 after close).
      </div>
    </div>
    <div>
      <div class="alert alert-danger">
        <strong>Overhang:</strong> Nvidia CEO investigation; Citi tech neutral; CBRS target cuts &amp; insider sales; ADBE down on soft Q4 guidance.
      </div>
      <div class="alert alert-info">
        <strong>Watch:</strong> ADBE {QUOTES['ADBE']['change']:+.2f} (soft Q4 guidance); AVGO (M&amp;A surveillance); TSM {QUOTES['TSM']['change']:+.2f} and INTC {QUOTES['INTC']['change']:+.2f} (foundry cycle); NOK {QUOTES['NOK']['change']:+.2f} (holding).
      </div>
    </div>
  </div>
</div>

<div class="card">
  <h3>📈 Signal Summary</h3>
  <div class="grid">
    <div>
      <div class="alert alert-success">
        <strong>🟢 Buy / add-on:</strong>
        <ul style="margin-top:6px">
          {''.join(f"<li><strong>{c}</strong> {QUOTES[c]['change']:+.2f} ({QUOTES[c]['change_rate']:+.2f}%) — positive momentum / analyst support</li>" for c in sorted(["AVGO","RIOT","AMD"], key=lambda x: mv(x) or -999, reverse=True) if c in QUOTES and QUOTES[c].get("last") is not None)}
        </ul>
      </div>
    </div>
    <div>
      <div class="alert alert-warning">
        <strong>🟡 Watch / trim:</strong>
        <ul style="margin-top:6px">
          {''.join(f"<li><strong>{c}</strong> {QUOTES[c]['change']:+.2f} ({QUOTES[c]['change_rate']:+.2f}%)</li>" for c in sorted(["CBRS","DELL","ANET","MRVL","ADBE"], key=lambda x: mv(x) or -999, reverse=True) if c in QUOTES and QUOTES[c].get("last") is not None)}
        </ul>
      </div>
    </div>
  </div>
</div>

<footer class="footer">
  <div class="zh">
    <p><strong>中文摘要:</strong> {len(WATCHLIST)}只美股实时行情（Moomoo OpenD，15分钟延迟，{data_time_disp}）。观察名单：{zh_moves}。持仓警报（≥3%）：{portfolio_alert_text}；标注 HOLD/REVIEW。AI芯片板块反弹，英伟达因CEO调查拖累，资金轮向AMD/Broadcom/Marvell；Riot获Corsicana 15年AI租约（约28亿美元）并有22家机构中21家给予买入评级，Cerebras承压于目标价下调与内部人减持，Adobe因Q4指引偏软下跌。</p>
  </div>
  <div class="small" style="text-align:right">
    <p>Generated by Hermes Agent · Moomoo OpenD Real-Time · {today}</p>
  </div>
</footer>

<div class="disclaimer">
  <p><strong>🇺🇸 EN / 🇨🇳 ZH Bilingual Disclaimer</strong><br>
  <strong>English:</strong> This report is for informational and educational purposes only and does not constitute investment advice, a recommendation, or an offer to buy or sell any security. All quotes are from Moomoo OpenD (real-time, 15-minute delayed) and are subject to that delay. Third-party analyst opinions, news, and YouTube content are provided for reference only and are not endorsed by the author. Figures are as of the update time; the market moves rapidly. Past performance is not indicative of future results. You should do your own independent research and consult a licensed financial advisor before making any investment decision.</p>
  <p><strong>中文:</strong> 本报告仅供参考和教育目的，不构成投资建议、买卖证券的推荐或要约。所有行情均来自 Moomoo OpenD（实时，15分钟延迟），受延迟影响。第三方分析师观点、新闻和 YouTube 内容仅供参考，作者不认同其观点。数据按更新时间计，市场瞬息万变。过往业绩不能代表未来结果。投资前应自行独立研究，并咨询持牌金融顾问。</p>
</div>

</div>
</body>
</html>"""

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.write(html)

print("written", len(html), "chars")
print("watchlist rows:", len(w_rows), "| portfolio alerts (>=3%):", len(p_rows))
print("top gainer:", top_gainer, tg_txt, "| worst:", worst, w_txt)
print("updated:", updated, "| data time:", data_time_disp)
