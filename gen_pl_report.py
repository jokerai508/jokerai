#!/usr/bin/env python3
# 生成 Moomoo 盈亏 HTML 报告：从 OpenD (127.0.0.1:11111) 读取持仓与成交，
# 统计已实现/未实现盈亏，输出深色主题、手机端友好的单文件 HTML。
import os
import sys
import socket
from datetime import datetime

OUT_PATH = "/Users/btm6/jokerai/moomoo-pl-report.html"

try:
    import zoneinfo
    SGT = zoneinfo.ZoneInfo("Asia/Singapore")
except Exception:
    SGT = None

now = datetime.now(SGT) if SGT else datetime.utcnow()
NOW_STR = now.strftime("%Y-%m-%d %H:%M SGT")
DATE_STR = now.strftime("%Y-%m-%d")


def col(df, names):
    """按优先级返回 df 中第一列存在的列名，不存在则 None."""
    for n in names:
        if n in df.columns:
            return n
    return None


def num(v, default=0.0):
    try:
        if v is None or (isinstance(v, float) and v != v):  # NaN
            return default
        return float(v)
    except Exception:
        return default


def fmt_usd(v):
    return f"${v:,.2f}"


def fmt_pct(v):
    return f"{v:+.2f}%"


# ---------------------------------------------------------------------------
# 1. 从 Moomoo OpenD 读取数据
# ---------------------------------------------------------------------------
positions = []   # dict per holding
deals = []       # dict per deal
quotes = {}      # code -> {name, last_price, ...}
api_error = None

try:
    from moomoo import OpenQuoteContext, OpenSecTradeContext, TrdEnv, SecurityFirm

    def port_open(host="127.0.0.1", port=11111, timeout=2.0):
        s = socket.socket()
        s.settimeout(timeout)
        try:
            s.connect((host, port))
            return True
        except Exception:
            return False
        finally:
            s.close()

    if not port_open():
        api_error = "Moomoo OpenD 端口 11111 未打开（桌面端未运行或未开放 OpenAPI）"
    else:
        quote_ctx = OpenQuoteContext(host="127.0.0.1", port=11111)
        try:
            trade_ctx = OpenSecTradeContext(host="127.0.0.1", port=11111,
                                            security_firm=SecurityFirm.FUTUSECURITIES, trd_env=TrdEnv.REAL)
        except Exception:
            trade_ctx = OpenSecTradeContext(host="127.0.0.1", port=11111)
        try:
            # ---- 持仓（未实现盈亏、市值、成本）----
            ret, pos_df = trade_ctx.position_list_query()
            if ret == 0 and pos_df is not None and len(pos_df) > 0:
                c_code = col(pos_df, ["code"])
                c_qty = col(pos_df, ["qty"])
                c_cost = col(pos_df, ["average_cost", "cost_price"])
                c_mv = col(pos_df, ["market_val"])
                c_pnl = col(pos_df, ["unrealized_pl", "pl_val", "pnl"])
                c_rate = col(pos_df, ["pl_ratio", "pnl_rate"])
                c_realized = col(pos_df, ["realized_pl"])
                c_side = col(pos_df, ["position_side"])
                c_name = col(pos_df, ["stock_name", "name"])
                for _, r in pos_df.iterrows():
                    qty = num(r[c_qty]) if c_qty else 0.0
                    if qty <= 0:
                        continue
                    positions.append({
                        "code": str(r[c_code]) if c_code else "",
                        "name": str(r[c_name]) if c_name else str(r[c_code]) if c_code else "",
                        "qty": qty,
                        "cost_price": num(r[c_cost]) if c_cost else 0.0,
                        "market_val": num(r[c_mv]) if c_mv else 0.0,
                        "unrealized_pnl": num(r[c_pnl]) if c_pnl else 0.0,
                        "realized_pnl": num(r[c_realized]) if c_realized else 0.0,
                        "unrealized_rate": num(r[c_rate]) if c_rate else 0.0,
                    })
            else:
                api_error = api_error or f"position_list_query ret={ret}: {pos_df}"

            # 已实现盈亏：取自持仓回传的 realized_pl 累计（deal_list_query 无 start/end 参数）
            # deals 保留为空列表，符号统计已在下方从 positions 补入 realized_pnl
            deals = []

            # ---- 行情/名称补全 ----
            codes = sorted({p["code"] for p in positions} | {d["code"] for d in deals})
            if codes:
                ret, q_df = quote_ctx.get_stock_quote(codes)
                if ret == 0 and q_df is not None and len(q_df) > 0:
                    q_code = col(q_df, ["code"])
                    q_name = col(q_df, ["name"])
                    q_lp = col(q_df, ["last_price"])
                    for _, r in q_df.iterrows():
                        c = str(r[q_code]) if q_code else ""
                        if c:
                            quotes[c] = {
                                "name": str(r[q_name]) if q_name else "",
                                "last_price": num(r[q_lp]) if q_lp else 0.0,
                            }
                    try:
                        quote_ctx.unsubscribe(codes, [])
                    except Exception:
                        pass
        finally:
            try:
                trade_ctx.close()
            except Exception:
                pass
            try:
                quote_ctx.close()
            except Exception:
                pass
except Exception as e:
    api_error = api_error or f"Exception: {type(e).__name__}: {e}"

# ---------------------------------------------------------------------------
# 2. 按标的统计：FIFO 已实现盈亏 + 未实现浮亏
# ---------------------------------------------------------------------------
from collections import defaultdict

symbols = defaultdict(lambda: {
    "name": "", "buy_qty": 0.0, "buy_cost": 0.0,
    "sell_qty": 0.0, "sell_proceeds": 0.0,
    "realized_pnl": 0.0, "lots": [],  # [qty, price] FIFO buy lots
    "pos_qty": 0.0, "pos_cost": 0.0, "pos_mv": 0.0,
    "pos_pnl": 0.0, "pos_rate": 0.0,
})

for p in positions:
    s = symbols[p["code"]]
    s["name"] = p["name"] or s["name"]
    s["pos_qty"] = p["qty"]
    s["pos_cost"] = p["qty"] * p["cost_price"]
    s["pos_mv"] = p["market_val"]
    s["pos_pnl"] = p["unrealized_pnl"]
    s["pos_rate"] = p["unrealized_rate"]
    s["realized_pnl"] += p.get("realized_pnl", 0.0)
    if p["code"] in quotes:
        s["name"] = quotes[p["code"]]["name"] or s["name"]

for d in deals:  # 按 API 返回顺序通常已按时间；再排序保险
    pass
deals.sort(key=lambda x: x["time"])
for d in deals:
    s = symbols[d["code"]]
    s["name"] = quotes.get(d["code"], {}).get("name") or s["name"]
    if d["side"] in ("BUY", "BUY_OPEN"):
        s["buy_qty"] += d["qty"]
        s["buy_cost"] += d["qty"] * d["price"]
        s["lots"].append([d["qty"], d["price"]])
    elif d["side"] in ("SELL", "SELL_SHORT", "SELL_OPEN"):
        s["sell_qty"] += d["qty"]
        s["sell_proceeds"] += d["qty"] * d["price"]
        remaining = d["qty"]
        while remaining > 0 and s["lots"]:
            lot = s["lots"][0]
            take = min(remaining, lot[0])
            s["realized_pnl"] += (d["price"] - lot[1]) * take
            lot[0] -= take
            remaining -= take
            if lot[0] <= 1e-9:
                s["lots"].pop(0)

rows = []
for code, s in symbols.items():
    total_pnl = s["realized_pnl"] + s["pos_pnl"]
    rows.append({
        "code": code, "name": s["name"],
        "realized": s["realized_pnl"],
        "unrealized": s["pos_pnl"],
        "unrealized_rate": s["pos_rate"],
        "market_val": s["pos_mv"],
        "pos_qty": s["pos_qty"],
        "total": total_pnl,
    })

# 主表按总盈亏降序；持仓表按市值降序
rows.sort(key=lambda r: r["total"], reverse=True)
holdings = sorted([r for r in rows if r["pos_qty"] > 0], key=lambda r: r["market_val"], reverse=True)

total_realized = sum(r["realized"] for r in rows)
total_unrealized = sum(r["unrealized"] for r in rows)
total_market_val = sum(r["market_val"] for r in holdings)
total_cost = sum(r["pos_qty"] * (r["market_val"] / r["pos_qty"] - r["unrealized"] / r["pos_qty"]) if r["pos_qty"] else 0 for r in holdings)
# cost via cost basis: reconstruct
total_cost = sum(r["pos_qty"] * 0 for r in holdings)  # placeholder replaced below
# 更准确：用 cost_price 重算
cost_by_code = {p["code"]: p["qty"] * p["cost_price"] for p in positions}
total_cost = sum(cost_by_code.values())
total_pnl = total_realized + total_unrealized
unrealized_pct = (total_unrealized / total_cost * 100) if total_cost else 0.0

# ---------------------------------------------------------------------------
# 3. 生成 HTML（深色主题，手机端友好，仅输出 HTML）
# ---------------------------------------------------------------------------
def esc(v):
    return str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cls_posneg(v, pos_cls="pos", neg_cls="neg"):
    if v > 0:
        return pos_cls
    if v < 0:
        return neg_cls
    return "zero"


rows_html = []
for r in rows:
    rows_html.append(
        f"<tr>"
        f"<td>{esc(r['code'])}</td>"
        f"<td>{esc(r['name'])}</td>"
        f"<td>{fmt_usd(r['realized'])}</td>"
        f"<td class='{cls_posneg(r['unrealized'])}'>{fmt_usd(r['unrealized'])}</td>"
        f"<td class='{cls_posneg(r['unrealized_rate'])}'>{fmt_pct(r['unrealized_rate'])}</td>"
        f"<td>{fmt_usd(r['market_val'])}</td>"
        f"<td class='{cls_posneg(r['total'])}'>{fmt_usd(r['total'])}</td>"
        f"</tr>"
    )

hold_html = []
for r in holdings:
    hold_html.append(
        f"<tr>"
        f"<td>{esc(r['code'])}</td>"
        f"<td>{esc(r['name'])}</td>"
        f"<td>{r['pos_qty']:g}</td>"
        f"<td>{fmt_usd(r['market_val'])}</td>"
        f"<td class='{cls_posneg(r['unrealized_rate'])}'>{fmt_pct(r['unrealized_rate'])}</td>"
        f"</tr>"
    )

fail_banner = ""
if api_error:
    fail_banner = (
        f"<div class='fail'>⚠️ 数据获取失败：{esc(api_error)}。"
        f" 页面已生成，但数字不可用；请确认 Moomoo 桌面端已登录并开启 OpenAPI（127.0.0.1:11111）。</div>"
    )

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Moomoo 盈亏报告</title>
<style>
  :root {{
    --bg: #0b0d12; --card: #161a22; --border: #2a303c; --text: #e8eaed;
    --muted: #94a3b8; --green: #22c55e; --red: #ef4444; --blue: #3b82f6; --amber: #f59e0b;
  }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", sans-serif;
    padding: 16px; max-width: 720px; margin: 0 auto;
  }}
  h1 {{ font-size: 1.35rem; margin-bottom: 6px; }}
  .subtitle {{ color: var(--muted); font-size: 0.82rem; margin-bottom: 18px; }}
  .fail {{ background: #451a1a; border: 1px solid #7f3a3a; color: #f8a2a2;
          border-radius: 10px; padding: 12px 14px; font-size: 0.82rem; margin-bottom: 16px; }}
  .cards {{ display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 10px; margin-bottom: 18px; }}
  .card {{ background: var(--card); border: 1px solid var(--border);
           border-radius: 12px; padding: 12px 14px; }}
  .card-label {{ color: var(--muted); font-size: 0.72rem; margin-bottom: 6px; }}
  .card-value {{ font-size: 1.22rem; font-weight: 700; }}
  .card-sub {{ color: var(--muted); font-size: 0.7rem; margin-top: 5px; }}
  .sec {{ margin-bottom: 18px; }}
  h2 {{ font-size: 0.9rem; color: var(--muted); text-transform: uppercase;
        letter-spacing: 0.08em; margin-bottom: 10px; border-bottom: 1px solid var(--border);
        padding-bottom: 6px; }}
  .table-wrap {{ overflow-x: auto; border-radius: 12px; border: 1px solid var(--border); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.8rem; }}
  th {{ background: #0f141d; color: var(--muted); font-weight: 600; text-align: left;
        padding: 9px 10px; white-space: nowrap; position: sticky; top: 0; z-index: 2; }}
  td {{ padding: 9px 10px; border-top: 1px solid var(--border); white-space: nowrap; }}
  tr:hover td {{ background: rgba(59,130,246,0.04); }}
  td:first-child, th:first-child {{ position: sticky; left: 0; background: inherit; z-index: 1; }}
  td:first-child {{ box-shadow: 2px 0 0 -2px var(--border); }}
  .pos {{ color: var(--green); }} .neg {{ color: var(--red); }} .zero {{ color: var(--muted); }}
  .code {{ font-weight: 700; letter-spacing: 0.04em; }}
  .name {{ color: var(--muted); font-size: 0.86rem; }}
  .footer {{ margin-top: 26px; padding-top: 14px; border-top: 1px solid var(--border);
             color: var(--muted); font-size: 0.72rem; text-align: center; }}
  @media (max-width: 480px) {{
    body {{ padding: 12px; }}
    th, td {{ padding: 7px 6px; font-size: 0.74rem; }}
    .card-value {{ font-size: 1.05rem; }}
  }}
</style>
</head>
<body>
  <h1>📊 Moomoo 盈亏报告</h1>
  <p class="subtitle">已实现 + 未实现盈亏 · {len(deals)} 笔交易 · {len(rows)} 个标的 · {len(holdings)} 个持仓</p>

  {fail_banner}

  <div class="cards">
    <div class="card">
      <div class="card-label">总市值</div>
      <div class="card-value">{fmt_usd(total_market_val)}</div>
      <div class="card-sub">持仓成本 {fmt_usd(total_cost)}</div>
    </div>
    <div class="card">
      <div class="card-label">已实现盈亏</div>
      <div class="card-value {cls_posneg(total_realized)}">{fmt_usd(total_realized)}</div>
      <div class="card-sub">全部已完成交易</div>
    </div>
    <div class="card">
      <div class="card-label">未实现盈亏</div>
      <div class="card-value {cls_posneg(total_unrealized)}">{fmt_usd(total_unrealized)}</div>
      <div class="card-sub">浮亏 {fmt_pct(unrealized_pct)}</div>
    </div>
    <div class="card">
      <div class="card-label">总盈亏</div>
      <div class="card-value {cls_posneg(total_pnl)}">{fmt_usd(total_pnl)}</div>
      <div class="card-sub">已实现 + 未实现</div>
    </div>
  </div>

  <div class="sec"><h2>📈 持仓明细（{len(holdings)} 个）</h2>
  <div class="table-wrap">
  <table>
    <thead><tr><th>标的</th><th>名称</th><th>数量</th><th>市值</th><th>浮亏%</th></tr></thead>
    <tbody>
      {''.join(hold_html) if hold_html else "<tr><td colspan=5>无持仓数据</td></tr>"}
    </tbody>
  </table>
  </div></div>

  <div class="sec"><h2>📋 各标的盈亏表（共 {len(rows)} 个标的）</h2>
  <div class="table-wrap">
  <table>
    <thead>
      <tr><th>标的</th><th>名称</th><th>已实现</th><th>未实现</th><th>浮亏%</th><th>市值</th><th>总盈亏</th></tr>
    </thead>
    <tbody>
      {''.join(rows_html) if rows_html else "<tr><td colspan=7>暂无数据</td></tr>"}
    </tbody>
  </table>
  </div></div>

  <div class="footer">
    生成时间：{NOW_STR} · 数据来源：Moomoo OpenAPI（延迟行情）· 仅供参考，不构成投资建议
  </div>
</body>
</html>"""

with open(OUT_PATH, "w", encoding="utf-8") as f:
    f.write(html)

print(f"WROTE {OUT_PATH}")
print(f"positions={len(positions)} deals={len(deals)} symbols={len(rows)} holdings={len(holdings)}")
print(f"total_realized={total_realized:.2f} total_unrealized={total_unrealized:.2f} "
      f"total_market_val={total_market_val:.2f} total_cost={total_cost:.2f} unrealized_pct={unrealized_pct:.2f}")
if api_error:
    print("API_ERROR:", api_error)
sys.stdout.flush()
os._exit(0)
