"""Works out what each skill does at each level by running the formulas in the game's own tables.

Everything is worked out with no points in any other skill, so synergies and masteries aren't included.
Numbers are cut down to whole ones at every division, the way the game does it.
"""
import re

LEVELS = 40
TOKEN = re.compile(r"\s*(?:(\d+)|([A-Za-z_]\w*)|'([^']*)'|(>=|<=|==|!=|[-+*/()?:.,<>]))")
MASTERY = {"math": r"passive_mastery_\w+_th$", "madm": r"passive_mastery_\w+_dmg$", "macr": r"passive_mastery_\w+_crit$", "manc": r"passive_mastery_noconsume$",
           "mapi": r"skill_pierce$", "mair": r"passive_mastery_item_req_percent$"}


class Unknown(Exception):
    """A value that depends on something outside the skill, like your character's level."""


def div(a, b):
    if not b: return 0
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def climb(base, steps, lvl):
    """The game's five growth brackets: levels 2-8, 9-16, 17-22, 23-28 and 29 on."""
    if lvl < 1: return 0
    out, last = base, 1
    for top, step in zip((8, 16, 22, 28, 10 ** 6), steps):
        out += max(0, min(lvl, top) - last) * step
        last = max(last, min(lvl, top))
    return out


class Calc:
    def __init__(self, raw):
        self.skills = {s["skill"].lower(): s for s in raw["skills"] if "skill" in s}
        self.missiles = {m["Missile"].lower(): m for m in raw["missiles"] if "Missile" in m}
        self.desc = {d["skilldesc"]: d for d in raw["skilldesc"] if "skilldesc" in d}

    def run(self, expr, row, lvl, depth=0):
        if isinstance(expr, (int, float)): return int(expr)
        if depth > 8: raise Unknown("loop")
        toks = [next((k, g) for k, g in zip("nis.", m.groups()) if g is not None) for m in TOKEN.finditer(str(expr).strip().strip('"'))]
        p = Parser(self, toks, row, lvl, depth)
        out = p.ternary()
        if p.i != len(toks): raise Unknown(f"can't read {expr}")
        return out

    def field(self, name, row, lvl, depth=0):
        g = lambda k: row.get(k) or 0
        missile = "Missile" in row
        m = re.fullmatch(r"par?(\d+)", name)
        if m: return int(g(f"Param{m[1]}"))
        m = re.fullmatch(r"(ln|dm)(\d)(\d)", name)
        if m:
            a, b = (int(g(f"Param{int(x) or 10}")) for x in m.groups()[1:])
            if m[2] == "9": b = int(g("Param10"))  # "91" means 9 and 10
            if lvl < 1: return 0
            return a + (lvl - 1) * b if m[1] == "ln" else a + div(div(110 * lvl, lvl + 6) * (b - a), 100)
        if name in ("lvl", "blvl"): return lvl
        shift = g("HitShift")
        if name in ("edmn", "edmx", "enma", "exma", "edns", "edxs", "enms", "exms"):
            hi = name in ("edmx", "exma", "edxs", "exms")
            K = "Max" if hi else "Min"
            v = climb(g("E" + K), [g(f"{K}ELev{i}") if missile else g(f"E{K}Lev{i}") for i in range(1, 6)], lvl) << shift
            return v if name.endswith("s") else v >> 8
        if name in ("pnma", "pxma"):
            K = "Min" if name == "pnma" else "Max"
            return climb(g(K + ("Damage" if missile else "Dam")), [g(f"{K}LevDam{i}") for i in range(1, 6)], lvl) << shift >> 8
        if name == "edln":
            if lvl < 1: return 0
            return g("ELen") + max(0, min(lvl, 8) - 1) * g("ELevLen1") + max(0, min(lvl, 16) - 8) * g("ELevLen2") + max(0, lvl - 16) * g("ELevLen3")
        if name == "rang": return self.run(g("Range"), row, lvl, depth + 1) + max(0, lvl - 1) * g("LevRange")
        if name == "mael": return 0
        if name == "usmc": return max(g("mana") + (lvl - 1) * g("lvlmana") << g("manashift"), g("minmana") << 8)
        if name == "mps": return div(self.field("usmc", row, lvl) * 25, 256)
        if name == "toht": return g("ToHit") + (lvl - 1) * g("LevToHit") if g("ToHit") or g("LevToHit") else self._stat("item_tohit_percent$", row, lvl, depth)
        if name in MASTERY: return self._stat(MASTERY[name], row, lvl, depth)
        m = re.fullmatch(r"(clc|ast|pst|ps)(\d+)", name)
        if m:
            k = {"clc": "calc", "ast": "aurastatcalc", "pst": "passivecalc", "ps": "passivecalc"}[m[1]] + m[2]
            return self.run(row[k], row, lvl, depth + 1) if row.get(k) not in (None, "") else 0
        if name == "len" and row.get("auralencalc"): return self.run(row["auralencalc"], row, lvl, depth + 1)
        if name == "rng" and row.get("aurarangecalc"): return self.run(row["aurarangecalc"], row, lvl, depth + 1)
        m = re.fullmatch(r"m([123])(en|ex|eo|ey|nm|xm|rn)", name)
        if m:
            mis = self.missiles.get(str(self.desc.get(row.get("skilldesc"), {}).get(f"descmissile{m[1]}", "")).lower())
            if mis: return self.field({"en": "edmn", "ex": "edmx", "eo": "edns", "ey": "edxs", "nm": "pnma", "xm": "pxma", "rn": "rang"}[m[2]], mis, lvl)
        raise Unknown(name)

    def _stat(self, pat, row, lvl, depth):
        for kind, calc in (("passivestat", "passivecalc"), ("aurastat", "aurastatcalc")):
            for i in range(1, 15):
                if re.match(pat, str(row.get(f"{kind}{i}", ""))): return self.run(row.get(f"{calc}{i}", 0), row, lvl, depth + 1)
        return 0


class Parser:
    def __init__(self, calc, toks, row, lvl, depth):
        self.c, self.t, self.i, self.row, self.lvl, self.depth = calc, toks, 0, row, lvl, depth

    def peek(self): return self.t[self.i][1] if self.i < len(self.t) else None

    def take(self, want=None):
        if self.i >= len(self.t) or (want and self.t[self.i][1] != want): raise Unknown(f"expected {want}")
        self.i += 1
        return self.t[self.i - 1]

    def ternary(self):
        a = self.compare()
        if self.peek() == "?":
            self.take(); b = self.ternary(); self.take(":"); c = self.ternary()
            return b if a else c
        return a

    def compare(self):
        a = self.add()
        while self.peek() in (">=", "<=", "==", "!=", "<", ">"):
            op = self.take()[1]; b = self.add()
            a = int({">=": a >= b, "<=": a <= b, "==": a == b, "!=": a != b, "<": a < b, ">": a > b}[op])
        return a

    def add(self):
        a = self.mul()
        while self.peek() in ("+", "-"): a = a + self.mul() if self.take()[1] == "+" else a - self.mul()
        return a

    def mul(self):
        a = self.unary()
        while self.peek() in ("*", "/"): a = a * self.unary() if self.take()[1] == "*" else div(a, self.unary())
        return a

    def unary(self):
        if self.peek() == "-": self.take(); return -self.unary()
        if self.peek() == "+": self.take(); return self.unary()
        return self.atom()

    def atom(self):
        kind, v = self.take()
        if kind == "n": return int(v)
        if v == "(":
            a = self.ternary(); self.take(")")
            return a
        if kind != "i": raise Unknown(v)
        if self.peek() != "(": return self.c.field(v, self.row, self.lvl, self.depth)
        self.take("(")
        if v in ("min", "max"):
            a = self.ternary(); self.take(","); b = self.ternary(); self.take(")")
            return min(a, b) if v == "min" else max(a, b)
        name = self.take()[1].lower(); self.take(".")
        if v == "stat": self.take(); self.take(")"); return 0
        if v == "miss":
            f = self.take()[1]; self.take(")")
            if name not in self.c.missiles: raise Unknown(name)
            return self.c.field(f, self.c.missiles[name], self.lvl, self.depth)
        other = self.c.skills.get(name)
        if not other: raise Unknown(name)
        if v == "sklvl":
            at = self.c.field(self.take()[1], self.row, self.lvl, self.depth); self.take("."); f = self.take()[1]; self.take(")")
            return self.c.field(f, other, at, self.depth + 1)
        if v == "skill":
            f = self.take()[1]; self.take(")")
            return self.c.field(f, other, self.lvl if other is self.row else 0, self.depth + 1)
        raise Unknown(v)


def fill(text, vals):
    vals = list(vals)
    return re.sub(r"%\+?d", lambda m: ("+" if "+" in m[0] and not str(vals[0]).startswith("-") else "") + str(vals.pop(0)) if vals else m[0], text).replace("%%", "%")


def short(x): return f"{round(x, 1):g}"


class Skills:
    def __init__(self, raw, strings, clean):
        self.calc, self.s = Calc(raw), lambda k: clean(strings.get(k, "")).replace("\n", " ") if k else ""
        self.block = lambda k: "\n".join(l.strip() for l in clean(strings.get(k, "")).split("\n")) if k else ""  # a description, lines kept
        self.skipped = []

    def read(self, row):
        """-> (lines that change with level, lines that don't, synergies)"""
        d = self.calc.desc[row["skilldesc"]]
        name = self.s(d.get("str name"))
        level, fixed, syn = [], [], []
        order = [("desc", i) for i in range(9, 0, -1)] + [("dsc2", i) for i in range(1, 10)] + [("dsc3", i) for i in range(1, 10)]  # the game draws the first block bottom up
        for part, i in order:
            kind = d.get(f"{part}line{i}")
            if not kind or kind in (13, 34, 40, 78): continue  # a minion's own life and damage, and headings
            a, b = self.s(d.get(f"{part}texta{i}")), self.s(d.get(f"{part}textb{i}"))
            ca, cb = d.get(f"{part}calca{i}", 0), d.get(f"{part}calcb{i}", 0)
            try: rows = [self.line(kind, a, b, ca, cb, row, l) for l in range(1, LEVELS + 1)]
            except Unknown as e:
                self.skipped.append((name, a, str(e)))
                continue
            if kind == 74 and a and "%" not in a:  # an extra the skill picks up at some level
                at = next((l for l in range(1, LEVELS + 1) if self.calc.run(ca, row, l)), None)
                if at: fixed.append(a + (f" (from level {at})" if at > 1 else ""))
                continue
            if not a or (kind != 18 and all(re.fullmatch(r"\D*[+-]?0(-0)?\D*", r) for r in rows)): continue
            if part == "dsc3": syn.append(rows[0])
            elif len(set(rows)) == 1: fixed.append(rows[0])
            else: level.append(rows)
        if row.get("SrcDam") and not any("Weapon Damage" in f for f in fixed): fixed.append(f"{short(row['SrcDam'] * 100 / 128)}% of Weapon Damage")
        return level, fixed, syn

    def line(self, kind, a, b, ca, cb, row, lvl):
        run = lambda e: self.calc.run(e, row, lvl)
        if kind == 18: return a
        if kind in (31, 36):
            v = run(ca) / (run(cb) or 1)
            return fill(a if v == 1 or not b else b, [short(v)])
        if kind == 74: return fill(a, [run(ca)])
        if kind in (41, 75): return self.span(a, run(ca), run(cb))
        if kind == 76: return fill(a.replace("%s", b, 1), [run(ca)])
        if kind == 77: return fill(a.replace("%s", b, 1), [run(ca), run(cb)])
        if kind == 79: return fill(a.replace("%s", b, 1), [short(run(ca) / (run(cb) or 1))])
        raise Unknown(f"line type {kind}")

    @staticmethod
    def span(a, lo, hi):
        if len(re.findall(r"%\+?d", a)) < 2: return fill(a, [lo])
        if lo == hi: a = re.sub(r"(%\+?d)-%\+?d", r"\1", a)
        return fill(a, [lo, hi])
