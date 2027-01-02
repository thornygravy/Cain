"""What each class page shows: starting stats, builds, breakpoints and the gear made for that class."""
import json
import re
from pathlib import Path

from stats import CLASSES

ROOT = Path(__file__).resolve().parent.parent
PAGES = json.loads((ROOT / "data/classes.json").read_text())  # the one-line description and the builds
MAIN = ("Faster Cast Rate", "Faster Cast Rate, Lightning and Chain Lightning", "Faster Hit Recovery", "Faster Block Rate")


def bonuses(lines, cls):
    """The skill bonuses among an item's stat lines, shortened for a table."""
    out = []
    for l in lines:
        if m := re.fullmatch(rf"\+(\S+) to {cls} Skill Levels", l): out.append(f"+{m[1]} {cls} skills")
        elif m := re.fullmatch(r"\+(\S+) to All Skills", l): out.append(f"+{m[1]} all skills")
        elif m := re.fullmatch(rf"\+(\S+) to (.+?) \({cls} Only\)", l): out.append(f"+{m[1]} {m[2].removesuffix(' Skills')}")
        elif m := re.fullmatch(r"\+(\S+) to (Fire) Skills", l): out.append(f"+{m[1]} {m[2]}")
    return out


def pages(mode, entries, charstats, breakpoints):
    named = {}
    for e in entries.values():
        if e["kind"] in ("unique", "set", "runeword", "setitem"): named.setdefault(e["name"], e)
    stats = {c["class"]: c for c in charstats}
    out = {}
    for cls in CLASSES:
        key = cls.lower()
        skills = {e["name"]: e["id"] for e in entries.values() if e["kind"] == "skill" and e["cats"][0] == f"classes/{key}/skills"}
        if not skills: continue
        c = stats[cls]

        def find(table, name, what):
            if name not in table: raise SystemExit(f"{mode}: classes.json lists a {what} that doesn't exist for the {cls}: {name}")
            return table[name]

        # Classic has no synergies or runewords, so none of the builds hold there
        builds = [] if mode == "classic" else [dict(name=b["name"], what=b["what"],
                    skills=[dict(id=find(skills, n, "skill"), name=n) for n in b["skills"]],
                    gear=[{k: find(named, n, "item")[k] for k in ("id", "name", "kind")} for n in b["gear"]]) for b in PAGES[cls]["builds"]]

        own, others = [], []
        for e in entries.values():
            stat = [l for s in e["sections"] if s["title"] == "Stats" for l in s.get("lines", [])]
            if e["kind"] == "unique":
                mine = f"{cls} Only" in e["tags"]
                got = bonuses(stat, cls)
                if not mine and not any(cls in l for l in stat if bonuses([l], cls)): continue
                (own if mine else others).append(dict(id=e["id"], name=e["name"], kind="unique", base=e["sub"], level=e["level"], bonus=", ".join(got)))
            elif e["kind"] == "set" and ["Class", cls] in e["facts"]:
                full = [l for s in e["sections"] if s["title"] == "Full Set Bonus" for l in s["lines"]]
                pieces = e["sections"][0]["links"]
                # the game files some sets under a class that anyone can wear, like Vidala's Rig, so look for something really made for it
                if not any(f"{cls} Only" in entries[p]["tags"] for p in pieces) and not any(f"{cls} Skill Levels" in l for l in full): continue
                got = ", ".join(bonuses(full, cls))
                own.append(dict(id=e["id"], name=e["name"], kind="set", base=f"Set, {len(pieces)} pieces", level=e["level"], bonus=got and f"{got} with the full set"))
        order = lambda r: (r["level"], r["name"])

        tables = breakpoints[cls]
        main = sorted((t for t in tables if t[0] in MAIN), key=lambda t: MAIN.index(t[0]))
        out[key] = dict(
            name=cls, about=PAGES[cls]["about"], builds=builds, aka=PAGES[cls]["aka"],
            stats=[["Strength", c["str"]], ["Dexterity", c["dex"]], ["Vitality", c["vit"]], ["Energy", c["int"]], ["Life", c["vit"] + c["hpadd"]]],
            life=[c["LifePerLevel"] / 4, c["LifePerVitality"] / 4],
            breakpoints=[[title, [[v, top - i] for i, v in enumerate([0] + steps)]] for title, top, steps in main], more=len(tables) > len(main),
            gear=sorted(own, key=order), others=sorted(others, key=order),
            all_gear=sum(f"classes/{key}/gear" in e["cats"] for e in entries.values()))
    return out
