import json
from moomoo import OpenQuoteContext, SubType

tickers = ["US.XLK", "US.XLF", "US.XLV", "US.XLI", "US.XLY", "US.XLC",
           "US.XLP", "US.XLE", "US.XLB", "US.XLRE", "US.XLU", "US.SPX", "US.NDX"]

ctx = OpenQuoteContext(host="127.0.0.1", port=11111)
results = {}
try:
    ctx.subscribe(tickers, SubType.QUOTE)
    ret, data = ctx.get_market_snapshot(tickers)
    if ret == 0:
        for _, row in data.iterrows():
            results[row.get("code", "")] = {
                "name": row.get("name", ""),
                "last_price": row.get("last_price"),
                "prev_close": row.get("prev_close_price"),
                "change": row.get("change"),
                "change_rate": row.get("change_rate"),
                "volume": row.get("volume"),
                "update_time": str(row.get("update_time", "")),
            }
    else:
        results["_api_error"] = f"ret={ret}: {data}"
finally:
    try:
        ctx.close()
    except Exception:
        pass

print(json.dumps(results, indent=2))
with open("/Users/btm6/jokerai/sector_snapshot.json", "w") as f:
    json.dump(results, f, indent=2)
