import json
d = json.load(open('/Users/btm6/jokerai/portfolios_run_20261119.json'))
for a in d['accounts']:
    if a['trd_env'] != 'REAL':
        continue
    print('ACC', a['acc_id'], a['acc_type'], '| assets', round(a['funds']['total_assets'], 2),
          '| cash', a['funds']['cash'], '| mkt_val', round(a['funds']['market_val'], 2),
          '| frozen', round(a['funds']['frozen_cash'], 2))
    tot_val = 0.0
    tot_upl = 0.0
    tot_cost = 0.0
    for p in a.get('positions', []):
        code = p.get('code', '').replace('US.', '')
        qty = p.get('qty', 0)
        avg = p.get('average_cost', 0) or 0
        px = p.get('nominal_price', 0) or 0
        val = p.get('market_val', 0) or 0
        upl = p.get('unrealized_pl', 0) or 0
        cost = avg * qty
        plpct = (upl / cost * 100) if cost else 0
        tot_val += val
        tot_upl += upl
        tot_cost += cost
        print(f"   {code:8s} qty={qty:>6} avg={avg:>10.4f} px={px:>10.4f} val={val:>12.2f} uPL={upl:>10.2f} pl%={plpct:>7.2f}")
    print('   SUM mkt_val=%.2f sum_uPL=%.2f sum_cost=%.2f port_pl%%=%.2f' % (tot_val, tot_upl, tot_cost, (tot_upl / tot_cost * 100) if tot_cost else 0))
