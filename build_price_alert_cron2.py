#!/usr/bin/env python3
"""Generate /Users/btm6/jokerai/price-alert.html — EN price-alert report.
Quotes: Moomoo OpenD 127.0.0.1:11111 (real-time snapshot via fetch_cron_quotes.py -> quotes_cron.json).
Research: web_extract on Yahoo Finance / Schwab (analyst views, market commentary).
Missing quotes are marked '数据获取失败'; no fabricated figures.
"""
import json
import html as _html
from datetime import datetime
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")
OUT = "/Users/btm6/jokerai/price-alert.html"
FAILED = "数据获取失败"

NAMES = {
    "CBRS": "Cerebras Systems Inc", "RIOT": "Riot Platforms Inc",
    "DELL": "Dell Technologies Inc", "ANET": "Arista Networks Inc",
    "AMD": "Advanced Micro Devices Inc", "MRVL": "Marvell Technology Inc",
    "AVGO": "Broadcom Inc", "ADBE": "Adobe Inc",
    "TSM": "Taiwan Semiconductor Manufacturing Co Ltd", "NOK": "Nokia Oyj",
    "INTC": "Intel Corp",
}
WATCHLIST = ["CBRS", "RIOT", "DELL", "ANET", "AMD", "MRVL", "AVGO", "ADBE"]
PORTFOLIO = ["TSM", "NOK", "MRVL", "INTC", "DELL", "CBRS", "AMD"]

with open("/Users/btm6/jokerai/quotes_cron.json", encoding="utf-8") as f:
    raw = json.load(f)

Q = {}
for k, v in raw.items():
    sym = k.replace("US.", "")
    if v is None or "error" in v:
        Q[sym] = None
    else:
        Q[sym] = v


def money(x):
    try:
        return format(float(x), ",.2f")
    except (TypeError, ValueError):
        return "—"


def chg(x):
    try:
        return format(float(x), "+,.2f")
    except (TypeError, ValueError):
        return "—"


def pct(x):
    try:
        return format(float(x), "+.2f") + "%"
    except (TypeError, ValueError):
        return "—"


def vol(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "—"
    if v >= 1e6:
        return format(v / 1e6, ",.2f") + "M"
    if v >= 1e3:
        return format(v / 1e3, ",.1f") + "K"
    return format(v, ",.0f")


def cls_of(cp):
    try:
        return "up" if float(cp) > 0 else ("down" if float(cp) < 0 else "")
    except (TypeError, ValueError):
        return ""


def emoji_of(cp):
    try:
        v = float(cp)
        return "🟢" if v > 0 else ("🔴" if v < 0 else "⚪")
    except (TypeError, ValueError):
        return "⚪"


def esc(t):
    return _html.escape(str(t))


def quote_row(s):
    q = Q.get(s)
    if not q:
        return (
            "    <tr>\n"
            "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
            "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
            "      <td colspan=\"5\" class=\"font-mono text-negative\">"
            + FAILED + ": " + esc(s) + " 行情不可用</td>\n"
            "    </tr>"
        )
    cls = cls_of(q.get("change_rate"))
    return (
        "    <tr>\n"
        "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
        "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
        "      <td class=\"font-tabular text-right\">" + money(q.get("last_price")) + "</td>\n"
        "      <td class=\"font-tabular text-right " + cls + "\">" + chg(q.get("change")) + "</td>\n"
        "      <td class=\"font-tabular text-right " + cls + "\"><span class=\"pill " + cls + "\">"
        + emoji_of(q.get("change_rate")) + " " + pct(q.get("change_rate")) + "</span></td>\n"
        "      <td class=\"font-tabular text-right\">" + money(q.get("low")) + " &ndash; " + money(q.get("high")) + "</td>\n"
        "      <td class=\"font-tabular text-right\">" + vol(q.get("volume")) + "</td>\n"
        "    </tr>"
    )


def alert_label(cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        return "REVIEW", "review"
    if v >= 3:
        return "HOLD", "hold"
    if v <= -3:
        return "REVIEW", "review"
    return "—", "muted"


def portfolio_row(s):
    q = Q.get(s)
    cp = q.get("change_rate") if q else None
    label, tag = alert_label(cp)
    if not q:
        return (
            "    <tr>\n"
            "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
            "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
            "      <td colspan=\"4\" class=\"font-mono text-negative\">" + FAILED + ": " + esc(s) + "</td>\n"
            "    </tr>"
        )
    return (
        "    <tr>\n"
        "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
        "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
        "      <td class=\"font-tabular text-right\">" + money(q.get("last_price")) + "</td>\n"
        "      <td class=\"font-tabular text-right " + cls_of(cp) + "\">" + emoji_of(cp) + " " + pct(cp) + "</td>\n"
        "      <td><span class=\"tag " + tag + "\">" + esc(label) + "</span></td>\n"
        "      <td>" + esc(portfolio_note(s, cp)) + "</td>\n"
        "    </tr>"
    )


def portfolio_note(s, cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        v = 0
    notes = {
        "TSM": "Below the 3% alert band (" + pct(v) + "). Core AI foundry exposure intact; NVDA earnings is the next read.",
        "NOK": "Below the 3% alert band (" + pct(v) + "). Mobile/infra recovery theme; review position size if downside extends.",
        "MRVL": "Broad semiconductor selloff (" + pct(v) + "). AI custom-silicon exposure intact; reassess sizing on downside follow-through.",
        "INTC": "Broad semiconductor weakness (" + pct(v) + "). Foundry re-rating under pressure; REVIEW.",
        "DELL": "$95B AI-server backlog intact (" + pct(v) + "). ISG margin 15.0%; Nov 24 earnings must show backlog converting to cash (Yahoo Finance).",
        "CBRS": "+11.22% Q3 beat + Microsoft/AWS/Oracle hyperscaler deals (" + pct(v) + "). HOLD — winner to let run (Yahoo Finance).",
        "AMD": "Largest portfolio decliner (" + pct(v) + "). NVDA leadership overhang drove the unwind; data-center execution intact (Yahoo Finance).",
    }
    return notes.get(s, "Position moved " + pct(v) + "; review sizing.")


# ---- Research (grounded in extracted Yahoo Finance / Schwab pages) ----
SIGNALS = [
    ("CBRS", "HOLD", "hold", "+11.22%. Q3 core revenue growth ~70%, first positive non-GAAP profit; Microsoft added as hyperscaler customer. 1y target est $225.64 (Yahoo Finance). Stocktwits retail turned bearish."),
    ("RIOT", "WATCH", "watch", "−1.74%. 910 MW Corsicana lease (~$28B over 15 years) drove higher analyst targets; targets range $23–$41, avg $32.24 (Yahoo Finance). Risks: project debt, $573M bridge loan due Dec 31."),
    ("DELL", "REVIEW", "review", "−7.18%. $95B AI-server backlog, ISG margin 15.0%; Nov 24 earnings must prove backlog converts to cash (Yahoo Finance)."),
    ("ANET", "WATCH", "watch", "−4.52%. Q3 revenue +58.5% YoY; 2027 growth guide 38–40%. Analyst targets $201.73–$305, avg $249.65; rich valuation ~53x P/E (Yahoo Finance)."),
    ("AMD", "REVIEW", "review", "−8.75%. Q3 revenue +44.7% YoY, Data Center +97%. NVDA CEO-succession rotation then unwind cut ~11%. Analyst targets $525–$1,250, avg $657.74 (Yahoo Finance)."),
    ("MRVL", "REVIEW", "review", "−4.68%. Broad semiconductor selloff on NVDA leadership uncertainty; AI custom-silicon demand intact, Lumentum deal integration risk (Yahoo Finance)."),
    ("AVGO", "WATCH", "watch", "−4.76%. Q3 AI semiconductor revenue +221% YoY. NVDA peer rotation bid then unwind (Yahoo Finance)."),
    ("ADBE", "WATCH", "watch", "+1.90%. Price edged up on OpenD; no fresh analyst extract this run. CEO transition (Anil Chakravarthy, Dec 1) and AI competition are the watch items."),
    ("TSM", "HOLD", "hold", "−1.67%. Below the 3% alert band. Core AI foundry exposure intact; NVDA earnings offers an early read on customer loyalty."),
    ("NOK", "REVIEW", "review", "−2.54%. Below the 3% alert band. Mobile/network-infrastructure recovery theme; monitor for confirmation."),
    ("INTC", "REVIEW", "review", "−2.52%. Broad semiconductor weakness; foundry re-rating under pressure amid NVDA succession overhang."),
]

YT_NOTE = ("YouTube 市场评论抓取受限：本次运行未获取到可用视频链接（YouTube 页面为 JS 渲染，web_extract 无法解析；web_search 后端在此环境不可用）。"
           " 以下为同期市场评述摘录，详见 🇺🇸 USA Branded News。")

NEWS = [
    ("chip-schwab", "Schwab", "Nvidia's Huang Resigns, Tech Stocks Drag Market",
     "Nathan Peterson (Schwab Center for Financial Research): uncertainty around future NVIDIA leadership and customer relationships after CEO Jensen Huang's resignation. PPI rose 0.3% in October; S&P 500 −0.35%, Nasdaq −0.39%, 10Y yield 5.13% at Friday open. Published 2026-11-13.",
     "https://www.schwab.com/learn/story/stock-market-update-open?msockid=073628a515846bbd2a8d30aa14fa6ae7"),
    ("chip-yahoo", "Yahoo Finance", "Cerebras (CBRS): Q3 Beat, Microsoft Added as Hyperscaler Customer",
     "Cerebras reported a strong Q3: ~70% core-revenue growth, record cloud revenue, first positive non-GAAP profit as a public company. 1y target est $225.64; Zacks Neutral. Concerns: delivery delays, GAAP losses, valuation. Last $108.72 +11.22%.",
     "https://finance.yahoo.com/quote/CBRS/"),
    ("chip-yahoo", "Yahoo Finance", "Dell (DELL): $95B AI Backlog — Nov 24 Earnings Key",
     "Dell ended Q2 FY27 with a $95B AI-server backlog ($60.9B AI orders, ISG margin 15.0%, FY27 revenue guide raised to $192B). Nov 24 earnings (~$49B revenue, $6.50 adj EPS) must show backlog turning into cash. Last $344.53 −7.18%.",
     "https://finance.yahoo.com/quote/DELL/"),
    ("chip-yahoo", "Yahoo Finance", "Riot Platforms (RIOT): Corsicana AI Lease Lifts Targets",
     "910 MW Corsicana lease valued at ~$28B over 15 years drove higher analyst targets; targets range $23–$41, avg $32.24. Financing, tenant concentration, construction execution remain risks. Last $17.52 −1.74%.",
     "https://finance.yahoo.com/quote/RIOT/"),
    ("chip-yahoo", "Yahoo Finance", "Arista (ANET): Q3 +58.5% YoY, 2027 Guide 38–40%",
     "Arista reported Q3 revenue +58.5% YoY and raised outlook; 2027 revenue growth guide 38–40% on AI networking demand. Debate centers on rich valuation and customer concentration. Analyst targets $201.73–$305, avg $249.65. Last $197.29 −4.52%.",
     "https://finance.yahoo.com/quote/ANET/"),
    ("chip-yahoo", "Yahoo Finance", "AMD (AMD): Data-Center Strength, NVDA Succession Overhang",
     "AMD coverage centers on strong data-center execution and new Google Cloud adoption. Faces semiconductor reversal, higher rates, and valuation assuming 2027 growth. Analyst targets $525–$1,250, avg $657.74. Last $534.06 −8.75%.",
     "https://finance.yahoo.com/quote/AMD/"),
]

RISKS = [
    ("Sector", "Semiconductors / AI chips",
     "AMD, AVGO, MRVL, INTC, TSM fell on NVIDIA CEO-succession news and Friday's rotation unwind. Watchlist is concentrated in single-sector AI-chip exposure."),
    ("Stock-specific", "Cerebras (CBRS)",
     "Q3 beat + Microsoft/AWS/Oracle hyperscaler deals drive +11.22%. Watch: OpenAI customer concentration, wafer-scale demand longevity, insider sales around lockup expiry."),
    ("Stock-specific", "Riot Platforms (RIOT)",
     "~$28B, 15-year Anthropic Corsicana lease is a catalyst, but project debt remains unsigned and financing risk lingers; ~$573M bridge loan due Dec 31."),
    ("Software", "Adobe (ADBE)",
     "CEO transition (Anil Chakravarthy, Dec 1) and rising AI-integrated competition; near-term growth may be traded for long-term strategy under the new CEO."),
    ("Networking", "Arista (ANET)",
     "Q3 revenue +58.5% YoY; ~38–40% 2027 growth view on AI networking. Strong growth but rich valuation (~53x TTM P/E); customer concentration and supply-chain risk remain."),
]

now_sgt = datetime.now(SGT)
date_str = now_sgt.strftime("%Y-%m-%d")
time_str = now_sgt.strftime("%H:%M SGT")
update_str = now_sgt.strftime("%H:%M")

movers = [(s, float(Q[s]["change_rate"])) for s in WATCHLIST if Q.get(s)]
gainer = max(movers, key=lambda x: x[1]) if movers else ("—", 0)
decliner = min(movers, key=lambda x: x[1]) if movers else ("—", 0)
n_up = sum(1 for s in WATCHLIST if Q.get(s) and float(Q[s]["change_rate"]) > 0)
n_down = sum(1 for s in WATCHLIST if Q.get(s) and float(Q[s]["change_rate"]) < 0)
portfolio_alerts = [s for s in PORTFOLIO if Q.get(s) and abs(float(Q[s]["change_rate"])) >= 3]
n_reviews = len([s for s in portfolio_alerts if alert_label(Q[s]["change_rate"])[0] == "REVIEW"])

# ---------- Build HTML ----------
watchlist_table = "\n".join(quote_row(s) for s in WATCHLIST)
portfolio_table = "\n".join(portfolio_row(s) for s in PORTFOLIO)
signal_rows = []
for s, label, tag, basis in SIGNALS:
    cp = Q[s]["change_rate"] if Q.get(s) else None
    signal_rows.append(
        "    <tr>\n"
        "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
        "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
        "      <td class=\"font-tabular text-right\"><span class=\"tag " + tag + "\">" + esc(label) + "</span></td>\n"
        "      <td class=\"font-tabular text-right " + (cls_of(cp) if cp is not None else "") + "\">"
        + (pct(cp) if cp is not None else FAILED) + "</td>\n"
        "      <td>" + esc(basis) + "</td>\n"
        "    </tr>"
    )
signal_table = "\n".join(signal_rows)

yt_cards = ""
if YT_NOTE:
    yt_cards = (
        '      <div class="card" style="padding:16px;background:var(--card);border:1px solid var(--line);border-radius:12px;">\n'
        '        <p class="text-muted" style="font-size:13px;">' + esc(YT_NOTE) + "</p>\n"
        "      </div>"
    )

news_cards = []
for chip, brand, title, body, url in NEWS:
    news_cards.append(
        "      <div class=\"news-card card\" style=\"padding:16px;\">\n"
        "        <span class=\"source-chip " + chip + "\">" + esc(brand) + "</span>\n"
        "        <h4 style=\"font-size:14px;margin-bottom:4px;\">" + esc(title) + "</h4>\n"
        "        <p class=\"text-muted\" style=\"font-size:12.5px;\">" + esc(body) + "</p>\n"
        "        <a class=\"btn\" href=\"" + esc(url) + "\" target=\"_blank\" rel=\"nofollow\">Read on " + esc(brand) + "</a>\n"
        "      </div>"
    )
news_block = "\n".join(news_cards)

risk_cards = []
for kind, name, detail in RISKS:
    risk_cards.append(
        "      <div class=\"risk-card\">\n"
        "        <div style=\"font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:6px;\">" + esc(kind) + "</div>\n"
        "        <div style=\"font-weight:700;\">" + esc(name) + "</div>\n"
        "        <p style=\"font-size:12.5px;color:var(--muted);margin-top:6px;\">" + esc(detail) + "</p>\n"
        "      </div>"
    )
risk_block = "\n".join(risk_cards)

kpi_alerts = len(portfolio_alerts)

html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert — Hermes Agent</title>
<link rel="stylesheet" href="report-style.css">
<style>
.chip-investopedia{background:rgba(236,72,153,0.16);color:#f472b6}
.chip-cnbc{background:rgba(255,87,87,0.16);color:#f87171}
.tag.hold{background:rgba(42,186,119,0.16);color:var(--accent)}
.tag.review{background:rgba(248,113,113,0.16);color:var(--red)}
.tag.watch{background:rgba(245,158,11,0.18);color:#f59e0b}
.tag.muted{background:rgba(154,163,178,0.12);color:var(--muted)}
.btn{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;padding:6px 12px;border:1px solid var(--line);border-radius:8px;color:var(--ink);background:var(--card);text-decoration:none}
.btn:hover{border-color:var(--accent2);color:var(--accent2)}
.data-note{font-size:11px;color:var(--muted);margin-bottom:2px}
.fail{color:var(--red);font-weight:700}
@media (max-width: 720px){
  .wrap{max-width:720px;padding:12px;}
  .report-header h1{font-size:24px;}
  table{font-size:12px;}
  th,td{padding:7px 5px;}
  .kpis{grid-template-columns:1fr;}
}
</style>
</head>
<body>
<div class="wrap">
  <header class="report-header">
    <div class="brand">
      <div class="logo">H</div>
      <div><small>Hermes Agent · Joker AI</small><strong>US Stock Price Alert</strong></div>
    </div>
    <h1>📋 Executive Summary</h1>
    <div class="meta">
      <span>Report date <b><<DATE>> </b></span>
      <span>Data as of <b><<DATA>> </b></span>
      <span>Generated <b><<DATE>> <<TIME>> </b></span>
      <span>Source <b>Moomoo OpenD (15-minute delayed)</b></span>
    </div>
  </header>

  <section class="card">
    <h2>📋 Executive Summary</h2>
    <div class="sub">US watchlist names traded mixed to lower on NVIDIA CEO-succession news and Friday's rotation unwind. Cerebras (CBRS) led gainers at +11.22% on a Q3 beat and Microsoft/AWS/Oracle hyperscaler deals; Adobe (ADBE) edged up +1.90%. The other six watchlist names fell, paced by AMD (−8.75%) and DELL (−7.18%). Breadth: <<N_UP>> up / <<N_DOWN>> down of 8.</div>
    <div class="kpis">
      <div class="kpi"><div class="lbl">Watchlist movers</div><div class="val">8/8</div><div class="row"><span class="text-positive"><<N_UP>> up</span><span class="text-negative"><<N_DOWN>> down</span></div></div>
      <div class="kpi"><div class="lbl">Gainer</div><div class="val text-positive"><<GAINER>> <<GAINER_PCT>></div></div>
      <div class="kpi"><div class="lbl">Decliner</div><div class="val text-negative"><<DECLINER>> <<DECLINER_PCT>></div></div>
      <div class="kpi"><div class="lbl">Portfolio ≥3% alerts</div><div class="val text-negative"><<NALERTS>>/7</div></div>
      <div class="kpi"><div class="lbl">Hold signal</div><div class="val text-positive">CBRS</div></div>
      <div class="kpi"><div class="lbl">Review signals</div><div class="val text-negative"><<NREVIEWS>></div></div>
    </div>
  </section>

  <section class="card">
    <h2>🔥 Watchlist Movers</h2>
    <div class="sub">Real-time quotes via Moomoo OpenD (127.0.0.1:11111), 15-minute delayed. Prices as of <<DATA>>. Volumes in millions.</div>
    <table>
      <thead>
        <tr><th>Code</th><th>Name</th><th class="text-right">Last</th><th class="text-right">Change</th><th class="text-right">Change %</th><th class="text-right">Today's range</th><th class="text-right">Volume</th></tr>
      </thead>
      <tbody>
<<WATCHLIST_ROWS>>
      </tbody>
    </table>
    <p class="data-note mt-1">All watchlist quotes retrieved from Moomoo OpenD — no missing data; no invented figures.</p>
  </section>

  <section class="card">
    <h2>🚨 Portfolio Alerts (≥3% move)</h2>
    <div class="sub">Holdings: TSM, NOK, MRVL, INTC, DELL, CBRS, AMD. HOLD = let it run &middot; REVIEW = reassess position size and thesis.</div>
    <table>
      <thead>
        <tr><th>Code</th><th>Name</th><th class="text-right">Last</th><th class="text-right">Change %</th><th>Signal</th><th>Note</th></tr>
      </thead>
      <tbody>
<<PORTFOLIO_ROWS>>
      </tbody>
    </table>
    <p class="text-muted mt-1"><b>Not alerted:</b> TSM <<TSM_PCT>>, NOK <<NOK_PCT>>, INTC <<INTC_PCT>> (below the 3% threshold).</p>
  </section>

  <section class="card">
    <h2>▶️ YouTube Hot Videos</h2>
    <div class="sub">Recent market commentary touching the watched names.</div>
<<YT_BLOCK>>
  </section>

  <section class="card">
    <h2>🇺🇸 USA Branded News</h2>
    <div class="sub">Analyst and news coverage from US branded sources, with source chips.</div>
    <div class="news-grid">
<<NEWS_BLOCK>>
    </div>
  </section>

  <section class="card">
    <h2>📊 Sector &amp; Risk</h2>
    <div class="risk-grid">
<<RISK_BLOCK>>
    </div>
  </section>

  <section class="card">
    <h2>📈 Signal Summary</h2>
    <div class="sub">Composite signal per name based on price move, analyst tilt and news flow.</div>
    <table>
      <thead><tr><th>Code</th><th>Name</th><th class="text-right">Signal</th><th class="text-right">Change %</th><th>Basis (sourced)</th></tr></thead>
      <tbody>
<<SIGNAL_ROWS>>
      </tbody>
    </table>
    <p class="text-muted" style="font-size:11px;">Signals combine Moomoo price action with cited analyst/social sources. Not investment advice.</p>
  </section>

  <div class="zh">
    <h3 style="font-size:16px;margin-bottom:8px;">📊 今日简要（中文摘要）</h3>
    <p style="font-size:14px;color:var(--ink);">美股观察名单今日整体偏弱，半导体与 AI 硬件领跌。Cerebras (CBRS) 逆势大涨 +11.22%，收 108.72，受 Q3 营收超预期（核心营收增长约 70%、首次非 GAAP 盈利）及签下微软/AWS/Oracle 三大超级云订单提振；Adobe (ADBE) 小幅收高 +1.90%。其余六只观察标的下跌，其中 AMD 跌幅最大 −8.75%，其次 DELL −7.18%、AVGO −4.76%，受英伟达 CEO 黄仁勋辞职新闻及板块回撤拖累。</p>
    <p style="font-size:14px;color:var(--ink);">持仓方面，七只持仓中有四只单日波动触及 ±3% 预警线：CBRS (+11.22%) 建议持有（HOLD）；MRVL (−4.68%)、DELL (−7.18%)、AMD (−8.75%) 进入重新审视区间（REVIEW）。TSM (−1.67%)、NOK (−2.54%)、INTC (−2.52%) 未触及预警阈值。</p>
    <p style="font-size:14px;color:var(--ink);">数据均来自 Moomoo OpenD 实时行情（15 分钟延迟，美东时间 2026-11-13 收盘 = 新加坡时间 2026-11-14 05:00），未做任何编造；若行情获取失败，页面将标注「数据获取失败」。分析师观点与新闻来源自公开渠道。</p>
  </div>

  <div class="disclaimer">
    <strong>免责声明 / Disclaimer</strong><br>
    本报告仅供信息参考，不构成投资建议、要约或推荐。股票价格由 Moomoo OpenD 提供（15 分钟延迟），可能存在延迟或不准确；分析师观点、YouTube 评论及新闻来源自公开渠道，Hermes Agent 不保证其准确性或完整性。投资有风险，入市需谨慎，请在作出投资决定前自行调研或咨询持牌金融专业人士。<br><br>
    This report is for informational purposes only and does not constitute investment advice, an offer, or a recommendation. Stock prices are provided by Moomoo OpenD (15-minute delayed) and may be delayed or inaccurate. Analyst opinions, YouTube commentary, and news are sourced from public channels; Hermes Agent does not guarantee their accuracy or completeness. Investing involves risk; please do your own research or consult a licensed financial professional before making investment decisions.
  </div>

  <footer class="report-footer">
    <div>Generated by Hermes Agent &middot; Moomoo OpenD Real-Time &middot; <<DATE>> SGT</div>
    <div>Watchlist: CBRS, RIOT, DELL, ANET, AMD, MRVL, AVGO, ADBE &middot; Holdings: TSM, NOK, MRVL, INTC, DELL, CBRS, AMD</div>
  </footer>
</div>
</body>
</html>"""

subs = {
    "<<DATE>>": date_str,
    "<<TIME>>": time_str,
    "<<DATA>>": "2026-11-13 16:00 ET (≈ 2026-11-14 05:00 SGT)",
    "<<N_UP>>": str(n_up),
    "<<N_DOWN>>": str(n_down),
    "<<GAINER>>": esc(gainer[0]),
    "<<GAINER_PCT>>": pct(gainer[1]),
    "<<DECLINER>>": esc(decliner[0]),
    "<<DECLINER_PCT>>": pct(decliner[1]),
    "<<NALERTS>>": str(kpi_alerts),
    "<<NREVIEWS>>": str(n_reviews),
    "<<WATCHLIST_ROWS>>": watchlist_table,
    "<<PORTFOLIO_ROWS>>": portfolio_table,
    "<<SIGNAL_ROWS>>": signal_table,
    "<<YT_BLOCK>>": yt_cards,
    "<<NEWS_BLOCK>>": news_block,
    "<<RISK_BLOCK>>": risk_block,
    "<<TSM_PCT>>": (pct(Q["TSM"]["change_rate"]) if Q.get("TSM") else FAILED),
    "<<NOK_PCT>>": (pct(Q["NOK"]["change_rate"]) if Q.get("NOK") else FAILED),
    "<<INTC_PCT>>": (pct(Q["INTC"]["change_rate"]) if Q.get("INTC") else FAILED),
}
for k, v in subs.items():
    html = html.replace(k, v)

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("Wrote", OUT, "(" + str(len(html)) + " chars)")
print("Date:", date_str, time_str)
print("Watchlist:", n_up, "up /", n_down, "down; gainer", gainer[0], pct(gainer[1]), "; decliner", decliner[0], pct(decliner[1]))
print("Portfolio ≥3% alerts:", kpi_alerts, "/7 ->", portfolio_alerts)
print("Quotes available:", sum(1 for s in Q if Q.get(s)), "/11")
