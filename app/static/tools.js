/* The two calculator pages. The attack speed maths is in speed.js, the numbers behind it in data/speed.json. */
'use strict';
let speedData;
const speedNeeds = async () => speedData ??= await api('speed');
const CLASSIC = ['Amazon', 'Barbarian', 'Necromancer', 'Paladin', 'Sorceress', 'Rogue Scout', 'Desert Mercenary', 'Iron Wolf'];
const inMode = who => mode === 'classic' ? CLASSIC.includes(who) : who !== 'Warlock' || mode === 'rotw';
const MERCS = { 'Rogue Scout': 'Rogue Scout (Act 1)', 'Desert Mercenary': 'Desert Mercenary (Act 2)', 'Iron Wolf': 'Iron Wolf (Act 3)', 'Barbarian Mercenary': 'Barbarian (Act 5)' };
const whoList = keys => { const ks = keys.filter(inMode).sort(), one = k => `<option value="${k}">${MERCS[k] || k}</option>`; return ks.filter(k => !MERCS[k]).map(one).join('') + `<optgroup label="Mercenaries">${Object.keys(MERCS).filter(k => ks.includes(k)).map(one).join('')}</optgroup>`; };
const field = (label, control, cls = '') => `<label class="field ${cls}"><span>${label}</span>${control}</label>`;
const number = (id, value, max) => `<input id="${id}" type="number" inputmode="numeric" min="0" max="${max}" value="${value || ''}" placeholder="0">`;
const amount = (el, max) => Math.max(0, Math.min(max, Math.trunc(+el.value) || 0));

/* ---------- attack speed ---------- */
async function speedPage(my, weapon) {
  const at = mode, [data, all] = await Promise.all([speedNeeds(), api(`${mode}/weapons`)]);
  if (my !== turn || at !== mode) return;
  reveal('tools/speed');
  const s = { who: 'Paladin', form: '', skill: 'zeal', weapon: 'base-phase-blade', second: '', gearIas: 0, weaponIas: 0, secondIas: 0, buffs: {}, ...store.get('speed', {}) };
  const byId = Object.fromEntries(all.map(w => [w.id, w]));
  const full = () => ({ ...s, mode, data, weapon: byId[s.weapon] || null, second: byId[s.second] || null });
  if (weapon && byId[weapon]) {  // arrived from a weapon's page: keep the class if it can use it, otherwise pick one that can
    s.weapon = weapon; s.second = '';
    const w = byId[weapon], can = who => Speed.fits({ ...full(), who, form: '', skill: 'normal' }, w);
    if (!inMode(s.who) || !can(s.who)) s.who = w.only || (w.grip === 'bow' || w.grip === 'xbw' ? 'Amazon' : 'Barbarian');
    if (!Speed.skillsFor(full()).some(k => k.id === s.skill) || !Speed.fits(full(), w)) { s.form = ''; s.skill = 'normal'; }
  }
  show(`${crumbs('tools/speed')}<div class="head"><h1>Attack Speed</h1><div class="sub">The game runs at 25 frames a second and an attack always takes whole frames, so speed only helps when it reaches the next step.</div></div>
    <div class="calc"><form class="panel" id="sform"></form><div id="sout" aria-live="polite"></div></div>`, 'Attack Speed');
  const form = $('#sform'), out = $('#sout');

  const weapons = second => {
    const groups = {};
    all.filter(w => Speed.fits(full(), w, second)).sort((a, b) => a.name.localeCompare(b.name)).forEach(w => (groups[w.type] ??= []).push(w));
    return groups;
  };
  const picker = (id, groups, none) => `<select id="${id}">${none ? `<option value="">${none}</option>` : ''}${Object.keys(groups).sort().map(g => `<optgroup label="${esc(g)}">${groups[g].map(w => `<option value="${w.id}">${esc(w.name)} [${w.wsm}]</option>`).join('')}</optgroup>`).join('')}</select>`;
  function draw() {
    if (!inMode(s.who) || !data.classes[s.who]) s.who = 'Paladin';
    const forms = Speed.forms(full()); if (!forms.includes(s.form)) s.form = '';
    const skills = Speed.skillsFor(full()); if (!skills.some(k => k.id === s.skill)) s.skill = s.form === 'wolf' && s.who === 'Druid' ? 'fury' : 'normal';
    const sk = Speed.SKILLS[s.skill], groups = weapons(), ids = Object.values(groups).flat().map(w => w.id);
    const bare = sk.grips.includes('hth') && data.classes[s.who].hth && s.skill !== 'smite';
    if (!(ids.includes(s.weapon) || (bare && s.weapon === ''))) s.weapon = ['base-phase-blade', 'base-hydra-bow', 'base-matriarchal-bow', 'base-runic-talons', 'base-colossus-voulge', 'base-short-sword', 'base-short-bow', 'base-spear', 'base-javelin'].find(i => ids.includes(i)) || ids[0];
    const seconds = sk.two && s.weapon && (['Assassin'].includes(s.who) || ['1hs', '1ht'].includes(byId[s.weapon].grip) || byId[s.weapon].either) ? weapons(true) : null, ids2 = seconds ? Object.values(seconds).flat().map(w => w.id) : [];
    if (!ids2.includes(s.second)) s.second = sk.two === 'must' ? (ids2.includes(s.weapon) ? s.weapon : ids2[0]) : '';
    const c = full(), buffs = Object.entries(Speed.BUFFS).filter(([, b]) => Speed.usable(b, c) && inMode(b.who?.[0] || s.who)), swap = c.weapon?.either && ['Barbarian', 'Barbarian Mercenary'].includes(s.who) && !s.second && s.skill !== 'whirlwind' && s.who === 'Barbarian';
    form.innerHTML = `${field('Character', `<select id="who">${whoList(Object.keys(data.classes))}</select>`)}
      ${forms.length > 1 ? field('Form', `<select id="form">${forms.map(f => `<option value="${f}">${Speed.FORMS[f].name}</option>`).join('')}</select>`) : ''}
      ${field('Attack', `<select id="skill">${skills.map(k => `<option value="${k.id}">${esc(k.name)}</option>`).join('')}</select>`)}
      ${field(s.second ? 'First weapon' : 'Weapon', picker('weapon', groups, bare ? 'No weapon' : ''))}
      ${swap ? `<label class="check"><input type="checkbox" id="onehand"${s.onehand ? ' checked' : ''}>Held in one hand</label>` : ''}
      ${seconds ? field('Second weapon', picker('second', seconds, sk.two === 'must' ? '' : 'None')) : ''}
      ${s.second ? field('IAS on first weapon', number('weaponIas', s.weaponIas, 200), 'half') + field('IAS on second weapon', number('secondIas', s.secondIas, 200), 'half') : ''}
      ${field(s.second ? 'IAS on everything else' : 'Total IAS, weapon included', number('gearIas', s.gearIas, 400))}
      <h2>Skill levels</h2>${buffs.filter(([, b]) => !b.slow).map(([k, b]) => field(k === 'own' ? sk.name : b.name, number(`b-${k}`, s.buffs[k], 60), 'half')).join('')}
      <details${s.decrepify || s.chilled || s.buffs.holyfreeze ? ' open' : ''}><summary>Slowed by</summary><div class="slows"><label class="check"><input type="checkbox" id="decrepify"${s.decrepify ? ' checked' : ''}>Decrepify</label><label class="check"><input type="checkbox" id="chilled"${s.chilled ? ' checked' : ''}>Chilled</label>
      ${field('Holy Freeze level', number('b-holyfreeze', s.buffs.holyfreeze, 60))}</div></details>`;
    for (const k of ['who', 'form', 'skill', 'weapon', 'second']) if (form.querySelector('#' + k)) form.querySelector('#' + k).value = s[k];
    result();
  }
  function result() {
    store.set('speed', { ...s, data: undefined });
    const c = full(), sk = Speed.SKILLS[s.skill], ias = +s.gearIas || 0, now = Speed.attack(c), steps = Speed.steps(c), i = steps.findLastIndex(x => x.ias <= ias), next = steps[i + 1];
    const rate = r => (25 / r.perHit).toFixed(r.perHit < 25 ? 1 : 2), unit = sk.kind === 'set' ? 'uses a second' : 'hits a second';
    const what = s.second ? 'IAS on everything else' : 'Total IAS';
    const [lead, tail] = now.text.split(', last hit ');
    out.innerHTML = `<div class="result"><b>${esc(lead)}</b> <span>${lead === '1' ? 'frame' : 'frames'}</span><small>${rate(now)} ${unit}${tail ? `, then a last hit of ${tail} frames` : ''}</small></div>
      <p class="hint">${next ? `<b>${next.ias - ias}% more IAS</b> gets you to the next step, at ${next.ias}%.` : 'This is as fast as it gets with this setup.'}${i > 0 && ias > steps[i].ias ? ` You could drop ${ias - steps[i].ias}% and be just as fast.` : ''}</p>
      <div class="scroll"><table class="steps"><thead><tr><th class="n">${what}</th><th>Frames</th><th class="n">${unit.replace(/^./, x => x.toUpperCase())}</th></tr></thead><tbody>${steps.map((x, k) => `<tr${k === i ? ' class="now" aria-current="true"' : ''}><td class="n">${x.ias}%</td><td>${esc(x.text)}</td><td class="n">${rate(x)}</td></tr>`).join('')}</tbody></table></div>
      ${notes(c, sk).map(n => `<p class="note">${n}</p>`).join('')}`;
  }
  form.onsubmit = ev => ev.preventDefault();
  form.oninput = ev => {
    const t = ev.target;
    if (t.type === 'number') { const v = amount(t, +t.max); if (t.id.startsWith('b-')) s.buffs[t.id.slice(2)] = v; else s[t.id] = v; result(); return; }
    if (t.type === 'checkbox') { s[t.id] = t.checked; result(); return; }
    s[t.id] = t.value; draw(); form.querySelector('#' + t.id)?.focus();
  };
  draw();
}
function notes(c, sk) {
  const n = [];
  if (c.skill === 'normal') n.push(c.form ? 'Also covers Feral Rage, Maul and any other skill without its own entry.' : 'Also covers skills that use the ordinary swing or shot, like Berserk, Concentrate, Vengeance, Sacrifice and most bow skills.');
  if (sk.average) n.push('Both weapons are averaged here. Resurrected doesn\'t always switch to the second weapon\'s stats at the right moment, so with two different weapons the real speed can be a little off.');
  if (sk.kind === 'spin') n.push('The first two hits always land on frames 4 and 8. After that Whirlwind hits this often.');
  if (c.skill === 'frenzy') n.push('Enter your Frenzy level to count the speed it gives with a full charge.');
  if (c.data.classes[c.who].merc) n.push('Mercenaries can use Fanaticism and slows like you do, but their skills don\'t get the hidden slowdown that yours do.');
  if (c.who === 'Warlock') n.push('Warlock timings are newer and less tested than the rest.');
  return n;
}

/* ---------- cast rate, hit recovery and block ---------- */
const KINDS = [['Faster Cast Rate', 'fcr'], ['Faster Hit Recovery', 'fhr'], ['Faster Block Rate', 'fbr']];
async function stepsPage(my, pick) {
  const at = mode, data = await speedNeeds();
  if (my !== turn || at !== mode) return;
  reveal('tools/breakpoints');
  const s = { who: 'Sorceress', ...store.get('steps', {}) };
  if (pick) s.who = pick;
  if (!inMode(s.who) || !data.breakpoints[s.who]) s.who = 'Sorceress';
  show(`${crumbs('tools/breakpoints')}<div class="head"><h1>Breakpoints</h1><div class="sub">Cast rate, hit recovery and block rate only help when they reach the next step. Anything in between does nothing.</div></div>
    <div class="tools"><select id="who" aria-label="Character">${whoList(Object.keys(data.breakpoints))}</select><span id="nums" class="nums"></span></div><div class="bps" id="bps"></div>`, 'Breakpoints');
  $('#who').value = s.who;
  const tables = () => data.breakpoints[s.who];
  const draw = () => {
    $('#nums').innerHTML = KINDS.filter(([k]) => tables().some(t => t[0].startsWith(k))).map(([k, id]) => `<label>Your ${id.toUpperCase()} ${number(id, s[id], 700)}</label>`).join('');
    paint();
  };
  const paint = () => {
    store.set('steps', s);
    $('#bps').innerHTML = tables().map(([title, top, list]) => {
      const [kind, id] = KINDS.find(([k]) => title.startsWith(k)), have = s[id] || 0, rows = [0, ...list], i = rows.findLastIndex(v => v <= have), next = rows[i + 1], rest = title.slice(kind.length + 2);
      return `<section><h2>${kind}${rest ? `<small>${esc(rest.replace(/^./, c => c.toUpperCase()))}</small>` : ''}</h2><p class="hint">${next === undefined ? 'As fast as it gets.' : have ? `<b>${next - have}% more</b> for the next step.` : `First step at ${next}%.`}</p>
        <table class="steps"><thead><tr><th class="n">${id.toUpperCase()}</th><th class="n">Frames</th></tr></thead><tbody>${rows.map((v, k) => `<tr${have && k === i ? ' class="now" aria-current="true"' : ''}><td class="n">${v}%</td><td class="n">${top - k}</td></tr>`).join('')}</tbody></table></section>`;
    }).join('');
  };
  $('#who').oninput = ev => { s.who = ev.target.value; draw(); };
  $('#nums').oninput = ev => { s[ev.target.id] = amount(ev.target, 700); paint(); };
  draw();
}
