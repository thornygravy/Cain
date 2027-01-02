"""Compiles data/raw into cain.db, the SQLite file the app serves.

    python tools/build.py [output.db]

Every entry is stored once per game mode, because the same item can have different stats in each:
  classic = the pre-expansion rows of the LoD tables, lod = Lord of Destruction, rotw = Reign of the Warlock.
"""
import json, re, sqlite3, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from stats import CLASSES, CODE, Stats, num, rng  # noqa: E402
from world import World  # noqa: E402
import classpage  # noqa: E402

RAW = ROOT / "data/raw"
load = lambda p: json.loads((RAW / p).read_text())
STR = load("strings.json")
GROUPS = load("rotw/propertygroups.json")
SET_CLASS = {s["index"]: s.get("UIClass") for s in load("rotw/sets.json") if "index" in s}  # the LoD table has no class column
ALIASES = json.loads((ROOT / "data/aliases.json").read_text())

# Sidebar tree. (id, label, children)
SLOTS = [("helm", "Helms"), ("body", "Body Armor"), ("shield", "Shields"), ("glove", "Gloves"), ("belt", "Belts"), ("boot", "Boots")]
WEAPONS = [("sword", "Swords"), ("axe", "Axes"), ("mace", "Maces & Hammers"), ("dagger", "Daggers"), ("spear", "Spears"), ("polearm", "Polearms"),
           ("javelin", "Javelins"), ("throwing", "Throwing"), ("bow", "Bows"), ("crossbow", "Crossbows"), ("staff", "Staves"), ("wand", "Wands"),
           ("scepter", "Scepters"), ("claw", "Claws"), ("orb", "Orbs")]
OTHER = [("ring", "Rings"), ("amulet", "Amulets"), ("charm", "Charms"), ("jewel", "Jewels"), ("quiver", "Quivers")]
SLOT_NAMES = dict(SLOTS + WEAPONS + OTHER)
SINGULAR = dict(helm="Helm", body="Body Armor", shield="Shield", glove="Gloves", belt="Belt", boot="Boots", sword="Sword", axe="Axe", mace="Mace",
                dagger="Dagger", spear="Spear", polearm="Polearm", javelin="Javelin", throwing="Throwing Weapon", bow="Bow", crossbow="Crossbow", staff="Staff",
                wand="Wand", scepter="Scepter", claw="Claw", orb="Orb", ring="Ring", amulet="Amulet", charm="Charm", jewel="Jewel", quiver="Quiver")
SPEED = json.loads((ROOT / "data/speed.json").read_text())
CUBE = [("quest", "Quests & Portals"), ("runes", "Rune Upgrades"), ("gems", "Gem Upgrades"), ("sockets", "Sockets"), ("upgrade", "Item Upgrades"),
        ("repair", "Repair & Recharge"), ("magic", "Magic & Rare Items"), ("sunder", "Sunder Charms"), ("potion", "Potions & Ammo")]
CRAFTS = [("blood", "Blood"), ("caster", "Caster"), ("hitpower", "Hit Power"), ("safety", "Safety")]


def slot_tree(prefix):
    return ([(f"{prefix}/{k}", n, []) for k, n in SLOTS] + [(f"{prefix}/weapon", "Weapons", [(f"{prefix}/weapon/{k}", n, []) for k, n in WEAPONS])]
            + [(f"{prefix}/{k}", n, []) for k, n in OTHER])


TREE = [
    ("classes", "Classes", [(f"classes/{c.lower()}", c, [(f"classes/{c.lower()}/skills", "Skills", []), (f"classes/{c.lower()}/gear", "Gear", [])]) for c in CLASSES]),
    ("items", "Items", [
        ("items/unique", "Uniques", slot_tree("items/unique")),
        ("items/set", "Sets", []),
        ("items/base", "Base Items", slot_tree("items/base")),
        ("items/misc", "Keys & Quest Items", [])]),
    ("runewords", "Runewords", [(f"runewords/{k}", n, []) for k, n in [("weapon", "Weapons"), ("body", "Body Armor"), ("helm", "Helms"), ("shield", "Shields")]]),
    ("runes", "Runes", []),
    ("gems", "Gems", [(f"gems/{g.lower()}", g, []) for g in ("Amethyst", "Diamond", "Emerald", "Ruby", "Sapphire", "Topaz", "Skull")]),
    ("cube", "Horadric Cube", [(f"cube/{k}", n, []) for k, n in CUBE]),
    ("crafting", "Crafted Items", [(f"crafting/{k}", n, []) for k, n in CRAFTS]),
    ("monsters", "Monsters", [("monsters/bosses", "Bosses", []), ("monsters/super", "Super Uniques", [])] + [(f"monsters/act{i}", f"Act {i}", []) for i in range(1, 6)]),
    ("areas", "Areas", [("areas/85", "Level 85 Areas", [])] + [(f"areas/act{i}", f"Act {i}", []) for i in range(1, 6)]),
    ("mercs", "Mercenaries", []),
    ("tools", "Calculators", [("tools/speed", "Attack Speed", []), ("tools/breakpoints", "Breakpoints", [])]),
]

TYPE_NAMES = {"tors": "Body Armor", "weap": "Any Weapon", "mele": "Melee Weapon", "miss": "Ranged Weapon", "shld": "Any Shield", "shie": "Shield",
              "ashd": "Paladin Shield", "h2h": "Claw", "h2h2": "Claw", "helm": "Helm", "knif": "Dagger", "pole": "Polearm", "hamm": "Hammer",
              "grim": "Grimoire", "head": "Necromancer Head", "pala": "Paladin Item", "orb": "Orb", "swor": "Sword", "blde": "Sword or Dagger", "staf": "Staff",
              "rod": "Staff, Wand or Scepter", "armo": "Any Armor", "amaz": "Amazon Item", "phlm": "Barbarian Helm", "pelt": "Druid Pelt",
              "circ": "Circlet", "scha": "Small Charm", "mcha": "Large Charm", "lcha": "Grand Charm", "csch": "Grand Charm", "cjwl": "Colossal Jewel",
              "cloa": "Cloak", "bowq": "Arrows", "xboq": "Bolts", "ques": "Quest Item"}
CLASS_OF_TYPE = {"amaz": "Amazon", "sorc": "Sorceress", "necr": "Necromancer", "pala": "Paladin", "barb": "Barbarian", "drui": "Druid", "assn": "Assassin", "warl": "Warlock"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’]", "", s.lower())).strip("-")


def strip_color(s):
    return re.sub(r"ÿc.", "", s).strip()


class Mode(World):
    strings, clean = STR, staticmethod(strip_color)

    def __init__(self, mode):
        self.mode = mode
        folder = "rotw" if mode == "rotw" else "lod"
        self.raw = {p.stem: json.loads(p.read_text()) for p in (RAW / folder).glob("*.json")}
        self.fmt = Stats(self.raw, STR, GROUPS)
        self.types = {t["Code"]: t for t in self.raw["itemtypes"] if "Code" in t}
        self.entries = {}
        classic = mode == "classic"
        ok = lambda r: "code" in r and "type" in r and not (classic and r.get("version", 0) >= 100)
        self.items = {r["code"]: dict(r, table=t) for t in ("armor", "weapons", "misc") for r in self.raw[t] if ok(r)}
        self.classic = classic

    # --- helpers ---
    def anc(self, t):
        seen, todo = [], [t]
        while todo:
            c = todo.pop(0)
            if c and c in self.types and c not in seen:
                seen.append(c)
                todo += [self.types[c].get("Equiv1"), self.types[c].get("Equiv2")]
        return seen

    def slot(self, it):
        a = self.anc(it["type"])
        for code, s in (("helm", "helm"), ("tors", "body"), ("shld", "shield"), ("glov", "glove"), ("belt", "belt"), ("boot", "boot"), ("ring", "ring"), ("amul", "amulet"),
                        ("char", "charm"), ("jewl", "jewel"), ("bowq", "quiver"), ("xboq", "quiver"), ("h2h", "claw"), ("orb", "orb"), ("jave", "javelin"), ("taxe", "throwing"),
                        ("tkni", "throwing"), ("tpot", "throwing"), ("knif", "dagger"), ("swor", "sword"), ("axe", "axe"), ("spea", "spear"), ("pole", "polearm"), ("bow", "bow"),
                        ("xbow", "crossbow"), ("staf", "staff"), ("wand", "wand"), ("scep", "scepter"), ("blun", "mace")):
            if code in a: return s

    def cls(self, it):
        return next((CLASS_OF_TYPE[t] for t in self.anc(it["type"]) if t in CLASS_OF_TYPE), None)

    def block(self, it):
        """What the shield's tooltip would read: its own block plus the bonus of whoever holds it."""
        factor = {c["class"]: c["BlockFactor"] for c in self.raw["charstats"] if c.get("BlockFactor") and (self.mode == "rotw" or c["class"] != "Warlock")}
        who = self.cls(it)
        if who: return f"{it.get('block', 0) + factor[who]}%"
        by = defaultdict(list)
        for c, f in factor.items(): by[f].append(c)
        groups = sorted(by.items(), reverse=True)
        return ", ".join(f"{it.get('block', 0) + f}% {'/'.join(sorted(cs))}" for f, cs in groups[:-1]) + f", {it.get('block', 0) + groups[-1][0]}% others"

    def cat(self, prefix, slot):
        return f"{prefix}/weapon/{slot}" if slot in dict(WEAPONS) else f"{prefix}/{slot}"

    def name(self, code):
        it = self.items.get(code)
        if code in ("cjw", "cs2"): return {"cjw": "Colossal Jewel", "cs2": "Renewed Sunder Charm"}[code]  # these share a name with another item
        return strip_color(STR.get(it.get("namestr", code), it["name"])) if it else code

    def tname(self, t):
        return TYPE_NAMES.get(t) or self.types[t].get("ItemType", t)

    def add(self, id, kind, name, **kw):
        e = dict(id=id, kind=kind, name=name, cats=[], facts=[], sections=[], tags=[], aka=ALIASES.get(id, []))
        e.update(kw)
        if id in self.entries: raise SystemExit(f"{self.mode}: two entries called {id}")
        self.entries[id] = e
        return e

    def props(self, row, pat, n, suffix=""):
        """pat like 'prop{}' 'par{}' 'min{}' 'max{}'"""
        c, p, a, b = pat
        return self.fmt.lines([(row.get(c.format(i) + suffix), row.get(p.format(i) + suffix), row.get(a.format(i) + suffix), row.get(b.format(i) + suffix)) for i in range(1, n + 1)])

    def season(self, r):
        a, b = r.get("firstLadderSeason"), r.get("lastLadderSeason")
        if not a: return []
        return [f"Ladder season {a}" if a == b else f"Ladder seasons {a}-{b}" if b else f"Ladder season {a} onward"]

    # --- base items ---
    def bases(self):
        skip = {"body", "play", "gold", "elix", "herb", "torc"}
        dead = {"0sc", "hpo", "mpo", "rps", "rpl", "bps", "bpl", "hpf", "mpf", "flg"}
        self.base_id = {}
        names = defaultdict(list)
        for code, it in self.items.items():
            if it["type"] in skip or code in dead or it["type"] in ("rune",) or it["type"].startswith("gem"): continue
            names[slug(self.name(code))].append(code)
        for s, codes in names.items():
            for i, c in enumerate(codes): self.base_id[c] = f"base-{s}" + (f"-{c}" if i else "")
        for code, id in self.base_id.items():
            it, slot, name = self.items[code], self.slot(self.items[code]), self.name(code)
            facts, tags = [], []
            tier = None
            if it["table"] != "misc" and it.get("ubercode"):
                tier = "Elite" if code == it.get("ultracode") else "Exceptional" if code == it.get("ubercode") else "Normal"
                if it.get("normcode") == code: tier = "Normal"
            weapon = it["table"] == "weapons"
            if tier: facts.append(["Tier", tier])
            hold = dict(wsm=it.get("speed", 0), grip=it.get("2handedwclass") or it["wclass"], either=bool(it.get("1or2handed")), thrown=bool(it.get("maxmisdam"))) if weapon and it["type"] != "tpot" else {}
            if weapon:
                if it.get("maxdam"): facts.append(["One-Hand Damage", f"{it['mindam']}-{it['maxdam']}"])
                if it.get("2handmaxdam"): facts.append(["Two-Hand Damage", f"{it['2handmindam']}-{it['2handmaxdam']}"])
                if it.get("maxmisdam"): facts.append(["Throw Damage", f"{it['minmisdam']}-{it['maxmisdam']}"])
                if it.get("type") != "tpot": facts.append(["Base Speed", f"[{it.get('speed', 0)}]"])
                if it.get("rangeadder"): facts.append(["Range", f"+{it['rangeadder']}"])
            elif it["table"] == "armor":
                facts.append(["Defense", rng(it.get("minac"), it.get("maxac"))])
                if slot == "shield": facts.append(["Block Chance", self.block(it)])
                if it.get("maxdam"): facts.append([{"boot": "Kick Damage", "shield": "Smite Damage"}.get(slot, "Damage"), rng(it["mindam"], it["maxdam"])])
                if slot in ("body", "shield"): facts.append(["Weight", {0: "Light", 5: "Medium", 10: "Heavy"}.get(it.get("speed", 0), str(it.get("speed")))])
            if it.get("reqstr"): facts.append(["Required Strength", it["reqstr"]])
            if it.get("reqdex"): facts.append(["Required Dexterity", it["reqdex"]])
            if it.get("levelreq"): facts.append(["Required Level", it["levelreq"]])
            if it.get("level") and it["table"] != "misc": facts.append(["Quality Level", it["level"]])
            if it.get("durability") and not it.get("nodurability"): facts.append(["Durability", it["durability"]])
            socks = self.sockets(it)
            if socks: facts.append(["Max Sockets", socks[-1] if socks[0] == socks[-1] else f"{socks[0]} / {socks[1]} / {socks[2]}"])
            cls = self.cls(it)
            tname = self.tname(it["type"])
            cats = [self.cat("items/base", slot)] if slot else ["items/misc"]
            if cls: cats.append(f"classes/{cls.lower()}/gear"); tags.append(f"{cls} Only")
            e = self.add(id, "base", name, cats=cats, slot=slot or "misc", type=tname, facts=facts, tags=tags, code=code, tier=tier, hold=hold or None,
                         level=it.get("levelreq", 0), sock=socks[-1] if socks else 0,
                         sub=" ".join(x for x in (tier, tname if tname != name else SINGULAR.get(slot, "")) if x))
            if socks and socks[0] != socks[-1]:
                steps = f"{socks[0]} up to 25, {socks[1]} up to 40, {socks[2]} above that" if len(set(socks)) == 3 else f"{socks[0]} up to {25 if socks[0] != socks[1] else 40}, {socks[2]} above that"
                e["note"] = f"Max sockets depend on item level: {steps}."
            fam = [c for c in (it.get("normcode"), it.get("ubercode"), it.get("ultracode")) if c in self.base_id]
            if len(set(fam)) > 1: e["sections"].append(dict(title="Upgrades", links=[self.base_id[c] for c in dict.fromkeys(fam)]))

    def sockets(self, it):
        t = self.types[it["type"]]
        if not it.get("gemsockets") or not it.get("hasinv"): return None
        cap = min(it["gemsockets"], it.get("invwidth", 1) * it.get("invheight", 1))
        out = [min(cap, t.get(f"MaxSockets{i}", 0)) for i in (1, 2, 3)]
        return out if out[-1] else None

    # --- runes and gems ---
    def runes(self):
        if self.classic: return
        self.rune_id = {}
        rows = {g["code"]: g for g in self.raw["gems"] if g.get("code", "").startswith("r")}
        codes = sorted(rows)
        for n, code in enumerate(codes, 1):
            nm = self.name(code)
            short = nm.replace(" Rune", "")
            id = f"rune-{slug(short)}"
            self.rune_id[code] = id
            e = self.add(id, "rune", nm, cats=["runes"], slot="rune", type="Rune", code=code, num=n, level=self.items[code].get("levelreq", 0),
                         sub=f"Rune #{n}", facts=[["Rune Number", n], ["Required Level", self.items[code].get("levelreq", 0) or "None"]])
            self.socket_stats(e, rows[code])

    def socket_stats(self, e, g):
        for k, t in (("weapon", "In a Weapon"), ("helm", "In Armor or a Helm"), ("shield", "In a Shield")):
            lines = self.gem_mods(g, k)
            if lines: e["sections"].append(dict(title=t, lines=lines))
        a, b = [s for s in e["sections"] if s["title"] == "In Armor or a Helm"], [s for s in e["sections"] if s["title"] == "In a Shield"]
        if a and b and a[0]["lines"] == b[0]["lines"]:
            a[0]["title"] = "In Armor, a Helm or a Shield"
            e["sections"].remove(b[0])

    def gem_mods(self, g, k):
        return self.props(g, (k + "Mod{}Code", k + "Mod{}Param", k + "Mod{}Min", k + "Mod{}Max"), 3)

    def gems(self):
        quality = ["Chipped", "Flawed", "", "Flawless", "Perfect"]
        for g in self.raw["gems"]:
            code = g.get("code", "")
            it = self.items.get(code)
            if not it or it["type"] == "rune": continue
            nm = self.name(code)
            family = next(f for f in ("Amethyst", "Diamond", "Emerald", "Ruby", "Sapphire", "Topaz", "Skull") if f in nm)
            q = nm.replace(family, "").strip()
            e = self.add(f"gem-{slug(nm)}", "gem", nm, cats=[f"gems/{family.lower()}"], slot="gem", type=family, code=code, num=quality.index(q),
                         level=it.get("levelreq", 0), sub=f"{q or 'Standard'} gem", facts=[["Quality", q or "Standard"], ["Required Level", it.get("levelreq", 0) or "None"]])
            self.socket_stats(e, g)

    # --- uniques and sets ---
    def base_facts(self, it):
        b = self.entries[self.base_id[it["code"]]]
        return [f for f in b["facts"] if f[0] in ("One-Hand Damage", "Two-Hand Damage", "Throw Damage", "Defense", "Base Speed", "Required Strength", "Required Dexterity", "Block Chance")]

    def uniques(self):
        shown = {"PreCrafted": "Latent", "Crafted": "Renewed"}
        for u in self.raw["uniqueitems"]:
            code, idx = u.get("code"), u["index"]
            if code not in self.items or (self.classic and u.get("version", 0) >= 100): continue
            named = "Rupture Rift Heavens Fissure Break Cleft Bile Thunder Frost Fire Stone Light".split()
            special = code in ("cm3", "cs2") or idx.split()[-1] in named and u.get("*ID", 0) > 400  # not random drops, but real items
            if not u.get("spawnable") and not special: continue
            it, name = self.items[code], strip_color(STR.get(idx, idx))
            lines = self.props(u, ("prop{}", "par{}", "min{}", "max{}"), 12)
            sub_id = ""
            if idx == "Rainbow Facet":
                el = next(x for x in ("Lightning", "Cold", "Fire", "Poison") if any(l.startswith(("Adds", "+")) and x in l for l in lines))
                when = "Die" if any("when you Die" in l for l in lines) else "Level Up"
                name, sub_id = f"Rainbow Facet: {el} ({when})", ""
            slot, cls, bname = self.slot(it), self.cls(it), self.name(code)
            cats, tags = [self.cat("items/unique", slot)], []
            if cls: cats.append(f"classes/{cls.lower()}/gear"); tags.append(f"{cls} Only")
            tags += self.season(u)
            if u.get("carry1"): tags.append("Carry limit 1")
            facts = self.base_facts(it) + [["Required Level", u.get("lvl req", 0) or 1], ["Quality Level", u.get("lvl")]]
            e = self.add(f"unique-{slug(name)}", "unique", name, cats=cats, slot=slot, type=self.tname(it["type"]), code=code, key=slug(idx), facts=facts, tags=tags,
                         level=u.get("lvl req", 0), sub=bname, base=self.base_id[code], sections=[dict(title="Stats", lines=lines)])
            self.season_note(e, u)

    def season_note(self, e, r):
        if self.mode == "rotw" and (r.get("firstLadderSeason") or 0) >= 15:
            e["note"] = "The game data limits this version of the stats to the ladder season shown. Switch to LoD to see the original."

    def sets(self):
        members = defaultdict(list)
        for s in sorted(self.raw["setitems"], key=lambda s: s.get("*ID", 0)):  # bonuses tied to one other piece go by this order
            if s.get("item") in self.items and s.get("set") and s.get("spawnable"): members[s["set"]].append(s)
        for st in self.raw["sets"]:
            idx = st["index"]
            if idx not in members or (self.classic and st.get("version", 0) >= 100): continue
            name = strip_color(STR.get(idx, st.get("name", idx)))
            sid, items = f"set-{slug(name)}", members[idx]
            cls = CODE.get(SET_CLASS.get(idx))
            if cls == "Warlock" and self.mode != "rotw": continue
            ids = []
            for s in items:
                it, nm = self.items[s["item"]], strip_color(STR.get(s["index"], s["index"]))
                iid = f"setitem-{slug(nm)}"
                ids.append(iid)
                own = self.props(s, ("prop{}", "par{}", "min{}", "max{}"), 9)
                sec = [dict(title="Stats", lines=own)] if own else []
                bonus = []
                others = [strip_color(STR.get(o["index"], o["index"])) for o in items if o is not s]
                for i in range(1, 6):
                    label = f"{i + 1} items" if s.get("add func") != 1 else f"with {others[i - 1]}" if i <= len(others) else ""
                    for x in "ab":
                        bonus += [f"{l} ({label})" for l in self.fmt.lines([(s.get(f"aprop{i}{x}"), s.get(f"apar{i}{x}"), s.get(f"amin{i}{x}"), s.get(f"amax{i}{x}"))])]
                if bonus: sec.append(dict(title="Bonus with the Set", lines=bonus, set=True))
                sec.append(dict(title="Part of", links=[sid]))
                slot, icls = self.slot(it), self.cls(it)
                e = self.add(iid, "setitem", nm, cats=["items/set"] + ([f"classes/{icls.lower()}/gear"] if icls else []), slot=slot, type=self.tname(it["type"]), code=s["item"], key=slug(s["index"]),
                             level=s.get("lvl req", 0), sub=self.name(s["item"]), base=self.base_id[s["item"]], set=sid, sections=sec, tags=([f"{icls} Only"] if icls else []) + self.season(s),
                             facts=self.base_facts(it) + [["Required Level", s.get("lvl req", 0) or 1], ["Quality Level", s.get("lvl")]])
                self.season_note(e, s)
            part = []
            for i in range(2, 6):
                for x in "ab":
                    part += [f"{l} ({i} items)" for l in self.fmt.lines([(st.get(f"PCode{i}{x}"), st.get(f"PParam{i}{x}"), st.get(f"PMin{i}{x}"), st.get(f"PMax{i}{x}"))])]
            full = self.props(st, ("FCode{}", "FParam{}", "FMin{}", "FMax{}"), 8)
            sec = [dict(title="Items", links=ids)] + ([dict(title="Partial Bonus", lines=part, set=True)] if part else []) + ([dict(title="Full Set Bonus", lines=full, set=True)] if full else [])
            self.add(sid, "set", name, cats=["items/set"] + ([f"classes/{cls.lower()}/gear"] if cls else []), slot="set", type="Set", sub=f"{len(ids)} piece set" + (f" for the {cls}" if cls else ""),
                     level=max(self.entries[i]["level"] for i in ids), facts=[["Pieces", len(ids)]] + ([["Class", cls]] if cls else []), sections=sec)

    # --- runewords ---
    def runewords(self):
        if self.classic: return
        gem = {g["code"]: g for g in self.raw["gems"] if "code" in g}
        for r in self.raw["runes"]:
            if not r.get("complete"): continue
            rotw_only = "*Patch Release" not in r  # the Warlock runewords are the only finished ones with no patch number
            if r["*Rune Name"] == "Famine": rotw_only = False
            if rotw_only and self.mode != "rotw": continue
            name = strip_color(STR.get(r["Name"], r["*Rune Name"]))
            codes = [r[f"Rune{i}"] for i in range(1, 7) if r.get(f"Rune{i}")]
            types = [r[f"itype{i}"] for i in range(1, 7) if r.get(f"itype{i}")]
            excl = [r[f"etype{i}"] for i in range(1, 4) if r.get(f"etype{i}")]
            fits = [c for c, it in self.items.items() if c in self.base_id and (a := self.anc(it["type"])) and any(t in a for t in types) and not any(t in a for t in excl)
                    and (self.sockets(it) or [0])[-1] >= len(codes)]
            slots = {("weapon" if self.items[c]["table"] == "weapons" else self.slot(self.items[c])) for c in fits}
            level = max(self.items[c].get("levelreq", 0) for c in codes)
            sec = [dict(title="Runeword Stats", lines=self.props(r, ("T1Code{}", "T1Param{}", "T1Min{}", "T1Max{}"), 7))]
            by = {}
            for s, k in (("weapon", "weapon"), ("body", "helm"), ("helm", "helm"), ("shield", "shield")):
                if s in slots: by.setdefault(k, []).append(SINGULAR.get(s, "Weapon"))
            for k, where in by.items():
                lines = [f"{l} ({self.name(c).replace(' Rune', '')})" for c in codes for l in self.gem_mods(gem[c], k)]
                sec.append(dict(title="From the Runes" + (f": {' or '.join(where)}" if len(by) > 1 else ""), lines=lines, dim=True))
            cls = next((CLASS_OF_TYPE[t] for t in types if t in CLASS_OF_TYPE), None) or ({"ashd": "Paladin", "h2h": "Assassin", "grim": "Warlock", "pala": "Paladin", "orb": "Sorceress"}.get(types[0]) if len(types) == 1 else None)
            tn = list(dict.fromkeys(self.tname(t) for t in types))
            self.add(f"runeword-{slug(name)}", "runeword", name, cats=[f"runewords/{s}" for s in ("weapon", "body", "helm", "shield") if s in slots] + ([f"classes/{cls.lower()}/gear"] if cls else []),
                     slot="runeword", type=" / ".join(tn), sub=f"{len(codes)} socket {' / '.join(tn)}", level=level, sock=len(codes), runes=[self.rune_id[c] for c in codes],
                     facts=[["Goes In", " / ".join(tn) + (f" (not {', '.join(self.tname(t) for t in excl)})" if excl else "")], ["Sockets", f"exactly {len(codes)}"], ["Required Level", level]],
                     tags=self.season(r) + (["Reign of the Warlock"] if rotw_only else []), sections=sec, fits=[self.base_id[c] for c in fits])
            self.season_note(self.entries[f"runeword-{slug(name)}"], r)

    # --- cube ---
    def cube(self):
        words = {}
        for e in list(self.entries.values()):
            if e["kind"] in ("rune", "gem") or e["cats"] == ["items/misc"] or e["slot"] == "quiver": words[e["name"].lower()] = e["id"]
        for u in "stone-of-jordan the-stone-of-jordan".split():
            if f"unique-{u}" in self.entries: words["stone of jordan"] = f"unique-{u}"
        for e in list(self.entries.values()):
            if e["kind"] == "unique" and e["slot"] == "charm": words.setdefault(e["name"].lower(), e["id"])
        fix = {f"Uber Ancient Summon Material {'from ' if i == 1 else ''}Act{' ' if i == 1 else ''}{i}": self.name(f"ua{i}") for i in range(1, 6)}
        fix |= {f"Uber Ancient Summon Material Act{i}": self.name(f"ua{i}") for i in range(1, 6)}
        n = 0
        for r in self.raw["cubemain"]:
            d = r.get("description", "")
            if r.get("enabled") != 1 or (self.classic and r.get("version", 0) >= 100) or "->" not in d: continue
            if "from Act 1 + Act2" in d: d = "1 " + " + 1 ".join(self.name(f"ua{i}") for i in range(1, 6)) + " -> Portal to Colossal Summit"
            for a, b in fix.items(): d = d.replace(a, b)
            left, right = [re.sub(r"\s+", " ", x).strip() for x in d.split("->")]
            ings = []
            for part in left.split(" + "):
                m = re.match(r"(\d+) (.*)", part)
                qty, text = (int(m[1]), m[2]) if m else (1, part)
                key = text.lower().replace("standard ", "")
                key = key if key in words else re.sub(r"(ies|es|s)$", lambda k: {"ies": "y", "es": "", "s": ""}[k[0]], key)
                key = key if key in words else re.sub(r"s$", "", text.lower().replace("standard ", ""))
                ings.append(dict(qty=qty, text=text, id=words.get(key)))
            craft = next((c for c, label in CRAFTS if right.startswith(label + " ")), None)
            lines = self.props(r, ("mod {}", "mod {} param", "mod {} min", "mod {} max"), 5)
            group = self.cube_group(left, right)
            out_id = words.get(right.lower().replace("standard ", ""))
            result = re.sub(r"^1 ", "", right)
            title = result if craft else {"Low Quality Rare Item": "Reroll Rare Item (Low)", "High Quality Rare Item": "Reroll Rare Item (High)"}.get(result, result)
            id = f"cube-{slug(left)}-to-{slug(right)}"[:150]
            if id in self.entries: continue
            n += 1
            order = r.get("*order", n)
            slotname = right.split()[-1].lower() if craft else None
            e = self.add(id, "craft" if craft else "cube", title, cats=[f"crafting/{craft}" if craft else f"cube/{group}"], slot="cube", type="Crafted Item" if craft else "Cube Recipe",
                         sub=left, ings=ings, out=out_id, num=order, level=0, tags=self.season(r) + (["Ladder only"] if r.get("ladder") else []), code=r.get("output") if out_id else None,
                         facts=[], sections=[dict(title="Fixed Stats", lines=lines)] if lines else [])
            if craft: e["note"] = "The base can be the normal, exceptional or elite version. Crafted items also roll 1 to 4 random affixes." if slotname not in ("amulet", "ring", "weapon") else "Crafted items also roll 1 to 4 random affixes."
            mats = [i["id"] for i in ings if i["id"]] + ([out_id] if out_id else [])
            for m in dict.fromkeys(mats): self.entries[m].setdefault("recipes", []).append(id)

    @staticmethod
    def cube_group(left, right):
        l, r = left.lower(), right.lower()
        if re.match(r"^(latent |renewed )?(virulent|gelid|magnetic|incendiary|breaching|mystical) ", r): return "sunder"
        if r.endswith(" rune"): return "runes"
        if "portal" in r and "scroll" not in r or r in ("horadric staff", "khalim's will", "token of absolution"): return "quest"
        if re.match(r"^(chipped|flawed|standard|flawless|perfect) ", r): return "gems"
        if "socket" in r: return "sockets"
        if "repaired" in r: return "repair"
        if re.match(r"^(exceptional|elite|normal) ", r): return "upgrade"
        if "potion" in r or r in ("arrows", "bolts"): return "potion"
        return "magic"

    # --- calculators ---
    def tools(self):
        self.add("tool-attack-speed", "tool", "Attack Speed Calculator", cats=["tools/speed"], slot="tool", type="Calculator", sub="Frames per attack for any weapon, skill and buff", sections=[])
        self.add("tool-breakpoints", "tool", "Breakpoints", cats=["tools/breakpoints"], slot="tool", type="Calculator", sub="Faster cast, hit recovery and block steps for every class", sections=[])
        for who, tables in SPEED["breakpoints"].items():
            if (self.classic and who in ("Assassin", "Druid", "Barbarian Mercenary")) or (who == "Warlock" and self.mode != "rotw"): continue
            sec = [dict(title=n, lines=[f"{v}%: {f} frames" for v, f in zip([0] + s, range(top, 0, -1))]) for n, top, s in tables]
            kinds = " and ".join(k for k in ("Cast", "Hit Recovery", "Block") if any(k in n for n, _, _ in tables)).replace(" and ", ", ", max(0, len(tables) > 2 and 1)).lower()
            short = {"Sorceress": "sorc", "Necromancer": "necro", "Paladin": "pally", "Barbarian": "barb", "Amazon": "zon", "Assassin": "sin"}.get(who, who.lower())
            aka = [f"{n} {k}" for n in dict.fromkeys((short, who.lower())) for k in ("fcr", "fhr", "fbr", "breakpoints") if k == "breakpoints" or any({"fcr": "Cast", "fhr": "Hit", "fbr": "Block"}[k] in n2 for n2, _, _ in tables)]
            self.add(f"breakpoints-{slug(who)}", "tool", f"{who} Breakpoints", cats=["tools/breakpoints"], slot="tool", type="Breakpoints", sub=f"Faster {kinds} steps", sections=sec, who=who, aka=aka)

    # --- links back ---
    def crosslinks(self):
        names = {n.lower(): i for n, i in self.skill_id.items()}
        for e in list(self.entries.values()):
            if e["kind"] not in ("unique", "setitem", "set", "runeword"): continue
            text = " | ".join(l for s in e["sections"] for l in s.get("lines", []))
            told = re.findall(r"(?:to cast (?:level \d+|a) |Level [\d-]+ |\+[\d-]+ to )(.+?)(?: on | when | Aura | \(|$| \|)", text)
            uses = list(dict.fromkeys(names[t.lower()] for t in told if t.lower() in names))
            if uses: e["sections"].append(dict(title="Skills", links=uses))
            for u in uses: self.entries[u].setdefault("gives", []).append(e["id"])
        for e in list(self.entries.values()):
            if e["kind"] in ("unique", "setitem"): self.entries[e["base"]].setdefault("special", []).append(e["id"])
            if e["kind"] == "runeword":
                for r in dict.fromkeys(e["runes"]): self.entries[r].setdefault("words", []).append(e["id"])
                for b in e["fits"]: self.entries[b].setdefault("words", []).append(e["id"])
        for e in self.entries.values():
            for key, title in (("opens", "Leads To"), ("feeds", "Boosts"), ("gives", "Items With This Skill"), ("special", "Unique & Set Versions"), ("words", "Runewords"), ("fits", "Bases That Work"), ("recipes", "Cube Recipes")):
                if e.get(key):
                    title = "Runewords You Can Make in It" if key == "words" and e["kind"] == "base" else title
                    e["sections"].append(dict(title=title, links=e.pop(key), fold=key in ("fits", "words", "gives")))

    def run(self):
        for step in (self.bases, self.runes, self.gems, self.uniques, self.sets, self.runewords, self.cube, self.skills, self.areas, self.monsters, self.area_links, self.mercs, self.tools, self.crosslinks): step()
        if self.fmt.unknown: print(self.mode, "stats with no text:", sorted(self.fmt.unknown))
        for e in self.entries.values():
            for s in e["sections"]:
                for l in s.get("links", []): assert l in self.entries, (self.mode, e["id"], l)
        return self.entries


def main(out):
    out = Path(out)
    out.unlink(missing_ok=True)
    db = sqlite3.connect(out)
    db.executescript("CREATE TABLE entry(mode TEXT, id TEXT, kind TEXT, name TEXT, data TEXT, PRIMARY KEY(mode, id)); CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);")
    pages = {}
    for mode in ("classic", "lod", "rotw"):
        m = Mode(mode)
        es = m.run()
        pages[mode] = classpage.pages(mode, es, m.raw["charstats"], SPEED["breakpoints"])
        for key, page in pages[mode].items():  # so that search can find the class pages
            names = [page["name"].lower(), *page["aka"]]
            m.add(f"class-{key}", "class", page["name"], slot="classes", type="Class", level=0, sub="Starting stats, builds, breakpoints, gear and skills",
                  aka=page.pop("aka") + [f"{n} {what}" for n in names for what in ("skills", "build", "builds")], find=["class"])
        db.executemany("INSERT INTO entry VALUES(?,?,?,?,?)", [(mode, e["id"], e["kind"], e["name"], json.dumps({k: v for k, v in e.items() if k == "sections" or v not in (None, [], "")}, ensure_ascii=False)) for e in es.values()])
        count = defaultdict(int)
        for e in es.values(): count[e["kind"]] += 1
        print(f"{mode}: {len(es)} entries", dict(count))
    ids = {r[0] for r in db.execute("SELECT DISTINCT id FROM entry")}
    lost = set(ALIASES) - ids
    if lost: raise SystemExit(f"aliases.json names entries that don't exist: {sorted(lost)}")
    db.execute("INSERT INTO meta VALUES('tree', ?)", (json.dumps(TREE),))
    db.execute("INSERT INTO meta VALUES('speed', ?)", (json.dumps(SPEED),))
    db.execute("INSERT INTO meta VALUES('classes', ?)", (json.dumps(pages, ensure_ascii=False),))
    db.commit(); db.execute("VACUUM"); db.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "cain.db")
