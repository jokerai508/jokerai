import sys, os, json
SCRIPTS = "/Users/btm6/.hermes/skills/moomoo/moomooapi/scripts"
sys.path.insert(0, SCRIPTS)
from common import create_quote_context, check_ret, safe_close, is_empty, safe_get, safe_float, safe_int
# US indices / macro
codes = [".INX",".IXIC",".VIX",".DXY",".TNX",".IXIC"]
codes = list(dict.fromkeys(codes))
ctx = create_quote_context()
out = {}
try:
    ret, data = ctx.get_market_snapshot(codes)
    if not is_empty(data):
        for i in range(len(data)):
            row = data.iloc[i] if hasattr(data,"iloc") else data[i]
            code = safe_get(row,"code",default="N/A")
            out[code] = dict(name=safe_get(row,"name",default=""),
                last=safe_float(safe_get(row,"last_price",0)),
                prev=safe_float(safe_get(row,"prev_close_price",0)),
                high=safe_float(safe_get(row,"high_price",0)),
                low=safe_float(safe_get(row,"low_price",0)),
                volume=safe_int(safe_get(row,"volume",0)),
                upd=safe_get(row,"update_time",default=""))
    print(json.dumps(out, ensure_ascii=False))
finally:
    safe_close(ctx)
