"""The text side of search, shared by the server and tools/train.py so both see words the same way."""
import re
import zlib
from difflib import SequenceMatcher

BUCKETS, DIM = 8192, 48

# What players type -> what the game writes.
SLANG = {
    "fcr": "faster cast rate", "ias": "increased attack speed", "frw": "faster run walk", "fhr": "faster hit recovery", "fbr": "faster block rate",
    "mf": "better chance magic items", "gf": "extra gold monsters", "ll": "life stolen", "ml": "mana stolen", "leech": "stolen", "lifesteal": "life stolen", "manasteal": "mana stolen",
    "cb": "crushing blow", "ow": "open wounds", "ds": "deadly strike", "ed": "enhanced", "dr": "damage reduced", "pdr": "damage reduced", "mdr": "magic damage reduced",
    "cbf": "cannot be frozen", "cnbf": "cannot be frozen", "itd": "ignore target defense", "ar": "attack rating", "res": "resist", "resists": "resist", "resistance": "resist", "resistances": "resist",
    "allres": "all resist", "@res": "all resist", "ctc": "chance cast", "eth": "ethereal", "dmg": "damage", "def": "defense", "str": "strength", "dex": "dexterity", "vit": "vitality",
    "ene": "energy", "hp": "life", "ltng": "lightning", "light": "lightning", "psn": "poison", "tele": "teleport", "immunes": "immune", "immunity": "immune", "immunities": "immune", "merc": "mercenary", "mercs": "mercenary", "hireling": "mercenary", "alvl": "level", "tz": "terror zone", "nm": "nightmare", "wp": "waypoint", "bo": "battle orders", "bc": "battle command", "conc": "concentration",
    "fana": "fanaticism", "convic": "conviction", "medi": "meditation", "amp": "amplify damage", "decrep": "decrepify", "os": "socket", "sox": "sockets", "xp": "experience", "exp": "experience",
    "ammy": "amulet", "ammulet": "amulet", "armour": "armor", "chest": "body armor", "chestpiece": "body armor", "helmet": "helm", "hat": "helm", "sorc": "sorceress", "sorcs": "sorceress",
    "pally": "paladin", "pala": "paladin", "barb": "barbarian", "necro": "necromancer", "nec": "necromancer", "zon": "amazon", "ama": "amazon", "sin": "assassin", "assa": "assassin",
    "dudu": "druid", "lock": "warlock", "rw": "runeword", "uni": "unique", "uniq": "unique", "xbow": "crossbow", "poly": "polearm", "pole": "polearm", "skiller": "grand charm", "ubers": "pandemonium",
    "reroll": "rerolled", "teleporting": "teleport", "teleports": "teleport", "freezing": "frozen", "freeze": "frozen", "unfreezable": "cannot be frozen",
    "socketed": "socket", "sockets": "socket", "repaired": "repair", "repairs": "repair", "recharged": "recharge", "upgraded": "upgrade", "torso": "body",
}
STOP = set("a an the of to for with that which what whats is are i me my lets let gives give giving get gets getting can do does in on and or it its from has have having thing item items one some best good where how "
           "make makes making want need you your be when find add adds plus per level character only".split())

def words(text):
    text = re.sub(r"['’]", "", text.lower())
    out = []
    for w in re.findall(r"[a-z@]+|\d+", text):
        out += SLANG[w].split() if w in SLANG else [w]
    return out


def content(ws):
    return [stem(w) for w in ws if w not in STOP]


def stem(w):
    if len(w) > 4 and w.endswith("ies"): return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"): return w[:-1]
    return w


def features(text):
    """Hashed whole words, plus letter triples so typos still land near the right name."""
    out = []
    for w in content(words(text)):
        out.append(zlib.crc32(b"w:" + w.encode()) % BUCKETS)
        p = f"<{w}>"
        out += [zlib.crc32(b"t:" + p[i:i + 3].encode()) % BUCKETS for i in range(len(p) - 2)]
    return out


def grams(s):
    s = f"  {re.sub(r'[^a-z0-9]+', ' ', re.sub(chr(39), '', s.lower())).strip()} "
    return {s[i:i + 3] for i in range(len(s) - 2)}


def close(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def entry_text(e):
    """Everything on an entry worth searching: what it is, then what it does."""
    parts = [e["name"], e.get("sub", ""), e.get("type", ""), KIND_WORDS.get(e["kind"], ""), " ".join(e.get("tags", []))]
    parts += [str(v) for k, v in e.get("facts", []) if k in ("Tier", "Class", "Weight")]
    parts += [r.replace("rune-", "") for r in e.get("runes", [])]
    parts += e.get("find", [])
    for s in e.get("sections", []): parts += s.get("lines", [])
    return " . ".join(parts)


KIND_WORDS = {"unique": "unique", "setitem": "set item", "set": "set", "runeword": "runeword", "rune": "rune", "gem": "gem", "cube": "cube recipe", "craft": "crafted recipe craft", "base": "base", "skill": "skill", "monster": "monster",
              "boss": "boss monster", "class": "class", "area": "area zone map", "merc": "mercenary merc hireling", "tool": "calculator breakpoints"}
