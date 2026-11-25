import json
d = json.load(open('/Users/btm6/jokerai/portfolios_fresh.json'))
for a in d['accounts']:
    print('ACC', a['acc_id'], a['trd_env'], a['acc_type'], a['trdmarket_auth'],
          '| assets', a['funds']['total_assets'], 'cash', a['funds']['cash'],
          'mkt_val', a['funds']['market_val'], 'us_cash', a['funds']['us_cash'])
    for p in a.get('positions', []):
        print('   ', p.get('code'), '|', p.get('name'), '| qty', p.get('qty'),
              '| avg_cost', p.get('average_cost'), '| px', p.get('nominal_price'),
              '| val', p.get('market_val'), '| uPL', p.get('unrealized_pl'),
              '| pl%', round(p.get('pl_ratio_avg_cost', 0) * 100, 2))
