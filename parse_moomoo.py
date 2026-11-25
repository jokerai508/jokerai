import json, re

def extract_json(path):
    txt = open(path).read()
    for line in txt.splitlines():
        line = line.strip()
        if line.startswith('{'):
            try:
                return json.loads(line)
            except Exception:
                continue
    return None

# ---- Positions ----
d = extract_json('/Users/btm6/jokerai/portfolios_run_20261119.json')
if d:
    for a in d['accounts']:
        if a['trd_env'] != 'REAL':
            continue
        print('ACC', a['acc_id'], a['acc_type'], '| assets %.2f' % a['funds']['total_assets'],
              '| mkt_val %.2f' % a['funds']['market_val'], '| cash', a['funds']['cash'],
              '| frozen %.2f' % a['funds']['frozen_cash'])
        tot_val = tot_upl = tot_cost = 0.0
        for p in a.get('positions', []):
            code = p.get('code', '').replace('US.', '')
            qty = p.get('qty', 0) or 0
            avg = p.get('average_cost', 0) or 0
            px = p.get('nominal_price', 0) or 0
            val = p.get('market_val', 0) or 0
            upl = p.get('unrealized_pl', 0) or 0
            cost = avg * qty
            plpct = (upl / cost * 100) if cost else 0
            tot_val += val; tot_upl += upl; tot_cost += cost
            print(f"   {code:8s} qty={qty:>6} avg={avg:>10.4f} px={px:>10.4f} val={val:>12.2f} uPL={upl:>10.2f} pl%={plpct:>7.2f}")
        print('   SUM mkt_val=%.2f uPL=%.2f cost=%.2f pl%%=%.2f' % (tot_val, tot_upl, tot_cost,
              (tot_upl / tot_cost * 100) if tot_cost else 0))

# ---- Quotes ----
q = extract_json('/Users/btm6/jokerai/quotes_fresh_run.json')
print('\nQUOTES:')
if q and q.get('data'):
    for r in q['data']:
        code = r['code'].replace('US.', '')
        last = r['last_price']; prev = r['prev_close_price'] or last
        chg = last - prev; chgp = (chg / prev * 100) if prev else 0
        print(f"   {code:8s} last={last:>10.4f} prev={prev:>10.4f} chg={chg:>+9.4f} chg%={chgp:>+8.4f} vol={r.get('volume'):>12,.0f} date={r.get('data_date')} {r.get('data_time')}")
else:
    print('   no quote data')
