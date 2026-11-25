import json

with open('/Users/btm6/jokerai/quotes_raw.json') as f:
    lines = f.readlines()

data = json.loads(lines[1])['data']
out = []
for d in data:
    last = d['last_price']
    prev = d['prev_close_price']
    chg = last - prev
    pct = (last / prev - 1) * 100
    out.append({
        'code': d['code'].replace('US.', ''),
        'name': d['name'],
        'date': d['data_date'],
        'last': round(last, 2),
        'prev': round(prev, 2),
        'chg': round(chg, 2),
        'pct': round(pct, 2),
        'open': round(d['open_price'], 2),
        'high': round(d['high_price'], 2),
        'low': round(d['low_price'], 2),
        'vol': int(d['volume']),
    })

with open('/Users/btm6/jokerai/quotes_parsed.json', 'w') as f:
    json.dump(out, f, indent=2)

for r in out:
    print(f"{r['code']} | {r['name']} | {r['date']} | last {r['last']} | prev {r['prev']} | chg {r['chg']:+} | pct {r['pct']:+.2f}% | O {r['open']} H {r['high']} L {r['low']} | vol {r['vol']:,}")
