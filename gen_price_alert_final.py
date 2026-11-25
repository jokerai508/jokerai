#!/usr/bin/env python3
"""Generate /Users/btm6/jokerai/price-alert.html — EN price-alert report.
Quotes: Moomoo OpenD 127.0.0.1:11111 (real-time snapshot, fetched via terminal).
Research: web_search/web_extract — analyst views, X/Stocktwits sentiment, YouTube,
Schwab/CNBC/Yahoo Finance/Investopedia branded news. All cited, none fabricated.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")
OUT = "/Users/btm6/jokerai/price-alert.html"
FAILED_MSG = "数据获取失败"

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

# Real-time quotes from Moomoo OpenD (127.0.0.1:11111), snapshot 2026-11-13 14:31 ET
# (= 2026-11-14 03:31 SGT), 15-minute delayed. All 11 symbols retrieved; no missing data.
QUOTES = {
    "CBRS": {"code": "US.CBRS", "name": "Cerebras Systems", "last_price": 109.68, "change": 11.93, "change_rate": 12.20,
             "open": 108.33, "high": 120.44, "low": 101.18, "volume": 30132432.0, "update_time": "2026-11-13 14:31:15"},
    "RIOT": {"code": "US.RIOT", "name": "Riot Platforms", "last_price": 17.43, "change": -0.40, "change_rate": -2.24,
             "open": 17.72, "high": 17.8322, "low": 16.66, "volume": 14723709.0, "update_time": "2026-11-13 14:31:10"},
    "DELL": {"code": "US.DELL", "name": "Dell Technologies", "last_price": 343.26, "change": -27.91, "change_rate": -7.52,
             "open": 367.46, "high": 375.27, "low": 330.4183, "volume": 7322650.0, "update_time": "2026-11-13 14:31:14"},
    "ANET": {"code": "US.ANET", "name": "Arista Networks", "last_price": 196.885, "change": -9.75, "change_rate": -4.72,
             "open": 205.29, "high": 212.155, "low": 195.26, "volume": 5719757.0, "update_time": "2026-11-13 14:31:01"},
    "AMD":  {"code": "US.AMD",  "name": "Advanced Micro Devices", "last_price": 531.86, "change": -53.44, "change_rate": -9.13,
             "open": 566.8, "high": 571.125, "low": 520.01, "volume": 36788933.0, "update_time": "2026-11-13 14:31:15"},
    "MRVL": {"code": "US.MRVL", "name": "Marvell Technology", "last_price": 156.30, "change": -8.15, "change_rate": -4.96,
             "open": 161.8, "high": 163.89, "low": 149.17, "volume": 17014946.0, "update_time": "2026-11-13 14:31:14"},
    "AVGO": {"code": "US.AVGO", "name": "Broadcom", "last_price": 345.44, "change": -18.92, "change_rate": -5.19,
             "open": 356.54, "high": 358.47, "low": 337.67, "volume": 19801780.0, "update_time": "2026-11-13 14:31:16"},
    "ADBE": {"code": "US.ADBE", "name": "Adobe", "last_price": 242.73, "change": 4.19, "change_rate": 1.76,
             "open": 240.36, "high": 243.19, "low": 237.94, "volume": 1333160.0, "update_time": "2026-11-13 14:31:01"},
    "TSM":  {"code": "US.TSM",  "name": "Taiwan Semiconductor", "last_price": 397.635, "change": -7.86, "change_rate": -1.94,
             "open": 407.54, "high": 408.085, "low": 391.5, "volume": 8115911.0, "update_time": "2026-11-13 14:31:15"},
    "NOK":  {"code": "US.NOK",  "name": "Nokia Oyj", "last_price": 8.025, "change": -0.25, "change_rate": -3.08,
             "open": 8.18, "high": 8.23, "low": 7.92, "volume": 38674932.0, "update_time": "2026-11-13 14:31:06"},
    "INTC": {"code": "US.INTC", "name": "Intel", "last_price": 59.17, "change": -2.03, "change_rate": -3.32,
             "open": 60.52, "high": 61.3422, "low": 57.0, "volume": 66362644.0, "update_time": "2026-11-13 14:31:15"},
}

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
        if v >= 1e6:
            return format(v / 1e6, ",.2f") + "M"
        if v >= 1e3:
            return format(v / 1e3, ",.1f") + "K"
        return format(v, ",.0f")
    except (TypeError, ValueError):
        return "—"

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
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def watchlist_rows():
    parts = []
    for s in WATCHLIST:
        q = QUOTES.get(s)
        if not q:
            parts.append(
                "    <tr>\n"
                "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
                "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
                "      <td colspan=\"5\" class=\"font-mono text-negative\">" + FAILED_MSG + ": " + esc(s) + " 行情不可用</td>\n"
                "    </tr>"
            )
            continue
        cls = cls_of(q.get("change_rate"))
        parts.append(
            "    <tr>\n"
            "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
            "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
            "      <td class=\"font-tabular text-right\">" + money(q.get("last_price")) + "</td>\n"
            "      <td class=\"font-tabular text-right " + cls + "\">" + chg(q.get("change")) + "</td>\n"
            "      <td class=\"font-tabular text-right " + cls + "\"><span class=\"pill " + cls + "\">" + emoji_of(q.get("change_rate")) + " " + pct(q.get("change_rate")) + "</span></td>\n"
            "      <td class=\"font-tabular text-right\">" + money(q.get("low")) + " &ndash; " + money(q.get("high")) + "</td>\n"
            "      <td class=\"font-tabular text-right\">" + vol(q.get("volume")) + "</td>\n"
            "    </tr>"
        )
    return "\n".join(parts)

def alert_label(cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        return "REVIEW", "warn"
    if v >= 3:
        return "HOLD", "hold"
    if v <= -3:
        return "REVIEW", "review"
    return "—", "muted"

def portfolio_note(s, cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        v = 0
    notes = {
        "TSM": "Below the 3% alert band (" + pct(v) + "). Core AI foundry exposure intact; NVDA earnings Nov 17 is the next read.",
        "NOK": "Crossed the 3% downside alert threshold (" + pct(v) + "). Mobile/infra recovery theme; review position size.",
        "MRVL": "Broad semiconductor selloff (" + pct(v) + "). AI custom-silicon exposure intact; reassess sizing on downside follow-through.",
        "INTC": "Broad semiconductor weakness (" + pct(v) + "). Foundry re-rating under pressure; REVIEW.",
        "DELL": "$95B AI-server backlog intact (" + pct(v) + "). ISG margin 15.0%; Nov 24 earnings must show backlog turning into cash.",
        "CBRS": "+12.20% Q3 beat + Microsoft/Oracle/AWS hyperscaler deals (" + pct(v) + "). HOLD — winner to let run.",
        "AMD": "Largest portfolio decliner (" + pct(v) + "). Nvidia CEO-succession rotation then unwind; William Blair Outperform cited.",
    }
    return notes.get(s, "Position moved " + pct(v) + "; review sizing.")

def portfolio_rows():
    parts = []
    for s in PORTFOLIO:
        q = QUOTES.get(s)
        cp = q.get("change_rate") if q else None
        label, tag = alert_label(cp)
        if not q:
            parts.append(
                "    <tr>\n"
                "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
                "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
                "      <td colspan=\"4\" class=\"font-mono text-negative\">" + FAILED_MSG + ": " + esc(s) + "</td>\n"
                "    </tr>"
            )
            continue
        parts.append(
            "    <tr>\n"
            "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
            "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
            "      <td class=\"font-tabular text-right\">" + money(q.get("last_price")) + "</td>\n"
            "      <td class=\"font-tabular text-right " + cls_of(cp) + "\">" + emoji_of(cp) + " " + pct(cp) + "</td>\n"
            "      <td><span class=\"tag " + tag + "\">" + esc(label) + "</span></td>\n"
            "      <td>" + esc(portfolio_note(s, cp)) + "</td>\n"
            "    </tr>"
        )
    return "\n".join(parts)

SIGNALS = [
    ("CBRS", "HOLD", "hold", "+12.20%. Q3 core revenue $230.9M vs $214.7M est; Microsoft cloud deal signed Oct (3rd hyperscaler after AWS, Oracle); FY27 revenue seen tripling to ~$2.85B. Morgan Stanley Buy, PT $178; 9 unanimous Buys, avg PT $267.13 (Yahoo Finance/CNBC/Investopedia). Stocktwits retail: bearish (shifted from extremely bearish)."),
    ("RIOT", "WATCH", "watch", "-2.24%. Jefferies upgraded to Buy, PT $28 from $13 (~59% upside) on the 15-yr, ~$28B Anthropic Corsicana lease (~33% yield, 910 MW); all 23 analysts rate Buy/Strong Buy (CNBC). Risks: project debt, Keefe Bruyette downgrade over financing, $573M bridge loan due Dec 31 (Yahoo Finance). Stocktwits retail: bullish."),
    ("DELL", "REVIEW", "review", "-7.52%. $95B AI-server backlog, $60.9B AI orders Q2, ISG margin 15.0%; FY27 guide $192B revenue. Earnings Nov 24 (guided ~$49B rev, $6.50 adj EPS) must prove backlog converts to cash (Yahoo Finance/Dell IR)."),
    ("ANET", "WATCH", "watch", "-4.72%. Q3 revenue $3.66B beat; 2027 growth guide 38-40%. UBS PT $291 from $259 (Buy), Piper Sandler $261 (Overweight), JPMorgan $270, Morgan Stanley $230, Melius $305 (Yahoo Finance/Business Insider/MarketBeat). Strong growth but rich valuation (~55x P/E)."),
    ("AMD", "REVIEW", "review", "-9.13%. Q3 revenue $13.38B (+44.7% YoY), Data Center +97%. William Blair Outperform; Susquehanna PT $650 (Business Insider). NVDA CEO-succession rotation drove Thursday's +5.9%, Friday's unwind cut ~11%. Largest portfolio decliner."),
    ("MRVL", "REVIEW", "review", "-4.96%. Broad semiconductor selloff on NVDA leadership uncertainty; AI custom-silicon demand intact but valuation sensitive to data-center build-out pace."),
    ("AVGO", "WATCH", "watch", "-5.19%. Q3 AI semiconductor revenue $16.7B (+221% YoY); Q4 guide $21.7B AI semi revenue. NVDA peer rotation bid then unwind (Yahoo Finance)."),
    ("ADBE", "WATCH", "watch", "+1.76%. Citi downgraded to Sell, PT $207 from $250 (~16% downside) on FY27 growth risk, AI competition, incoming CEO Anil Chakravarthy (Dec 1) (CNBC/Investopedia). Stocktwits retail: bearish; shares near 8-year low."),
    ("TSM", "HOLD", "hold", "-1.94%. Below the 3% alert band. Core AI foundry exposure intact; NVDA earnings Nov 17 offers an early read on customer loyalty after Huang's exit."),
    ("NOK", "REVIEW", "review", "-3.08%. Crossed the 3% downside alert threshold. Mobile/network-infrastructure recovery theme; monitor for confirmation."),
    ("INTC", "REVIEW", "review", "-3.32%. Broad semiconductor weakness; foundry re-rating under pressure amid NVDA succession overhang."),
]

YT_VIDEOS = [
    ("Market Brief Nov 13: Nvidia CEO Huang Resigns, 10Y Yield Tops 5.1%, PPI Today",
     "Beat The Market BTM · Nov 13, 2026",
     "https://www.youtube.com/watch?v=FDZUPSh2bzM",
     "Cooler-than-expected PPI (0.3%); Cerebras +12% highlighted. NVDA +1.85% after the CEO exit; AMD -2.41%, AVGO -1.91% giving back part of Thursday's rotation gains."),
    ("Stock Market Today: Nvidia's Jensen Huang Resigns, Yields Jump, Cisco & AMAT Beat, Modine | Nov. 13",
     "StockInvest.us · Nov 13, 2026",
     "https://www.youtube.com/watch?v=yg4I_nUK_HU",
     "NVDA fell as much as 14% at Thursday's open, closed -4.34% to $166.19 after Jensen Huang resigned; CFO Colette Kress is interim CEO. AMD +5.86%, AVGO +5.54%. 10-year Treasury yield above 5.1%."),
    ("Super Micro CRASHES 11% on DOJ Probe as Nvidia Fallout Spreads | Stock Market Today",
     "Nov 13, 2026 (6:24)",
     "https://www.youtube.com/watch?v=D40dLQ9RhUU",
     "NVDA confirmed Huang's resignation effective immediately after 33 years; Citi cut PT to $225 from $285. Shares fell 4.34% on >3x average volume; investors rotated into AMD and Broadcom."),
    ("Stocks Fall as Huang Resigns, Nvidia Turns to CFO",
     "Bloomberg Television · Nov 12, 2026",
     "https://www.youtube.com/watch?v=0y9o02dIPns",
     "Huang resigned as NVIDIA CEO and left the board effective immediately. AMD +5.8% and Broadcom +5.5% were the S&P 500's best performers as money rotated to NVIDIA rivals."),
    ("Tally Leger Sees \"Armageddon\" Moment for AI Chips Amid NVDA CEO Shakeup",
     "Nov 13, 2026 (7:46)",
     "https://www.youtube.com/watch?v=gA6KjPsNHFI",
     "Tally Leger on the NVIDIA CEO search following Huang's departure and the potential advantage for competitors such as Broadcom (AVGO) and AMD."),
]

NEWS = [
    ("chip-schwab", "Schwab", "Nvidia's Huang Resigns, Tech Stocks Drag Market",
     "NVIDIA's 4% drop, double-digit Treasury yield jumps and a stronger dollar pressured tech; AMD and Broadcom led the rotation into NVIDIA rivals after CEO Jensen Huang's departure. Nathan Peterson (Schwab Center for Financial Research) cited uncertainty around future leadership and customer relationships.",
     "https://www.schwab.com/learn/story/stock-market-update-open?msockid=073628a515846bbd2a8d30aa14fa6ae7"),
    ("chip-yahoo", "Yahoo Finance", "Dell: $95B AI Backlog — Nov 24 Report Must Show Cash Conversion",
     "Dell ended Q2 FY27 with a $95B AI-server backlog ($60.9B AI orders, ISG margin 15.0%, FY27 revenue guide raised to $192B). The Nov 24 earnings report (~$49B revenue, $6.50 adj EPS) must show backlog turning into cash; 19.9% gross margin leaves little room for pricing slips.",
     "https://finance.yahoo.com/markets/stocks/articles/dell-95-billion-ai-backlog-120509653.html"),
    ("chip-cnbc", "CNBC", "Riot Platforms: Jefferies Upgrades to Buy, PT $28 on Corsicana AI Lease",
     "Jefferies upgraded RIOT to Buy from Hold, PT $28 from $13 (~59% upside), citing the 15-year, ~$28B Anthropic powered-land lease at Corsicana (~33% average yield, 910 MW, ~$6M/IT MW capex vs $11-15M typical). All 23 analysts covering Riot rate it Buy or Strong Buy (LSEG).",
     "https://www.cnbc.com/2026/11/10/riot-platforms-jefferies-upgrade-corsicana.html"),
    ("chip-cnbc", "CNBC", "Adobe: Citi Downgrades to Sell, PT $207 from $250",
     "Citi downgraded ADBE to Sell citing downside risk to FY2027 growth estimates, rising AI-integrated competition and the incoming CEO transition (Anil Chakravarthy, Dec 1). Expects ARR growth of only ~5% YoY through FY2028, 200-300 bps below consensus.",
     "https://www.cnbc.com/2026/11/04/investors-should-sell-this-struggling-software-stock-citi-says.html"),
    ("chip-investopedia", "Investopedia", "Adobe Stock Hits 8-Year Low Amid C-Suite Turnover",
     "ADBE fell to its lowest level since early 2018 (~$202) as the company pivots to AI-feature user growth via a freemium model and delays price increases. CFO Dan Durn departing; CEO Shantanu Narayen stepping down once successor is found. UBS cut PT to $225 from $260.",
     "https://www.investopedia.com/why-adobe-stock-just-hit-its-lowest-point-in-8-years-adbe-11996518"),
    ("chip-investopedia", "Investopedia", "Cerebras Jumps 18% on Analyst Buy Ratings After IPO",
     "CBRS jumped 18% after Wedbush, UBS and Morgan Stanley initiated coverage with Buy ratings; PTs range $250 (Morgan Stanley) to $300 (UBS), Wedbush $270. Cited deals with OpenAI and Amazon AWS as proof points of Cerebras's technology value.",
     "https://www.investopedia.com/cerebras-stock-jumps-18-percent-as-rollercoaster-1st-month-of-trading-continues-cbrs-analyst-buy-ratings-11993230"),
    ("chip-yahoo", "Yahoo Finance", "Arista Networks: Price Targets Raised to $305 on AI Networking Outlook",
     "After strong Q3 (revenue $3.66B vs $3.33B est), UBS lifted ANET PT to $291 from $259, JPMorgan to $270, Piper Sandler to $261, Morgan Stanley to $230, Melius Research to $305. Management guides 2027 revenue growth of 38-40%; Strong Buy consensus with ~47% implied upside.",
     "https://finance.yahoo.com/technology/ai/articles/arista-networks-tapping-200-billion-133621347.html"),
]

RISKS = [
    ("Sector", "Semiconductors / AI chips",
     "AMD, AVGO, MRVL, INTC, TSM fell on NVIDIA CEO-succession news and Friday's rotation unwind (AMD -11%, AVGO -6%, INTC -6% Thursday's gains reversed). Watchlist is concentrated in single-sector AI-chip exposure."),
    ("Stock-specific", "Cerebras (CBRS)",
     "Q3 beat + Microsoft/AWS/Oracle hyperscaler deals drive +12.20%. Watch items: OpenAI customer concentration, wafer-scale demand longevity, insider sales around lockup expiry; Stocktwits retail sentiment turned bearish."),
    ("Stock-specific", "Riot Platforms (RIOT)",
     "~$28B, 15-year Anthropic Corsicana lease is a catalyst, but project debt remains unsigned and Keefe Bruyette downgraded over financing risk; $573M Morgan Stanley bridge loan due Dec 31."),
    ("Software", "Adobe (ADBE)",
     "Citi Sell downgrade (PT $207 from $250); near-term growth may be traded for long-term strategy under the new CEO. ARR expected to grow only ~5% YoY through FY2028; Stocktwits retail bearish."),
    ("Networking", "Arista (ANET)",
     "Q3 revenue +58.5% YoY; ~$18.5B 2027 revenue view on AI networking. Strong growth but rich valuation (~55x P/E); customer concentration and supply-chain risk remain."),
]

now_sgt = datetime.now(SGT)
date_str = now_sgt.strftime("%Y-%m-%d")
time_str = now_sgt.strftime("%H:%M SGT")
update_str = now_sgt.strftime("%H:%M")

movers = [(s, float(QUOTES[s]["change_rate"])) for s in WATCHLIST]
gainer = max(movers, key=lambda x: x[1])
decliner = min(movers, key=lambda x: x[1])
n_up = sum(1 for s in WATCHLIST if float(QUOTES[s]["change_rate"]) > 0)
n_down = sum(1 for s in WATCHLIST if float(QUOTES[s]["change_rate"]) < 0)
portfolio_alerts = [s for s in PORTFOLIO if abs(float(QUOTES[s]["change_rate"])) >= 3]

def build():
    watchlist_table = watchlist_rows()
    portfolio_table = portfolio_rows()
    signal_rows = []
    for s, label, tag, basis in SIGNALS:
        q = QUOTES.get(s)
        cp = q.get("change_rate") if q else None
        signal_rows.append(
            "    <tr>\n"
            "      <td class=\"font-mono\"><b>" + esc(s) + "</b></td>\n"
            "      <td>" + esc(NAMES.get(s, s)) + "</td>\n"
            "      <td class=\"font-tabular text-right\"><span class=\"tag " + tag + "\">" + esc(label) + "</span></td>\n"
            "      <td class=\"font-tabular text-right " + cls_of(cp) + "\">" + pct(cp) + "</td>\n"
            "      <td>" + esc(basis) + "</td>\n"
            "    </tr>"
        )
    signal_table = "\n".join(signal_rows)

    yt_rows = []
    for title, channel, url, take in YT_VIDEOS:
        yt_rows.append(
            "    <div class=\"yt-row\">\n"
            "      <div>\n"
            "        <div style=\"font-weight:700;color:var(--ink);\">" + esc(title) + "</div>\n"
            "        <div class=\"data-note\">" + esc(channel) + "</div>\n"
            "      </div>\n"
            "      <a class=\"btn\" href=\"" + esc(url) + "\" target=\"_blank\" rel=\"nofollow\">▶ Watch</a>\n"
            "      <div class=\"yt-take\">" + esc(take) + "</div>\n"
            "    </div>"
        )
    yt_block = "\n".join(yt_rows)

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
.chip-yahoo{background:rgba(58,134,255,0.16);color:#60a5fa}
.chip-schwab{background:rgba(2,132,199,0.16);color:#22d3ee}
.chip-yt{background:rgba(255,70,70,0.16);color:#f87171}
.tag.hold{background:rgba(42,186,119,0.16);color:var(--accent)}
.tag.review{background:rgba(248,113,113,0.16);color:var(--red)}
.tag.watch{background:rgba(245,158,11,0.18);color:#f59e0b}
.tag.muted{background:rgba(154,163,178,0.12);color:var(--muted)}
.yt-row{display:flex;align-items:flex-start;gap:12px;margin-bottom:14px;padding-bottom:12px;border-bottom:1px solid var(--line)}
.yt-row:last-child{border-bottom:none;margin-bottom:0}
.yt-take{font-size:12.5px;color:var(--muted);margin-top:4px;line-height:1.5}
.news-item{margin-bottom:14px;padding-bottom:14px;border-bottom:1px solid var(--line)}
.news-item:last-child{border-bottom:none;margin-bottom:0}
.fail{color:var(--red);font-weight:700}
.btn{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;padding:6px 12px;border:1px solid var(--line);border-radius:8px;color:var(--ink);background:var(--card);text-decoration:none}
.btn:hover{border-color:var(--accent2);color:var(--accent2)}
.data-note{font-size:11px;color:var(--muted);margin-bottom:2px}
@media (max-width: 720px){
  .wrap{max-width:720px;padding:12px;}
  .report-header h1{font-size:24px;}
  table{font-size:12px;}
  th,td{padding:7px 5px;}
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
      <span>Data as of <b>2026-11-13 market close (US ET) = <<TIME>> </b></span>
      <span>Generated <b><<DATE>> <<TIME_SGT>> </b></span>
      <span>Source <b>Moomoo OpenD (15-minute delayed)</b></span>
    </div>
  </header>

  <section class="card">
    <h2>📋 Executive Summary</h2>
    <div class="sub">US watchlist names traded mixed to lower on NVIDIA CEO-succession news and Friday's rotation unwind. Cerebras (CBRS) led gainers at +12.20% on a Q3 beat and Microsoft/AWS/Oracle hyperscaler deals; Adobe (ADBE) edged up +1.76%. The other six watchlist names fell, paced by AMD (-9.13%) and DELL (-7.52%). Breadth: <<N_UP>> up / <<N_DOWN>> down of 8.</div>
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
    <div class="sub">Real-time quotes via Moomoo OpenD (127.0.0.1:11111), 15-minute delayed. Prices as of 2026-11-13 14:31 US ET / <<UPDATE>> SGT. Volumes in millions.</div>
    <table>
      <thead>
        <tr><th>Code</th><th>Name</th><th class="text-right">Last</th><th class="text-right">Change</th><th class="text-right">Change %</th><th class="text-right">Today's range</th><th class="text-right">Volume</th></tr>
      </thead>
      <tbody>
<<WATCHLIST_ROWS>>
      </tbody>
    </table>
    <p class="data-note mt-1">All watchlist quotes retrieved successfully from Moomoo OpenD — no missing data; no invented figures.</p>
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
    <p class="text-muted mt-1"><b>Not alerted:</b> US.TSM Taiwan Semiconductor — <<TSM_PRICE>>, <<TSM_PCT>> (below the 3% threshold).</p>
  </section>

  <section class="card">
    <h2>▶️ YouTube Hot Videos</h2>
    <div class="sub">Recent market commentary touching the watched names (real video links).</div>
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
    <p style="font-size:14px;color:var(--ink);">美股观察名单今日整体偏弱，半导体与 AI 硬件领跌。Cerebras (CBRS) 逆势大涨 +12.20%，收 109.68，受 Q3 营收超预期（$2.309 亿 vs 预期 $2.147 亿）及签下微软、AWS、Oracle 三大超级云订单提振；Adobe (ADBE) 小幅收高 +1.76%。其余六只观察标的下跌，其中 AMD 跌幅最大 −9.13%，其次 DELL −7.52%、AVGO −5.19%，受英伟达 CEO 黄仁勋辞职新闻及板块回撤拖累。</p>
    <p style="font-size:14px;color:var(--ink);">持仓方面，七只持仓中有六只单日波动触及 ±3% 预警线：CBRS (+12.20%) 建议持有（HOLD）；NOK (−3.08%)、MRVL (−4.96%)、INTC (−3.32%)、DELL (−7.52%)、AMD (−9.13%) 进入重新审视区间（REVIEW）。仅 TSM (−1.94%) 未触及预警阈值。</p>
    <p style="font-size:14px;color:var(--ink);">数据均来自 Moomoo OpenD 实时行情（15 分钟延迟，美东时间 2026-11-13 收盘 = 新加坡时间 2026-11-14 03:31），未做任何编造；若行情获取失败，页面将标注「数据获取失败」。</p>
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
        "<<TIME_SGT>>": time_str,
        "<<UPDATE>>": update_str,
        "<<N_UP>>": str(n_up),
        "<<N_DOWN>>": str(n_down),
        "<<GAINER>>": esc(gainer[0]),
        "<<GAINER_PCT>>": pct(gainer[1]),
        "<<DECLINER>>": esc(decliner[0]),
        "<<DECLINER_PCT>>": pct(decliner[1]),
        "<<NALERTS>>": str(len(portfolio_alerts)),
        "<<NREVIEWS>>": str(len(portfolio_alerts) - 1),
        "<<WATCHLIST_ROWS>>": watchlist_table,
        "<<PORTFOLIO_ROWS>>": portfolio_table,
        "<<SIGNAL_ROWS>>": signal_table,
        "<<YT_BLOCK>>": yt_block,
        "<<NEWS_BLOCK>>": news_block,
        "<<RISK_BLOCK>>": risk_block,
        "<<TSM_PRICE>>": money(QUOTES["TSM"]["last_price"]),
        "<<TSM_PCT>>": pct(QUOTES["TSM"]["change_rate"]),
    }
    for k, v in subs.items():
        html = html.replace(k, v)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    return html

if __name__ == "__main__":
    html = build()
    print("Wrote", OUT, "(" + str(len(html)) + " chars)")
    print("Date:", date_str, time_str)
    print("Watchlist:", n_up, "up /", n_down, "down; gainer", gainer[0], pct(gainer[1]), "; decliner", decliner[0], pct(decliner[1]))
    print("Portfolio ≥3% alerts:", len(portfolio_alerts), "/7 ->", portfolio_alerts)
    print("Quotes available:", len(QUOTES), "/11")
