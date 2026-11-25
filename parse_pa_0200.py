import json
raw = open('/tmp/pa_data.json').read()
start = raw.index('{'); end = raw.rindex('}')
data = json.loads(raw[start:end+1])
out = {}
for code, e in data.items():
    sym = code.replace('US.','')
    s = e.get('snap') or {}; t = e.get('tech') or {}
    last = s.get('last', 0); prev = s.get('prev_close', 0)
    chg = last - prev if prev else 0
    chg_pct = round(chg/prev*100, 2) if prev else None
    out[sym] = dict(name=s.get('name'), last=last, prev=prev, open=s.get('open'),
        high=s.get('high'), low=s.get('low'), volume=s.get('volume'),
        chg=round(chg,2), chg_pct=chg_pct, rsi14=t.get('rsi14'), ma20=t.get('ma20'),
        vs_ma20=t.get('vs_ma20'), ma20_dist=t.get('ma20_dist'), avg_vol20=t.get('avg_vol20'),
        vol_ratio=t.get('vol_ratio'), hi52=t.get('hi52'), lo52=t.get('lo52'),
        dd_high=t.get('dd_high'), up_low=t.get('up_low'), pos_pct=t.get('pos_pct'),
        bars=e.get('bars'), hi52_snap=s.get('hi52_snap'), lo52_snap=s.get('lo52_snap'))
open('/Users/btm6/jokerai/pa_clean_0200.json','w').write(json.dumps(out, ensure_ascii=False, indent=2))
for sym in ['CBRS','RIOT','DELL','ANET','AMD','MRVL','AVGO','ADBE','TSM','NOK','INTC']:
    d = out[sym]
    print(f"{sym:5} {str(d['name'])[:20]:20} last={str(d['last']):>8} chg={d['chg_pct']}% RSI={d['rsi14']} MA20={d['ma20']} vs={d['vs_ma20']}({d['ma20_dist']}%) vol={d['vol_ratio']}x H52={d['hi52']} L52={d['lo52']} ddH={d['dd_high']}% pos={d['pos_pct']}% bars={d['bars']} snapH52={d['hi52_snap']}")
