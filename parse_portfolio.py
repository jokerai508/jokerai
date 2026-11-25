import json, re
text = open("/Users/btm6/jokerai/portfolio_raw.txt").read()
start = text.find('{"accounts"')
end = text.rfind('}') + 1
data = json.loads(text[start:end])
summary = {"accounts": [], "our_tickers": ["TSM","NOK","MRVL","INTC","DELL","CBRS","AMD"]}
tot_mv = 0.0; tot_pl = 0.0; tot_cost = 0.0
for a in data["accounts"]:
    f = a.get("funds") or {}
    entry = {"acc_id": a["acc_id"], "trd_env": a["trd_env"], "acc_type": a["acc_type"],
             "funds": f, "positions": []}
    for p in a.get("positions") or []:
        sym = p["code"].split(".")[-1]
        rec = {"symbol": sym, "name": p.get("name"), "qty": p.get("qty"),
               "avg_cost": p.get("average_cost"), "price": p.get("nominal_price"),
               "market_val": p.get("market_val"), "unrealized_pl": p.get("unrealized_pl"),
               "pl_pct": p.get("pl_ratio_avg_cost")}
        entry["positions"].append(rec)
        if sym in summary["our_tickers"]:
            tot_mv += p.get("market_val") or 0
            tot_pl += p.get("unrealized_pl") or 0
            tot_cost += (p.get("average_cost") or 0) * (p.get("qty") or 0)
    summary["accounts"].append(entry)
summary["our_portfolio_market_val"] = round(tot_mv, 2)
summary["our_portfolio_unrealized_pl"] = round(tot_pl, 2)
summary["our_portfolio_cost_basis"] = round(tot_cost, 2)
summary["our_portfolio_pl_pct"] = round(tot_pl / tot_cost * 100, 2) if tot_cost else None
open("/Users/btm6/jokerai/portfolio_summary.json","w").write(json.dumps(summary, indent=2))
print(json.dumps({"our_mv": summary["our_portfolio_market_val"],
                  "our_pl": summary["our_portfolio_unrealized_pl"],
                  "our_cost": summary["our_portfolio_cost_basis"],
                  "our_pl_pct": summary["our_portfolio_pl_pct"]}, indent=2))
for a in summary["accounts"]:
    print(a["acc_id"], a["trd_env"], "funds:", a["funds"])
    for p in a["positions"]:
        if p["symbol"] in summary["our_tickers"]:
            print("  ", p)
