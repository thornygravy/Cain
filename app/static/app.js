'use strict';
const $ = s => document.querySelector(s);
const main = $('#main'), input = $('#q');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const store = { get(k, d) { try { return JSON.parse(localStorage.getItem('cain.' + k)) ?? d; } catch { return d; } }, set(k, v) { try { localStorage.setItem('cain.' + k, JSON.stringify(v)); } catch {} } };
const MODES = { classic: 'Classic', lod: 'LoD', rotw: 'RotW' };
const LONG = { classic: 'Classic', lod: 'Lord of Destruction', rotw: 'Reign of the Warlock' };
const CHEV = '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>';
let meta, mode, tree = [], names = {}, turn = 0, open = new Set(store.get('open', ['items'])), path = new Set(), have = new Set(store.get('runes', []));

async function api(path) {
  const r = await fetch(`/api/${path}`);
  if (!r.ok) { const e = new Error('api'); e.status = r.status; e.detail = (await r.json().catch(() => ({}))).detail; throw e; }
  return r.json();
}
const href = id => id.startsWith('class-') ? `#/c/classes/${id.slice(6)}` : `#/e/${encodeURIComponent(id)}`;
const cat = id => `#/c/${id}`;
const pic = (e, size) => e.img ? `<img src="/api/image/${encodeURIComponent(e.id)}" alt="" loading="lazy" data-slot="${esc(e.slot)}" data-size="${size}">` : icon(e.slot, size);
const name = (e, cls = 'row-name') => `<a class="${cls} q-${e.kind}" href="${href(e.id)}">${esc(e.name)}</a>`;
const runeName = id => id.replace('rune-', '').replace(/^./, c => c.toUpperCase());
const runeChips = ids => ids.map(r => `<a class="chip" href="${href(r)}">${runeName(r)}</a>`).join(' ');
document.addEventListener('error', ev => { const i = ev.target; if (i.parentElement?.classList.contains('stone')) return i.remove(); if (i.tagName === 'IMG' && i.dataset.slot) i.outerHTML = icon(i.dataset.slot, i.dataset.size); }, true);

/* ---------- sidebar ---------- */
function drawTree(current = '') {
  const node = n => {
    const isOpen = open.has(n.id) || path.has(n.id), kids = n.children.length;
    return `<li><div class="tree-row${n.id === current ? ' is-current' : ''}">${kids ? `<button class="chev" type="button" data-toggle="${n.id}" aria-expanded="${isOpen}" aria-label="${esc(n.name)}">${CHEV}</button>` : '<span class="gap"></span>'}
      <a class="tree-link" href="${cat(n.id)}"${n.id === current ? ' aria-current="page"' : ''}><span>${esc(n.name)}</span>${n.id.startsWith('tools') ? '' : `<span class="count">${n.count}</span>`}</a></div>${kids && isOpen ? `<ul>${n.children.map(node).join('')}</ul>` : ''}</li>`;
  };
  $('#tree').innerHTML = `<ul>${tree.map(node).join('')}</ul>`;
}
function plainTree() { path.clear(); drawTree(); }
function reveal(id) {
  const parts = id.split('/');
  path = new Set(parts.map((_, i) => parts.slice(0, i + 1).join('/')));  // open while you're in it, without changing what you opened yourself
  drawTree(id);
  $('#tree .is-current')?.scrollIntoView({ block: 'nearest' });
}
$('#tree').addEventListener('click', ev => {
  const b = ev.target.closest('[data-toggle]');
  if (!b) { if (ev.target.closest('a')) closeNav(); return; }
  const id = b.dataset.toggle;
  if (open.has(id) || path.has(id)) { open.delete(id); path.delete(id); } else open.add(id);
  store.set('open', [...open]);
  drawTree($('#tree [aria-current]')?.getAttribute('href').slice(4) || '');
  $(`#tree [data-toggle="${id}"]`)?.focus();
});
const closeNav = () => { document.body.classList.remove('nav-open'); $('#menuBtn').setAttribute('aria-expanded', 'false'); };
$('#menuBtn').onclick = () => { const on = document.body.classList.toggle('nav-open'); $('#menuBtn').setAttribute('aria-expanded', on); };
$('#scrim').onclick = closeNav;

/* ---------- game version ---------- */
async function setMode(m, redraw = true) {
  mode = m; store.set('mode', m);
  document.querySelectorAll('#modes button').forEach(b => { const on = b.dataset.mode === m; b.setAttribute('aria-checked', on); b.tabIndex = on ? 0 : -1; });
  const t = await api(`${m}/tree`);
  if (mode !== m) return;
  tree = t; names = {};
  (function walk(ns) { ns.forEach(n => { names[n.id] = n.name; walk(n.children); }); })(tree);
  if (redraw) route();
}
$('#modes').onclick = ev => { const b = ev.target.closest('button'); if (b) setMode(b.dataset.mode); };
$('#modes').onkeydown = ev => {
  const d = { ArrowRight: 1, ArrowLeft: -1 }[ev.key], ks = Object.keys(MODES);
  if (d) { ev.preventDefault(); const m = ks[(ks.indexOf(mode) + d + 3) % 3]; setMode(m); $(`#modes [data-mode="${m}"]`).focus(); }
};

/* ---------- settings ---------- */
const DEFAULTS = { theme: 'auto', size: 'normal', switch: true, tries: false, seen: true, random: false, stats: false, counts: true };
const set = { ...DEFAULTS, ...store.get('settings', {}) };
try { set.theme = localStorage.getItem('cain.theme') || 'auto'; } catch {}  // kept as plain text on its own, so theme.js can read it before the page draws
const SETTINGS = [
  ['Look', [
    ['theme', 'Theme', '', { auto: 'Device', dark: 'Dark', light: 'Light' }],
    ['size', 'Page size', '', { small: 'Small', normal: 'Normal', large: 'Large' }],
    ['counts', 'Entry counts', 'How many entries each category has'],
  ]],
  ['Game version', [['switch', 'Version switch at the top', 'When off, it moves in here']]],
  ['Start page', [
    ['tries', 'Search suggestions', 'A few searches to try'],
    ['random', 'Random find', 'A different unique, set item or runeword every visit'],
    ['seen', 'Recently viewed', 'The last 8 pages you opened. When off, nothing new is remembered'],
  ]],
  ['Lists', [['stats', 'Always show stats', 'Opens every item in lists and search, no need to press View']]],
];
function applySettings() {
  const root = document.documentElement;
  set.theme === 'auto' ? delete root.dataset.theme : root.dataset.theme = set.theme;
  root.dataset.size = set.size;
  root.classList.toggle('no-counts', !set.counts);
  root.classList.toggle('no-switch', !set.switch);
  set.switch ? $('.topbar').append($('#modes')) : $('#modeSlot')?.append($('#modes'));
}
function drawSettings() {
  if (!$('#settings').contains($('#modes'))) $('#setBody').innerHTML = '';
  else $('.topbar').append($('#modes'));  // keep the switch while the box is redrawn
  $('#setBody').innerHTML = SETTINGS.map(([title, items]) => `<section><h3>${title}</h3>${items.map(([k, label, hint, picks]) => picks
    ? `<div class="set-row"><span id="l-${k}">${label}</span><div class="modes" role="radiogroup" aria-labelledby="l-${k}">${Object.entries(picks).map(([v, t]) => `<label><input type="radio" name="${k}" value="${v}"${set[k] === v ? ' checked' : ''}><span>${t}</span></label>`).join('')}</div></div>`
    : `<label class="set-row"><span>${label}<small>${hint}</small></span><input class="switch" type="checkbox" role="switch" name="${k}"${set[k] ? ' checked' : ''}></label>`).join('')}
    ${title === 'Game version' ? '<div id="modeSlot"></div>' : ''}${title === 'Start page' && store.get('seen', []).length ? '<button class="btn" id="forget" type="button">Clear recently viewed</button>' : ''}</section>`).join('');
  applySettings();
}
function saveSettings() {
  store.set('settings', { ...set, theme: undefined });
  try { localStorage.setItem('cain.theme', set.theme); } catch {}
  applySettings();
  if (!/^#\/(c\/tools|speed)/.test(location.hash)) route();  // the calculators have nothing to redraw
}
$('#setBtn').onclick = () => { closeNav(); drawSettings(); $('#settings').showModal(); };
$('#setClose').onclick = () => $('#settings').close();
$('#settings').onclick = ev => { if (ev.target === $('#settings')) $('#settings').close(); };
$('#setBody').onchange = ev => { const t = ev.target; if (t.name in DEFAULTS) { set[t.name] = t.type === 'checkbox' ? t.checked : t.value; saveSettings(); } };
$('#setBody').addEventListener('click', ev => { if (ev.target.id === 'forget') { store.set('seen', []); ev.target.remove(); route(); } });
$('#setReset').onclick = () => { Object.assign(set, DEFAULTS); saveSettings(); drawSettings(); };

/* ---------- pieces ---------- */
function crumbs(id, last) {
  const parts = id.split('/'), out = ['<a href="#/">Cain</a>'];
  parts.forEach((_, i) => { const p = parts.slice(0, i + 1).join('/'); if (names[p] && (last || i < parts.length - 1)) out.push(`<a href="${cat(p)}">${esc(names[p])}</a>`); });
  return `<nav class="crumbs" aria-label="Breadcrumb">${out.join('<i>/</i>')}</nav>`;
}
function light(text, qs) {
  if (!qs?.length) return esc(text);
  const re = new RegExp(`(${qs.map(q => q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`, 'ig');
  return text.split(re).map((t, i) => i % 2 ? `<mark>${esc(t)}</mark>` : esc(t)).join('');
}
function row(e, opt = {}) {
  const bits = [];
  if (e.kind === 'runeword') bits.push(`<span>${runeChips(e.runes)}</span>`, esc(e.type));
  else if (e.kind === 'cube' || e.kind === 'craft') bits.push(esc(e.sub));
  else if (e.sub) bits.push(esc(e.sub));
  if (e.level > 1) bits.push(`Level ${e.level}`);
  (e.tags || []).forEach(t => bits.push(`<span class="tag">${esc(t)}</span>`));
  const why = opt.q && e.why?.length ? `<div class="why">${e.why.map(l => light(l, opt.q)).join(' &middot; ')}</div>` : '';
  const lines = e.lines || [];
  return `<div class="row"><a class="thumb" href="${href(e.id)}" tabindex="-1" aria-hidden="true">${pic(e, 28)}</a><div>${name(e)}<div class="meta">${bits.map(b => b.startsWith('<') ? b : `<span>${b}</span>`).join('')}</div>${why}</div>
    ${lines.length ? `<button class="btn" type="button" data-more aria-expanded="${set.stats}" aria-label="Stats for ${esc(e.name)}">${set.stats ? 'Hide' : 'View'}</button><div class="more"${set.stats ? '' : ' hidden'}>${lines.map(l => `<div class="stat">${esc(l)}</div>`).join('')}${e.kind === 'unique' || e.kind === 'setitem' ? `<div><a class="lk" href="${href(e.id)}">Open ${esc(e.name)}</a></div>` : ''}</div>` : '<span></span>'}</div>`;
}
main.addEventListener('click', ev => {
  const b = ev.target.closest('[data-more]');
  if (b) { const p = b.nextElementSibling; p.hidden = !p.hidden; b.textContent = p.hidden ? 'View' : 'Hide'; b.setAttribute('aria-expanded', !p.hidden); }
});
const show = (html, title) => { main.innerHTML = `<div class="page">${html}</div>`; document.title = title ? `${title} - Cain` : 'Cain'; };

/* ---------- pages ---------- */
const TRIES = { classic: ['stone of jordan', 'mf boots', 'cow level'], lod: ['shako', 'armor that lets me teleport', 'fcr amulet', 'blizzard', 'pindle', 'cow level'], rotw: ['warlock grimoire', 'armor that lets me teleport', 'cold sunder', 'miasma bolt', 'pindle'] };
async function home(my) {
  const find = set.random ? await api(`${mode}/random`) : null;
  if (my !== turn) return;
  plainTree();
  const seen = set.seen ? store.get('seen', []) : [];
  const cards = tree.flatMap(t => t.id === 'items' ? t.children : [t]);
  const glyphs = { 'items/unique': 'helm', 'items/set': 'set', 'items/base': 'sword', 'items/misc': 'misc', runewords: 'runeword', runes: 'rune', gems: 'gem', cube: 'cube', crafting: 'crafting', classes: 'classes', monsters: 'monster', areas: 'area', mercs: 'merc', tools: 'tool' };
  show(`<div class="head"><h1>${LONG[mode]}</h1>${set.tries ? `<div class="sub tries"><span>Try</span>${TRIES[mode].map(t => `<a class="btn" href="#/s/${encodeURIComponent(t)}">${t}</a>`).join('')}</div>` : ''}</div>
    <div class="folders">${cards.map(c => `<a class="folder" href="${cat(c.id)}">${icon(glyphs[c.id], 22)}<span>${esc(c.name)}</span>${c.id === 'tools' ? '' : `<span class="count">${c.count}</span>`}</a>`).join('')}</div>
    ${find ? `<h2>Random find</h2><div class="rows">${row(find)}</div>` : ''}
    ${seen.length ? `<h2>Recently viewed</h2><div class="links">${seen.map(link).join('')}</div>` : ''}`);
}
const link = e => `<a href="${href(e.id)}"><b class="q-${e.kind}">${esc(e.name)}</b><small>${esc(e.kind === 'runeword' ? e.runes.map(runeName).join(' ') + ' in ' + e.type : e.sub)}</small></a>`;

async function category(id, my) {
  if (id === 'tools/speed') return speedPage(my);
  if (id === 'tools/breakpoints') return stepsPage(my);
  if (/^classes\/\w+$/.test(id)) return classPage(id, my);
  const rows = await api(`${mode}/list/${id}`);
  if (my !== turn) return;
  reveal(id);
  const title = names[id] || id;
  const up = id.split('/').slice(0, -1).join('/');
  const full = { 'items/unique': `Unique ${title}`, 'items/unique/weapon': `Unique ${title}`, 'items/base': `Base ${title}`, 'items/base/weapon': `Base ${title}`, runewords: `${title.replace(/s$/, '')} Runewords`,
    areas: id === 'areas/85' ? title : `${title} Areas`, monsters: id.includes('act') ? `${title} Monsters` : title }[up] || (/^classes\/\w+\//.test(id) ? `${names[up]} ${title}` : title);
  const head = `${crumbs(id)}<div class="head"><h1>${esc(full)}</h1><div class="sub" id="n"></div></div>`;
  if (/^classes\/\w+\/skills$/.test(id)) return treePage(id, head, rows, full);
  if (id.startsWith('runewords')) return runewordsPage(head, rows, full);
  if (id === 'tools') return folderPage(id, head, full);
  if (id.startsWith('monsters')) return monsterPage(head, rows, full);
  if (id.startsWith('areas')) return areaPage(id, head, rows, full);
  if (id === 'runes') return runesPage(head, rows);
  if (id.startsWith('gems')) return gemsPage(head, rows);
  if (id.startsWith('items/base')) return basePage(head, rows);
  listPage(id, head, rows);
}
function folderPage(id, head, title) {
  const kids = tree.find(t => t.id === id).children;
  show(`${head}<div class="folders">${kids.map(k => `<a class="folder" href="${cat(k.id)}">${icon('tool', 22)}<span>${esc(k.name)}</span></a>`).join('')}</div>`, title);
  $('#n').textContent = 'Attack speed, cast rate, hit recovery and block rate';
}
const total = (n, all, what) => { $('#n').textContent = n === all ? `${n} ${what}` : `${n} of ${all} ${what}`; };

function listPage(id, head, rows) {
  const key = store.get('sort', 'name');
  const kids = (tree.flatMap(function f(t) { return [t, ...t.children.flatMap(f)]; }).find(t => t.id === id)?.children || []);
  const kinds = [...new Set(rows.map(r => r.kind))];
  const KIND = { unique: 'Uniques', setitem: 'Set items', set: 'Sets', base: 'Base items', runeword: 'Runewords' };
  if (id === 'items/set') rows = rows.filter(r => r.kind === 'set');
  const cube = id.startsWith('cube') || id.startsWith('crafting');
  show(`${head}${kids.length && !cube ? `<div class="folders" style="margin-bottom:22px">${kids.map(k => `<a class="folder" href="${cat(k.id)}"><span>${esc(k.name)}</span><span class="count">${k.count}</span></a>`).join('')}</div>` : ''}
    <div class="tools"><input id="f" type="search" placeholder="Filter this list" aria-label="Filter this list">
    ${id.startsWith('classes/') && kinds.length > 1 ? `<select id="kind" aria-label="Kind"><option value="">Everything</option>${kinds.map(k => `<option value="${k}">${KIND[k] || k}</option>`).join('')}</select>` : ''}
    ${cube ? '' : `<select id="lvl" aria-label="Required level"><option value="">Any level</option>${[20, 30, 40, 50, 60, 70, 80].map(l => `<option value="${l}">Up to level ${l}</option>`).join('')}</select>
    <select id="sort" aria-label="Sort"><option value="name">By name</option><option value="level">By level</option></select>`}</div>
    <div class="rows" id="rows"></div>`, names[id]);
  if ($('#sort')) $('#sort').value = key;
  const draw = () => {
    const f = $('#f').value.toLowerCase().split(/\s+/).filter(Boolean), lv = $('#lvl')?.value, kd = $('#kind')?.value, by = $('#sort')?.value;
    let out = rows.filter(r => {
      const text = `${r.name} ${r.sub || ''} ${r.type || ''} ${(r.aka || []).join(' ')} ${(r.lines || []).join(' ')}`.toLowerCase();
      if (!f.every(w => text.includes(w)) || (lv && (r.level || 0) > +lv) || (kd && r.kind !== kd)) return false;
      return true;
    });
    if (cube) out.sort((a, b) => (a.num || 0) - (b.num || 0));
    else out.sort((a, b) => (by === 'level' ? (a.level || 0) - (b.level || 0) : 0) || a.name.localeCompare(b.name));
    total(out.length, rows.length, id === 'items/set' ? 'sets' : cube ? 'recipes' : 'entries');
    $('#rows').innerHTML = out.map(r => row(r)).join('') || `<p class="none">Nothing matches these filters.</p>`;
  };
  main.querySelectorAll('.tools input, .tools select').forEach(el => el.oninput = () => { if (el.id === 'sort') store.set('sort', el.value); draw(); });
  draw();
}
const cell = (e, where) => (e.sections || []).filter(s => s.title.includes(where)).flatMap(s => s.lines).map(esc).join('<br>');
function runesPage(head, rows) {
  rows.sort((a, b) => a.num - b.num);
  show(`${head}<div class="scroll"><table class="stackable"><thead><tr><th class="n">#</th><th>Rune</th><th class="n">Level</th><th>Weapon</th><th>Armor and helm</th><th>Shield</th></tr></thead><tbody>${rows.map(r =>
    `<tr><td class="n" data-l="#">${r.num}</td><td>${stone(r.id, r.num)}</td><td class="n" data-l="Level">${r.level || ''}</td><td data-l="Weapon">${cell(r, 'Weapon')}</td><td data-l="Armor">${cell(r, 'Armor')}</td><td data-l="Shield">${cell(r, 'Shield')}</td></tr>`).join('')}</tbody></table></div>`, 'Runes');
  total(rows.length, rows.length, 'runes');
}
function gemsPage(head, rows) {
  rows.sort((a, b) => a.type.localeCompare(b.type) || a.num - b.num);
  show(`${head}<div class="scroll"><table class="stackable"><thead><tr><th>Gem</th><th class="n">Level</th><th>Weapon</th><th>Armor and helm</th><th>Shield</th></tr></thead><tbody>${rows.map(r =>
    `<tr><td>${name(r)}</td><td class="n" data-l="Level">${r.level || ''}</td><td data-l="Weapon">${cell(r, 'Weapon')}</td><td data-l="Armor">${cell(r, 'Armor')}</td><td data-l="Shield">${cell(r, 'Shield')}</td></tr>`).join('')}</tbody></table></div>`, 'Gems');
  total(rows.length, rows.length, 'gems');
}
function basePage(head, rows) {
  const fact = (e, k) => (e.facts || []).find(f => f[0] === k)?.[1] ?? '';
  const armor = rows.some(r => fact(r, 'Defense')), weapon = rows.some(r => fact(r, 'One-Hand Damage') || fact(r, 'Two-Hand Damage') || fact(r, 'Throw Damage'));
  const dmg = e => [['One-Hand Damage', ''], ['Two-Hand Damage', ' two-hand'], ['Throw Damage', ' thrown']].map(([k, t]) => fact(e, k) && fact(e, k) + t).filter(Boolean).join(', ');
  const cols = [['Name', e => e.name], ['Type', e => e.type], ['Tier', e => e.tier || '', e => ['Normal', 'Exceptional', 'Elite'].indexOf(e.tier)], ...(armor ? [['Defense', e => fact(e, 'Defense'), 0, 1]] : []), ...(weapon ? [['Damage', dmg], ['Speed', e => String(fact(e, 'Base Speed')).replace(/[[\]]/g, ''), 0, 1]] : []),
    ['Str', e => fact(e, 'Required Strength'), 0, 1], ['Dex', e => fact(e, 'Required Dexterity'), 0, 1], ['Level', e => e.level || '', 0, 1], ['Sockets', e => e.sock || '', 0, 1]];
  let sort = 0, dir = 1;
  show(`${head}<div class="tools"><input id="f" type="search" placeholder="Filter this list" aria-label="Filter this list"><select id="tier" aria-label="Tier"><option value="">Any tier</option><option>Normal</option><option>Exceptional</option><option>Elite</option></select>
    <select id="sock" aria-label="Sockets"><option value="">Any sockets</option>${[2, 3, 4, 5, 6].map(s => `<option value="${s}">${s}+ sockets</option>`).join('')}</select></div><div class="scroll"><table class="stackable" id="t"></table></div>`, 'Base Items');
  const draw = () => {
    const f = $('#f').value.toLowerCase(), t = $('#tier').value, s = +$('#sock').value, val = cols[sort][2] || cols[sort][1];
    const num = v => { const n = parseFloat(v); return Number.isNaN(n) ? v === '' ? -1e9 : v : n; };
    const out = rows.filter(r => `${r.name} ${r.type}`.toLowerCase().includes(f) && (!t || r.tier === t) && (r.sock || 0) >= s)
      .sort((a, b) => { const x = num(val(a)), y = num(val(b)); return dir * (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y))) || a.name.localeCompare(b.name); });
    $('#t').innerHTML = `<thead><tr>${cols.map((c, i) => `<th${c[3] ? ' class="n"' : ''}${i === sort ? ` aria-sort="${dir > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" data-s="${i}">${c[0]}${i === sort ? dir > 0 ? ' ↑' : ' ↓' : ''}</button></th>`).join('')}</tr></thead><tbody>${out.map(r =>
      `<tr>${cols.map((c, i) => i ? `<td${c[3] ? ' class="n"' : ''} data-l="${c[0]}">${esc(c[1](r))}</td>` : `<td>${name(r)}</td>`).join('')}</tr>`).join('')}</tbody>`;
    total(out.length, rows.length, 'base items');
  };
  $('#t').onclick = ev => { const b = ev.target.closest('[data-s]'); if (b) { const i = +b.dataset.s; dir = i === sort ? -dir : 1; sort = i; draw(); $(`#t [data-s="${i}"]`).focus(); } };
  main.querySelectorAll('.tools input, .tools select').forEach(el => el.oninput = draw);
  draw();
}

/* ---------- classes ---------- */
async function classPage(id, my) {
  const c = await api(`${mode}/class/${id.split('/')[1]}`);
  if (my !== turn) return;
  reveal(id);
  const a = /^[AEIOU]/.test(c.name) ? 'an' : 'a';
  const items = rows => `<div class="scroll"><table class="stackable gear"><thead><tr><th>Item</th><th>Base</th><th class="n">Level</th><th>Skill bonus</th></tr></thead><tbody>${rows.map(r =>
    `<tr><td>${name(r)}</td><td data-l="Base">${esc(r.base)}</td><td class="n" data-l="Level">${r.level || ''}</td><td data-l="Bonus">${esc(r.bonus) || '–'}</td></tr>`).join('')}</tbody></table></div>`;
  const builds = c.builds.map(b => `<article class="build"><h3>${esc(b.name)}</h3><p>${esc(b.what)}</p>
    <h4>Put 20 points in</h4><div class="bskills">${b.skills.map(s => `<a class="q-skill" href="${href(s.id)}">${esc(s.name)}</a>`).join(', ')}</div>
    <h4>Look for</h4><ul>${b.gear.map(g => `<li>${name(g, 'bgear')}</li>`).join('')}</ul></article>`).join('');
  const tables = c.breakpoints.map(([title, rows]) => {
    const [kind, ...rest] = title.split(', ');
    return `<div class="bpt"><h3>${esc(kind)}${rest.length ? `<small>${esc(rest.join(', '))}</small>` : ''}</h3><table><thead><tr><th>Needed</th><th class="n">Frames</th></tr></thead><tbody>${rows.map(([v, f]) => `<tr><td>${v}%</td><td class="n">${f}</td></tr>`).join('')}</tbody></table></div>`;
  }).join('');
  const sets = c.gear.some(r => r.kind === 'set');
  const parts = [
    builds && ['builds', 'Builds', `<div class="builds">${builds}</div>`],
    ['speed', 'Breakpoints', `<div class="bptables">${tables}</div><p class="sub">${c.more ? `Some forms and weapons use other steps. <a class="lk2" href="${href(`breakpoints-${c.name.toLowerCase()}`)}">All ${c.name} breakpoints</a>. ` : ''}Attack speed depends on the weapon: <a class="lk2" href="${cat('tools/speed')}">open the calculator</a>.</p>`],
    c.gear.length && ['gear', `${c.name} Specific`, `${items(c.gear)}<p class="sub">Uniques only ${a} ${c.name} can equip${sets ? ', and the sets made for the class' : ''}.</p>
      ${c.others.length ? `<details class="others"><summary>${c.others.length} other unique${c.others.length > 1 ? 's' : ''} with ${c.name} bonuses</summary>${items(c.others)}</details>` : ''}
      <p class="sub"><a class="lk2" href="${cat(`${id}/gear`)}">All ${c.name} gear, bases included (${c.all_gear})</a></p>`],
    ['trees', 'Skill trees', skillTrees(c.skills, true)],
  ].filter(Boolean);
  show(`${crumbs(id)}<header class="chead"><div class="cintro"><h1>${esc(c.name)}</h1><p>${esc(c.about)}</p>
      <div class="jumps">${parts.map(([k, label]) => `<button class="btn" type="button" data-jump="c-${k}">${label}</button>`).join('')}</div></div>
    <div class="cstats"><table><thead><tr>${c.stats.map(([k]) => `<th>${k}</th>`).join('')}</tr></thead><tbody><tr>${c.stats.map(([, v]) => `<td>${v}</td>`).join('')}</tr></tbody></table>
      <p>Starting stats. +${c.life[0]} life a level, +${c.life[1]} life a point of vitality.</p></div></header>
    ${parts.map(([k, label, body]) => `<section id="c-${k}"><h2 class="csec">${label}</h2>${body}</section>`).join('')}`, c.name);
}

/* ---------- skills, monsters, areas ---------- */
function skillTrees(skills, small) {
  return `<div class="strees${small ? ' small' : ''}">${[0, 1, 2].map(t => {
    const own = skills.filter(s => s.tab[0] === t), at = Object.fromEntries(own.map(s => [s.id, s.tab]));
    const x = c => (c - .5) * 100, y = r => (r - .5) * 100;
    const lines = own.flatMap(s => (s.need || []).filter(n => at[n]).map(n => `<path d="M${x(at[n][2])} ${y(at[n][1])}L${x(s.tab[2])} ${y(s.tab[1])}"/>`)).join('');
    return own.length ? `<section class="stree"><h${small ? 3 : 2}>${esc(own[0].tab[3])}</h${small ? 3 : 2}><div class="sgrid"><svg viewBox="0 0 300 600" preserveAspectRatio="none" aria-hidden="true">${lines}</svg>${own.sort((a, b) => a.tab[1] - b.tab[1] || a.tab[2] - b.tab[2]).map(s =>
      `<a class="snode" href="${href(s.id)}" style="grid-area:${s.tab[1]}/${s.tab[2]}" title="${esc(s.lines[0])}"><b>${esc(s.name)}</b>${small ? '' : `<small>Level ${s.level}</small>`}</a>`).join('')}</div></section>` : '';
  }).join('')}</div>`;
}
function treePage(id, head, rows, title) {
  const skills = rows.filter(r => r.kind === 'skill'), gear = rows.length - skills.length, cls = id.split('/').slice(0, 2).join('/');
  show(`${head}${skillTrees(skills)}${gear ? `<div class="folders" style="margin-top:26px"><a class="folder" href="${cat(cls + '/gear')}">${icon('helm', 22)}<span>${esc(names[cls])} gear</span><span class="count">${gear}</span></a></div>` : ''}`, title);
  total(skills.length, skills.length, 'skills');
}
const RES = ['Physical', 'Magic', 'Fire', 'Lightning', 'Cold', 'Poison'], DIFFS = ['Normal', 'Nightmare', 'Hell'];
function monsterPage(head, rows, title) {
  show(`${head}<div class="tools"><input id="f" type="search" placeholder="Filter this list" aria-label="Filter this list">
    <select id="diff" aria-label="Difficulty">${DIFFS.map((d, i) => `<option value="${i}">${d}</option>`).join('')}</select>
    <select id="imm" aria-label="Immunity"><option value="">Any resistances</option>${RES.map((r, i) => `<option value="${i}">${r} immune</option>`).join('')}<option value="none">No immunities</option></select></div>
    <div class="scroll"><table class="stackable res" id="t"></table></div>`, title);
  $('#diff').value = store.get('diff', 2);
  rows.sort((a, b) => a.name.localeCompare(b.name));
  const draw = () => {
    const f = $('#f').value.toLowerCase(), d = +$('#diff').value, im = $('#imm').value;
    const out = rows.filter(r => `${r.name} ${r.sub} ${(r.aka || []).join(' ')}`.toLowerCase().includes(f) && (im === '' || (im === 'none' ? r.res[d].every(v => v < 100) : r.res[d][im] >= 100)));
    $('#t').innerHTML = `<thead><tr><th>Name</th><th>Type</th>${RES.map(r => `<th class="n">${r}</th>`).join('')}</tr></thead><tbody>${out.map(r =>
      `<tr><td>${name(r)}</td><td data-l="Type">${esc(r.kind === 'boss' ? r.sub : r.type)}</td>${r.res[d].map((v, i) => `<td class="n${v >= 100 ? ' immune' : ''}" data-l="${RES[i]}">${v}%</td>`).join('')}</tr>`).join('')}</tbody>`;
    total(out.length, rows.length, 'monsters');
  };
  main.querySelectorAll('.tools input, .tools select').forEach(el => el.oninput = () => { if (el.id === 'diff') store.set('diff', +el.value); draw(); });
  draw();
}
function areaPage(id, head, rows, title) {
  show(`${head}<div class="tools"><input id="f" type="search" placeholder="Filter this list" aria-label="Filter this list"><select id="sort" aria-label="Sort"><option value="">In game order</option><option value="2">Highest level in Hell</option><option value="name">By name</option></select></div>
    <div class="scroll"><table class="stackable"><thead><tr><th>Area</th><th class="n">Act</th><th class="n">Normal</th><th class="n">Nightmare</th><th class="n">Hell</th><th>Waypoint</th></tr></thead><tbody id="b"></tbody></table></div>`, title);
  const draw = () => {
    const f = $('#f').value.toLowerCase(), by = $('#sort').value;
    const out = rows.filter(r => `${r.name} ${(r.aka || []).join(' ')}`.toLowerCase().includes(f)).sort((a, b) => by === 'name' ? a.name.localeCompare(b.name) : (by ? b.alvl[2] - a.alvl[2] : 0) || a.num - b.num);
    $('#b').innerHTML = out.map(r => `<tr><td>${name(r)}</td><td class="n" data-l="Act">${r.sub.match(/\d/)[0]}</td>${r.alvl.map((v, i) => `<td class="n${v === 85 && i === 2 ? ' top' : ''}" data-l="${DIFFS[i]}">${v || ''}</td>`).join('')}<td data-l="Waypoint">${r.wp ? 'Yes' : ''}</td></tr>`).join('');
    total(out.length, rows.length, 'areas');
  };
  main.querySelectorAll('.tools input, .tools select').forEach(el => el.oninput = draw);
  draw();
}
const grid = t => `<table class="res"><thead><tr>${t.cols.map((c, i) => `<th${i ? ' class="n"' : ''}>${esc(c)}</th>`).join('')}</tr></thead><tbody>${t.rows.map(r =>
  `<tr>${r.map((c, i) => i ? `<td class="n${RES.includes(r[0]) && parseInt(c) >= 100 ? ' immune' : ''}">${esc(c)}</td>` : `<th scope="row">${esc(c)}</th>`).join('')}</tr>`).join('')}</tbody></table>`;
const STEPS = [1, 5, 10, 15, 20, 30, 40];
const skillTable = ls => grid({ cols: ['Level', ...STEPS], rows: ls.map(([a, b, v]) => [(a.replace(/[:\s+]+$/, '') + (a && b.trim() ? (/^[%)]/.test(b) ? ` ${b.trim()}` : ` (${b.trim()})`) : b.trim())).replace(/^./, c => c.toUpperCase()) || 'Bonus', ...STEPS.map(l => v[l - 1])]) });
function skillSlider(ls) {
  const s = $('#slvl'); if (!s) return;
  const draw = () => { const l = +s.value; $('#slab').textContent = `Level ${l}`; $('#slines').innerHTML = ls.map(([a, b, v]) => `<div class="stat">${esc(a + v[l - 1] + b)}</div>`).join(''); };
  s.value = store.get('slvl', 20);
  s.oninput = () => { draw(); store.set('slvl', +s.value); };
  draw();
}

async function entry(id, my) {
  let e;
  try { e = await api(`${mode}/entry/${encodeURIComponent(id)}`); }
  catch (err) {
    if (my !== turn) return;
    const others = err.detail?.modes || [];
    plainTree();
    if (!others.length) return show('<h1>Not found</h1><p class="sub">There is no entry with that address. Try searching for it.</p>', 'Not found');
    const o = await api(`${others[0]}/entry/${encodeURIComponent(id)}`);
    if (my !== turn) return;
    show(`<h1>${esc(o.name)}</h1><p class="sub">This isn't in ${LONG[mode]}.</p><p>${others.map(m => `<button class="btn" data-go="${m}">See it in ${MODES[m]}</button>`).join(' ')}</p>`, o.name);
    return;
  }
  if (my !== turn) return;
  if (e.kind === 'class') return location.replace(href(e.id));
  if (e.kind === 'tool') return e.id === 'tool-attack-speed' ? speedPage(my) : stepsPage(my, e.who);
  if (set.seen) store.set('seen', [{ id: e.id, name: e.name, kind: e.kind, sub: e.sub, type: e.type, runes: e.runes }, ...store.get('seen', []).filter(s => s.id !== id)].slice(0, 8));
  const home = e.cats[0], recipe = e.kind === 'cube' || e.kind === 'craft';
  reveal(home);
  const ref = i => e.refs[i], lines = e.sections.filter(s => s.lines), links = e.sections.filter(s => s.links);
  const first = lines[0]?.title, tables = e.sections.filter(s => s.table), small = tables.length === 1 && tables[0].table.cols.length <= 4;
  const rest = e.sections.filter(s => s.links || (s.table && !small));
  const diff = Object.entries(e.modes).filter(([, v]) => v === 'differs').map(([m]) => m), same = Object.keys(e.modes).filter(m => e.modes[m] === 'same');
  const ings = recipe ? `<h3>Put in the cube</h3><ul class="ings">${e.ings.map(i => `<li><b>${i.qty}</b>${i.id ? name(ref(i.id), 'lk') : esc(i.text)}</li>`).join('')}</ul>${e.out ? `<h3>You get</h3>${name(ref(e.out))}` : ''}` : '';
  show(`${crumbs(home, true)}<div class="entry"><article class="tip"><div class="pic">${pic(e, 68)}</div><h1 class="q-${e.kind}">${esc(e.name)}</h1>
    ${recipe ? '' : `<div class="base">${e.base ? `<a class="lk" href="${href(e.base)}">${esc(e.sub)}</a>` : esc(e.sub || '')}</div>`}${e.runes ? `<div class="runes">${runeChips(e.runes)}</div>` : ''}
    ${e.facts?.length ? `<div class="facts">${e.facts.map(([k, v]) => `<div><span>${esc(k)}:</span> ${esc(v)}</div>`).join('')}</div>` : ''}${ings}
    ${e.desc ? `<p class="desc">${esc(e.desc.replace(/(^|\n\n)./g, c => c.toUpperCase()))}</p>` : ''}
    ${e.levels?.length ? `<label class="slider"><span id="slab"></span><input type="range" id="slvl" min="1" max="40" aria-label="Skill level"></label><div id="slines"></div>` : ''}
    ${small ? grid(tables[0].table) : ''}
    ${lines.map(s => `${s.title === first && s.title === 'Stats' ? '' : `<h3>${esc(s.title)}</h3>`}${s.lines.map(l => `<div class="stat${s.dim ? ' dim' : s.set ? ' set' : ''}">${esc(l)}</div>`).join('')}`).join('')}
    ${e.tags?.length ? `<div class="tags">${e.tags.map(t => `<span class="tag">${esc(t)}</span>`).join('')}</div>` : ''}</article>
    <div class="side">${e.note ? `<p class="note">${esc(e.note)}</p>` : ''}
    ${diff.length ? `<p class="note">Different in ${diff.map(m => `<button type="button" data-go="${m}">${LONG[m]}</button>`).join(' and ')}.</p>` : ''}
    ${e.base ? `<h2>Base Item</h2><div class="links">${link(ref(e.base))}</div>` : ''}
    ${e.hold ? `<p><a class="btn" href="#/speed/${e.id}">Attack speed with this weapon</a></p>` : ''}
    ${e.levels?.length ? `<h2>By Level</h2><div class="scroll">${skillTable(e.levels)}</div><p class="sub">With no points in other skills, so synergies and masteries aren't counted. The hard cap is 20 points; anything above comes from gear.</p>` : ''}
    ${rest.map(s => { if (s.table) return `<h2>${esc(s.title)}</h2><div class="scroll">${grid(s.table)}</div>`;
      const wide = s.title === 'Cube Recipes'; const items = s.links.map(l => link(ref(l))); const cut = items.length > 12 && s.fold ? 12 : items.length;
      return `<h2>${esc(s.title)}${s.links.length > 3 ? ` <span class="count">${s.links.length}</span>` : ''}</h2><div class="links${wide ? ' wide' : ''}">${items.slice(0, cut).join('')}${cut < items.length ? `<div hidden class="rest" data-rest>${items.slice(cut).join('')}</div>` : ''}</div>${cut < items.length ? `<p><button class="btn" type="button" data-all>Show all ${items.length}</button></p>` : ''}`; }).join('')}
    ${e.aka?.length ? `<h2>Also called</h2><p class="sub">${e.aka.map(esc).join(', ')}</p>` : ''}</div></div>`, e.name);
  if (e.levels?.length) skillSlider(e.levels);
}
main.addEventListener('click', ev => {
  const go = ev.target.closest('[data-go]'), all = ev.target.closest('[data-all]');
  if (go) setMode(go.dataset.go);
  const jump = ev.target.closest('[data-jump]');
  if (jump) document.getElementById(jump.dataset.jump).scrollIntoView();
  if (all) { all.parentElement.previousElementSibling.querySelector('[data-rest]').hidden = false; all.parentElement.remove(); }
});

async function search(q, my) {
  const rows = await api(`${mode}/search?q=${encodeURIComponent(q)}`);
  if (my !== turn) return;
  plainTree();
  const qs = q.toLowerCase().split(/[^a-z0-9]+/).filter(w => w.length > 2);
  show(`<div class="head"><h1>“${esc(q)}”</h1><div class="sub">${rows.length ? `${rows.length} ${rows.length === 1 ? 'match' : 'matches'} in ${LONG[mode]}` : ''}</div></div>
    ${rows.length ? `<div class="rows">${rows.map(r => row(r, { q: qs })).join('')}</div>` : `<p class="none">Nothing in ${LONG[mode]} matches. Try a nickname, part of a name, or what it does.</p>`}`, q);
  main.scrollTop = 0;
}

/* ---------- routing ---------- */
async function route() {
  const my = ++turn, [, kind, ...rest] = location.hash.split('/'), arg = rest.join('/');
  let text; try { text = decodeURIComponent(arg); } catch { text = arg; }
  if (kind !== 's') input.value = ''; else if (document.activeElement !== input) input.value = text;
  try {
    if (kind === 'c') await category(text, my);
    else if (kind === 'e') await entry(text, my);
    else if (kind === 'speed') await speedPage(my, text);
    else if (kind === 's' && text) await search(text, my);
    else await home(my);
  } catch (e) {
    if (my !== turn) return;
    plainTree();
    if (e.status === 404) show(`<h1>Nothing here in ${LONG[mode]}</h1><p class="sub">This category is empty in this version of the game. Switch versions ${set.switch ? 'at the top' : 'in settings'}, or pick another from the sidebar.</p>`, 'Nothing here');
    else show('<h1>Can\'t reach Cain</h1><p class="sub">The container may be restarting. Reload in a moment.</p>', 'Offline');
  }
}

/* Back and Forward should find a page the way you left it: filters, opened rows and how far down you were.
   Each history entry gets a key, and what the page looked like is kept under it while the tab is open. */
const views = new Map();
let view;
const mark = () => { if (!history.state?.k) history.replaceState({ k: Math.random().toString(36).slice(2) }, ''); return history.state.k; };
function keep() {
  const head = [...main.querySelectorAll('th [data-s]')].find(b => b.closest('th').ariaSort);
  views.set(view, {
    top: main.scrollTop,
    fields: [...main.querySelectorAll('.tools input, .tools select')].filter(el => el.id).map(el => [el.id, el.value]),
    sort: head && [head.dataset.s, head.closest('th').ariaSort],
    open: [...main.querySelectorAll('[data-more][aria-expanded="true"]')].map(b => b.getAttribute('aria-label')),
    all: [...main.querySelectorAll('[data-rest]')].map(el => !el.hidden),
  });
}
function putBack(v) {
  for (const [id, value] of v.fields) {
    const el = document.getElementById(id);
    if (el && el.value !== value) { el.value = value; el.dispatchEvent(new Event('input')); }
  }
  if (v.sort) for (let i = 0; i < 2; i++) {  // a press sorts by the column, a second one turns it around
    const b = main.querySelector(`th [data-s="${v.sort[0]}"]`);
    if (b && b.closest('th').ariaSort !== v.sort[1]) b.click();
  }
  main.querySelectorAll('[data-more]').forEach(b => { if (v.open.includes(b.getAttribute('aria-label')) !== (b.getAttribute('aria-expanded') === 'true')) b.click(); });
  [...main.querySelectorAll('[data-rest]')].forEach((el, i) => { if (v.all[i] && el.hidden) el.parentElement.nextElementSibling?.querySelector('[data-all]')?.click(); });
  document.activeElement?.closest?.('#main') && document.activeElement.blur();
  main.scrollTop = v.top;
}
window.addEventListener('hashchange', async () => {
  closeNav();
  if (view) keep();
  const key = view = mark(), before = views.get(key);
  main.scrollTop = 0;
  await route();
  if (before && key === view) putBack(before);
});
let timer;
input.oninput = () => { clearTimeout(timer); timer = setTimeout(() => {
  const q = input.value.trim(), on = location.hash.startsWith('#/s/');
  if (!q) { if (on) { history.replaceState(history.state, '', '#/'); route(); } return; }
  if (on) history.replaceState(history.state, '', `#/s/${encodeURIComponent(q)}`);
  else { keep(); history.pushState(null, '', `#/s/${encodeURIComponent(q)}`); view = mark(); }
  route();
}, 110); };
$('#searchForm').onsubmit = async ev => {
  ev.preventDefault(); clearTimeout(timer);
  const q = input.value.trim(); if (!q) return;
  const best = await api(`${mode}/search?q=${encodeURIComponent(q)}&limit=1`);
  input.blur();
  if (best[0]) location.hash = href(best[0].id);
};
$('#searchClear').onclick = () => { input.value = ''; input.oninput(); input.focus(); };
document.addEventListener('keydown', ev => {
  if ($('#settings').open) return;
  const step = { ArrowDown: 1, ArrowUp: -1 }[ev.key];
  if (step && location.hash.startsWith('#/s/')) {
    const found = [...main.querySelectorAll('.rows .row-name')], at = found.indexOf(document.activeElement);
    if (at >= 0 || (document.activeElement === input && step > 0 && found.length)) {
      ev.preventDefault();
      at + step < 0 ? input.focus() : found[Math.min(at + step, found.length - 1)].focus();
    }
  }
  if (ev.key === '/' && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) { ev.preventDefault(); input.focus(); input.select(); }
  if (ev.key === 'Escape') { closeNav(); if (document.activeElement === input) input.blur(); }
});
(async () => {
  applySettings(); drawSettings();
  try { meta = await api('meta'); } catch { return show('<h1>Can\'t reach Cain</h1><p class="sub">The container may be restarting. Reload in a moment.</p>'); }
  view = mark();
  await setMode(MODES[store.get('mode')] ? store.get('mode') : meta.default_mode);
})();
