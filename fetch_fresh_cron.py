import json
from moomoo import *

tickers = ["US.CBRS", "US.RIOT", "US.DELL", "US.ANET", "US.AMD",
           "US.MRVL", "US.AVGO", "US.ADBE", "US.TSM", "US.NOK", "US.INTC"]

quote_ctx = OpenQuoteContext(host="127.0.0.1", port=11111)
results = {}
try:
    quote_ctx.subscribe(tickers, SubType.QUOTE)
    ret, data = quote_ctx.get_market_snapshot(tickers)
    if ret == 0:
        for _, row in data.iterrows():
            code = str(row.get("code", ""))
            lp = row.get("last_price")
            pc = row.get("prev_close_price")
            chg = None
            pct = None
            if lp is not None and pc not in (None, 0):
                chg = round(float(lp) - float(pc), 2)
                pct = round((float(lp) - float(pc)) / float(pc) * 100, 2)
            results[code] = {
                "code": code,
                "name": str(row.get("name", "")),
                "update_time": str(row.get("update_time", "")),
                "last_price": lp,
                "prev_close": pc,
                "change": chg,
                "change_rate": pct,
                "open": row.get("open_price"),
                "high": row.get("high_price"),
                "low": row.get("low_price"),
                "volume": row.get("volume"),
            }
    else:
        for t in tickers:
            results[t] = {"code": t, "error": f"Moomoo API ret={ret}: {data}"}
except Exception as e:
    for t in tickers:
        if t not in results:
            results[t] = {"code": t, "error": f"Exception: {str(e)}"}
finally:
    try:
        quote_ctx.close()
    except Exception:
        pass

with open("/Users/btm6/jokerai/quotes_fresh_cron.json", "w") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(json.dumps(results, indent=2, ensure_ascii=False))
