"""Copies the game tables Cain needs out of a blizzhackers/d2data checkout into data/raw.

    python tools/vendor.py /path/to/d2data

Only run this when the game gets a patch. d2data's json/ is Reign of the Warlock; json/base is Lord of Destruction.
"""
import json, re, sys
from pathlib import Path

TABLES = "armor weapons misc itemtypes uniqueitems sets setitems runes gems cubemain properties itemstatcost skills skilldesc charstats monstats".split()
SHARED = "propertygroups"
KEEP = {  # the big tables: only these columns are used
    "skills": "skill *Id charclass skilldesc reqlevel",
    "skilldesc": "skilldesc str name",
    "charstats": "class StrAllSkills StrSkillTab1 StrSkillTab2 StrSkillTab3",
    "monstats": "Id *hcIdx NameStr",
    "itemstatcost": "Stat op param",
}
DROP = re.compile(r"Magic(Lvl|Min|Max)$|sound|gfx|^flippy|^\*(Tooltip|eol|Desc)|^(cost|gamble cost|transtbl|bitfield1|lineNumber)$")

src, out = Path(sys.argv[1]) / "json", Path(__file__).parent.parent / "data/raw"
strings_used = set()
for mode, folder in (("lod", src / "base"), ("rotw", src)):
    for t in TABLES + ([SHARED] if mode == "rotw" else []):
        rows = json.loads((folder / f"{t}.json").read_text())
        rows = rows if isinstance(rows, list) else list(rows.values())
        if t in KEEP:
            cols = [c for c in ("Stat", "op param", "str name") if c in KEEP[t]] + KEEP[t].split()
            rows = [{k: v for k, v in r.items() if k in cols} for r in rows]
        rows = [{k: v for k, v in r.items() if v not in ("", None) and not DROP.search(k)} for r in rows]
        text = "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"
        (out / mode).mkdir(parents=True, exist_ok=True)
        (out / mode / f"{t}.json").write_text(text)
        strings_used |= {str(v) for r in rows for v in r.values()}
names = json.loads((src / "allstrings-eng.json").read_text())
names = {k: v for k, v in names.items() if k in strings_used}
(out / "strings.json").write_text(json.dumps(names, ensure_ascii=False, indent=0))
