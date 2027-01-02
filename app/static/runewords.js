/* The runewords page: every runeword with its stones, and one place for all the filters. */
'use strict';
const GROUP = { Circlet: 'Helm', 'Druid Pelt': 'Helm', 'Barbarian Helm': 'Helm', 'Amazon Bow': 'Bow', 'Amazon Spear': 'Spear' };
const FITS = ['Sword', 'Axe', 'Mace', 'Club', 'Hammer', 'Scepter', 'Polearm', 'Spear', 'Dagger', 'Claw', 'Staff', 'Wand', 'Orb', 'Bow', 'Crossbow', 'Body Armor', 'Helm', 'Shield', 'Paladin Shield', 'Necromancer Head', 'Grimoire'];
const STATS = {
  'All skills': /to All Skills/, 'Cast rate': /Faster Cast Rate/, 'Attack speed': /Increased Attack Speed/, Resistances: /Resist(ances)? \+|All Resistances/, 'Hit recovery': /Faster Hit Recovery/, 'Run speed': /Faster Run/,
  'Magic find': /Magic Items/, 'Gold find': /Gold from Monsters/, Aura: /Aura When Equipped/, 'Crushing blow': /Crushing Blow/, 'Deadly strike': /Deadly Strike/, 'Open wounds': /Open Wounds/,
  'Life steal': /Life Stolen/, 'Mana steal': /Mana Stolen/, "Can't be frozen": /Cannot Be Frozen/i, 'Casts a spell': /Chance to cast/i,
};
const runeNum = {};
/* One chipped stone, narrower at the top. */
const SHAPE = 'M13 2L33 3L38 8L41 22L46 43L42 50L10 50L2 45L5 31L10 9Z';
/* A rune as a carved stone. Shows your own picture instead when one was added to the pictures folder. */
function stone(id, num = runeNum[id], tag = 'a') {
  const n = runeName(id);
  return `<${tag} class="stone len${n.length}" ${tag === 'a' ? `href="${href(id)}"` : 'type="button" data-rune="' + id + '" aria-pressed="' + have.has(id) + '"'} title="${n} Rune"><svg viewBox="0 0 48 52" preserveAspectRatio="none" aria-hidden="true"><path d="${SHAPE}"/></svg><b>${n}</b>${meta.images ? `<img src="/api/image/${id}" alt="">` : ''}</${tag}>`;
}
const picked = { text: '', sockets: new Set(), fits: new Set(), stats: new Set(), level: 0 };

async function runewordsPage(head, rows, title) {
  const my = turn, runes = (await api(`${mode}/list/runes`)).sort((a, b) => a.num - b.num);
  if (my !== turn) return;
  runes.forEach(r => runeNum[r.id] = r.num);
  rows.forEach(r => { r.can = new Set(r.fits.map(f => GROUP[f] || f)); r.all = [...r.lines, ...r.extra]; r.text = `${r.name} ${r.type} ${(r.aka || []).join(' ')} ${r.all.join(' ')}`.toLowerCase(); });
  const levels = rows.map(r => r.level), low = Math.min(...levels), top = Math.max(...levels), wide = matchMedia('(min-width: 1181px)').matches;
  const socks = [...new Set(rows.map(r => r.sock))].sort(), fits = FITS.filter(f => rows.some(r => r.can.has(f)));
  picked.sockets.forEach(s => socks.includes(s) || picked.sockets.delete(s)); picked.fits.forEach(f => fits.includes(f) || picked.fits.delete(f));
  let by = store.get('rwsort', 'level'), all = store.get('runemode', 'have') === 'have';
  show(`${head}<div class="rwords"><details class="filters" id="filters"${wide ? ' open' : ''}><summary>Filters</summary>
      <input id="f" type="search" placeholder="Name or stat" aria-label="Name or stat">
      <h2>Runes</h2><div class="modes" id="how" role="group" aria-label="How runes filter"><button type="button" data-how="have">I have these</button><button type="button" data-how="uses">Uses these</button></div><div class="stones" id="pick"></div>
      <h2>Sockets</h2><div class="picks" data-set="sockets">${socks.map(s => chip(s, s)).join('')}</div>
      <h2><label for="lvl">Level</label><output id="lvlout"></output></h2><input id="lvl" type="range" min="${low}" max="${top}" value="${picked.level || top}">
      <h2>Goes in</h2><div class="picks" data-set="fits">${fits.map(f => chip(f, f)).join('')}</div>
      <h2>Has</h2><div class="picks" data-set="stats">${Object.keys(STATS).map(s => chip(s, s)).join('')}</div></details>
    <div><div class="rwhits"><span id="hits" aria-live="polite"></span><button class="btn" id="wipe" type="button">Clear filters</button></div>
      <div class="rwhead"><button type="button" data-by="name">Runeword</button><span>Runes</span><span>Goes in</span><button type="button" data-by="level">Level</button><span></span></div><div id="rows"></div></div></div>`, title);
  function chip(v, label) { return `<button class="chip" type="button" data-v="${esc(v)}">${esc(label)}</button>`; }
  const f = $('#f'), lvl = $('#lvl'), pick = $('#pick');
  f.value = picked.text;
  pick.innerHTML = runes.map(r => stone(r.id, r.num, 'button')).join('');
  const draw = () => {
    const words = picked.text.toLowerCase().split(/\s+/).filter(Boolean), max = picked.level || top;
    const out = rows.filter(r => words.every(w => r.text.includes(w)) && r.level <= max && (!picked.sockets.size || picked.sockets.has(r.sock)) && (!picked.fits.size || [...picked.fits].some(x => r.can.has(x)))
      && [...picked.stats].every(s => r.all.some(l => STATS[s].test(l))) && (!have.size || (all ? r.runes.every(x => have.has(x)) : [...have].every(x => r.runes.includes(x)))));
    out.sort((a, b) => (by === 'level' ? a.level - b.level : 0) || a.name.localeCompare(b.name));
    main.querySelectorAll('[data-set] .chip').forEach(b => { const s = b.parentElement.dataset.set; b.setAttribute('aria-pressed', picked[s].has(s === 'sockets' ? +b.dataset.v : b.dataset.v)); });
    main.querySelectorAll('[data-by]').forEach(b => b.setAttribute('aria-pressed', b.dataset.by === by));
    main.querySelectorAll('[data-how]').forEach(b => { b.setAttribute('aria-pressed', (b.dataset.how === 'have') === all); b.setAttribute('aria-checked', (b.dataset.how === 'have') === all); });
    pick.classList.toggle('idle', !have.size); pick.querySelectorAll('.stone').forEach(b => b.setAttribute('aria-pressed', have.has(b.dataset.rune)));
    $('#lvlout').textContent = max === top ? 'Any' : `Up to ${max}`;
    const on = have.size + picked.sockets.size + picked.fits.size + picked.stats.size + (picked.text ? 1 : 0) + (max < top ? 1 : 0);
    $('#wipe').hidden = !on; $('#filters summary').textContent = on ? `Filters (${on})` : 'Filters';
    $('#hits').textContent = out.length === rows.length ? `${rows.length} runewords` : `${out.length} of ${rows.length} runewords`;
    $('#rows').innerHTML = out.map(r => `<div class="rword">${name(r)}<div class="stones">${r.runes.map(x => stone(x)).join('')}</div><span class="fit">${esc(r.type)}${(r.tags || []).map(t => ` <span class="tag">${esc(t)}</span>`).join('')}</span><span class="lv">${r.level}</span>
      <button class="btn" type="button" data-more aria-expanded="${set.stats}" aria-label="Stats for ${esc(r.name)}">${set.stats ? 'Hide' : 'View'}</button><div class="more"${set.stats ? '' : ' hidden'}>${r.lines.map(l => `<div class="stat">${esc(l)}</div>`).join('')}${r.extra.map(l => `<div class="extra">${esc(l)}</div>`).join('')}</div></div>`).join('')
      || `<p class="none">No runeword matches all of that.${have.size && all ? ' Add more runes, or switch to “Uses these”.' : ''}</p>`;
  };
  f.oninput = () => { picked.text = f.value; draw(); };
  lvl.oninput = () => { picked.level = +lvl.value === top ? 0 : +lvl.value; draw(); };
  main.querySelector('.rwords').onclick = ev => {
    const b = ev.target.closest('button'); if (!b) return;
    const { rune, v, by: sort, how } = b.dataset, group = b.parentElement.dataset.set;
    if (rune) { have.delete(rune) || have.add(rune); store.set('runes', [...have]); }
    else if (group) { const x = group === 'sockets' ? +v : v; picked[group].delete(x) || picked[group].add(x); }
    else if (sort) store.set('rwsort', by = sort);
    else if (how) store.set('runemode', (all = how === 'have') ? 'have' : 'uses');
    else if (b.id === 'wipe') { have.clear(); store.set('runes', []); picked.sockets.clear(); picked.fits.clear(); picked.stats.clear(); picked.text = f.value = ''; picked.level = 0; lvl.value = top; }
    else return;
    draw();
  };
  draw();
}
