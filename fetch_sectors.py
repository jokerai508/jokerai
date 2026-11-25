import json
from moomoo import OpenQuoteContext, SubType

etfs = ["US.XLK","US.XLC","US.XLU","US.XLE","US.XLV","US.XLP","US.XLY",
        "US.XLI","US.XLB","US.XLRE","US.XLF"]
names = {"US.XLK":"Technology","US.XLC":"Communication","US.XLU":"Utilities",
         "US.XLE":"Energy","US.XLV":"Health Care","US.XLP":"Staples",
         "US.XLY":"Discretionary","US.XLI":"Industrials","US.XLB":"Materials",
         "US.XLRE":"Real Estate","US.XLF":"Financials"}
ctx = OpenQuoteContext(host="127.0.0.1", port=11111)
out = []
try:
    ctx.subscribe(etfs, SubType.QUOTE)
    ret, data = ctx.get_market_snapshot(etfs)
    if ret == 0:
        for _, row in data.iterrows():
            code = str(row.get("code",""))
            lp = row.get("last_price"); pc = row.get("prev_close_price")
            pct = round((lp-pc)/pc*100,2) if (lp and pc) else None
            out.append({"code": code, "sector": names.get(code, code),
                        "last": lp, "pct": pct})
        out.sort(key=lambda x: (x["pct"] is None, -(x["pct"] or 0)))
    else:
        out = [{"error": f"ret={ret}: {data}"}]
except Exception as e:
    out = [{"error": str(e)}]
finally:
    ctx.close()
print(json.dumps(out, indent=2))
open("/Users/btm6/jokerai/sectors_cron.json","w").write(json.dumps(out, indent=2))
