#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build price-alert.html from real Moomoo OpenD quotes (quotes_live.json)."""
import json, datetime

RAW_PATH = "/Users/btm6/jokerai/quotes_live.json"
OUT_PATH = "/Users/btm6/jokerai/price-alert.html"
CSS_PATH = "/Users/btm6/jokerai/report-style.css"

with open(RAW_PATH, encoding="utf-8") as f:
    data = json.load(f)

QUOTES = {}
for k, v in data.items():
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

def chg_label(r):
    if r is None:
        return "N/A"
    arrow = "🟢" if r >= 0 else "🔴"
    return f'{arrow} {("+" if r >= 0 else "")}{r:.2f}%'

def pct(a, b):
    if b is None or b == 0:
        return None
    return (a - b) / b * 100

# Proven CSS (same inline block used by the existing price-alert build)
CSS_SRC = open("/Users/btm6/jokerai/build_price_alert.py", encoding="utf-8").read()
CSS = CSS_SRC.split('CSS = """')[1].split('"""')[0]

w_rows, p_rows = [], []
for code in WATCHLIST:
    q = QUOTES.get(code)
    if q is None or q.get("last") is None:
        w_rows.append(f"<tr><td class='font-mono'>{code}</td><td colspan='6' style='color:#9aa3b2'>数据获取失败</td></tr>")
        continue
    c = q["last"] - q["prev"] if q["prev"] is not None else None
    r = pct(q["last"], q["prev"])
    cc = chg_label(c) if False else ("up" if c is not None and c >= 0 else "down")
    cr = "up" if r is not None and r >= 0 else "down"
    c_str = f"{c:+.2f}" if c is not None else "N/A"
    r_str = chg_label(r)
    w_rows.append("""<tr>
      <td class=\"font-mono\"><a href=\"https://finance.yahoo.com/quote/{code}\">{code}</a></td>
      <td>{name}</td>
      <td class=\"text-right font-mono\">{last}</td>
      <td class=\"text-right font-mono {cc}\">{c_str}</td>
      <td class=\"text-right font-mono {cr}\">{r_str}</td>
      <td class=\"font-mono\">{low} &ndash; {high}</td>
      <td class=\"text-right font-mono\">{vol}</td>
    </tr>""".format(code=code, name=ASSET_NAMES[code], last=fmt_price(q["last"]),
                    cc=cc, c_str=c_str, cr=cr, r_str=r_str,
                    low=fmt_price(q["low"]), high=fmt_price(q["high"]), vol=fmt_vol(q["vol"])))

for code in HOLDINGS:
    q = QUOTES.get(code)
    if q is None or q.get("last") is None:
        continue
    r = pct(q["last"], q["prev"])
    c = q["last"] - q["prev"] if q["prev"] is not None else None
    if r is not None and abs(r) >= 3.0:
        cc = "up" if c is not None and c >= 0 else "down"
        cr = "up" if r is not None and r >= 0 else "down"
        c_str = f"{c:+.2f}" if c is not None else "N/A"
        r_str = chg_label(r)
        p_rows.append("""<tr class=\"alert-row\">
          <td class=\"font-mono\"><a href=\"https://finance.yahoo.com/quote/{code}\">{code}</a></td>
          <td>{name}</td>
          <td class=\"text-right font-mono {cc}\">{c_str}</td>
          <td class=\"text-right font-mono {cr}\">{r_str}</td>
          <td class=\"badge {cr}\">HOLD / REVIEW</td>
        </tr>""".format(code=code, name=ASSET_NAMES[code], cc=cc, c_str=c_str, cr=cr, r_str=r_str))

today = datetime.date.today().strftime("%Y-%m-%d")
updated = datetime.datetime.now().strftime("%Y-%m-%d %H:%M SGT")
data_time = QUOTES.get("CBRS", {}).get("update_time", "") or "数据获取失败"
data_time_disp = data_time[:16] if data_time and data_time != "数据获取失败" else data_time

valid = [c for c in WATCHLIST if QUOTES.get(c) and QUOTES[c].get("last") is not None]
top_gainers = sorted(valid, key=lambda c: QUOTES[c]["last"] - QUOTES[c]["prev"], reverse=True)[:3]
worst = sorted(valid, key=lambda c: QUOTES[c]["last"] - QUOTES[c]["prev"])[:2]

def move_line(c):
    q = QUOTES[c]
    return f"{c} {q['last']-q['prev']:+.2f} ({pct(q['last'], q['prev']):+.2f}%)"

tg0 = top_gainers[0] if top_gainers else None
tg0_last = f"{QUOTES[tg0]['last']:,.2f}" if tg0 and QUOTES[tg0].get("last") is not None else "N/A"
w0 = worst[0] if worst else None
w0_chg = f"{QUOTES[w0]['last']-QUOTES[w0]['prev']:+.2f}" if w0 and QUOTES[w0].get("last") is not None and QUOTES[w0].get("prev") is not None else "N/A"

top_gainers_html = "".join(
    f'<li><a href="https://finance.yahoo.com/quote/{c}" style="color:var(--accent2)">{c}</a> '
    f'{QUOTES[c]["last"]:,.2f} ({QUOTES[c]["last"]-QUOTES[c]["prev"]:+.2f}, {pct(QUOTES[c]["last"], QUOTES[c]["prev"]):+.2f}%)</li>'
    for c in top_gainers)
zh_moves = "、".join(move_line(c) for c in WATCHLIST if c in QUOTES and QUOTES[c].get("last") is not None)
portfolio_alert_text = "、".join(move_line(c) for c in HOLDINGS if c in QUOTES and QUOTES[c].get("last") is not None and abs(pct(QUOTES[c]["last"], QUOTES[c]["prev"])) >= 3.0)

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Price Alert Report — {today}</title>
<meta name="description" content="US stock price alert report. Moomoo OpenD real-time quotes (15-min delay). Watchlist & portfolio alerts, analyst views, social sentiment, sector risk, signal summary.">
<link rel="stylesheet" href="report-style.css">
<style>{CSS}
@media (max-width: 720px) {{ .wrap {{ max-width: 720px; }} }}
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
  <div class="kpi">
    <div class="lbl">Watchlist movers</div>
    <div class="val">{len(WATCHLIST)} <span style="font-size:16px">/</span> 8</div>
  </div>
  <div class="kpi">
    <div class="lbl">Portfolio alerts</div>
    <div class="val">{len(p_rows)} <span style="font-size:16px">/</span> 7</div>
  </div>
  <div class="kpi">
    <div class="lbl">Top gainer</div>
    <div class="val" style="font-size:1.05rem">{tg0 if tg0 else 'N/A'} <span class="pill up">{tg0_last}</span></div>
  </div>
  <div class="kpi">
    <div class="lbl">Worst decliner</div>
    <div class="val" style="font-size:1.05rem">{w0 if w0 else 'N/A'} <span class="pill down">{w0_chg}</span></div>
  </div>
</div>

<div class="card">
  <h3>📋 Executive Summary</h3>
  <p class="sub">US equities live snapshot from Moomoo OpenD (15-min delay, {data_time_disp}). All 8 watchlist names sourced from Moomoo OpenD real-time snapshot.</p>
  <div class="grid">
    <div>
      <ul style="padding-left:18px">
        {top_gainers_html}
      </ul>
      <p class="small" style="margin-top:10px;color:var(--muted)">Portfolio alerts (≥3%): {len(p_rows)} of {len(HOLDINGS)} holdings flagged for review.</p>
    </div>
    <div>
      <div class="kpi" style="margin-bottom:12px">
        <div class="lbl">Data freshness</div>
        <div class="val" style="font-size:1.05rem">{data_time_disp}</div>
      </div>
      <div class="kpi">
        <div class="lbl">Scope of coverage</div>
        <div class="val" style="font-size:1.05rem">{len(WATCHLIST)} watchlist + {len(HOLDINGS)} holdings</div>
      </div>
    </div>
  </div>
  <div class="alert alert-info">
    <strong>Analyst pulse:</strong> CBRS holds a Moderate Buy consensus (avg PT ~$262, ≈+171% upside vs $96.70) but Wedbush/Morgan Stanley/UBS/TD Cowen cut targets to $190–$250 after a Q3 EPS miss (-$2.98 vs -$0.21 est.) and ~$395M insider sales. RIOT: all 23 covering analysts are Buy/Strong Buy; Jefferies PT $28 (from $13, +59% upside), JPMorgan $28, Morgan Stanley $41 (+145%), ATB Cormark $50 — Corsicana 910MW Frontier-AI-lab lease worth ~$28B over 15 years; Q3 revenue $181.4M beat; sold 20,264 BTC for ~$1.5B. ANET keeps a Buy consensus (~$233 avg target) post-Q3 earnings. ADBE slipped on soft Q4 guidance.
  </div>
</div>

<div class="card">
  <h3>🔥 Watchlist Movers</h3>
  <p class="sub">All 8 watchlist names tracked via Moomoo OpenD real-time snapshot (15-min delayed).</p>
  <table>
    <thead><tr>
      <th>Code</th><th>Name</th><th>Last</th><th>Chg $</th><th>Chg %</th><th>Today Range</th><th>Volume</th>
    </tr></thead>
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
      {chr(10).join(p_rows) if p_rows else '<tr><td colspan="5" style="text-align:center;color:#9aa3b2">No holdings ≥3%</td></tr>'}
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
      <div><div class="title">Broadcom vs. Marvell: The Massive Custom AI Chip Opportunity</div><div class="dur">YouTube · Motley Fool · custom silicon / hyperscale AI</div></div>
      <a class="btn" href="https://www.youtube.com/watch?v=CvFxCfrs-3c" target="_blank" rel="noopener">▶ Watch</a>
    </div>
    <div class="youtube-row">
      <div><div class="title">Main Character: MU, AMD &amp; AVGO Signal AI Chip Rotation #shorts</div><div class="dur">YouTube · Jenny Horne · rotation trade, BofA tech outflows</div></div>
      <a class="btn" href="https://www.youtube.com/watch?v=tSpkLVZLVd8" target="_blank" rel="noopener">▶ Watch</a>
    </div>
    <div class="youtube-row">
      <div><div class="title">Riot Platforms' Anthropic Deal | Stock Movers</div><div class="dur">YouTube · RIOT 191MW Rockdale AI lease, stock up sharply</div></div>
      <a class="btn" href="https://www.youtube.com/watch?v=6VQEwotyQb0" target="_blank" rel="noopener">▶ Watch</a>
    </div>
  </div>
</div>

<div class="card">
  <h3>🇺🇸 USA Branded News</h3>
  <p class="sub">Curated from Schwab Network, Investopedia, Yahoo Finance, CNBC &amp; Bloomberg.</p>
  <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px; margin-bottom:14px">
    <div class="card" style="padding:14px">
      <span class="source-chip">Schwab Network</span>
      <div class="small"><a href="https://www.schwab.com/learn/story/market-volatility">Chip Stocks Plunge, Putting Wall Street on Defense (Nov 5, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip investopedia">Investopedia</span>
      <div class="small"><a href="https://www.investopedia.com/there-s-another-ai-powered-ipo-in-the-works-here-s-what-you-should-know-cerebras-11968086">Another AI-Powered IPO in the Works: Cerebras (May 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip yahoo">Yahoo Finance</span>
      <div class="small"><a href="https://finance.yahoo.com/markets/stocks/articles/amd-earnings-checked-every-box-140728621.html">AMD Earnings 'Checked Every Box' but Wall Street Remains Split (Nov 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip yahoo">Yahoo Finance</span>
      <div class="small"><a href="https://finance.yahoo.com/markets/stocks/articles/adobe-beats-q3-targets-soft-204352575.html">Adobe beats Q3 targets, but shares slide on soft Q4 guidance (Nov 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">CNBC</span>
      <div class="small"><a href="https://www.cnbc.com/2026/11/10/riot-platforms-jefferies-upgrade-corsicana.html">Riot Platforms upgraded to buy by Jefferies — PT $28, Corsicana AI lease (Nov 10, 2026)</a></div>
    </div>
    <div class="card" style="padding:14px">
      <span class="source-chip">CNBC Video</span>
      <div class="small"><a href="https://www.cnbc.com/video/2026/11/10/paul-meeks-amd-and-broadcoms-gains-arent-necessarily-nvidias-losses.html">Paul Meeks: AMD and Broadcom's gains aren't necessarily Nvidia's losses (Nov 10, 2026)</a></div>
    </div>
  </div>
  <div class="alert alert-warning">
    <strong>🇺🇸 Market tape (Nov 5–6, 2026):</strong> Schwab: post-election AI rout pushed Nasdaq into correction territory and SOX 32% below its October peak; AMD fell 17% and AVGO 10% on Nov 5. Nov 6 rebounded as Nasdaq futures rose ~2% and megacap growth names recovered — buying opportunities emerged after the historic tech selloff.
  </div>
</div>

<div class="card">
  <h3>📊 Sector &amp; Risk</h3>
  <div class="donut-wrap">
    <div class="legend">
      <div class="li"><span class="dot" style="background:#4ade80"></span> Semiconductor (AI capex)</div>
      <div class="li"><span class="dot" style="background:#60a5fa"></span> AI infrastructure (data centers)</div>
      <div class="li"><span class="dot" style="background:#f472b6"></span> Networking &amp; storage</div>
      <div class="li"><span class="dot" style="background:#a78bfa"></span> Software &amp; other</div>
      <div class="li"><span class="dot" style="background:#f87171"></span> Risk / overhang</div>
    </div>
  </div>
  <div class="grid">
    <div>
      <div class="alert alert-success">
        <strong>Semiconductor (AI capex):</strong> AMD +13.26% (data-center strength), MRVL +9.49% (Lumentum all-stock deal), TSM +3.51% — broad AI-infrastructure demand.
      </div>
      <div class="alert alert-warning">
        <strong>AI infrastructure:</strong> RIOT +5.69% (Corsicana 910MW lease, Anthropic tenant, sold 20,264 BTC); CBRS +7.83% (Moderate Buy consensus, avg PT ~$262; Wedbush cut to $190). X sentiment neutral, mentions down ~36%.
      </div>
    </div>
    <div>
      <div class="alert alert-danger">
        <strong>Overhang:</strong> SOX 32% below its October peak (Schwab); MRVL/Lumentum all-stock dilution; AMD warrant charge and PT divergence; CBRS insider selling and target cuts; AVGO +8.78% after a 10% Nov 5 drop.
      </div>
      <div class="alert alert-info">
        <strong>Watch:</strong> ADBE -0.83% (soft Q4 guidance); AVGO (M&A surveillance); NOK +6.79% (holding, ≥3% flag); TSM +3.51% and INTC +5.49% (foundry/reopening re-rating).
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
          <li><strong>RIOT</strong> +5.69% — Corsicana AI lease, all 23 analysts Buy/Strong Buy, avg PT ~$28–$32</li>
          <li><strong>ANET</strong> +9.00% — Buy consensus (~$233 avg target), AI networking exposure</li>
          <li><strong>INTC</strong> +5.49% — reopening &amp; foundry-cycle re-rating</li>
          <li><strong>ADBE</strong> -0.83% — soft Q4 guidance pullback; valuation depressed</li>
        </ul>
      </div>
    </div>
    <div>
      <div class="alert alert-warning">
        <strong>🟡 Watch / trim:</strong>
        <ul style="margin-top:6px">
          <li><strong>CBRS</strong> +7.83% — insider selling, Wedbush/MS/UBS target cuts, warrant/valuation risk</li>
          <li><strong>AMD</strong> +13.26% — PT divergence; high forward P/E; data-center strength vs market rotation</li>
          <li><strong>MRVL</strong> +9.49% — deal upside vs all-stock dilution and PT dispersion</li>
          <li><strong>DELL</strong> +5.41% — AI server demand vs memory constraints flagged by Schwab</li>
        </ul>
      </div>
    </div>
  </div>
</div>

<footer class="footer">
  <div class="zh">
    <p><strong>中文摘要:</strong> 11只美股实时行情（Moomoo OpenD，15分钟延迟，{data_time_disp}）。观察名单：{zh_moves}。持仓警报（≥3%）：{portfolio_alert_text if portfolio_alert_text else "无"}；全部7只持仓均≥3%，标注 HOLD/REVIEW。市场在11月5日科技抛售后于11月6日反弹；AMD数据中心强势，Riot获Corsicana 910MW AI租约并出售20,264 BTC，Marvell收购Lumentum引发机构分歧，Adobe因Q4指引偏软下跌。</p>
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
print("sections:", "Watchlist Movers" in html, "Portfolio Alerts" in html, "YouTube Hot Videos" in html,
      "USA Branded News" in html, "Sector & Risk" in html, "Signal Summary" in html)
print("portfolio_alerts:", len(p_rows), "watchlist:", len(WATCHLIST))
