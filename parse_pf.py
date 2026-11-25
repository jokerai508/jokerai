import json
raw = open('/Users/btm6/jokerai/portfolio_raw.json').read()
start = raw.find('{"accounts"')
data, _ = json.JSONDecoder().raw_decode(raw[start:])
WATCH = set(["TSM","NOK","MRVL","INTC","DELL","CBRS","AMD"])
out = {}
for acc in data['accounts']:
    if acc['trd_env'] == 'REAL' and acc['ctx_type'] == 'SEC':
        total_mv = sum(float(p['market_val']) for p in acc['positions'])
        total_pl = sum(float(p['unrealized_pl']) for p in acc['positions'])
        total_cost = sum(float(p['qty'])*float(p['average_cost']) for p in acc['positions'])
        positions = []
        for p in acc['positions']:
            sym = p['code'].split('.')[-1]
            qty = float(p['qty']); cost = float(p['average_cost'])
            price = float(p['nominal_price']); mv = float(p['market_val'])
            positions.append({"sym": sym, "name": p['name'], "qty": qty, "cost": cost,
                "price": price, "market_val": mv, "unrealized_pl": float(p['unrealized_pl']),
                "pl_pct": float(p['pl_ratio_avg_cost']), "watch": sym in WATCH})
        out['funds'] = acc['funds']
        out['total_market_val'] = round(total_mv,2)
        out['total_unrealized_pl'] = round(total_pl,2)
        out['total_cost'] = round(total_cost,2)
        out['total_pl_pct'] = round((total_pl/total_cost*100) if total_cost else 0,2)
        out['positions'] = positions
        break
print(json.dumps(out, indent=2))
open('/Users/btm6/jokerai/pf_positions.json','w').write(json.dumps(out, indent=2))
