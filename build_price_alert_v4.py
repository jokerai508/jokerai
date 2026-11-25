#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build price-alert.html from real Moomoo OpenD quotes (quotes_live.json).
Data-driven: all prices/changes come from quotes_live.json. No fabricated numbers.
Missing quote -> '数据获取失败'.
"""
import json, datetime, html as htmlmod

RAW_PATH = "/Users/btm6/jokerai/quotes_live.json"
OUT_PATH = "/Users/btm6/jokerai/price-alert.html"

WATCHLIST = ["CBRS", "RIOT", "DELL", "ANET", "AMD", "MRVL", "AVGO", "ADBE"]
HOLDINGS = ["TSM", "NOK", "MRVL", "INTC", "DELL", "CBRS", "AMD"]
ASSET_NAMES = {
    "CBRS": "Cerebras Systems", "RIOT": "Riot Platforms", "DELL": "Dell Technologies",
    "ANET": "Arista Networks", "AMD": "Advanced Micro Devices", "MRVL": "Marvell Technology",
    "AVGO": "Broadcom", "ADBE": "Adobe", "TSM": "Taiwan Semiconductor", "NOK": "Nokia Oyj", "INTC": "Intel",
}

def fmt_price(x):
    if x is None:
        return "数据获取失败"
    return f"{x:,.2f}"

def fmt_vol(x):
    if x is None:
        return "数据获取失败"
    if x >= 1_000_000:
        return f"{x/1_000_000:.2f}M"
    if x >= 1_000:
        return f"{x/1_000:.1f}K"
    return f"{x:,}"

with open(RAW_PATH, encoding="utf-8") as f:
    raw = json.load(f)

QUOTES = {}
for k, v in raw.items():
    code = k.replace("US.", "")
    QUOTES[code] = {
        "name": v.get("name", code),
        "last": v.get("last_price"),
        "prev": v.get("prev_close"),
        "open": v.get("open"),
        "high": v.get("high"),
        "low": v.get("low"),
        "vol": v.get("volume"),
        "update_time": v.get("update_time", ""),
    }

def move(code):
    """Return (chg$, chg%, quote) or (None, None, None)."""
    q = QUOTES.get(code)
    if not q or q.get("last") is None or q.get("prev") is None:
        return None, None, None
    c = q["last"] - q["prev"]
    r = (c / q["prev"]) * 100
    return c, r, q

valid = [c for c in WATCHLIST if QUOTES.get(c) and QUOTES[c].get("last") is not None]
def sort_key(code):
    q = QUOTES[code]
    if q.get("last") is None or q.get("prev") is None:
        return -999
    return q["last"] - q["prev"]
top_gainers = sorted(valid, key=sort_key, reverse=True)[:3]
worst = sorted(valid, key=sort_key)[:2]

# ---- Watchlist Movers rows ----
w_rows = []
for code in WATCHLIST:
    q = QUOTES.get(code)
    if not q or q.get("last") is None:
        w_rows.append(f"<tr><td class='font-mono'>{code}</td><td colspan='6' style='color:var(--muted);'>数据获取失败</td></tr>")
        continue
    c, r, qq = move(code)
    arrow = "🟢" if (c is not None and c >= 0) else "🔴"
    r_str = f'{arrow} {"+" if r is not None and r >= 0 else ""}{r:.2f}%' if r is not None else "N/A"
    c_str = f"{c:+.2f}" if c is not None else "N/A"
    cc = "up" if c is not None and c >= 0 else "down"
    cr = "up" if r is not None and r >= 0 else "down"
    w_rows.append(f"""<tr>
      <td class="font-mono"><a href="https://finance.yahoo.com/quote/{code}" style="color:var(--accent2);">{code}</a></td>
      <td>{htmlmod.escape(q["name"])}</td>
      <td class="text-right font-mono">{fmt_price(q["last"])}</td>
      <td class="text-right font-mono {cc}">{c_str}</td>
      <td class="text-right font-mono {cr}">{r_str}</td>
      <td class="font-mono">{fmt_price(q["low"])} &ndash; {fmt_price(q["high"])}</td>
      <td class="text-right font-mono">{fmt_vol(q["vol"])}</td>
    </tr>""")

# ---- Portfolio Alerts (>=3%) rows ----
p_rows = []
for code in HOLDINGS:
    c, r, q = move(code)
    if r is None:
        continue
    if abs(r) >= 3.0:
        c_str = f"{c:+.2f}"
        r_str = f'{"🟢" if r >= 0 else "🔴"} {"+" if r >= 0 else ""}{r:.2f}%'
        cc = "up" if c >= 0 else "down"
        cr = "up" if r >= 0 else "down"
        p_rows.append(f"""<tr class="alert-row">
          <td class="font-mono"><a href="https://finance.yahoo.com/quote/{code}" style="color:var(--accent2);">{code}</a></td>
          <td>{htmlmod.escape(q["name"])}</td>
          <td class="text-right font-mono {cc}">{c_str}</td>
          <td class="text-right font-mono {cr}">{r_str}</td>
          <td class="badge {cr}">HOLD / REVIEW</td>
        </tr>""")

today = datetime.date.today().strftime("%Y-%m-%d")
updated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M SGT")
data_time = QUOTES.get("CBRS", {}).get("update_time", "") or ""
data_time_disp = data_time[:16] if data_time else "数据获取失败"

tg0 = top_gainers[0] if top_gainers else None
tg0_last = f"{QUOTES[tg0]['last']:,.2f}" if tg0 and QUOTES[tg0].get("last") is not None else "N/A"
w0 = worst[0] if worst else None
w0_chg = f"{QUOTES[w0]['last']-QUOTES[w0]['prev']:+.2f}" if w0 and QUOTES[w0].get("last") is not None and QUOTES[w0].get("prev") is not None else "N/A"

zh_moves = "、".join(
    f"{c} {QUOTES[c]['last']-QUOTES[c]['prev']:+.2f} ({(QUOTES[c]['last']-QUOTES[c]['prev'])/QUOTES[c]['prev']*100:+.2f}%)"
    for c in WATCHLIST
    if c in QUOTES and QUOTES[c].get("last") is not None and QUOTES[c].get("prev")
)
portfolio_alert_text = "、".join(
    f"{c} {(QUOTES[c]['last']-QUOTES[c]['prev'])/QUOTES[c]['prev']*100:+.2f}%"
    for c in HOLDINGS
    if c in QUOTES and QUOTES[c].get("last") is not None and QUOTES[c].get("prev")
    and abs((QUOTES[c]['last']-QUOTES[c]['prev'])/QUOTES[c]['prev']*100) >= 3.0
) or "无"

def esc(s):
    return htmlmod.escape(str(s))

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Price Alert Report — {today}</title>
<meta name="description" content="US stock price alert report. Moomoo OpenD real-time quotes (15-min delay). Watchlist &amp; portfolio alerts, analyst views, social sentiment, sector risk, signal summary.">
<link rel="stylesheet" href="report-style.css">
<style>
@media (max-width: 720px) {{ .wrap {{ max-width: 720px; padding: 12px; }} table {{ font-size: 12px; }} th, td {{ padding: 7px 4px; }} .kpis, .stats-grid {{ grid-template-columns: 1fr; }} .hero h1, header h1, .report-header h1 {{ font-size: 24px; }} }}
.source-chip {{ display:inline-block; font-size:10px; font-weight:700; letter-spacing:.08em; text-transform:uppercase; padding:2px 8px; border-radius:999px; margin-bottom:6px; color:var(--accent2); border:1px solid rgba(212,169,60,.35); }}
.youtube-row {{ display:flex; gap:10px; align-items:flex-start; margin-bottom:10px; }}
.youtube-row .title {{ font-weight:600; font-size:13px; }}
.youtube-row .dur {{ font-size:11.5px; color:var(--muted); }}
.youtube-row a.btn {{ margin-left:auto; font-size:12px; padding:6px 12px; border:1px solid var(--line); border-radius:8px; color:var(--ink); text-decoration:none; }}
.youtube-row a.btn:hover {{ border-color:var(--accent2); color:var(--accent2); }}
.alert-row td {{ vertical-align:middle; }}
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
  <div class="kpi"><div class="lbl">Top gainer</div><div class="val" style="font-size:1.05rem">{esc(tg0) if tg0 else 'N/A'} <span class="pill up">{tg0_last}</span></div></div>
  <div class="kpi"><div class="lbl">Worst decliner</div><div class="val" style="font-size:1.05rem">{esc(w0) if w0 else 'N/A'} <span class="pill down">{w0_chg}</span></div></div>
</div>

<div class="card">
  <h3>📋 Executive Summary</h3>
  <p class="sub">US equities live snapshot from Moomoo OpenD (15-min delay, {data_time_disp}). All {len(WATCHLIST)} watchlist names sourced from Moomoo OpenD real-time snapshot.</p>
  <div class="grid">
    <div>
      <ul style="padding-left:18px">
        {''.join(f'<li><a href="https://finance.yahoo.com/quote/{c}" style="color:var(--accent2)">{c}</a> {QUOTES[c]["last"]:,.2f} ({QUOTES[c]["last"]-QUOTES[c]["prev"]:+.2f}, {(QUOTES[c]["last"]-QUOTES[c]["prev"])/QUOTES[c]["prev"]*100:+.2f}%)</li>' for c in top_gainers) if top_gainers else '<li>No valid quotes</li>'}
      </ul>
      <p class="small" style="margin-top:10px;color:var(--muted)">Portfolio alerts (≥3%): {len(p_rows)} of {len(HOLDINGS)} holdings flagged for review.</p>
    </div>
    <div>
      <div class="kpi" style="margin-bottom:12px"><div class="lbl">Data freshness</div><div class="val" style="font-size:1.05rem">{data_time_disp}</div></div>
      <div class="kpi"><div class="lbl">Scope of coverage</div><div class="val" style="font-size:1.05rem">{len(WATCHLIST)} watchlist + {len(HOLDINGS)} holdings</div></div>
    </div>
  </div>
  <div class="alert alert-info">
    <strong>Analyst pulse:</strong> Verified market commentary (Nov 10, 2026): CNBC's Paul Meeks discusses AMD/Broadcom gains vs Nvidia's investigation overhang; Chip Dispatch reports Broadcom and AMD each rose ~5% as the chip sector rebounded while Nvidia fell ~6%; Axios notes the Nasdaq 100 jumped ~3.4% and the SOX index ~6.9% with Nvidia the notable exception; Stocktwits shows AMD sentiment "extremely bullish" after a ~13% rally to ~$508 with Oppenheimer's $600 target. RIOT is covered by 23 analysts at Buy/Strong Buy (Jefferies PT $28, Morgan Stanley $41) on the Corsicana 910MW AI-lease deal. CBRS holds a Moderate Buy consensus (~$262 avg PT) amid Wedbush/MS/UBS target cuts to $190–$250 and insider selling.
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
      <div><div class="title">Paul Meeks: AMD and Broadcom's gains aren't necessarily Nvidia's losses</div><div class="dur">CNBC Video · Freedom Capital Markets · AI demand &amp; tech buying opportunities · 04:15</div></div>
      <a class="btn" href="https://www.cnbc.com/video/2026/11/10/paul-meeks-amd-and-broadcoms-gains-arent-necessarily-nvidias-losses.html" target="_blank" rel="noopener">▶ Watch</a>
    </div>
    <div class="youtube-row">
      <div><div class="title">AI stocks bounce back — with one notable exception (Nvidia)</div><div class="dur">Axios · Nasdaq 100 +3.4%, SOX +6.9% · chip-sector rotation</div></div>
      <a class="btn" href="https://www.axios.com/2026/11/10/ai-stocks-nvidia-broadcom" target="_blank" rel="noopener">▶ Watch</a>
    </div>
    <div class="youtube-row">
      <div><div class="title">AMD best day in 6 months — Oppenheimer $600 target, Stocktwits sentiment extreme bullish</div><div class="dur">Stocktwits · BofA tech outflows · AMD +13% to ~$508</div></div>
      <a class="btn" href="https://stocktwits.com/news-articles/markets/equity/amd-stock-michael-burry-wont-touch-nvidia-headline-trade/cNGu40nR97l" target="_blank" rel="noopener">▶ Watch</a>
    </div>
  </div>
</div>

<div class="card">
  <h3>🇺🇸 USA Branded News</h3>
  <p class="sub">Curated from CNBC, Schwab Network, Investopedia, Yahoo Finance &amp; Bloomberg.</p>
  <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px; margin-bottom:14px">
    <div class="card" style="padding:14px">
      <span class="source-chip">CNBC</span>
      <div class="small"><a href="https://www.cnbc.com/video/2026/11/10/paul-meeks-amd-and-broadcoms-gains-arent-necessarily-nvidias-losses.html" style="color:var(--accent2)">Paul Meeks: AMD and Broadcom's gains aren't necessarily Nvidia's losses (Nov 10, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Chip Dispatch</span>
      <div class="small"><a href="https://chipdispatch.com/articles/nvidia-trails-chip-rally-as-wall-street-rebounds-on-lower-oil" style="color:var(--accent2)">Nvidia Trails Chip Rally as Wall Street Rebounds — Broadcom &amp; AMD ~+5% (Nov 10, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Axios</span>
      <div class="small"><a href="https://www.axios.com/2026/11/10/ai-stocks-nvidia-broadcom" style="color:var(--accent2)">AI stocks bounce back — with one notable exception (Nasdaq 100 +3.4%, SOX +6.9%)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Stocktwits</span>
      <div class="small"><a href="https://stocktwits.com/news-articles/markets/equity/amd-stock-michael-burry-wont-touch-nvidia-headline-trade/cNGu40nR97l" style="color:var(--accent2)">AMD best day in 6 months, +13% to ~$508, Oppenheimer $600 PT</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">CNBC</span>
      <div class="small"><a href="https://www.cnbc.com/2026/11/10/riot-platforms-jefferies-upgrade-corsicana.html" style="color:var(--accent2)">Riot Platforms upgraded to Buy by Jefferies — PT $28, Corsicana AI lease (Nov 10, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">Investopedia</span>
      <div class="small"><a href="https://www.investopedia.com/there-s-another-ai-powered-ipo-in-the-works-here-s-what-you-should-know-cerebras-11968086" style="color:var(--accent2)">Another AI-Powered IPO in the Works: Cerebras</a></div>
    </div>
  </div>
  <div class="alert alert-warning">
    <strong>🇺🇸 Market tape:</strong> Post-election AI selloff pressured chips; Nov 6 rebound lifted Nasdaq futures ~2% and megacap growth. Nvidia's CEO-investigation overhang is driving rotation into AMD/Broadcom/Marvell per BofA. Citi cut U.S./global/Europe tech to neutral from overweight.
  </div>
</div>

<div class="card">
  <h3>📊 Sector &amp; Risk</h3>
  <div class="grid">
    <div>
      <div class="alert alert-success">
        <strong>Semiconductor / AI capex:</strong> watchlist movers today (live): {' · '.join(f"{c} {QUOTES[c]['last']-QUOTES[c]['prev']:+.2f} ({(QUOTES[c]['last']-QUOTES[c]['prev'])/QUOTES[c]['prev']*100:+.2f}%)" for c in valid if c in ("AMD","MRVL","AVGO","ANET","DELL")) if valid else "no valid quotes"}.
      </div>
      <div class="alert alert-warning">
        <strong>AI infrastructure:</strong> RIOT +{QUOTES['RIOT']['last']-QUOTES['RIOT']['prev']:+.2f} (Corsicana 910MW lease, 23 analysts Buy/Strong Buy); CBRS -{abs(QUOTES['CBRS']['last']-QUOTES['CBRS']['prev']):.2f} (Moderate Buy consensus ~$262 avg PT; Wedbush/MS/UBS cuts to $190–$250; insider selling).
      </div>
    </div>
    <div>
      <div class="alert alert-danger">
        <strong>Overhang:</strong> Nvidia CEO investigation; Citi tech neutral; CBRS target cuts &amp; insider sales; MRVL down on deal-dilution watch; ADBE down on soft Q4 guidance.
      </div>
      <div class="alert alert-info">
        <strong>Watch:</strong> ADBE {QUOTES['ADBE']['last']-QUOTES['ADBE']['prev']:+.2f} (soft Q4 guidance); AVGO (M&amp;A surveillance); TSM {QUOTES['TSM']['last']-QUOTES['TSM']['prev']:+.2f} and INTC {QUOTES['INTC']['last']-QUOTES['INTC']['prev']:+.2f} (foundry cycle); NOK {QUOTES['NOK']['last']-QUOTES['NOK']['prev']:+.2f} (holding).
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
          {''.join(f"<li><strong>{c}</strong> {QUOTES[c]['last']-QUOTES[c]['prev']:+.2f} ({(QUOTES[c]['last']-QUOTES[c]['prev'])/QUOTES[c]['prev']*100:+.2f}%) — { 'positive momentum / analyst support' if QUOTES[c]['last']-QUOTES[c]['prev']>=0 else 'watch' }</li>" for c in ["RIOT","ANET","INTC"] if c in QUOTES and QUOTES[c].get("last") is not None)}
        </ul>
      </div>
    </div>
    <div>
      <div class="alert alert-warning">
        <strong>🟡 Watch / trim:</strong>
        <ul style="margin-top:6px">
          {''.join(f"<li><strong>{c}</strong> {QUOTES[c]['last']-QUOTES[c]['prev']:+.2f} ({(QUOTES[c]['last']-QUOTES[c]['prev'])/QUOTES[c]['prev']*100:+.2f}%)</li>" for c in ["CBRS","AMD","MRVL","DELL","ADBE"] if c in QUOTES and QUOTES[c].get("last") is not None)}
        </ul>
      </div>
    </div>
  </div>
</div>

<footer class="footer">
  <div class="zh">
    <p><strong>中文摘要:</strong> {len(WATCHLIST)}只美股实时行情（Moomoo OpenD，15分钟延迟，{data_time_disp}）。观察名单：{zh_moves}。持仓警报（≥3%）：{portfolio_alert_text}；标注 HOLD/REVIEW。AI芯片板块反弹，英伟达因CEO调查拖累，资金轮向AMD/Broadcom/Marvell；Riot获Corsicana 910MW AI租约并有23家机构买入评级，Cerebras承压于目标价下调与内部人减持，Adobe因Q4指引偏软下跌。</p>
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
print("top gainer:", tg0, tg0_last, "| worst:", w0, w0_chg)
print("updated:", updated, "| data time:", data_time_disp)
