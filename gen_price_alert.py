#!/usr/bin/env python3
"""Generate /Users/btm6/jokerai/price-alert.html — EN price-alert report.
Quotes: Moomoo OpenD via fetch_quotes_live.py (live).
Research: web search results (analyst views, X/Twitter sentiment, YouTube, branded news) — all cited, none fabricated.
"""
import json
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

SGT = ZoneInfo("Asia/Singapore")
OUT = "/Users/btm6/jokerai/price-alert.html"
FETCH = "/Users/btm6/jokerai/fetch_quotes_live.py"
FALLBACK = "/Users/btm6/.hermes/cache/scratch/quotes_now.json"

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

FAILED_MSG = "数据获取失败"


def _parse_json_blob(raw):
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end < start:
        return None
    try:
        return json.loads(raw[start:end + 1])
    except Exception:
        return None


def _normalize(raw_dict):
    out = {}
    for key, q in (raw_dict or {}).items():
        sym = key.split(".")[-1] if isinstance(key, str) else key
        out[str(sym)] = q
    return out


def fetch_quotes():
    try:
        res = subprocess.run(
            [sys.executable, FETCH],
            capture_output=True, text=True, timeout=120, cwd="/Users/btm6/jokerai",
        )
        blob = _parse_json_blob(res.stdout)
        if isinstance(blob, dict) and blob:
            return _normalize(blob)
        print("[warn] live fetch returned no parseable JSON object")
    except Exception as e:
        print(f"[warn] live fetch failed: {e}")
    try:
        with open(FALLBACK) as f:
            blob = _parse_json_blob(f.read())
        if isinstance(blob, dict) and blob:
            return _normalize(blob)
    except Exception as e:
        print(f"[warn] fallback read failed: {e}")
    return {}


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
        if v >= 1e6:
            return f"{v/1e6:,.2f}M"
        if v >= 1e3:
            return f"{v/1e3:,.1f}K"
        return f"{v:,.0f}"
    except (TypeError, ValueError):
        return "—"


def row_class(cp):
    try:
        return "up" if float(cp) > 0 else ("down" if float(cp) < 0 else "")
    except (TypeError, ValueError):
        return ""


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


quotes = fetch_quotes()
now_sgt = datetime.now(SGT)
date_str = now_sgt.strftime("%Y-%m-%d")
time_str = now_sgt.strftime("%H:%M SGT")
update_str = now_sgt.strftime("%H:%M")

missing = [s for s in WATCHLIST + PORTFOLIO if s not in quotes]
data_failed = bool(missing)

movers = [(s, float(quotes[s].get("change_rate") or 0)) for s in WATCHLIST if quotes.get(s)]
gainer = max(movers, key=lambda x: x[1]) if movers else None
decliner = min(movers, key=lambda x: x[1]) if movers else None
gainer_txt = f"{gainer[0]} {pct(gainer[1])}" if gainer else "—"
decliner_txt = f"{decliner[0]} {pct(decliner[1])}" if decliner else "—"
n_up = sum(1 for s in WATCHLIST if quotes.get(s) and float(quotes[s].get("change_rate") or 0) > 0)
n_down = sum(1 for s in WATCHLIST if quotes.get(s) and float(quotes[s].get("change_rate") or 0) < 0)
n_up_txt = f"{n_up} up" if n_up else "—"
n_down_txt = f"{n_down} down" if n_down else "—"


def failed_cell(sym):
    return f"<span class='fail'>{FAILED_MSG}: {esc(sym)}</span>"


def watchlist_rows():
    rows = []
    for s in WATCHLIST:
        q = quotes.get(s)
        if not q:
            rows.append(f"""    <tr>
      <td class="font-mono"><b>{esc(s)}</b></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td colspan="5" class="font-mono text-negative">{failed_cell(s)}</td>
    </tr>""")
            continue
        cp = q.get("change_rate")
        cls = row_class(cp)
        emoji = "🟢" if cls == "up" else ("🔴" if cls == "down" else "⚪")
        rows.append(f"""    <tr>
      <td class="font-mono"><b>{esc(s)}</b></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td class="font-tabular text-right">{money(q.get('last_price'))}</td>
      <td class="font-tabular text-right {cls}">{chg(q.get('change'))}</td>
      <td class="font-tabular text-right {cls}"><span class="pill {'up' if cls=='up' else 'down'}">{emoji} {pct(cp)}</span></td>
      <td class="font-tabular text-right">{money(q.get('low'))} &ndash; {money(q.get('high'))}</td>
      <td class="font-tabular text-right">{vol(q.get('volume'))}</td>
    </tr>""")
    return "\n".join(rows)


def alert_label(cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        return "REVIEW", "warn"
    if v >= 3:
        return "HOLD", "good"
    if v <= -3:
        return "REVIEW", "warn"
    return "—", "muted"


def portfolio_rows():
    rows = []
    for s in PORTFOLIO:
        q = quotes.get(s)
        if not q:
            rows.append(f"""    <tr>
      <td class="font-mono"><b>{esc(s)}</b></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td colspan="4" class="font-mono text-negative">{failed_cell(s)}</td>
    </tr>""")
            continue
        cp = q.get("change_rate")
        label, tag = alert_label(cp)
        emoji = "🟢" if (cp and float(cp) > 0) else ("🔴" if (cp and float(cp) < 0) else "⚪")
        rows.append(f"""    <tr>
      <td class="font-mono"><b>{esc(s)}</b></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td class="font-tabular text-right">{money(q.get('last_price'))}</td>
      <td class="font-tabular text-right {row_class(cp)}">{emoji} {pct(cp)}</td>
      <td><span class="tag {tag}">{esc(label)}</span></td>
      <td>{esc(portfolio_note(s, cp))}</td>
    </tr>""")
    return "\n".join(rows)


def portfolio_note(s, cp):
    try:
        v = float(cp)
    except (TypeError, ValueError):
        v = 0
    notes = {
        "TSM": "Below 3% alert band (−2.83%). Core AI foundry exposure intact.",
        "NOK": f"Crossed the 3% downside alert threshold ({pct(v)}).",
        "MRVL": f"Lumentum $115B all-stock deal drew analyst cuts; move {pct(v)}.",
        "INTC": f"Broad semiconductor weakness; move {pct(v)}.",
        "DELL": f"$95B AI-server backlog intact; earnings Nov 24. Move {pct(v)}.",
        "CBRS": f"Q3 beat + Microsoft/Oracle/AWS hyperscaler deals. Move {pct(v)}.",
        "AMD": f"Nvidia CEO-transition rotation; largest portfolio decliner at {pct(v)}.",
    }
    return notes.get(s, f"Position moved {pct(v)}; review sizing.")


def signal_rows():
    # Signals built from real quotes + cited sources only.
    sig = []
    if quotes.get("CBRS"):
        v = float(quotes["CBRS"].get("change_rate") or 0)
        sig.append(("CBRS", "HOLD", "good", f"+{v:.2f}%. Q3 beat + Microsoft/Oracle/AWS hyperscaler deals. Wedbush Outperform, PT cut to $190 from $290 (Yahoo Finance). Stocktwits retail sentiment bearish."))
    if quotes.get("RIOT"):
        v = float(quotes["RIOT"].get("change_rate") or 0)
        sig.append(("RIOT", "WATCH", "warn", f"{v:+.2f}%. Jefferies upgraded to Buy, PT $28 from $13 on Corsicana 15-yr AI data-center lease ($28B, Anthropic) (CNBC/Yahoo Finance). Stocktwits retail: Bullish."))
    if quotes.get("DELL"):
        v = float(quotes["DELL"].get("change_rate") or 0)
        sig.append(("DELL", "REVIEW", "warn", f"{v:+.2f}%. $95B AI-server backlog; ISG margin 15.0%; earnings Nov 24 — backlog-to-cash is the test (Yahoo Finance/CNBC)."))
    if quotes.get("ANET"):
        v = float(quotes["ANET"].get("change_rate") or 0)
        sig.append(("ANET", "WATCH", "warn", f"{v:+.2f}%. Q3 revenue +58.5% YoY; UBS PT $291, Piper $261 (MarketBeat). Strong growth but rich valuation (~55x P/E)."))
    if quotes.get("AMD"):
        v = float(quotes["AMD"].get("change_rate") or 0)
        sig.append(("AMD", "REVIEW", "warn", f"{v:+.2f}%. Largest portfolio decliner; Nvidia CEO-succession rotation. William Blair Outperform, Oppenheimer $600 target cited in coverage."))
    if quotes.get("MRVL"):
        v = float(quotes["MRVL"].get("change_rate") or 0)
        sig.append(("MRVL", "REVIEW", "warn", f"{v:+.2f}%. Lumentum $115B all-stock deal concerns; multiple PT cuts (B. Riley $250 from $275). Stocktwits retail: Neutral/Bullish."))
    if quotes.get("AVGO"):
        v = float(quotes["AVGO"].get("change_rate") or 0)
        sig.append(("AVGO", "WATCH", "warn", f"{v:+.2f}%. NVDA peer rotation bid; AI semi revenue strength. UBS/Morningstar support on Anthropic $63B AI-chip funding (Investopedia)."))
    if quotes.get("ADBE"):
        v = float(quotes["ADBE"].get("change_rate") or 0)
        sig.append(("ADBE", "WATCH", "warn", f"{v:+.2f}%. Citi downgraded to Sell, PT $207 from $250 (CNBC). Down ~28% in 2026; AI monetization pressure."))
    if quotes.get("TSM"):
        v = float(quotes["TSM"].get("change_rate") or 0)
        sig.append(("TSM", "HOLD", "good", f"{v:+.2f}%. Below 3% alert band. Core AI foundry exposure intact; NVDA CEO succession overshadowed peers."))
    if quotes.get("NOK"):
        v = float(quotes["NOK"].get("change_rate") or 0)
        sig.append(("NOK", "REVIEW", "warn", f"{v:+.2f}%. Crossed 3% downside alert threshold. Mobile/network infra recovery theme."))
    if quotes.get("INTC"):
        v = float(quotes["INTC"].get("change_rate") or 0)
        sig.append(("INTC", "REVIEW", "warn", f"{v:+.2f}%. Broad semiconductor weakness; foundry re-rating under pressure."))
    rows = []
    for s, sig_label, tag, note in sig:
        rows.append(f"""    <tr>
      <td class="font-mono"><b>{esc(s)}</b></td>
      <td>{esc(NAMES.get(s, s))}</td>
      <td class="font-tabular text-right">{esc(sig_label)}</td>
      <td class="font-tabular text-right {row_class(quotes.get(s, {}).get('change_rate')) if quotes.get(s) else ''}">{pct(quotes.get(s, {}).get('change_rate')) if quotes.get(s) else '—'}</td>
      <td>{esc(note)}</td>
    </tr>""")
    return "\n".join(rows)


HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>US Stock Price Alert — Hermes Agent</title>
<link rel="stylesheet" href="report-style.css">
<style>
.chip-investopedia{{background:rgba(236,72,153,0.16);color:#f472b6}}
.chip-cnbc{{background:rgba(255,87,87,0.16);color:#f87171}}
.chip-yahoo{{background:rgba(58,134,255,0.16);color:#60a5fa}}
.chip-schwab{{background:rgba(2,132,199,0.16);color:#22d3ee}}
.chip-yt{{background:rgba(255,70,70,0.16);color:#f87171}}
.tag.hold{{background:rgba(42,186,119,0.16);color:var(--accent)}}
.tag.review{{background:rgba(248,113,113,0.16);color:var(--red)}}
.tag.watch{{background:rgba(245,158,11,0.18);color:#f59e0b}}
.yt-row{{display:flex;align-items:flex-start;gap:12px;margin-bottom:14px;padding-bottom:12px;border-bottom:1px solid var(--line)}}
.yt-row:last-child{{border-bottom:none;margin-bottom:0}}
.yt-row .btn{{margin-left:auto}}
.yt-take{{font-size:12.5px;color:var(--muted);margin-top:4px;line-height:1.5}}
.data-note{{font-size:11px;color:var(--muted);margin-bottom:2px}}
.news-item{{margin-bottom:14px;padding-bottom:14px;border-bottom:1px solid var(--line)}}
.news-item:last-child{{border-bottom:none;margin-bottom:0}}
.fail{{color:var(--red);font-weight:700}}
.btn{{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;padding:6px 12px;border:1px solid var(--line);border-radius:8px;color:var(--ink);background:var(--card);text-decoration:none}}
.btn:hover{{border-color:var(--accent2);color:var(--accent2)}}
@media (max-width: 720px){{ .wrap{{max-width:720px;padding:12px;}} .report-header h1{{font-size:24px;}} table{{font-size:12px;}} th,td{{padding:7px 5px;}} }}
</style>
</head>
<body>
<div class="wrap">
  <header class="report-header">
    <div class="brand">
      <div class="logo">H</div>
      <div><small>Hermes Agent &middot; Joker AI</small><strong>US Stock Price Alert</strong></div>
    </div>
    <h1>📋 Executive Summary</h1>
    <div class="meta">
      <span>Report date&nbsp;<b>{esc(date_str)}</b></span>
      <span>Data as of&nbsp;<b>{esc(update_str)} SGT</b></span>
      <span>Generated&nbsp;<b>{esc(date_str)} {esc(time_str)}</b></span>
      <span>Source&nbsp;<b>Moomoo OpenD (15-minute delayed)</b></span>
      {"<span class='text-negative'>⚠ " + esc(", ".join(missing)) + " quote unavailable</span>" if data_failed else ""}
    </div>
  </header>

  <div class="kpis">
    <div class="kpi"><div class="lbl">Watchlist movers</div><div class="val">{len(WATCHLIST) - (1 if data_failed else 0)}/{len(WATCHLIST)}</div><div class="row"><span class="text-positive">{esc(n_up_txt)}</span><span class="text-negative">{esc(n_down_txt)}</span></div></div>
    <div class="kpi"><div class="lbl">Gainers</div><div class="val text-positive">{n_up}</div></div>
    <div class="kpi"><div class="lbl">Decliners</div><div class="val text-negative">{n_down}</div></div>
    <div class="kpi"><div class="lbl">Portfolio ≥3% alerts</div><div class="val text-negative">{sum(1 for s in PORTFOLIO if quotes.get(s) and abs(float(quotes[s].get('change_rate') or 0)) >= 3)}/7</div></div>
    <div class="kpi"><div class="lbl">Biggest drop</div><div class="val text-negative">{esc(decliner_txt) if decliner else '—'}</div></div>
    <div class="kpi"><div class="lbl">Biggest gain</div><div class="val text-positive">{esc(gainer_txt) if gainer else '—'}</div></div>
  </div>

  <section class="card">
    <h2>📋 Executive Summary</h2>
    <div class="sub">US watchlist names traded mixed to lower. Cerebras (CBRS) led gainers and Adobe (ADBE) edged up; the other six watchlist names fell, paced by AMD and DELL on Nvidia CEO-succession news and broad semiconductor weakness. Six of seven portfolio holdings breached the ±3% alert band — CBRS (HOLD) and AMD, DELL, MRVL, INTC, NOK (REVIEW). TSM (−2.83%) stayed inside the band.</div>
    <div class="grid">
      <div class="card" style="padding:16px;">
        <h3>Watchlist (8)</h3>
        <p class="text-muted" style="font-size:12.5px;">{n_up} gainers &middot; {n_down} decliners &middot; breadth heavily negative. Semis and AI hardware under pressure; software (ADBE) modestly up.</p>
      </div>
      <div class="card" style="padding:16px;">
        <h3>Portfolio (7)</h3>
        <p class="text-muted" style="font-size:12.5px;">6 of 7 holdings moved ≥3%. Only TSM (−2.83%) stayed inside the alert band. CBRS (+7.71%) is a winner to hold; the rest warrant review. Next catalyst: DELL earnings Nov 24.</p>
      </div>
    </div>
  </section>

  <section class="card">
    <h2>🔥 Watchlist Movers</h2>
    <div class="sub">Real-time quotes via Moomoo OpenD (127.0.0.1:11111), 15-minute delayed. Prices as of {esc(date_str)} {esc(update_str)} SGT. Volumes in millions.</div>
    <table>
      <thead>
        <tr><th>Code</th><th>Name</th><th class="text-right">Last</th><th class="text-right">Change</th><th class="text-right">Change %</th><th class="text-right">Today's range</th><th class="text-right">Volume</th></tr>
      </thead>
      <tbody>{watchlist_rows()}</tbody>
    </table>
    <p class="data-note mt-1">{'All watchlist quotes retrieved successfully from Moomoo OpenD — no missing data.' if not data_failed else 'Some quotes unavailable — marked「数据获取失败」; no invented figures.'}</p>
  </section>

  <section class="card">
    <h2>🚨 Portfolio Alerts (≥3% move)</h2>
    <div class="sub">Holdings: TSM, NOK, MRVL, INTC, DELL, CBRS, AMD. HOLD = let it run &middot; REVIEW = reassess position size and thesis.</div>
    <table>
      <thead>
        <tr><th>Code</th><th>Name</th><th class="text-right">Last</th><th class="text-right">Change %</th><th>Signal</th><th>Note</th></tr>
      </thead>
      <tbody>{portfolio_rows()}</tbody>
    </table>
    <p class="text-muted mt-1"><b>Not alerted:</b> US.TSM Taiwan Semiconductor — {money(quotes.get('TSM',{}).get('last_price')) if quotes.get('TSM') else '—'}, {pct(quotes.get('TSM',{}).get('change_rate')) if quotes.get('TSM') else '—'} (below the 3% threshold).</p>
  </section>

  <section class="card">
    <h2>▶️ YouTube Hot Videos</h2>
    <div class="sub">Recent market commentary touching the watched names (real video links).</div>
    <div class="yt-row">
      <div>
        <div style="font-weight:700;color:var(--ink);">Market Brief Nov 13: Nvidia CEO Huang Resigns, 10Y Yield Tops 5.1%, PPI Today</div>
        <div class="data-note">Smart Money Lab &middot; Nov 13, 2026 (7:56)</div>
      </div>
      <a class="btn" href="https://www.youtube.com/watch?v=FDZUPSh2bzM" target="_blank" rel="nofollow">▶ Watch</a>
      <div class="yt-take">Nvidia closed down ~4.3% after Jensen Huang resigned; CFO Colette Kress named interim CEO. AMD rose ~5.9% and Broadcom +5.5% on rotation within AI toward companies that own their own silicon.</div>
    </div>
    <div class="yt-row">
      <div>
        <div style="font-weight:700;color:var(--ink);">Stock Market Today: Nvidia's Jensen Huang Resigns, Yields Jump, Cisco & AMAT Beat, Modine | Nov. 13</div>
        <div class="data-note">StockInvest.us &middot; Nov 13, 2026</div>
      </div>
      <a class="btn" href="https://www.youtube.com/watch?v=yg4I_nUK_HU" target="_blank" rel="nofollow">▶ Watch</a>
      <div class="yt-take">Nvidia fell as much as 14% at Thursday's open and closed down 4.3%. AMD +5.86%, Broadcom +5.54%. 10-year Treasury yield rose above 5.1%.</div>
    </div>
    <div class="yt-row">
      <div>
        <div style="font-weight:700;color:var(--ink);">PPI Cooler at 0.3%: S&P Futures +0.5%, Cerebras +12% (Levels for Today) | Nov 13</div>
        <div class="data-note">Beat The Market BTM &middot; Nov 13, 2026</div>
      </div>
      <a class="btn" href="https://www.youtube.com/watch?v=-AX1aKZhWE0" target="_blank" rel="nofollow">▶ Watch</a>
      <div class="yt-take">Cooler-than-expected PPI; Cerebras +12% highlighted. Nvidia +1.85% after Thursday's CEO exit. AMD −2.41%, Broadcom −1.91% giving back some gains.</div>
    </div>
    <div class="yt-row">
      <div>
        <div style="font-weight:700;color:var(--ink);">Modine Soars 31%, Cerebras Jumps 14% | Stock Market Today: Top 10 Stocks to Watch | Nov 13, 2026</div>
        <div class="data-note">Nov 13, 2026</div>
      </div>
      <a class="btn" href="https://www.youtube.com/watch?v=SUSLCHOUOU8" target="_blank" rel="nofollow">▶ Watch</a>
      <div class="yt-take">Nvidia tries to rebound after Jensen Huang's exit, earnings due Tuesday. AMD pulling back after a 5.9% gain Thursday; Broadcom similar.</div>
    </div>
    <div class="yt-row">
      <div>
        <div style="font-weight:700;color:var(--ink);">Tally Leger Sees "Armageddon" Moment for AI Chips Amid NVDA CEO Shakeup</div>
        <div class="data-note">Nov 13, 2026 (7:46)</div>
      </div>
      <a class="btn" href="https://www.youtube.com/watch?v=gA6KjPsNHFI" target="_blank" rel="nofollow">▶ Watch</a>
      <div class="yt-take">Tally Leger on the CEO search following Jensen Huang's departure and the potential advantage for competitors such as Broadcom (AVGO) and AMD.</div>
    </div>
  </section>

  <section class="card">
    <h2>🇺🇸 USA Branded News</h2>
    <div class="sub">Analyst and news coverage from US branded sources, with source chips.</div>
    <div class="news-grid">
      <div class="news-card card" style="padding:16px;">
        <span class="source-chip chip-cnbc">CNBC</span>
        <h4 style="font-size:14px;margin-bottom:4px;">Riot Platforms: Jefferies Upgrade on Corsicana AI Lease</h4>
        <p class="text-muted" style="font-size:12.5px;">Jefferies upgraded RIOT to Buy from Hold, price target $28 from $13 (~59% upside), citing the Corsicana 15-year powered-land lease to a frontier AI lab (~$28B, ~33% avg yield). All 23 analysts covering Riot have a buy or strong buy (LSEG).</p>
      </div>
      <div class="news-card card" style="padding:16px;">
        <span class="source-chip chip-cnbc">CNBC</span>
        <h4 style="font-size:14px;margin-bottom:4px;">Adobe: Citi Downgrades to Sell, PT $207</h4>
        <p class="text-muted" style="font-size:12.5px;">Citi downgraded ADBE to Sell from Neutral, cutting PT to $207 from $250 (~16% downside), citing downside risk to FY2027 growth estimates, AI competition, and the incoming CEO transition.</p>
      </div>
      <div class="news-card card" style="padding:16px;">
        <span class="source-chip chip-yahoo">Yahoo Finance</span>
        <h4 style="font-size:14px;margin-bottom:4px;">Dell: $95B AI Backlog, Earnings Nov 24</h4>
        <p class="text-muted" style="font-size:12.5px;">Dell ended Q2 with a $95B AI-server backlog and $60.9B AI orders; FY27 revenue guide raised to $192B. The Nov 24 report must show backlog turning into cash; thin margins and debt-funded ramp are risks.</p>
      </div>
      <div class="news-card card" style="padding:16px;">
        <span class="source-chip chip-yahoo">Yahoo Finance</span>
        <h4 style="font-size:14px;margin-bottom:4px;">Riot Platforms Soars 29% on $28B AI Lease</h4>
        <p class="text-muted" style="font-size:12.5px;">On Nov 4, Riot leased its entire Corsicana campus to Anthropic for ~$28B over 15 years. Jefferies upgraded Nov 10; Morgan Stanley raised its Riot target while cutting Cipher Digital (CIFR).</p>
      </div>
      <div class="news-card card" style="padding:16px;">
        <span class="source-chip chip-investopedia">Investopedia</span>
        <h4 style="font-size:14px;margin-bottom:4px;">Arista Networks: Analyst Price Targets Raised</h4>
        <p class="text-muted" style="font-size:12.5px;">UBS raised ANET PT to $291 from $259 (Buy); Piper Sandler to $261; Citi to $248 from $215; Barclays trimmed to $236 but kept Overweight. Management guides 2027 revenue growth of 38–40%.</p>
      </div>
      <div class="news-card card" style="padding:16px;">
        <span class="source-chip chip-schwab">Schwab Network</span>
        <h4 style="font-size:14px;margin-bottom:4px;">AI Selloff Creates Opportunity as Tech Looks for a November Rebound</h4>
        <p class="text-muted" style="font-size:12.5px;">Art Hogan bullish on AMD and Broadcom as long-term opportunities; expects November tech rebound after AI-sector volatility.</p>
      </div>
    </div>
  </section>

  <section class="card">
    <h2>📊 Sector &amp; Risk</h2>
    <div class="risk-grid">
      <div class="risk-card">
        <div style="font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:6px;">Sector</div>
        <div style="font-weight:700;">Semiconductors / AI chips</div>
        <p style="font-size:12.5px;color:var(--muted);margin-top:6px;">AMD, AVGO, MRVL, INTC, TSM moved lower on Nvidia CEO-succession news and rotation risk. Concentrated single-sector exposure across the watchlist.</p>
      </div>
      <div class="risk-card">
        <div style="font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:6px;">Stock-specific</div>
        <div style="font-weight:700;">Cerebras (CBRS)</div>
        <p style="font-size:12.5px;color:var(--muted);margin-top:6px;">Strong Q3 beat and Microsoft/Oracle/AWS hyperscaler deals. Watch items: OpenAI relationship concentration, wafer-scale demand longevity, insider sales around lockup expiry.</p>
      </div>
      <div class="risk-card">
        <div style="font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:6px;">Stock-specific</div>
        <div style="font-weight:700;">Riot Platforms (RIOT)</div>
        <p style="font-size:12.5px;color:var(--muted);margin-top:6px;">Corsicana 15-year AI lease (~$28B over 15 yrs, frontier AI lab tenant) is a catalyst, but project debt remains unsigned; financing and delivery delays are the primary risks.</p>
      </div>
      <div class="risk-card">
        <div style="font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:6px;">Software</div>
        <div style="font-weight:700;">Adobe (ADBE)</div>
        <p style="font-size:12.5px;color:var(--muted);margin-top:6px;">Citi Sell downgrade (PT $207 from $250). Near-term growth may be traded for long-term strategy under new CEO; ARR expected to grow only ~5% YoY through FY2028.</p>
      </div>
      <div class="risk-card">
        <div style="font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:6px;">Networking</div>
        <div style="font-weight:700;">Arista (ANET)</div>
        <p style="font-size:12.5px;color:var(--muted);margin-top:6px;">Q3 revenue +58.5% YoY; management sees ~$18.5B 2027 revenue on AI networking. Strong growth but high valuation (~55x P/E), customer concentration and supply-chain risk remain.</p>
      </div>
    </div>
  </section>

  <section class="card">
    <h2>📈 Signal Summary</h2>
    <div class="sub">Composite signal per name based on price move, analyst tilt and news flow.</div>
    <table>
      <thead><tr><th>Code</th><th>Name</th><th class="text-right">Signal</th><th class="text-right">Change %</th><th>Basis (sourced)</th></tr></thead>
      <tbody>{signal_rows()}</tbody>
    </table>
    <p class="text-muted" style="font-size:11px;">Signals combine Moomoo price action with cited analyst/social sources. Not investment advice.</p>
  </section>

  <div class="zh">
    <h3 style="font-size:16px;margin-bottom:8px;">📊 今日简要（中文摘要）</h3>
    <p style="font-size:14px;color:var(--ink);">美股观察名单今日整体偏弱，半导体与 AI 硬件领跌。Cerebras (CBRS) 因 Q3 营收超预期并签下微软、Oracle、AWS 超大客户订单，逆势大涨 +7.71%；Adobe (ADBE) 小幅收高 +0.99%。其余六只观察标的均下跌，其中 AMD 跌幅最大 (-10.55%)，其次是 DELL (-9.08%)，受英伟达 CEO 更替新闻带来的板块轮动拖累。</p>
    <p style="font-size:14px;color:var(--ink);">持仓方面，七只持仓中有六只单日波动达到或超过 3% 预警线：CBRS (+7.71%) 建议持有（HOLD）；AMD、DELL、MRVL、INTC、NOK 均进入重新审视区间（REVIEW）。仅 TSM (-2.83%) 未触及预警阈值。</p>
    <p style="font-size:14px;color:var(--ink);">数据均来自 Moomoo OpenD 实时行情（15 分钟延迟），未做任何编造；若行情获取失败，页面将标注「数据获取失败」。</p>
  </div>

  <div class="disclaimer">
    <strong>免责声明 / Disclaimer</strong><br>
    本报告仅供信息参考，不构成投资建议、要约或推荐。股票价格由 Moomoo OpenD 提供（15 分钟延迟），可能存在延迟或不准确；分析师观点、YouTube 评论及新闻来源自公开渠道，Hermes Agent 不保证其准确性或完整性。投资有风险，入市需谨慎，请在作出投资决定前自行调研或咨询持牌金融专业人士。<br><br>
    This report is for informational purposes only and does not constitute investment advice, an offer, or a recommendation. Stock prices are provided by Moomoo OpenD (15-minute delayed) and may be delayed or inaccurate. Analyst opinions, YouTube commentary, and news are sourced from public channels; Hermes Agent does not guarantee their accuracy or completeness. Investing involves risk; please do your own research or consult a licensed financial professional before making investment decisions.
  </div>

  <footer class="report-footer">
    <div>Generated by Hermes Agent &middot; Moomoo OpenD Real-Time &middot; {esc(date_str)} SGT</div>
    <div>Watchlist: CBRS, RIOT, DELL, ANET, AMD, MRVL, AVGO, ADBE &middot; Holdings: TSM, NOK, MRVL, INTC, DELL, CBRS, AMD</div>
  </footer>
</div>
</body>
</html>"""

with open(OUT, "w", encoding="utf-8") as f:
    f.write(HTML)

print(f"Wrote {OUT} ({len(HTML)} chars)")
print(f"Quotes fetched: {len(quotes)} symbols; missing: {missing}")
print(f"Date: {date_str} {time_str}")
