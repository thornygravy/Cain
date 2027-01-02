"""Skills, monsters, areas and mercenaries. Mixed into build.py's Mode."""
import json
import re
from collections import defaultdict
from pathlib import Path

from skills import Skills, short
from stats import CLASSES, CODE

WORLD = json.loads((Path(__file__).resolve().parent.parent / "data/raw/world.json").read_text())
DIFF = (("", "Normal"), ("(N)", "Nightmare"), ("(H)", "Hell"))
RES = (("Dm", "Physical"), ("Ma", "Magic"), ("Fi", "Fire"), ("Li", "Lightning"), ("Co", "Cold"), ("Po", "Poison"))
TOWNS = {1, 40, 75, 103, 109}
SAME_NAME = {47: "Lut Gholein Sewers Level 1", 48: "Lut Gholein Sewers Level 2", 49: "Lut Gholein Sewers Level 3", 92: "Kurast Sewers Level 1", 93: "Kurast Sewers Level 2",
             136: "Uber Tristram"}
# The game calls all of these by a shared name, so they get the ones players use.
BOSS_NAMES = {"diabloclone": "Diablo Clone", "uberandariel": "Lilith", "uberduriel": "Uber Duriel", "uberizual": "Uber Izual", "ubermephisto": "Uber Mephisto", "uberdiablo": "Uber Diablo",
              "uberbaal": "Uber Baal", "colossal1": "Colossal Talic", "colossal2": "Colossal Madawc", "colossal3": "Colossal Korlic"}
BOSSES = {"andariel": 37, "bloodraven": 17, "duriel": 73, "mephisto": 102, "izual": 105, "diablo": 108, "baalcrab": 132, "nihlathakboss": 124, "diabloclone": None,
          "uberandariel": 133, "uberduriel": 134, "uberizual": 135, "ubermephisto": 136, "uberdiablo": 136, "uberbaal": 136, "colossal1": 137, "colossal2": 137, "colossal3": 137}
EXTRA = {"councilmember1": 83, "councilmember2": 83, "councilmember3": 83}
# Boss enchantments: name, and the resistance each one adds
MODS = {5: ("Extra Strong", {}), 6: ("Extra Fast", {}), 7: ("Cursed", {}), 8: ("Magic Resistant", dict(Fi=40, Li=40, Co=40)), 9: ("Fire Enchanted", dict(Fi=75)),
        17: ("Lightning Enchanted", dict(Li=75)), 18: ("Cold Enchanted", dict(Co=75)), 24: ("Thief", {}), 25: ("Mana Burn", dict(Ma=20)), 26: ("Teleportation", {}),
        27: ("Spectral Hit", dict(Fi=20, Li=20, Co=20)), 28: ("Stone Skin", dict(Dm=50)), 29: ("Multiple Shots", {}), 30: ("Aura Enchanted", {}), 23: ("Poison Hit", {})}
MERC = {1: ("Rogue Scout", "Bows (Amazon ones too), helms and body armor", "Kashya in the Rogue Encampment"), 2: ("Desert Mercenary", "Spears, polearms and javelins, helms and body armor", "Greiz in Lut Gholein"),
        3: ("Iron Wolf", "One-handed swords, shields, helms and body armor", "Asheara in Kurast Docks"), 5: ("Barbarian", "Swords, helms (Barbarian ones too) and body armor", "Qual-Kehk in Harrogath")}


def slug(s): return re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’]", "", s.lower())).strip("-")


def span(a, b): return f"{a:,}" if a == b else f"{a:,}-{b:,}"


class World:
    # --- skills ---
    def skills(self):
        self.reader = Skills(self.raw, self.strings, self.clean)
        tabs = {c["class"]: [re.sub(r"^\S*%\S* to |\S*%\S* |Skills$", "", self.strings[c[f"StrSkillTab{i}"]]).strip() for i in (1, 2, 3)] for c in self.raw["charstats"] if c.get("class") in CLASSES}
        rows = {}
        for r in self.raw["skills"]:
            cls = CODE.get(r.get("charclass"))
            if not cls or (self.classic and cls in ("Assassin", "Druid")) or (cls == "Warlock" and self.mode != "rotw"): continue
            d = self.reader.calc.desc[r["skilldesc"]]
            if not d.get("SkillPage"): continue
            rows[r["skill"].lower()] = (r, d, cls, self.reader.s(d["str name"]).strip())
        ids = {k: f"skill-{slug(n)}" for k, (_, _, _, n) in rows.items()}
        self.skill_id = {n: ids[k] for k, (_, _, _, n) in rows.items()}
        for k, (r, d, cls, name) in rows.items():
            level, fixed, syn = self.reader.read(r)
            page = d["SkillPage"] - 1
            need = [ids[r[f"reqskill{i}"].lower()] for i in (1, 2, 3) if str(r.get(f"reqskill{i}", "")).lower() in ids]
            facts = [["Class", cls], ["Tree", tabs[cls][page]], ["Required Level", r.get("reqlevel", 1)]]
            sec = ([dict(title="Always", lines=fixed)] if fixed else []) + ([dict(title="Bonuses From Other Skills", lines=syn, set=True)] if syn else [])
            if need: sec.append(dict(title="Needs First", links=need))
            linked = [self.skill_id[s.split(":")[0]] for s in syn if s.split(":")[0] in self.skill_id] + [self.skill_id[s.rsplit(": +", 1)[0]] for s in syn if s.rsplit(": +", 1)[0] in self.skill_id]
            if linked: sec.append(dict(title="Synergies", links=list(dict.fromkeys(linked))))
            e = self.add(ids[k], "skill", name, cats=[f"classes/{cls.lower()}/skills"], slot="skill", type="Skill", sub=f"{cls}, {tabs[cls][page]}", level=r.get("reqlevel", 1), facts=facts, sections=sec,
                         desc=self.reader.block(d.get("str long")), tab=[page, d["SkillRow"], d["SkillColumn"], tabs[cls][page]], need=need, levels=[self.pack(x) for x in level])
            e["find"] = [e["desc"]] + [re.sub(r"[-+\d.,%]+", " ", x[0]).strip() for x in level]
        for e in list(self.entries.values()):
            if e["kind"] == "skill":
                for n in e["need"]: self.entries[n].setdefault("opens", []).append(e["id"])
                for s in e["sections"]:
                    if s["title"] == "Synergies":
                        for o in s["links"]: self.entries[o].setdefault("feeds", []).append(e["id"])

    @staticmethod
    def pack(rows):
        """Forty near-identical lines -> the wording once, plus the part that changes."""
        lo = 0
        while all(len(r) > lo and r[lo] == rows[0][lo] and not re.match(r"[-+\d]", rows[0][lo]) for r in rows): lo += 1
        charge = re.match(r"Charge \d - [^-+\d]+", rows[0])  # the charge's own number is part of its name
        if charge and all(r.startswith(charge[0]) for r in rows): lo = len(charge[0])
        hi = 0
        while all(len(r) - hi > lo and r[-1 - hi] == rows[-1][-1 - hi] and not re.match(r"[\d.]", rows[-1][-1 - hi]) for r in rows): hi += 1
        cut = [r[lo:len(r) - hi if hi else None] for r in rows]
        return [rows[-1][:lo], rows[-1][len(rows[-1]) - hi:] if hi else "", cut]

    # --- areas and monsters ---
    def areas(self):
        self.lvl = {l["Id"]: l for l in self.raw["levels"] if l.get("LevelName") and l["Id"] and not (self.classic and l["Act"] > 3) and not (self.mode != "rotw" and l["Id"] == 137)}
        self.area_id, groups = {}, defaultdict(list)
        for i, l in self.lvl.items():
            if self.classic and i in (39,) and False: continue
            name = SAME_NAME.get(i) or self.clean(self.strings.get(l["LevelName"], l["LevelName"]))
            groups[name].append(i); self.area_id[i] = f"area-{slug(name)}"
        self.groups, zone = groups, {i: z for z in WORLD["terror_zones"] for i in z}
        for name, ids in groups.items():
            l, act = self.lvl[ids[0]], self.lvl[ids[0]]["Act"] + 1
            alvl = [self.alvl(ids[0], d) for d, _ in DIFF]
            town = ids[0] in TOWNS
            facts = [["Act", act]]
            if not town and any(alvl): facts += [["Monster Level", f"{alvl[0] or '-'} / {alvl[1] or '-'} / {alvl[2] or '-'}"]]
            wp = l.get("Waypoint", 255) != 255
            facts.append(["Waypoint", "Yes" if wp else "No"])
            cats, tags = [f"areas/act{act}"], ["Town"] if town else []
            if alvl[2] == 85: cats.append("areas/85"); tags.append("Level 85 in Hell")
            tz = [] if self.classic else list(dict.fromkeys(self.area_id[i] for i in zone.get(ids[0], []) if i in self.area_id))
            if tz: tags.append("Terror Zone")
            near = list(dict.fromkeys(self.area_id[v] for i in ids for k in range(8) if (v := self.lvl[i].get(f"Vis{k}")) in self.area_id and self.area_id[v] != self.area_id[i]))
            sec = []
            if near: sec.append(dict(title="Leads To", links=near))
            if len(tz) > 1: sec.append(dict(title="Terrorized Together With", links=[a for a in tz if a != self.area_id[ids[0]]]))
            self.add(self.area_id[ids[0]], "area", name, cats=cats, slot="area", type="Area", num=ids[0], sub=f"Act {act}" + (" town" if town else ""), facts=facts, tags=tags, sections=sec, alvl=alvl, wp=wp)

    def alvl(self, i, d):
        l = self.lvl[i]
        return l.get(("MonLvl" if self.classic else "MonLvlEx") + d) or 0

    def monsters(self):
        self.mon = {m["Id"]: m for m in self.raw["monstats"] if "Id" in m}
        self.mlvl = {m["Level"]: m for m in self.raw["monlvl"] if "Level" in m}
        found = defaultdict(lambda: [[], [], []])
        for i, l in self.lvl.items():
            for k in range(1, 26):
                for d, keys in ((0, (f"mon{k}", f"umon{k}")), (1, (f"nmon{k}",)), (2, (f"nmon{k}",))):
                    for m in (l.get(x) for x in keys):
                        if m in self.mon and self.alvl(i, DIFF[d][0]) and i not in found[m][d]: found[m][d].append(i)
        for m, i in EXTRA.items():
            for d in range(3): found[m][d].append(i)
        names = defaultdict(list)
        for m in found:
            if self.mon[m].get("killable") and self.mon[m].get("enabled"): names[self.clean(self.strings.get(self.mon[m]["NameStr"], m))].append(m)
        for name, ids in sorted(names.items()): self.monster(name, ids, found)
        for m, area in BOSSES.items():
            if m not in self.mon or (area and area not in self.lvl) or (m == "diabloclone" and self.classic): continue
            self.boss(m, area)
        self.supers()

    def kind_of(self, m): return "Undead" if m.get("lUndead") or m.get("hUndead") else "Demon" if m.get("demon") else "Beast"

    def resists(self, m, extra=()):
        out = []
        for d, _ in DIFF: out.append([(m.get(f"Res{r}{d}") or 0) + sum(MODS[x][1].get(r, 0) for x in extra if x in MODS) for r, _ in RES])
        return out

    def life(self, m, d, lvls, col="HP"):
        lo, hi = ("minHP", "maxHP") if not d else ("MinHP" + d, "MaxHP" + d)
        if m.get("noRatio"): return m.get(lo, 0), m.get(hi, 0)
        at = [self.mlvl[min(110, l)][col + d] for l in lvls]
        return min(at) * (m.get(lo) or 0) // 100, max(at) * (m.get(hi) or 0) // 100

    def table(self, m, res, lvls, life=True):
        """Rows for one version of a monster. lvls: its possible levels per difficulty."""
        used = [k for k in range(3) if lvls[k]]
        rows = [["Level"] + [span(min(lvls[k]), max(lvls[k])) for k in used]]
        if life:
            hp = [self.life(m, DIFF[k][0], lvls[k]) for k in used]
            rows.append(["Life"] + [span(*h) for h in hp])
            if 2 in used:
                on = self.life(m, "(H)", lvls[2], "L-HP")
                if on != hp[used.index(2)]: rows.append(["Life online"] + ["" if k != 2 else span(*on) for k in used])
            if m.get("AC") and not m.get("noRatio"):
                rows.append(["Defense"] + [span(*[f(self.mlvl[min(110, l)]["AC" + DIFF[k][0]] * (m.get("AC" + DIFF[k][0]) or 0) // 100 for l in lvls[k]) for f in (min, max)]) for k in used])
        rows += [[n] + [f"{res[k][j]}%" for k in used] for j, (_, n) in enumerate(RES)]
        rows.append(["Life leech"] + [f"{m.get('Drain' + DIFF[k][0]) or 0}%" for k in used])
        return dict(cols=[""] + [DIFF[k][1] for k in used], rows=rows)

    @staticmethod
    def immune(all_res):
        """Tags like 'Cold immune in Hell' from every version of a monster."""
        out = []
        for k, dn in ((1, "Nightmare"), (2, "Hell")):
            hit = [n for j, (_, n) in enumerate(RES) if any(r[k][j] >= 100 for r in all_res)]
            out += [f"{n} immune in {dn}" for n in hit]
        return out

    def levels_of(self, m, where):
        base = [m.get("Level" + d) or 1 for d, _ in DIFF]
        if m.get("boss"): return [[b] if w else [] for b, w in zip(base, where)]
        return [[base[0]] if where[0] else []] + [sorted({self.alvl(i, DIFF[k][0]) for i in where[k]}) for k in (1, 2)]

    def monster(self, name, ids, found):
        versions = defaultdict(list)
        for i in ids:
            m = self.mon[i]
            versions[json.dumps([self.resists(m), [m.get("Drain" + d) for d, _ in DIFF]])].append(i)
        sec, every, cats, lv = [], [], [], 0
        for n, group in enumerate(versions.values()):
            m = self.mon[group[0]]
            where = [sorted({i for g in group for i in found[g][d]}) for d in range(3)]
            res = self.resists(m)
            every.append(res)
            title = "Stats" if len(versions) == 1 else f"Version {n + 1}"
            places = list(dict.fromkeys(self.area_id[i] for d in range(3) for i in where[d]))
            cats += [f"monsters/act{self.lvl[i]['Act'] + 1}" for d in range(3) for i in where[d]]
            lvls = self.levels_of(m, where)
            sec.append(dict(title=title, table=self.table(m, res, lvls)))
            sec.append(dict(title="Found In" if len(versions) == 1 else f"Version {n + 1} Found In", links=places, fold=True))
            for d in range(3):
                for i in where[d]: self.entries[self.area_id[i]].setdefault("mobs", {}).setdefault(d, []).append(f"monster-{slug(name)}")
            lv = max([lv] + lvls[2])
        m = self.mon[ids[0]]
        note = f"The game has {len(versions)} versions of this monster with different resistances. Which one you meet depends on the area." if len(versions) > 1 else None
        e = self.add(f"monster-{slug(name)}", "monster", name, cats=sorted(set(cats)), slot="monster", type=self.kind_of(m), sub=self.kind_of(m), tags=self.immune(every), sections=sec,
                     res=[[max(r[k][j] for r in every) for j in range(6)] for k in range(3)])
        if note: e["note"] = note

    def boss(self, i, area):
        m = self.mon[i]
        name = BOSS_NAMES.get(i) or self.clean(self.strings.get(m["NameStr"], i))
        res, act = self.resists(m), self.lvl[area]["Act"] + 1 if area else None
        uber = i.startswith(("uber", "colossal")) or i == "diabloclone"
        lvls = [[m.get("Level" + d) or 1] for d, _ in DIFF]
        if uber: lvls = [[], [], lvls[2]]
        if not m.get("boss") and not uber and area: lvls = [[lvls[0][0]], [self.alvl(area, "(N)") + 3], [self.alvl(area, "(H)") + 3]]
        sec = [dict(title="Stats", table=self.table(m, res, lvls))]
        if area: sec.append(dict(title="Found In", links=[self.area_id[area]]))
        self.add(f"boss-{slug(name)}", "boss", name, cats=["monsters/bosses"] + ([f"monsters/act{act}"] if act else []), slot="boss", type=self.kind_of(m), sub=f"{self.kind_of(m)} boss" + (f", Act {act}" if act and not uber else ""),
                 tags=[t for t in self.immune([res]) if not uber or "Hell" in t], sections=sec, res=res)
        if area: self.entries[self.area_id[area]].setdefault("chiefs", []).append(f"boss-{slug(name)}")

    def supers(self):
        where = defaultdict(list)
        for b in WORLD["bosses"]: where[slug(b["name"])].append(b["area"])
        for s in self.raw["superuniques"]:
            if s.get("Class") not in self.mon: continue
            name = self.clean(self.strings.get(s["Name"], s["Name"]))
            spots = [a for a in where[slug(name)] if a in self.lvl]
            if not spots or f"boss-{slug(name)}" in self.entries: continue  # some are left in the data but never appear
            m, mods = self.mon[s["Class"]], [s.get(f"Mod{i}") for i in (1, 2, 3)]
            mods = [x for x in mods if x in MODS]
            res, act = self.resists(m, mods), self.lvl[spots[0]]["Act"] + 1
            lvls = [[(m.get("Level") or 1) + 3], [self.alvl(spots[0], "(N)") + 3], [self.alvl(spots[0], "(H)") + 3]]
            if m.get("boss"): lvls = [[m.get("Level" + d) or 1] for d, _ in DIFF]
            kind = self.clean(self.strings.get(m["NameStr"], ""))
            facts = ([["Always Has", ", ".join(MODS[x][0] for x in mods)]] if mods else [])
            e = self.add(f"boss-{slug(name)}", "boss", name, cats=["monsters/super", f"monsters/act{act}"], slot="boss", type=self.kind_of(m), sub=f"Super Unique{' ' + kind if kind and kind != name else ''}, Act {act}",
                         facts=facts, tags=self.immune([res]), sections=[dict(title="Stats", table=self.table(m, res, lvls, life=False)), dict(title="Found In", links=list(dict.fromkeys(self.area_id[a] for a in spots)))], res=res)
            e["note"] = "Resistances include the bonuses it always has. It also gets one random bonus in Nightmare and two in Hell, which can add more."
            for a in dict.fromkeys(self.area_id[a] for a in spots): self.entries[a].setdefault("chiefs", []).append(e["id"])

    def area_links(self):
        for e in self.entries.values():
            mobs, sec = e.pop("mobs", None), []
            if e.get("chiefs"): sec.append(dict(title="Bosses", links=list(dict.fromkeys(e.pop("chiefs")))))
            if mobs:
                n, h = list(dict.fromkeys(mobs.get(0, []))), list(dict.fromkeys(mobs.get(1, []) + mobs.get(2, [])))
                if set(n) == set(h) or not n or not h: sec.append(dict(title="Monsters", links=n or h))
                else: sec += [dict(title="Monsters in Normal", links=n), dict(title="Monsters in Nightmare and Hell", links=h)]
            if sec: e["sections"] = sec + e["sections"]

    # --- mercenaries ---
    def mercs(self):
        groups = defaultdict(list)
        for h in self.raw["hireling"]:
            if "Hireling" not in h or h.get("Version", 0) != (0 if self.classic else 100) or (self.classic and h["Act"] > 3): continue
            groups[h["Act"], tuple(h[f"Skill{i}"] for i in range(1, 7) if h.get(f"Skill{i}"))].append(h)
        for (act, sk), rows in groups.items():
            job, gear, seller = MERC[act]
            names = [self.fmt.sk(s)[0] for s in sk]
            style = {1: lambda: names[1].split()[0], 2: lambda: names[1], 3: lambda: {"Inferno": "Fire", "Fire Bolt": "Fire", "Glacial Spike": "Cold", "Charged Bolt": "Lightning"}[names[0]], 5: lambda: names[0]}[act]()
            diffs = [DIFF[d - 1][1] for d in sorted({r["Difficulty"] for r in rows})]
            table = []
            for lvl in sorted({min(r["Level"] for r in rows), 30, 50, 70, 80, 90, 98}):
                fit = [r for r in rows if r["Level"] <= lvl]
                if not fit: continue
                r = max(fit, key=lambda r: (r["Level"], r["Difficulty"]))
                up = lvl - r["Level"]
                per = lambda a, b, div=1: r.get(a, 0) + r.get(b, 0) * up // div
                skl = [f"{r.get(f'Level{i}', 1) + r.get(f'LvlPerLvl{i}', 0) * up // 32}" for i in range(1, len(sk) + 1)]
                table.append([str(lvl), f"{per('HP', 'HP/Lvl'):,}", f"{per('Defense', 'Def/Lvl'):,}", str(per("Str", "Str/Lvl", 8)), str(per("Dex", "Dex/Lvl", 8)),
                              f"{per('Dmg-Min', 'Dmg/Lvl', 8)}-{per('Dmg-Max', 'Dmg/Lvl', 8)}", f"{per('ResistFire', 'ResistFire/Lvl', 4)}%"] + skl)
            links = [self.skill_id[n] for n in names if n in self.skill_id]
            self.add(f"merc-{slug(job)}-{slug(style)}", "merc", f"{job} ({style})", cats=["mercs"], slot="merc", type=job, num=act * 10 + len([1 for e in self.entries.values() if e["kind"] == "merc"]), sub=f"Act {act} mercenary",
                     facts=[["Hire From", seller], ["Hired In", ", ".join(diffs)], ["Can Wear", gear], ["Uses", ", ".join(names)]],
                     sections=[dict(title="By Level", table=dict(cols=["Level", "Life", "Defense", "Str", "Dex", "Damage", "Resists"] + names, rows=table)), dict(title="Skills", links=links)],
                     note="These are its own stats, before any gear. The skill columns show the level of each skill.")
