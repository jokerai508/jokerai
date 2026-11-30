# Affiliate Plan — Joker AI Learn (content-site)

> Status: skeleton built 2026-11-10. No programs joined yet, no real links pasted yet.
> All in-page links currently point to `#affiliate-...` placeholders, each marked with an HTML comment `<!-- PASTE REAL ... LINK HERE -->`.
> This doc tells you exactly which program to join and which link to paste where.

---

## 1. Programs to join (priority order)

| # | Program | Type | Why it fits | Realistic commission | Notes |
|---|---------|------|-------------|----------------------|-------|
| 1 | **Amazon Associates** | Books & hardware | Every article has a "go deeper" book slot; books convert from readers who finished a guide | ~4% on Books category (≈ $1.60 on a $40 book) — verify current rate card at signup | **Hard rule:** 3 qualifying sales within 180 days of account opening or the account is terminated. Links must be generated via SiteStripe/tagged URLs only. |
| 2 | **Alpaca** (broker referral) | Finance tool | Article a2 (the wheel) is its natural audience: retail options traders who need a commission-free account + paper trading. Referral bounties for qualified/funded accounts are far higher per conversion than book commissions | Varies by program terms (per-referral bounty; check current) | Best $-per-conversion of the list. Requires the reader to open + fund an account. |
| 3 | **TradingView** (partner/affiliate) | Finance tool | Article a4 (data APIs) readers want charts + alerts; paid plans are an easy upsell from a "free tier" article | Per-paid-plan commission via their partner program (check current) | Join via their partner program page; links must carry your affiliate tag. |
| 4 | **Twelve Data** (referral/paid tier) | Data API | Article a4's "outgrow the free tier" slot; free→paid upgrade path is exactly the article's narrative | Check if a referral program exists at signup; if not, use a plain link (no commission) — the slot still works editorially | Lowest priority: verify program existence before investing in it. |
| 5 (stretch) | **Interactive Brokers** or **QuantConnect** referral | Finance tool | Later-stage slot for a "broker comparison" or "algorithmic trading" article | Per-referral bounty (IBKR terms vary) | Only after articles 5–8 exist. Don't dilute the first four pages with a 5th CTA. |

**Join in this order:** Amazon → Alpaca → TradingView → Twelve Data. Amazon first because it unlocks all 4 book slots at once and is the fastest to approve.

---

## 2. Link slot map (exactly where each real link goes)

Search each file for the placeholder `href` / the `PASTE REAL` comment — one link per slot.

### a1-what-is-implied-volatility.html
| Slot ID | Section | Program | Suggested link target |
|---------|---------|---------|----------------------|
| `#affiliate-amazon-natenberg-iv` | "📚 Go deeper (optional)" aff-box | Amazon | *Option Volatility and Pricing* (Natenberg) — your Amazon product URL with tracking tag |

### a2-wheel-strategy-explained.html
| Slot ID | Section | Program | Suggested link target |
|---------|---------|---------|----------------------|
| `#affiliate-broker-alpaca-paper` | "🧪 Practice before you risk real money (optional)" aff-box | Alpaca | Your Alpaca referral URL (paper-trading signup) |
| `#affiliate-amazon-tamarre-selling` | "📚 The reference for selling strategies (optional)" aff-box | Amazon | *The Complete Guide to Option Selling Strategies* (T. Tamarre) |

### a3-reading-us-portfolio-diversification.html
| Slot ID | Section | Program | Suggested link target |
|---------|---------|---------|----------------------|
| `#affiliate-amazon-malkiel-randomwalk` | "📚 The classic on why most active picking underperforms (optional)" aff-box | Amazon | *A Random Walk Down Wall Street* (Malkiel) |

### a4-free-market-data-apis-for-retail.html
| Slot ID | Section | Program | Suggested link target |
|---------|---------|---------|----------------------|
| `#affiliate-twelvedata-paid` | "📈 When you outgrow the free tier (optional)" aff-box | Twelve Data | Their pricing page with referral tag (or plain link if no program) |
| `#affiliate-tradingview-pro` | "📊 Visual companion to your data (optional)" aff-box | TradingView | Plans page with your affiliate tag |
| `#affiliate-amazon-hilpisch-pythonfinance` | "📚 If you'll be building in Python (optional)" aff-box | Amazon | *Python for Finance* (Yves Hilpisch) |

**Total: 7 slots across 4 articles (1 + 2 + 1 + 3).** index.html intentionally carries no affiliate links — keep the landing page clean.

---

## 3. Expected revenue timeline (honest version)

Assumptions: 4 articles published, no ad spend, distribution = GitHub audience + social shares + organic SEO, you add ~2 articles/month.

| Period | Realistic traffic | Realistic affiliate revenue | What to focus on instead |
|--------|-------------------|------------------------------|---------------------------|
| **Month 1–3** | ~50–500 pageviews/mo (friends, your existing readers, early indexation) | **≈ $0** (maybe $5–10 if a reader buys a book) | Get indexed (submit sitemap in GSC), publish articles 5–8, start a free newsletter, fix on-page SEO |
| **Month 4–6** | 1–5k pageviews/mo if long-tail SEO kicks in | **$0–30/mo** (a few book sales, maybe 1 broker referral) | Double down on 2–3 queries that are actually getting impressions; cross-promote from your existing jokerai report audience |
| **Month 7–12** | 5–20k pageviews/mo with 15–24 articles | **$20–150/mo** | Broker/TradingView referrals start landing (high per-conversion); consider email sequence |
| **Year 2+** | 20–50k+ pageviews/mo if consistent | **$150–500/mo** ceiling, not a promise | This is a side-income engine, not a salary. Anyone promising more from a text-only site with no ads is selling you something. |

### The math behind the honesty
- **Amazon books:** ~4% × ~$40 book ≈ **$1.60 per sale**. To make $50/mo in books alone ≈ 31 sales/mo. At a 1–2% reader→click→purchase chain you'd need roughly **50k–100k pageviews/mo** to reliably hit that. A new 4-article site will not have that traffic for 6–12+ months.
- **Broker referrals (Alpaca/IBKR):** one funded referral ≈ several book commissions. This is why the a2 broker slot matters more than it looks: low volume, high per-conversion, and the a2 audience (wheel traders) is the highest-intent readers you'll have.
- **TradingView:** a few paid-plan conversions/mo at 10k+ pageviews/mo ≈ $20–80/mo.

**Break-even:**
- **Cash break-even ≈ day 1** — GitHub Pages is free, no ad spend, no paid tools for the site itself. Your only cash outlay is $0 (domain already exists).
- **Time break-even:** if your time is worth ~$20–40/h and you spend ~1 h/week writing/updating, you need **$20–40/mo in commissions** to justify the hours — realistically **month 6–12** with active distribution (newsletter + Reddit/X shares + SEO). Before that, the correct framing is: you're buying an audience and an SEO asset, not earning.

### Distribution levers (in order of effort-to-impact)
1. **SEO long-tail** (already built into the articles): "what is iv rank", "wheel strategy explained", "cash secured put example", "free stock data api", "stooq csv" — low competition, exactly what these pages answer.
2. **Existing audience:** your jokerai report readers already follow this brand; one "new guides" link in the reports footer is the cheapest traffic you'll ever get.
3. **Free newsletter** (Buttondown/MailerLite free tier): capture emails from day 1; affiliate revenue compounds from a list, not from Google.
4. **Community value-posts** (r/options, r/quant, X): answer the same questions natively, link the guide only when genuinely useful. No spam, or you burn the account.

---

## 4. Compliance checklist (do not skip)

- [x] Every page has the footer line **"Educational content, not financial advice."** (done in all 5 HTML files)
- [x] Affiliate links carry `rel="sponsored nofollow noopener"` (done on all 7 slots)
- [x] Affiliate disclosure line in every footer ("Some links on this site may be affiliate links…") (done)
- [ ] After joining Amazon: replace all `#affiliate-amazon-*` hrefs with SiteStripe-tagged URLs (never hand-type the tag)
- [ ] Keep the 180-day / 3-sale Amazon clock in mind: if a reader network exists, push a1 + a3 (the two book slots with the broadest audience) to them early
- [ ] No return guarantees, no fabricated stats — every number in the articles is either labeled "hypothetical" (worked examples) or stated qualitatively. Keep it that way in new articles.
