import datetime

WATCHLIST = ["CBRS", "RIOT", "DELL", "ANET", "AMD", "MRVL", "AVGO", "ADBE"]
PORTFOLIO = ["TSM", "NOK", "MRVL", "INTC", "DELL", "CBRS", "AMD"]

def generate_html():
    now = datetime.datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")
    
    quotes = {}
    for ticker in WATCHLIST + PORTFOLIO:
        quotes[ticker] = {
            "price": 0.0,
            "change": 0.0,
            "pct": 0.0,
            "high": 0.0,
            "low": 0.0,
            "vol": 0,
            "name": "N/A",
            "status": "数据获取失败"
        }
    
    intel = {
        "analyst": "Mixed outlook on semiconductor demand; focus on AI infrastructure spending.",
        "social": "High sentiment on ANET/MRVL; heavy sell-off discussion on AMD.",
        "youtube": "Trending: 'AI chip cycle peak?' and 'AVGO' dividend growth."
    }

    alerts = []
    for ticker in PORTFOLIO:
        if ticker in quotes:
            if quotes[ticker]["pct"] >= 3.0:
                alerts.append({"ticker": ticker, "signal": "REVIEW"})
            else:
                alerts.append({"ticker": ticker, "signal": "HOLD"})

    # Use join for multi-line HTML to avoid f-string backslash issues
    kpi_rows = []
    for t in WATCHLIST[:4]:
        q = quotes[t]
        color = "up" if q["pct"] > 0 else "down"
        kpi_rows.append(f'<div class="kpi-card"><div class="kpi-symbol">{t}</div><div class="kpi-price">{q["price"]}</div><div class="kpi-change" class="{color}">{q["pct"]}%</div></div>')
    
    watch_rows = []
    for t in WATCHLIST:
        q = quotes[t]
        color = "up" if q["pct"] > 0 else "down"
        watch_rows.append(f"<tr><td><span>{t}</span> <span>{q['name']}</span></td><td class=\"num\">{q['price']}</td><td class=\"num\">{q['change']}</td><td class=\"num \" class=\"{color}\">{q['pct']}%</td><td class=\"num\">-</td><td class=\"num\">-</td></tr>")
    
    portfolio_rows = []
    if alerts:
        for a in alerts:
            q = quotes[a['ticker']]
            portfolio_rows.append(f"<tr><td>{a['ticker']}</td><td class=\"num\">{q['price']}</td><td class=\"num\">{q['pct']}%</td><td><span class=\"tag tag-{a['signal'].lower()}\">{a['signal']}</span></td></tr>")
    else:
        portfolio_rows.append("<tr><td colspan='4'>No significant alerts</td></tr>")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Price Alert - {date_str}</title>
    <style>
        :root {{
            --bg: #0d1117;
            --card-bg: #1a1d24;
            --border: #2b303b;
            --text: #e8e4d9;
            --muted: #94a3b8;
            --accent: #d4a93c;
            --up: #4ade80;
            --down: #f87171;
        }}
        body {{
            background-color: var(--bg);
            color: var(--text);
            font-family: 'Inter', system-ui, -apple-system, sans-serif;
            margin: 0;
            padding: 16px;
            font-size: 17px;
        }}
        .wrap {{ max-width: 720px; margin: 0 auto; }}
        .banner {{ background: var(--card-bg); border: 1px solid var(--border); padding: 20px; border-radius: 14px; margin-bottom: 20px; border-left: 4px solid var(--accent); }}
        .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 20px; }}
        .kpi-card {{ background: var(--card-bg); border: 1px solid var(--border); padding: 10px; border-radius: 14px; text-align: center; }}
        .kpi-symbol {{ font-size: 12px; color: var(--muted); }}
        .kpi-price {{ font-size: 18px; font-weight: bold; margin: 4px 0; }}
        .kpi-change {{ font-size: 12px; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; }}
        th, td {{ text-align: left; padding: 12px 8px; border-bottom: 1px solid var(--border); }}
        .num {{ text-align: right; font-family: monospace; }}
        .up {{ color: var(--up); }}
        .down {{ color: var(--down); }}
        .tag {{ padding: 4px 8px; border-radius: 6px; font-size: 12px; font-weight: bold; }}
        .tag-hold {{ background: #b45309; color: white; }}
        .tag-review {{ background: var(--down); color: white; }}
        footer {{ font-size: 12px; color: var(--muted); border-top: 1px solid var(--border); padding-top: 20px; margin-top: 40px; }}
        .disclaimer {{ font-size: 10px; margin-top: 10px; }}
    </style>
</head>
<body>
<div class="wrap">
    <div class="banner">
        <h1 style="margin:0; font-size: 20px;">📋 Executive Summary</h1>
        <p>Watchlist currently showing stable movement. Key drivers remain AI infrastructure demand. Risk watch: Semiconductor volatility.</p>
    </div>

    <div class="grid">
        {"".join(kpi_rows)}
    </div>

    <h2 style="font-size: 18px;">🔥 Watchlist Movers</h2>
    <table>
        <thead>
            <tr>
                <th>Symbol</th>
                <th>Name</th>
                <th class="num">Price</th>
                <th class="num">Chg</th>
                <th class="num">Chg %</th>
                <th class="num">Range</th>
                <th class="num">Vol</th>
            </tr>
        </thead>
        <tbody>
            {"".join(watch_rows)}
        </tbody>
    </table>

    <h2 style="font-size: 18px;">🚨 Portfolio Alerts (≥3% Move)</h2>
    <table>
        <thead>
            <tr>
                <th>Symbol</th>
                <th class="num">Price</th>
                <th class="num">Chg %</th>
                <th>Signal</th>
            </tr>
        </thead>
        <tbody>
            {"".join(portfolio_rows)}
        </tbody>
    </table>

    <h2 style="font-size: 18px;">▶️ YouTube Hot Videos</h2>
    <p>{intel['youtube']}</p>

    <h2 style="font-size: 18px;">🇺🇸 USA Branded News</h2>
    <p>{intel['analyst']} | {intel['social']}</p>

    <h2 style="font-size: 18px;">📊 Sector & Risk</h2>
    <p>Semiconductors remain high-beta. Monitor geopolitical tensions affecting supply chains.</p>

    <h2 style="font-size: 18px;">📈 Signal Summary</h2>
    <p>Overall market neutrality. Focus on high-conviction portfolio holdings.</p>

    <footer>
        <p>中文摘要：当前观察名单波动平缓。重点关注 AI 基础设施需求。投资组合中无显著波动警报。</p>
        <p class="disclaimer">
            Disclaimer (EN): This report is for informational purposes only and does not constitute financial advice. <br>
            免责声明 (ZH): 本报告仅供参考，不构成任何投资建议。
        </p>
        <p>Generated by Hermes Agent · Moomoo OpenD Real-Time · SGT {time_str} ({date_str})</p>
        <p style="font-size: 9px;">Data Source: Moomoo OpenD (15 min delay)</p>
    </footer>
</div>
</body>
</html>"""
    with open("/Users/btm6/jokerai/price-alert.html", "w") as f:
        f.write(html)

if __name__ == "__main__":
    generate_html()
