import json
from moomoo import OpenQuoteContext, SubType

tickers = ["US.SPX", "US.NDX", "US.DJI", "US.VIX", "US.DXY", "US.IWM"]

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
with open("/Users/btm6/jokerai/index_snapshot.json", "w") as f:
    json.dump(results, f, indent=2)
