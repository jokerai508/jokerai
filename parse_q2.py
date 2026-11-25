#!/usr/bin/env python3
import json, re
raw = open("/Users/btm6/jokerai/quotes_raw2.json", encoding="utf-8").read()
m = re.search(r'\{.*\}', raw, re.S)
d = json.loads(m.group(0))
rows=[]
for q in d.get("data", []):
    last=q["last_price"]; prev=q["prev_close_price"]
    chg=last-prev; pct=chg/prev*100
    rows.append((q["code"],q["name"],round(last,2),round(prev,2),round(chg,2),round(pct,2),int(q["volume"]),q["data_date"]))
rows.sort(key=lambda r:r[0])
for r in rows:
    print("%s|%s|%s|%s|%s|%s%%|%s|%s" % r)
