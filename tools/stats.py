"""Turns the game's property codes into the lines you'd read on an item."""

CLASSES = ["Amazon", "Sorceress", "Necromancer", "Paladin", "Barbarian", "Druid", "Assassin", "Warlock"]
CODE = dict(zip("ama sor nec pal bar dru ass war".split(), CLASSES))

# {v} is the rolled value or range. The table's own tooltips swap several of these, so they're spelled out here.
T = {
 "ac": "+{v} Defense", "ac%": "+{v}% Enhanced Defense", "ac-hth": "+{v} Defense vs. Melee", "ac-miss": "+{v} Defense vs. Missile",
 "abs-cold": "+{v} Cold Absorb", "abs-cold%": "Cold Absorb {v}%", "abs-fire": "+{v} Fire Absorb", "abs-fire%": "Fire Absorb {v}%",
 "abs-ltng": "+{v} Lightning Absorb", "abs-ltng%": "Lightning Absorb {v}%", "abs-mag": "+{v} Magic Absorb",
 "addxp": "+{v}% to Experience Gained", "all-stats": "+{v} to All Attributes", "allskills": "+{v} to All Skills",
 "att": "+{v} to Attack Rating", "att%": "{v}% Bonus to Attack Rating", "att-demon": "+{v} to Attack Rating against Demons",
 "att-undead": "+{v} to Attack Rating against Undead", "block": "{v}% Increased Chance of Blocking",
 "charge-noconsume": "+{v}% chance for finishing moves to not consume charges", "cheap": "Reduces all Vendor Prices {v}%",
 "cold-max": "+{v} to Maximum Cold Damage", "cold-min": "+{v} to Minimum Cold Damage",
 "crush": "{v}% Chance of Crushing Blow", "deadly": "{v}% Deadly Strike", "demon-heal": "+{v} Life after each Demon Kill",
 "dex": "+{v} to Dexterity", "str": "+{v} to Strength", "vit": "+{v} to Vitality", "enr": "+{v} to Energy",
 "dmg": "Damage +{v}", "dmg%": "+{v}% Enhanced Damage", "dmg-ac": "{v} to Monster Defense per Hit",
 "dmg-demon": "+{v}% Damage to Demons", "dmg-undead": "+{v}% Damage to Undead", "dmg-max": "+{v} to Maximum Damage", "dmg-min": "+{v} to Minimum Damage",
 "dmg-to-mana": "{v}% Damage Taken Goes to Mana", "dur": "+{v} to Maximum Durability", "ease": "Requirements {v}%",
 "ethereal": "Ethereal", "explosivearrow": "Fires Explosive Arrows or Bolts [{v}]", "magicarrow": "Fires Magic Arrows [{v}]",
 "extra-cold": "+{v}% to Cold Skill Damage", "extra-fire": "+{v}% to Fire Skill Damage", "extra-ltng": "+{v}% to Lightning Skill Damage",
 "extra-mag": "+{v}% to Magic Skill Damage", "extra-pois": "+{v}% to Poison Skill Damage",
 "fire-max": "+{v} to Maximum Fire Damage", "fire-min": "+{v} to Minimum Fire Damage", "fireskill": "+{v} to Fire Skills",
 "freeze": "Freezes Target +{v}", "gold%": "{v}% Extra Gold from Monsters", "half-freeze": "Half Freeze Duration",
 "heal-kill": "+{v} Life after each Kill", "hp": "+{v} to Life", "hp%": "Increase Maximum Life {v}%",
 "ignore-ac": "Ignore Target's Defense", "indestruct": "Indestructible", "knock": "Knockback", "levelreq": "+{v} Required Level",
 "lifesteal": "{v}% Life Stolen per Hit", "manasteal": "{v}% Mana Stolen per Hit", "light": "+{v} to Light Radius",
 "light-thorns": "Attacker Takes Lightning Damage of {v}", "ltng-max": "+{v} to Maximum Lightning Damage", "ltng-min": "+{v} to Minimum Lightning Damage",
 "mag%": "{v}% Better Chance of Getting Magic Items", "mana": "+{v} to Mana", "mana%": "Increase Maximum Mana {v}%", "mana-kill": "+{v} to Mana after each Kill",
 "nofreeze": "Cannot Be Frozen", "noheal": "Prevent Monster Heal", "openwounds": "{v}% Chance of Open Wounds",
 "pierce": "Piercing Attack [{v}]", "pierce-cold": "-{v}% to Enemy Cold Resistance", "pierce-fire": "-{v}% to Enemy Fire Resistance",
 "pierce-ltng": "-{v}% to Enemy Lightning Resistance", "pierce-pois": "-{v}% to Enemy Poison Resistance",
 "pierce-mag": "-{v}% to Enemy Magic Resistance", "pierce-dmg": "-{v}% to Enemy Physical Resistance",
 "red-dmg": "Damage Reduced by {v}", "red-dmg%": "Damage Reduced by {v}%", "red-mag": "Magic Damage Reduced by {v}", "reduce-ac": "-{v}% Target Defense",
 "regen": "Replenish Life +{v}", "regen-mana": "Regenerate Mana {v}%", "regen-stam": "Heal Stamina Plus {v}%",
 "res-all": "All Resistances +{v}", "res-all-max": "+{v}% to All Maximum Resistances", "res-cold": "Cold Resist +{v}%", "res-fire": "Fire Resist +{v}%",
 "res-ltng": "Lightning Resist +{v}%", "res-pois": "Poison Resist +{v}%", "res-mag": "Magic Resist +{v}%",
 "res-cold-max": "+{v}% to Maximum Cold Resist", "res-fire-max": "+{v}% to Maximum Fire Resist",
 "res-ltng-max": "+{v}% to Maximum Lightning Resist", "res-pois-max": "+{v}% to Maximum Poison Resist",
 "res-pois-len": "Poison Length Reduced by {v}%", "rip": "Slain Monsters Rest in Peace", "slow": "Slows Target by {v}%",
 "sock": "Socketed ({v})", "stack": "Increased Stack Size [+{v}]", "stam": "+{v} Maximum Stamina", "stamdrain": "{v}% Slower Stamina Drain",
 "stupidity": "Hit Blinds Target +{v}", "thorns": "Attacker Takes Damage of {v}",
 "dmg-norm": "Adds {v} Damage", "dmg-fire": "Adds {v} Fire Damage", "dmg-ltng": "Adds {v} Lightning Damage", "dmg-cold": "Adds {v} Cold Damage",
 "dmg-mag": "Adds {v} Magic Damage", "dmg-elem": "Adds {v} Fire, Lightning and Cold Damage",
}
for i in "123":
    T["swing" + i] = "+{v}% Increased Attack Speed"; T["cast" + i] = "+{v}% Faster Cast Rate"; T["move" + i] = "+{v}% Faster Run/Walk"
    T["balance" + i] = "+{v}% Faster Hit Recovery"; T["block" + i] = "+{v}% Faster Block Rate"
for kind, name in (("cold", "Cold"), ("fire", "Fire"), ("light", "Lightning"), ("poison", "Poison"), ("magic", "Magic"), ("damage", "Physical")):
    T["pierce-immunity-" + kind] = f"Monster {name} Immunity is Sundered"

PER_LEVEL = {
 "abs-cold/lvl": "Absorbs {v} Cold Damage", "abs-fire/lvl": "Absorbs {v} Fire Damage", "ac/lvl": "+{v} Defense",
 "att%/lvl": "{v}% Bonus to Attack Rating", "att-dem/lvl": "+{v} to Attack Rating against Demons", "att-und/lvl": "+{v} to Attack Rating against Undead",
 "att/lvl": "+{v} to Attack Rating", "deadly/lvl": "{v}% Deadly Strike", "dex/lvl": "+{v} to Dexterity", "str/lvl": "+{v} to Strength", "vit/lvl": "+{v} to Vitality",
 "dmg%/lvl": "+{v}% Enhanced Maximum Damage", "dmg/lvl": "+{v} to Maximum Damage", "dmg-dem/lvl": "+{v}% Damage to Demons", "dmg-und/lvl": "+{v}% Damage to Undead",
 "dmg-cold/lvl": "+{v} to Maximum Cold Damage", "dmg-fire/lvl": "+{v} to Maximum Fire Damage", "dmg-ltng/lvl": "+{v} to Maximum Lightning Damage",
 "gold%/lvl": "{v}% Extra Gold from Monsters", "mag%/lvl": "{v}% Better Chance of Getting Magic Items", "hp/lvl": "+{v} to Life", "mana/lvl": "+{v} to Mana",
 "regen-stam/lvl": "Heal Stamina Plus {v}%", "res-ltng/lvl": "Lightning Resist +{v}%", "stam/lvl": "+{v} Maximum Stamina", "thorns/lvl": "Attacker Takes Damage of {v}",
}
TRIGGERS = {"att-skill": "on attack", "hit-skill": "on striking", "gethit-skill": "when struck", "kill-skill": "when you Kill an Enemy",
            "death-skill": "when you Die", "levelup-skill": "when you Level Up"}
HIDDEN = {"state", "bloody", "fade", "cold-len", "pois-len"}  # visual effects, or folded into another line


def num(x):
    return f"{x:g}"


def rng(a, b):
    a, b = a or 0, b or 0
    if a == b: return num(a)
    if a < 0 and b < 0: a, b = max(a, b), min(a, b)
    return f"{num(a)} to {num(b)}" if b < 0 else f"{num(a)}-{num(b)}"


class Stats:
    def __init__(self, raw, strings, groups):
        self.s = strings
        self.prop = {p["code"].lower(): p for p in raw["properties"] if "code" in p}
        self.shift = {x.get("Stat"): x.get("op param", 3) for x in raw["itemstatcost"]}
        self.groups = {g["code"]: g for g in groups if "code" in g}
        desc = {d["skilldesc"].lower(): d for d in raw["skilldesc"] if "skilldesc" in d}
        self.skill = {}
        for sk in raw["skills"]:
            if "skill" not in sk: continue
            d = desc.get(str(sk.get("skilldesc", "")).lower(), {})
            info = (strings.get(d.get("str name", ""), sk["skill"]), CODE.get(sk.get("charclass")))
            self.skill[str(sk.get("*Id"))] = self.skill.setdefault(sk["skill"].lower(), info)
        self.tabs = {}
        for c in raw["charstats"]:
            if c.get("class") in CLASSES:
                for i in (1, 2, 3):
                    self.tabs[CLASSES.index(c["class"]) * 3 + i - 1] = (strings[c[f"StrSkillTab{i}"]], c["class"])
        self.mon = {str(m.get("*hcIdx")): strings.get(m.get("NameStr"), m["Id"]) for m in raw["monstats"] if "Id" in m}
        self.unknown = set()

    def lines(self, props):
        """props: [(code, param, min, max)] -> [str]"""
        props = [(str(c).lower(), p, a, b) for c, p, a, b in props if c and not str(c).startswith("*")]
        have = {c: (p, a, b) for c, p, a, b in props}
        out = []
        for c, p, a, b in props:
            line = self.line(c, p, a, b, have)
            out += line if isinstance(line, list) else [line] if line else []
        return out

    def line(self, c, p, a, b, have):
        if c in HIDDEN: return None
        for el, name in (("cold", "Cold"), ("fire", "Fire"), ("ltng", "Lightning"), ("pois", "Poison")):
            if c in (el + "-min", el + "-max") and {el + "-min", el + "-max"} <= have.keys():
                if c.endswith("max"): return None
                lo, hi = have[c], have[el + "-max"]
                if el == "pois": return self.poison(have.get("pois-len", (0, 0, 0))[1], lo[1], hi[2])
                return f"Adds {rng(lo[1], hi[2])} {name} Damage"
        if c == "dmg-pois": return self.poison(p, a, b)
        if c in TRIGGERS:
            lvl = f"level {b}" if (b or 0) > 0 else "a"
            tail = "" if (b or 0) > 0 else " (level depends on item level)"
            return f"{a}% Chance to cast {lvl} {self.sk(p)[0]} {TRIGGERS[c]}{tail}"
        if c == "charged": return f"Level {b} {self.sk(p)[0]} ({a} Charges)"
        if c == "aura": return f"Level {rng(a, b)} {self.sk(p)[0]} Aura When Equipped"
        if c == "oskill": return f"+{rng(a, b)} to {self.sk(p)[0]}"
        if c == "skill":
            name, cls = self.sk(p)
            return f"+{rng(a, b)} to {name}" + (f" ({cls} Only)" if cls else "")
        if c == "skilltab":
            text, cls = self.tabs[int(p or 0)]
            return text.replace("%+d", "+%d").replace("%d", rng(a, b)) + f" ({cls} Only)"
        if c in CODE: return f"+{rng(a, b)} to {CODE[c]} Skill Levels"
        if c == "randclassskill": return f"+{p or 3} to Random Character Class Skills"
        if c == "skill-rand":
            cls = self.sk(a)[1]
            return f"+{p} to a Random {cls} Skill"
        if c == "reanimate": return f"{rng(a, b)}% Reanimate as: {self.mon.get(str(p), 'Undead')}"
        if c == "howl": return f"Hit Causes Monster to Flee {rng(round(a * 100 / 128), round(b * 100 / 128))}%"
        if c == "rep-dur": return f"Repairs 1 Durability in {num(100 // (p or a))} Seconds"
        if c == "rep-quant": return f"Replenishes Quantity [1 in {num(round(100 / (p or a), 1))} Seconds]"
        if c == "ease": return f"Requirements {'+' if a > 0 else ''}{rng(a, b)}%"
        if c == "sock" and p: a = b = p
        if c in PER_LEVEL:
            d = 2 ** self.shift.get(self.prop[c]["stat1"], 3)
            lo, hi = (p / d, p / d) if p else (a / d, b / d)
            pct = lambda n: PER_LEVEL[c].replace("{v}", n)
            return f"{pct(rng(lo, hi))} per Character Level ({int(lo)}-{int(hi * 99)})"
        if c in T:
            line = T[c].replace("{v}", rng(a, b))
            return line.replace("+-", "-").replace("--", "+") if "{v}" in T[c] else line
        group = next((g for k, g in self.groups.items() if k.lower() == c), None)
        if group:
            pick = []
            for i in range(1, 9):
                if group.get(f"Prop{i}"):
                    pick += self.lines([(group[f"Prop{i}"], group.get(f"ParMin{i}"), group.get(f"ModMin{i}"), group.get(f"ModMax{i}"))])
            if group["code"] == "skilltab-war": return "+1 to a Random Warlock Skill Tree (Warlock Only)"
            if group.get("PickMode") in (1, 2) and len(pick) > 1: return ["One of: " + " / ".join(pick)]
            return pick
        self.unknown.add(c)
        return None

    def sk(self, p):
        return self.skill.get(str(p).lower()) or (str(p), None)

    @staticmethod
    def poison(frames, a, b):
        frames = frames or 0
        lo, hi = round((a or 0) * frames / 256), round((b or 0) * frames / 256)
        return f"+{rng(lo, hi)} Poison Damage Over {num(round(frames / 25, 1))} Seconds"
