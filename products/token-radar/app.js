/* Token Radar — radar-3. Renders window.RADAR (written by main.ts from the sealed snapshot) into a
   dark trading-terminal board: all 758 protocols in lanes, fitted launch value, peer-record airdrop
   odds, costed net-per-hour verdicts, an integrity strip with both blind holdouts, and a detail
   drawer with the full value breakdown and a checkable farm plan. Pure DOM, zero network: no
   external assets, no runtime requests, no framework. Every number comes from data.js. */
'use strict';

const DATA = window.RADAR;
const ROWS = DATA.rows;
const MAX_IMPLIED = Math.max(...ROWS.map((r) => r.implied_value_usd));
const $ = (sel, root = document) => root.querySelector(sel);

/* ---------------------------------------------------------------- helpers */

function el(tag, props, ...kids) {
  const node = document.createElement(tag);
  if (props) {
    for (const [k, v] of Object.entries(props)) {
      if (v === null || v === undefined || v === false) continue;
      if (k === 'class') node.className = v;
      else if (k === 'text') node.textContent = v;
      else if (k === 'title') node.title = v;
      else if (k === 'dataset') Object.assign(node.dataset, v);
      else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? '' : String(v));
    }
  }
  for (const kid of kids.flat(9)) {
    if (kid === null || kid === undefined || kid === false) continue;
    node.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  }
  return node;
}

const fmtUsd = (n) => {
  const a = Math.abs(n);
  if (a >= 1e9) return `$${(n / 1e9).toFixed(2)}B`;
  if (a >= 1e6) return `$${(n / 1e6).toFixed(1)}M`;
  if (a >= 1e3) return `$${(n / 1e3).toFixed(1)}K`;
  return `$${Math.round(n)}`;
};
const fmtFull = (n) => `$${Math.round(n).toLocaleString('en-US')}`;
const fmtPct = (x, d = 1) => `${(x * 100).toFixed(d)}%`;
const fmtChange = (x) => `${x > 0 ? '+' : ''}${x.toFixed(2)}%`;
const fmtMult = (x) => `${x.toFixed(x >= 10 ? 1 : 3)}×`;
const laneClass = (lane) => (lane === 'pre-token farm' ? 'farm' : lane === 'pre-token below floor' ? 'below' : 'listed');
const laneShort = (lane) => (lane === 'pre-token farm' ? 'farm' : lane === 'pre-token below floor' ? 'below floor' : 'listed');
const verdictClass = (v) => (v === 'farm-ready' ? 'ready' : v === 'positive EV' ? 'ev' : 'wait');
const catEntry = (r) => DATA.fit.category[r.category ?? 'Other'];

/* ---------------------------------------------------------------- state */

const state = {
  lane: 'all',
  category: 'all',
  minTvl: 0,
  q: '',
  sort: 'implied',
  dir: -1,
  open: null,
  checked: Object.create(null),
};

const SORTS = {
  implied: (r) => r.implied_value_usd,
  tvl: (r) => r.tvl_usd,
  growth: (r) => (r.change_7d === null ? -1e9 : r.change_7d),
  odds: (r) => (r.odds === null ? -1 : r.odds.value),
  net: (r) => (r.farm === null ? -1e9 : r.farm.net_per_hour),
  name: (r) => r.name.toLowerCase(),
};

function filtered() {
  const q = state.q.trim().toLowerCase();
  let rows = ROWS.filter((r) => {
    if (state.lane === 'watchlist') { if (!r.is_watchlist) return false; }
    else if (state.lane !== 'all' && r.lane !== state.lane) return false;
    if (state.category !== 'all' && (r.category ?? 'Other') !== state.category) return false;
    if (r.tvl_usd < state.minTvl) return false;
    if (q && !(`${r.name} ${r.slug} ${r.category ?? ''} ${r.chains.join(' ')} ${r.symbol ?? ''}`.toLowerCase().includes(q))) return false;
    return true;
  });
  const key = SORTS[state.sort] ?? SORTS.implied;
  rows = [...rows].sort((a, b) => {
    const ka = key(a); const kb = key(b);
    const c = ka < kb ? -1 : ka > kb ? 1 : 0;
    return c !== 0 ? c * state.dir : a.rank - b.rank;
  });
  return rows;
}

/* ---------------------------------------------------------------- chrome */

function header() {
  return el('header', { class: 'top' },
    el('div', { class: 'brand' },
      el('span', { class: 'mark', 'aria-hidden': 'true' }),
      el('span', { class: 'brand-name' }, 'TOKEN ', el('b', {}, 'RADAR'), el('span', { class: 'cursor', 'aria-hidden': 'true' })),
    ),
    el('div', { class: 'top-meta' },
      el('span', { class: 'tag' }, DATA.model_version),
      el('span', {}, `as_of ${DATA.as_of}`),
      el('span', {}, `floor ${fmtUsd(DATA.floor_usd)}`),
      el('span', { title: DATA.source }, DATA.source.length > 64 ? `${DATA.source.slice(0, 61)}…` : DATA.source),
    ),
  );
}

function lede() {
  const c = DATA.counts;
  const fact = (b, span) => el('div', { class: 'fact' }, el('b', {}, b), el('span', {}, span));
  return el('section', { class: 'lede' },
    el('div', {},
      el('p', { class: 'kicker' }, 'sealed snapshot · fitted model · blind holdouts · costed verdicts'),
      el('h1', {}, 'Every protocol in the snapshot, ranked by fitted launch value — with launch odds from the peers’ record and a net-per-hour verdict you can check.'),
      el('p', {}, `All ${c.protocols} protocols in three lanes plus a watchlist overlay. The value model was fitted on ${c.labeled} labeled launches and tested blind twice; every candidate term — and a noise control — was rejected, so the kept model is the single global multiple, shown in full below. Pre-token protocols carry peer-record odds and a costed farm plan; listed protocols show what the market already priced.`),
    ),
    el('div', { class: 'facts' },
      fact(String(c.protocols), 'protocols ranked'),
      fact(`${c.watchlist_covered}/${c.watchlist}`, 'watchlist covered'),
      fact(String(c.pre_token), `pre-token · ${c.lanes['pre-token farm']} farmable`),
      fact(String(c.labeled), 'labeled launches'),
      fact(String(c.farm_ready), 'farm-ready verdicts'),
      fact('0', 'terms kept — all rejected'),
    ),
  );
}

/* ---------------------------------------------------------------- integrity strip */

function holdoutTable() {
  const [a, b] = DATA.validation.tests;
  const dec = DATA.validation.decisions;
  const variants = [
    ['baseline', 'baseline · global multiple', 'ref'],
    ['category', '+ category', dec.category],
    ['momentum', '+ momentum', dec.momentum],
    ['age', '+ listing age', dec.age],
    ['noise', 'noise control · fixed random offset', dec.noise_control],
  ];
  const head = el('tr', {},
    el('th', {}, 'variant'),
    el('th', { class: 'num' }, `A log-RMSE (n=${a.test_n})`),
    el('th', { class: 'num' }, `A log-MAE`),
    el('th', { class: 'num' }, `B log-RMSE (n=${b.test_n})`),
    el('th', { class: 'num' }, `B log-MAE`),
    el('th', {}, 'decision'),
  );
  const body = variants.map(([key, label, decision]) => {
    const ra = a.results[key]; const rb = b.results[key];
    const worseA = ra.log_rmse > a.results.baseline.log_rmse;
    const worseB = rb.log_rmse > b.results.baseline.log_rmse;
    return el('tr', { class: key === 'baseline' ? 'base' : '' },
      el('td', {}, label),
      el('td', { class: `num${worseA ? ' worse' : ''}` }, ra.log_rmse.toFixed(4)),
      el('td', { class: 'num' }, ra.log_mae.toFixed(4)),
      el('td', { class: `num${worseB ? ' worse' : ''}` }, rb.log_rmse.toFixed(4)),
      el('td', { class: 'num' }, rb.log_mae.toFixed(4)),
      el('td', {}, el('span', { class: `dec ${decision === 'ref' ? 'ref' : decision}` }, decision === 'ref' ? 'reference' : decision)),
    );
  });
  return el('table', { class: 'holdtable' }, el('thead', {}, head), el('tbody', {}, body));
}

function integrity() {
  const v = DATA.validation;
  const f = DATA.fit;
  const dec = v.decisions;
  const coef = (label, value, decision, hint) =>
    el('div', { class: 'fitcell' },
      el('b', {}, value),
      el('span', {}, label),
      hint ? el('span', { class: 'hint', style: 'display:block;color:var(--faint);font-size:10.5px' }, hint) : null,
      el('span', { class: `dec ${decision}` }, decision),
    );
  return el('section', { class: 'panel integrity', 'aria-label': 'Integrity strip' },
    el('div', {},
      el('h2', {}, 'Integrity strip'),
      el('p', { class: 'lead' }, 'One sealed snapshot, hashed at runtime from the input file’s bytes. Every coefficient below was fitted on the labeled launches and tested blind twice; a term is kept only if it lowers held-out log-RMSE versus the baseline in BOTH halves. The noise control — a fixed random-per-category offset, never fitted — is tested the same way and rejected.'),
    ),
    el('div', { class: 'imeta' },
      el('span', {}, 'as_of ', el('b', {}, DATA.as_of)),
      el('span', {}, 'source ', el('b', { title: DATA.source }, DATA.source)),
      el('span', {}, 'TVL floor ', el('b', {}, fmtFull(DATA.floor_usd))),
      el('span', {}, 'labeled ', el('b', {}, `${v.labeled_n}`)),
      el('span', {}, 'split ', el('b', {}, v.split_rule)),
      el('span', {}, 'halves ', el('b', {}, `${v.half1_n} / ${v.half2_n}`)),
    ),
    el('div', { class: 'hash' }, el('span', {}, 'snapshot sha256 · '), DATA.snapshot_sha256),
    el('p', { class: 'note' }, el('b', {}, 'fields used: '), DATA.fields_used.join(' · ')),
    el('div', { class: 'fitgrid' },
      coef('global multiple', fmtMult(f.global_multiple), 'kept', `geometric mean of ${f.pool_n} labeled launches`),
      coef('momentum β', f.momentum_beta.toFixed(4), dec.momentum, 'OLS on category residuals'),
      coef('listing-age γ', f.age_gamma.toFixed(4), dec.age, 'OLS on momentum residuals'),
      coef('kept terms', String(dec.kept_terms.length), dec.kept_terms.length ? 'kept' : 'rejected', dec.kept_terms.length ? dec.kept_terms.join(', ') : 'none survived both holdouts'),
    ),
    holdoutTable(),
    el('p', { class: 'note' }, `Test A fits half 1 (${v.half1_n}) and scores half 2 (${v.half2_n}); Test B fits half 2 and scores half 1. Log space is primary so a few 100× launches cannot dominate; linear RMSE/MAE, median ratio and within-2× share are in MODEL.md. `, el('b', {}, `Noise control: ${dec.noise_control} in both halves`), ` — the procedure rejects randomness, as it must. The kept value model is the single global multiple ${fmtMult(f.global_multiple)}.`),
  );
}

/* ---------------------------------------------------------------- controls */

let countNode;
let tbodyNode;

function controls() {
  const c = DATA.counts;
  const cats = [...new Set(ROWS.map((r) => r.category ?? 'Other'))].sort((a, b) => a.localeCompare(b));
  const laneOpts = [
    ['all', `All lanes (${c.protocols})`],
    ['pre-token farm', `Pre-token farm (${c.lanes['pre-token farm']})`],
    ['pre-token below floor', `Pre-token below floor (${c.lanes['pre-token below floor']})`],
    ['listed (validated)', `Listed · validated (${c.lanes['listed (validated)']})`],
    ['watchlist', `★ Watchlist (${c.watchlist})`],
  ];
  const field = (label, input) => el('div', { class: 'field' }, el('label', { for: input.id }, label), input);
  const laneSel = el('select', { id: 'f-lane', onchange: (e) => { state.lane = e.target.value; renderBody(); } },
    laneOpts.map(([v, t]) => el('option', { value: v, selected: v === state.lane }, t)));
  const catSel = el('select', { id: 'f-cat', onchange: (e) => { state.category = e.target.value; renderBody(); } },
    el('option', { value: 'all' }, `All categories (${cats.length})`),
    cats.map((cat) => el('option', { value: cat }, cat)));
  const tvlIn = el('input', { id: 'f-tvl', type: 'number', min: '0', step: '1000000', placeholder: '0', value: state.minTvl || '', oninput: (e) => { state.minTvl = Number(e.target.value) || 0; renderBody(); } });
  const qIn = el('input', { id: 'f-q', type: 'search', placeholder: 'name, slug, chain, symbol…', value: state.q, oninput: (e) => { state.q = e.target.value; renderBody(); } });
  countNode = el('span', { class: 'count', role: 'status' });
  return el('section', { class: 'controls', 'aria-label': 'Board filters' },
    field('lane', laneSel), field('category', catSel), field('min TVL ($)', tvlIn), field('search', qIn), countNode);
}

/* ---------------------------------------------------------------- board */

function sortHeader(label, key) {
  const active = state.sort === key;
  const arrow = active ? (state.dir === -1 ? '↓' : '↑') : '';
  return el('th', { 'aria-sort': active ? (state.dir === -1 ? 'descending' : 'ascending') : 'none' },
    el('button', {
      type: 'button',
      onclick: () => {
        if (state.sort === key) state.dir *= -1;
        else { state.sort = key; state.dir = key === 'name' ? 1 : -1; }
        renderBoard();
      },
    }, label, active ? el('span', { class: 'arrow', 'aria-hidden': 'true' }, arrow) : null),
  );
}

function rowNode(r) {
  const chainsShown = r.chains.slice(0, 2).join(', ') + (r.chains.length > 2 ? ` +${r.chains.length - 2}` : '');
  const tr = el('tr', {
    tabindex: '0',
    dataset: { slug: r.slug, selected: state.open === r.slug ? 'true' : 'false' },
    onclick: () => openDetail(r),
    onkeydown: (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openDetail(r); } },
  },
    el('td', { class: 'num rank' }, String(r.rank)),
    el('td', {}, el('div', { class: 'name' },
      el('b', {}, r.is_watchlist ? el('span', { class: 'wl', title: 'watchlist' }, '★') : null, r.name),
      el('span', { class: 'sub' }, r.slug))),
    el('td', {}, el('span', { class: `lane ${laneClass(r.lane)}` }, laneShort(r.lane))),
    el('td', { class: 'sub' }, r.category ?? 'Other'),
    el('td', { class: 'sub', title: r.chains.join(', ') }, chainsShown || '—'),
    el('td', { class: 'num' }, fmtUsd(r.tvl_usd)),
    el('td', { class: `num ${r.change_7d === null ? '' : r.change_7d >= 0 ? 'pos' : 'neg'}` }, r.change_7d === null ? '—' : fmtChange(r.change_7d)),
    el('td', {}, el('div', { class: 'implied' },
      el('span', { class: 'bar', 'aria-hidden': 'true' }, el('i', { style: `width:${Math.max(1.5, (r.implied_value_usd / MAX_IMPLIED) * 100)}%` })),
      el('span', { class: 'num' }, fmtUsd(r.implied_value_usd)))),
    el('td', {}, r.odds === null ? el('span', { class: 'sub' }, '—') : el('div', { class: 'odds' },
      el('span', { class: 'bar', 'aria-hidden': 'true' }, el('i', { style: `width:${Math.max(2, r.odds.value * 100)}%` })),
      el('span', { class: 'num' }, fmtPct(r.odds.value, 0)))),
    el('td', { class: `num ${r.farm === null ? '' : r.farm.net_per_hour >= 0 ? 'netpos' : 'netneg'}` }, r.farm === null ? '—' : `${r.farm.net_per_hour >= 0 ? '' : '−'}$${Math.abs(r.farm.net_per_hour).toFixed(2)}`),
    el('td', {}, r.farm !== null
      ? el('span', { class: `verdict ${verdictClass(r.farm.verdict)}` }, r.farm.verdict)
      : el('span', { class: 'verdict priced' }, 'priced')),
  );
  return tr;
}

function renderBoard() {
  const rows = filtered();
  const table = el('table', {},
    el('caption', {}, `${DATA.counts.protocols} protocols · one row each · ranked by fitted implied launch value · click a row for the value breakdown, odds derivation and costed plan`),
    el('thead', {}, el('tr', {},
      el('th', {}, '#'),
      sortHeader('protocol', 'name'),
      el('th', {}, 'lane'),
      el('th', {}, 'category'),
      el('th', {}, 'chains'),
      sortHeader('TVL', 'tvl'),
      sortHeader('7d', 'growth'),
      sortHeader('implied value', 'implied'),
      sortHeader('odds', 'odds'),
      sortHeader('net/hr', 'net'),
      el('th', {}, 'verdict'),
    )),
    tbodyNode = el('tbody', {}, rows.map(rowNode)),
  );
  const wrap = el('div', { class: 'table-wrap' }, rows.length ? table : el('div', { class: 'empty' },
    el('p', {}, 'No protocol matches these filters.'),
    el('button', { class: 'button primary', type: 'button', onclick: () => { state.lane = 'all'; state.category = 'all'; state.minTvl = 0; state.q = ''; renderBody(); } }, 'Reset filters')));
  const panel = $('#board-panel');
  panel.replaceChildren(wrap);
  countNode.textContent = `${rows.length} / ${ROWS.length} rows`;
}

function renderBody() {
  renderBoard();
}

/* ---------------------------------------------------------------- detail drawer */

let dialog;

function eqRow(label, value, hint, total) {
  return el('div', { class: total ? 'total' : '' },
    el('span', {}, label, hint ? el('span', { class: 'hint', style: 'display:block' }, hint) : null),
    el('b', {}, value));
}

function valueBreakdown(r) {
  const m = r.multiple;
  const entry = catEntry(r);
  const dec = DATA.validation.decisions;
  const catHint = dec.category === 'kept'
    ? (m.category_fallback ? `global fallback · ${m.category_n} labeled peers (<3)` : `${m.category_n} labeled peers`)
    : `kept model: global multiple · category term rejected by both holdouts${entry && !entry.fallback ? ` (candidate ${fmtMult(entry.multiple)} from ${entry.n} peers)` : ''}`;
  const rows = [
    eqRow('base TVL', fmtFull(r.tvl_usd)),
    eqRow('× fitted multiple', fmtMult(m.fitted), catHint),
    eqRow('× momentum adjustment', m.momentum_mult.toFixed(4), dec.momentum === 'kept' ? `β ${DATA.fit.momentum_beta.toFixed(4)} × 7d feature` : 'term rejected by holdouts · factor 1'),
    eqRow('× listing-age adjustment', m.age_mult.toFixed(4), dec.age === 'kept' ? `γ ${DATA.fit.age_gamma.toFixed(4)} × age feature` : 'term rejected by holdouts · factor 1'),
    eqRow('= implied launch value', fmtFull(r.implied_value_usd), null, true),
  ];
  return el('section', { class: 'detail-section' }, el('h3', {}, 'Value breakdown'), el('div', { class: 'equation' }, rows));
}

function pricedSection(r) {
  if (r.actual_multiple === null) {
    return el('section', { class: 'detail-section' }, el('h3', {}, 'What the market priced'),
      el('p', { class: 'note' }, 'No positive market capitalization in the snapshot for this entry, so there is no realized multiple to compare — the fitted multiple is the estimate.'));
  }
  const fitted = r.multiple.fitted;
  const actual = r.actual_multiple;
  const scale = Math.max(actual, fitted);
  const delta = ((actual - fitted) / fitted) * 100;
  const bar = (label, v, cls) => el('div', { class: 'vsrow' },
    el('span', {}, label),
    el('span', { class: 'bar', 'aria-hidden': 'true' }, el('i', { class: cls, style: `width:${Math.max(2, (v / scale) * 100)}%` })),
    el('b', {}, fmtMult(v)));
  return el('section', { class: 'detail-section' }, el('h3', {}, 'What the market already priced'),
    el('div', { class: 'vsbars' }, bar('actual mcap/TVL', actual, 'actual'), bar('fitted multiple', fitted, '')),
    el('p', { class: 'note' }, `The market prices ${r.name} at ${fmtMult(actual)} versus the fitted ${fmtMult(fitted)} — ${Math.abs(delta).toFixed(0)}% ${delta >= 0 ? 'above' : 'below'} the model. ${delta >= 0 ? 'The launch is validated at a premium.' : 'The market has repriced this launch below the model.'} This gap is the validation story, not a farm target.`));
}

function oddsSection(r) {
  const o = r.odds;
  if (o === null) return null;
  const rows = [
    eqRow('peer scope', o.peer_scope, 'same category + shared chain, then category, then all'),
    eqRow('peers with a token', `${o.peer_token_n} / ${o.peer_n}`, 'token = gecko id, symbol or positive mcap'),
    eqRow('base share', fmtPct(o.base)),
    eqRow('× TVL factor', o.tvl_factor.toFixed(4), `TVL ${r.tvl_usd >= DATA.floor_usd ? '≥' : '<'} floor ${fmtUsd(DATA.floor_usd)} · 0.4 + 0.6 × min(1, TVL/floor)`),
    eqRow('× peer-age factor', o.age_factor.toFixed(4), o.peer_age_median_days === null ? 'no peer listing ages · basis 365d' : `median peer listing age ${o.peer_age_median_days}d · 0.85 + 0.15 × min(1, age/730)`),
    eqRow('= airdrop odds', fmtPct(o.value), 'clamped to 2%…95%', true),
  ];
  return el('section', { class: 'detail-section' }, el('h3', {}, 'Airdrop odds · from the peers’ record'), el('div', { class: 'equation' }, rows));
}

function farmSection(r) {
  const f = r.farm;
  if (f === null) return null;
  const cell = (b, span) => el('div', { class: 'farmcell' }, el('b', {}, b), el('span', {}, span));
  return el('section', { class: 'detail-section' }, el('h3', {}, 'Costed farm verdict'),
    el('div', { class: 'farmgrid' },
      cell(fmtFull(f.position_usd), 'position · clamp(TVL×1e-5, $1K, $25K)'),
      cell(`${f.weekly_hours} h`, 'weekly effort'),
      cell(`${f.hold_weeks} wk`, 'hold period'),
      cell(`${f.farm_hours} h`, 'total farm hours'),
      cell(fmtFull(f.ev_usd), 'EV · implied × odds × position/TVL'),
      cell(fmtFull(f.gas_cost_usd), 'gas over the hold'),
    ),
    el('div', { class: 'bignet' },
      el('b', { class: f.net_per_hour >= 0 ? 'netpos' : 'netneg' }, `${f.net_per_hour >= 0 ? '' : '−'}$${Math.abs(f.net_per_hour).toFixed(2)}`),
      el('span', { class: 'lbl' }, 'net per hour = (EV − gas) / farm hours'),
      el('span', { class: `verdict ${verdictClass(f.verdict)}` }, f.verdict)),
    el('p', { class: 'note', style: 'margin-top:8px' }, 'Expected-value estimate under the stated priors, not a promise. Every input is above; re-price it with your own odds and costs.'));
}

function planSection(r) {
  const checked = state.checked[r.slug] ?? (state.checked[r.slug] = new Set());
  const items = r.farm_steps.map((s, i) => {
    // Steps arrive as "<text> Cost: <cost>. Time: <time>." — split for styling, fall back to whole.
    const ci = s.lastIndexOf(' Cost: ');
    const ti = s.lastIndexOf(' Time: ');
    const text = ci > 0 ? s.slice(0, ci) : s;
    const cost = ci > 0 && ti > ci ? s.slice(ci + 7, ti) : '';
    const time = ti > 0 ? s.slice(ti + 7).replace(/\.$/, '') : '';
    const cb = el('input', {
      type: 'checkbox',
      'aria-label': `step ${i + 1} done`,
      checked: checked.has(i),
      onchange: (e) => {
        if (e.target.checked) checked.add(i); else checked.delete(i);
        li.classList.toggle('done', e.target.checked);
      },
    });
    const li = el('li', { class: checked.has(i) ? 'done' : '' },
      cb,
      el('div', { class: 'stepbody' },
        el('b', {}, `${i + 1}. ${text}`),
        cost || time ? el('span', { class: 'cost' }, cost ? el('span', { class: 'c' }, `Cost: ${cost}`) : null, cost && time ? ' · ' : null, time ? el('span', { class: 't' }, `Time: ${time}`) : null) : null));
    return li;
  });
  const title = r.farm !== null ? `Farm plan · ${r.farm_steps.length} costed steps` : `What the market priced · ${r.farm_steps.length} steps`;
  return el('section', { class: 'detail-section' }, el('h3', {}, title), el('ol', { class: 'steps' }, items));
}

function openDetail(r) {
  state.open = r.slug;
  const sub = [
    r.category ?? 'Other',
    r.chains.join(', ') || 'no chains recorded',
    r.listed_at === null ? 'no listing date · pre-token' : `listed ${r.listed_at}${r.age_days !== null ? ` · ${r.age_days}d` : ''}`,
    r.gecko_id !== null ? `gecko: ${r.gecko_id}` : 'no gecko listing',
    r.symbol !== null ? `symbol: ${r.symbol}` : null,
  ].filter(Boolean).join(' · ');
  const head = el('div', { class: 'detail-head' },
    el('div', {},
      el('p', { class: 'kicker', style: 'font-family:var(--font-num);font-size:11px;letter-spacing:0.12em;color:var(--accent);text-transform:uppercase' },
        `rank ${r.rank} · `, el('span', { class: `lane ${laneClass(r.lane)}` }, r.lane), r.is_watchlist ? el('span', { class: 'wl' }, ' ★ watchlist') : null),
      el('h2', {}, r.name),
      el('p', { class: 'sub' }, sub)),
    el('button', { class: 'close', type: 'button', 'aria-label': 'close detail', onclick: closeDetail }, '✕ esc'));
  dialog.replaceChildren(
    head,
    valueBreakdown(r),
    pricedSection(r),
    oddsSection(r),
    farmSection(r),
    planSection(r),
  );
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
  renderBoard();
}

function closeDetail() {
  state.open = null;
  if (dialog.open) dialog.close();
  renderBoard();
}

/* ---------------------------------------------------------------- model panel */

function modelPanel() {
  const f = DATA.fit;
  const dec = DATA.validation.decisions;
  const cats = Object.entries(DATA.fit.category).filter(([, e]) => !e.fallback).sort((a, b) => b[1].n - a[1].n);
  const cell = (b, span, decision) => el('div', { class: 'fitcell' }, el('b', {}, b), el('span', {}, span), decision ? el('span', { class: `dec ${decision}` }, decision) : null);
  return el('section', { class: 'panel model', 'aria-label': 'The value model' },
    el('div', {},
      el('h2', {}, 'The value model, in the open'),
      el('p', { class: 'lead' }, `Fitted on ${f.pool_n} labeled launches (positive mcap/TVL), tested blind twice by slug hash. Category, momentum and listing-age terms were all rejected — within-category variance dwarfs between-category variance, so a category mean fitted on a handful of noisy launches does not generalize. The kept model is the single global multiple; the rejection is the result, not a tuning failure. Odds come from the peers’ record; verdicts are costed to a net-per-hour number.`),
    ),
    el('div', { class: 'formula' },
      `implied  = TVL × fitted multiple            (kept: global ${fmtMult(f.global_multiple)})\n` +
      `odds     = clamp(peer_token_share × tvl_factor × age_factor, 0.02, 0.95)\n` +
      `EV       = implied × odds × (position / TVL)\n` +
      `net/hr   = (EV − gas) / (weekly_hours × hold_weeks)`),
    el('div', { class: 'fitgrid' },
      cell(String(f.pool_n), 'labeled launches'),
      cell(fmtMult(f.global_multiple), 'global multiple', 'kept'),
      cell(f.momentum_beta.toFixed(4), 'momentum β', dec.momentum),
      cell(f.age_gamma.toFixed(4), 'listing-age γ', dec.age),
      cell(`${cats.length} / ${Object.keys(DATA.fit.category).length}`, 'categories fitted / seen'),
      cell(String(dec.kept_terms.length), 'terms kept'),
    ),
    el('div', {},
      el('h3', { style: 'margin-bottom:8px' }, 'Category multiples — fitted, then rejected by both holdouts'),
      el('div', { class: 'mults' },
        el('span', { class: 'mult global' }, 'global ', el('b', {}, fmtMult(f.global_multiple))),
        cats.map(([name, e]) => el('span', { class: 'mult', title: `${e.n} labeled peers` }, `${name} `, el('b', {}, fmtMult(e.multiple)), ` · n=${e.n}`))),
    ),
    el('p', { class: 'note' }, `Split: ${DATA.validation.split_rule}. Test A log-RMSE baseline ${DATA.validation.tests[0].results.baseline.log_rmse.toFixed(4)} vs category ${DATA.validation.tests[0].results.category.log_rmse.toFixed(4)}; Test B ${DATA.validation.tests[1].results.baseline.log_rmse.toFixed(4)} vs ${DATA.validation.tests[1].results.category.log_rmse.toFixed(4)}. Noise control ${dec.noise_control}. Full tables, linear metrics and the reproduce command are in MODEL.md at the repo root.`),
  );
}

/* ---------------------------------------------------------------- shell */

function render() {
  const main = $('#board');
  dialog = el('dialog', { class: 'detail', 'aria-label': 'Protocol detail', onclick: (e) => { if (e.target === dialog) closeDetail(); } });
  dialog.addEventListener('cancel', (e) => { e.preventDefault(); closeDetail(); });
  const shell = el('div', { class: 'shell' },
    header(),
    lede(),
    integrity(),
    controls(),
    el('section', { class: 'panel', id: 'board-panel', 'aria-label': 'The board' }),
    modelPanel(),
    el('footer', { class: 'foot' },
      el('span', {}, `${DATA.counts.protocols} rows · one sealed snapshot`),
      el('span', {}, `sha256 ${DATA.snapshot_sha256.slice(0, 16)}…`),
      el('span', {}, 'zero network · no external assets · no runtime requests'),
      el('span', {}, `model ${DATA.model_version}`)),
    dialog,
  );
  main.replaceChildren(shell);
  main.setAttribute('aria-busy', 'false');
  renderBoard();
}

if (!DATA || !Array.isArray(ROWS) || ROWS.length === 0) {
  $('#board').replaceChildren(el('div', { class: 'empty' }, el('p', {}, 'data.js did not load — run main.ts to write it.')));
} else {
  render();
}
