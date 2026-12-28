/* The attack speed engine. No page code in here, so the tests can run it on its own.
   The game runs at 25 frames a second and an attack always takes whole frames, which is why speed moves in steps. */
(function (root) {
  'use strict';
  const cut = Math.trunc;
  const gear = v => cut(120 * v / (120 + v));                                       // diminishing returns on item speed
  const curve = (from, to) => l => l ? from + cut((to - from) * cut(110 * l / (l + 6)) / 100) : 0;  // ...and on most skills
  const MELEE = ['1hs', '1ht', '2hs', '2ht', 'stf', 'ht1'], ANY = [...MELEE, 'hth', 'bow', 'xbw'], ONE = ['1hs', '1ht'];
  const HEROES = ['Amazon', 'Assassin', 'Barbarian', 'Druid', 'Necromancer', 'Paladin', 'Sorceress', 'Warlock'];
  const BUFFS = {
    fanaticism: { name: 'Fanaticism', speed: curve(10, 40) },
    burst: { name: 'Burst of Speed', speed: curve(15, 60), who: ['Assassin'] },
    werewolf: { name: 'Werewolf', speed: curve(10, 80), form: 'wolf' },
    maul: { name: 'Maul', speed: l => l ? 3 * (cut(l / 2) + 3) : 0, form: 'bear' },
    frenzy: { name: 'Frenzy', speed: curve(0, 50), who: ['Barbarian', 'Barbarian Mercenary'] },
    purge: { name: 'Hex: Purge', speed: l => l ? Math.min(30, 9 + l) : 0, who: ['Warlock'] },
    own: { name: 'Skill level', speed: curve(10, 30), skills: ['cleave', 'mirrored'] },
    holyfreeze: { name: 'Holy Freeze', speed: l => l ? -Math.min(50, curve(25, 60)(l)) : 0, slow: true },
  };
  // kind: plain = one swing. chain = several swings that cut each other short. set = a fixed sequence of frames.
  const SKILLS = {
    normal: { name: 'Normal attack', kind: 'plain', grips: ANY },
    throw: { name: 'Throw', kind: 'plain', who: HEROES, grips: ONE, thrown: true },
    zeal: { name: 'Zeal', kind: 'chain', who: HEROES, classic: ['Paladin'], grips: MELEE, repeat: 1, keep: 0 },
    smite: { name: 'Smite', kind: 'plain', who: ['Paladin'], grips: [...ONE, 'hth'], length: 12 },
    strafe: { name: 'Strafe', kind: 'chain', who: ['Amazon'], grips: ['bow', 'xbw'], repeat: 4, keep: 50 },
    fend: { name: 'Fend', kind: 'chain', who: ['Amazon'], grips: ['1ht', '2ht'], repeat: 4, keep: 70, spear: true },
    jab: { name: 'Jab', kind: 'set', who: ['Amazon', 'Desert Mercenary'], grips: ['1ht', '2ht', 'stf'], lengths: { '1ht': 18, '2ht': 21 }, merc: 14, spear: true },
    impale: { name: 'Impale', kind: 'set', who: ['Amazon'], grips: ['1ht', '2ht'], lengths: { '1ht': 21, '2ht': 24 }, bonus: 30, spear: true },
    claws: { name: 'Fists of Fire, Claws of Thunder, Blades of Ice', kind: 'set', who: ['Assassin'], grips: ['ht1'], length: 12, twin: 16, two: 'may' },
    dragonclaw: { name: 'Dragon Claw', kind: 'set', who: ['Assassin'], grips: ['ht1'], length: 16, two: 'must', average: true },
    talon: { name: 'Dragon Talon', kind: 'chain', who: ['Assassin'], grips: ANY, repeat: 1, keep: 0, act: 4, length: 13, speed: 256 },
    tail: { name: 'Dragon Tail', kind: 'plain', who: ['Assassin'], grips: ANY, length: 13, bonus: -40, speed: 256 },
    traps: { name: 'Laying traps', kind: 'plain', who: ['Assassin'], grips: ANY, length: 8, speed: 128 },
    frenzy: { name: 'Frenzy', kind: 'set', who: ['Barbarian', 'Barbarian Mercenary'], grips: [...ONE, '2hs'], length: 17, two: 'must', average: true },
    doubleswing: { name: 'Double Swing', kind: 'set', who: ['Barbarian'], grips: [...ONE, '2hs'], length: 17, bonus: 50, two: 'must', average: true },
    doublethrow: { name: 'Double Throw', kind: 'set', who: ['Barbarian'], grips: ONE, length: 12, two: 'must', average: true, thrown: true },
    whirlwind: { name: 'Whirlwind', kind: 'spin', who: ['Barbarian', 'Assassin'], grips: MELEE, two: 'may' },
    cleave: { name: 'Cleave', kind: 'set', who: ['Warlock'], grips: MELEE, lengths: { '1hs': 16, '1ht': 16, '2hs': 18, '2ht': 20, stf: 22 } },
    mirrored: { name: 'Mirrored Blades', kind: 'set', who: ['Warlock'], grips: [...MELEE, 'bow', 'xbw'], lengths: { '1hs': 16, '1ht': 16, '2hs': 19, '2ht': 21, stf: 17, bow: 18, xbw: 18 } },
    fury: { name: 'Fury', kind: 'chain', form: 'wolf', who: ['Druid'], grips: ANY, repeat: 3, keep: 30, first: 7, last: 13 },
    hunger: { name: 'Rabies, Hunger', kind: 'plain', form: 'wolf', who: ['Druid'], grips: ANY, length: 10 },
    hungerbear: { name: 'Hunger', kind: 'plain', form: 'bear', who: ['Druid'], grips: ANY, length: 10 },
  };
  const FORMS = { '': { name: 'Human' }, wolf: { name: 'Werewolf', length: 13, last: 9 }, bear: { name: 'Werebear', length: 12, last: 10 } };
  const LOW = -85, HIGH = 75, HIGH_FORM = 150;

  function speedFrom(c) {  // everything except items and the weapon itself
    let s = 0;
    for (const [k, b] of Object.entries(BUFFS)) if (usable(b, c, k)) s += b.speed(+(c.buffs || {})[k] || 0);
    if (c.decrepify) s -= 50;
    if (c.chilled) s -= 50;
    const sk = SKILLS[c.skill];
    if (!c.data.classes[c.who].merc) s += (sk.kind === 'set' ? -30 : 0) + (sk.bonus || 0);
    return s;
  }
  function usable(b, c) {
    return (!b.who || b.who.includes(c.who)) && (!b.form || b.form === (c.form || '')) && (!b.skills || b.skills.includes(c.skill));
  }
  const grip = (c, w) => !w ? 'hth' : w.either && (c.who === 'Barbarian' || c.who === 'Barbarian Mercenary') && (c.onehand || c.second || c.skill === 'whirlwind') ? '1hs' : w.grip;

  /* c: { data, who, form, skill, weapon, weaponIas, second, secondIas, onehand, gearIas, buffs, decrepify, chilled }  ->  { eias, swings: [frames...], perHit, text } */
  function attack(c) {
    const sk = SKILLS[c.skill], form = c.form ? FORMS[c.form] : null, two = c.second && sk.two, base = speedFrom(c), items = +c.gearIas || 0;
    const swing = (w, ias) => {
      const g = grip(c, w), cls = c.data.classes[c.who], human = cls[g][0];
      let eias;
      if (two && sk.average) eias = cut(base - (c.weapon.wsm + c.second.wsm) / 2 + (gear(items + (+c.weaponIas || 0)) + gear(items + (+c.secondIas || 0))) / 2);
      else eias = base - (w ? w.wsm : 0) + gear(items + (+ias || 0));
      const pct = Math.max(LOW, Math.min(form ? HIGH_FORM : HIGH, eias));
      const one = (length, rate, act) => {
        let from = 0;
        if ((c.who === 'Amazon' || c.who === 'Sorceress') && ['normal', 'fend', 'zeal'].includes(c.skill) && !['bow', 'xbw'].includes(g)) from = g === 'hth' ? 1 : 2;
        const step = form ? cut((rate + cut(rate * pct / 100)) * form.length / human) : cut(rate * (100 + pct) / 100);
        const up = (n) => Math.ceil(256 * n / step);
        if (sk.kind === 'spin') return [cut(256 * (act - from) / step)];
        if (sk.kind !== 'chain') return [up(length - from) - (sk.kind === 'set' ? 0 : 1)];
        const first = sk.first || sk.act || act, last = sk.last || (form ? form.last : sk.length || human);
        const out = [up(first - from) - (c.skill === 'fury' ? 1 : 0)];
        let back = from;
        for (let i = 0; i < sk.repeat; i++) {
          if (sk.repeat === 4 && i === 3) out.odd = up(last - back) - 1;  // the closing hit after an odd number of hits
          back = cut(cut((256 * back + step * out[i]) / 256) * sk.keep / 100); out.push(up(first - back));
        }
        out.push(up(last - back) - 1);
        return out;
      };
      const rate = sk.speed || (g === 'ht1' && sk.kind !== 'set' ? 208 : 256), act = cls.act[g];
      const length = form ? sk.length || form.length : c.data.classes[c.who].merc && sk.merc ? sk.merc : two && sk.twin ? sk.twin : sk.thrown && !sk.length ? cls.throw : sk.length || (sk.lengths || {})[g] || human;
      const runs = [one(length, rate, act)];
      if (!form && c.skill === 'normal' && cls[g][1]) runs.push(one(cls[g][1], g === 'ht1' ? 227 : rate, act));  // two alternating swings of different length
      return { eias, runs };
    };
    const a = swing(c.weapon, c.weaponIas), runs = a.runs;
    if (sk.kind === 'spin') {
      const b = two ? swing(c.second, c.secondIas).runs[0][0] : runs[0][0], n = Math.ceil((runs[0][0] + b) / 2);
      return { eias: a.eias, perHit: n, text: `${n}` };
    }
    if (sk.kind === 'chain') {
      const r = runs[0];
      if (c.skill === 'zeal' || c.skill === 'talon') return { eias: a.eias, perHit: r[0], last: r[r.length - 1], text: `${r[0]}, last hit ${r[r.length - 1]}`, hits: r };
      if (c.skill === 'fury') return { eias: a.eias, perHit: r.reduce((x, y) => x + y) / r.length, text: r.join(' + '), hits: r };
      const mid = (r[3] + r[4]) / 2, last = r.odd === r[5] ? r[5] : `${Math.min(r.odd, r[5])} or ${Math.max(r.odd, r[5])}`;  // settles into a two-beat rhythm
      return { eias: a.eias, perHit: mid, text: `${r[3] === r[4] ? r[3] : `${Math.min(r[3], r[4])} and ${Math.max(r[3], r[4])} in turn`}, last hit ${last}`, hits: r };
    }
    const flat = runs.map(r => r[0]);
    return { eias: a.eias, perHit: flat.reduce((x, y) => x + y) / flat.length, text: [...new Set(flat)].join(' and ') + (new Set(flat).size > 1 ? ' in turn' : ''), hits: flat };
  }

  /* Every step you can reach by adding speed on the rest of your gear. */
  function steps(c, top = 250) {
    const out = [];
    for (let v = 0; v <= top; v++) {
      const r = attack({ ...c, gearIas: v });
      if (!out.length || out[out.length - 1].text !== r.text) out.push({ ias: v, ...r });
    }
    return out;
  }
  function skillsFor(c) {
    return Object.entries(SKILLS).filter(([k, s]) => (k === 'normal' || (s.form || '') === (c.form || '')) && (c.mode === 'classic' && s.classic || s.who || [c.who]).includes(c.who)).map(([id, s]) => ({ id, name: s.name, two: s.two }));
  }
  function fits(c, w, second = false) {
    const sk = SKILLS[c.skill], cls = c.data.classes[c.who];
    if (w.only && w.only !== (({ 'Rogue Scout': 'Amazon', 'Barbarian Mercenary': 'Barbarian' })[c.who] || c.who)) return false;
    if (!cls[w.grip] || !sk.grips.includes(w.grip)) return false;
    if (sk.thrown && !w.thrown) return false;
    if (sk.spear && !['spear', 'javelin', 'polearm'].includes(w.slot)) return false;
    if (sk.spear && c.who === 'Amazon' && w.slot === 'polearm') return false;
    if (c.who === 'Desert Mercenary' && !['spear', 'javelin', 'polearm'].includes(w.slot)) return false;
    if (c.who === 'Barbarian Mercenary' && w.slot !== 'sword') return false;
    if (c.who === 'Assassin' && c.skill === 'whirlwind' && w.grip !== 'ht1') return false;
    if (c.skill === 'smite' && w.either) return false;
    if (second) return c.who === 'Assassin' ? w.grip === 'ht1' : ONE.includes(w.grip) || !!w.either;
    if (sk.two === 'must' && c.who !== 'Assassin') return ONE.includes(w.grip) || !!w.either;
    return true;
  }
  const forms = c => c.mode === 'classic' || c.data.classes[c.who].merc ? [''] : ['Druid', 'Barbarian'].includes(c.who) ? ['', 'wolf', 'bear'] : ['', 'bear'];
  const api = { forms, HEROES, attack, steps, skillsFor, fits, usable, BUFFS, SKILLS, FORMS, gear };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.Speed = api;
})(typeof window !== 'undefined' ? window : globalThis);
