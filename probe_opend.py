import moomoo
from moomoo import OpenQuoteContext, SubType
import sys, json

print("moomoo version:", getattr(moomoo, "__version__", "unknown"))

tickers = ["US.CBRS","US.RIOT","US.DELL","US.ANET","US.AMD","US.MRVL","US.AVGO","US.ADBE","US.TSM","US.NOK","US.INTC"]

try:
    quote_ctx = OpenQuoteContext(host="127.0.0.1", port=11111)
    ret, err = quote_ctx.subscribe(tickers, SubType.QUOTE)
    print("subscribe ret:", ret, "err:", str(err)[:200])
    ret, data = quote_ctx.get_market_snapshot(tickers)
    print("snapshot ret:", ret)
    if ret == 0:
        for _, row in data.iterrows():
            print(json.dumps({
                "code": row.get("code"),
                "last_price": row.get("last_price"),
                "open_price": row.get("open_price"),
                "high_price": row.get("high_price"),
                "low_price": row.get("low_price"),
                "prev_close": row.get("prev_close"),
                "volume": row.get("volume"),
                "turnover": row.get("turnover"),
                "update_time": str(row.get("update_time")),
            }, default=str))
    else:
        print("snapshot error:", str(data)[:300])
    quote_ctx.close()
except Exception as e:
    print("ERROR:", type(e).__name__, str(e)[:300])
