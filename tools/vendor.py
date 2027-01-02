"""Copies the game tables Cain needs out of a blizzhackers/d2data checkout into data/raw.

    python tools/vendor.py /path/to/d2data

Only run this when the game gets a patch. d2data's json/ is Reign of the Warlock; json/base is Lord of Destruction.
"""
import json, re, sys
from pathlib import Path

TABLES = ("armor weapons misc itemtypes uniqueitems sets setitems runes gems cubemain properties itemstatcost skills skilldesc charstats monstats "
          "levels superuniques hireling monlvl missiles").split()
SHARED = "propertygroups"
LEVELED = r"HitShift|EType|E(Min|Max|Len)|E(Min|Max)Lev\d|(Min|Max)ELev\d|ELevLen\d|(Min|Max)(Dam|LevDam\d)|(Min|Max)Damage|Src(Dam|Damage)|Param\d+"
KEEP = {  # the big tables: only the columns matching these are used
    "skills": r"skill|\*Id|charclass|skilldesc|reqlevel|reqskill\d|InGame|calc\d|(aura|passive)stat\d+|aurastatcalc\d|passivecalc\d+|auralencalc|aurarangecalc|minmana|manashift|mana|lvlmana|ToHit|LevToHit|" + LEVELED,
    "skilldesc": r"skilldesc|Skill(Page|Row|Column)|str (name|long)|descmissile\d|desc(line|text[ab]|calc[ab])\d|dsc[23](line|text[ab]|calc[ab])\d",
    "missiles": r"Missile|Range|LevRange|" + LEVELED,
    "charstats": r"class|StrAllSkills|StrSkillTab\d|str|dex|int|vit|hpadd|LifePerLevel|LifePerVitality|BlockFactor",
    "monstats": r"Id|\*hcIdx|NameStr|enabled|killable|boss|demon|[lh]Undead|noRatio|Level(\([NH]\))?|(Res(Dm|Ma|Fi|Li|Co|Po)|Drain|AC)(\([NH]\))?|(min|max|Min|Max)HP(\([NH]\))?",
    "levels": r"Id|Act|LevelName|MonLvl(Ex)?(\([NH]\))?|[nu]?mon\d+|Vis\d|Waypoint",
    "superuniques": r"Superunique|Name|Class|Mod\d",
    "monlvl": r"Level|(L-)?(HP|AC)(\([NH]\))?",
    "hireling": r"Hireling|\*SubType|Version|Act|Difficulty|Level|HP|HP/Lvl|Defense|Def/Lvl|Str|Str/Lvl|Dex|Dex/Lvl|Dmg-(Min|Max)|Dmg/Lvl|ResistFire|ResistFire/Lvl|Skill\d|Level\d|LvlPerLvl\d",
    "itemstatcost": r"Stat|op param",
}
DROP = re.compile(r"Magic(Lvl|Min|Max)$|sound|gfx|^flippy|^\*(Tooltip|eol|Desc)|^(cost|gamble cost|transtbl|bitfield1|lineNumber)$")

src, out = Path(sys.argv[1]) / "json", Path(__file__).parent.parent / "data/raw"
strings_used = set()
for mode, folder in (("lod", src / "base"), ("rotw", src)):
    for t in TABLES + ([SHARED] if mode == "rotw" else []):
        rows = json.loads((folder / f"{t}.json").read_text())
        rows = rows if isinstance(rows, list) else list(rows.values())
        if t in KEEP:
            rows = [{k: v for k, v in r.items() if re.fullmatch(KEEP[t], k)} for r in rows]
        rows = [{k: v for k, v in r.items() if v not in ("", None) and not DROP.search(k)} for r in rows]
        text = "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"
        (out / mode).mkdir(parents=True, exist_ok=True)
        (out / mode / f"{t}.json").write_text(text)
        strings_used |= {str(v) for r in rows for v in r.values()}
names = json.loads((src / "allstrings-eng.json").read_text())
names = {k: v for k, v in names.items() if k in strings_used}
(out / "strings.json").write_text(json.dumps(names, ensure_ascii=False, indent=0))

import csv  # noqa: E402

where = [dict(name=r["Name"], area=int(r["Area ID"])) for r in csv.DictReader((src.parent / "superboss_hell.csv").open())]
zones = [[l["level_id"] for l in z.get("levels", []) if l.get("level_id")] for z in json.loads((src / "desecratedzones.json").read_text())["desecrated_zones"][0]["zones"]]
(out / "world.json").write_text(json.dumps({"bosses": where, "terror_zones": zones}))
