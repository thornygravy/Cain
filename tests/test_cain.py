import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if not (ROOT / "cain.db").exists(): subprocess.run([sys.executable, str(ROOT / "tools/build.py")], check=True)
os.environ.setdefault("CAIN_IMAGES", "/nonexistent")

from fastapi.testclient import TestClient  # noqa: E402

from app.images import Images, sprite_to_png  # noqa: E402
from app.main import MODES, WIKI, app  # noqa: E402

web = TestClient(app)
get = lambda m, i: web.get(f"/api/{m}/entry/{i}").json()
lines = lambda e: [l for s in e["sections"] for l in s.get("lines", [])]


def test_counts_match_the_real_game():
    count = lambda m, k: sum(e["kind"] == k for e in WIKI[m].entries)
    assert (count("lod", "set"), count("lod", "setitem"), count("lod", "rune"), count("lod", "gem")) == (32, 127, 33, 35)
    assert (count("classic", "set"), count("classic", "rune"), count("classic", "runeword")) == (16, 0, 0)


@pytest.mark.parametrize("id,want", [
    ("unique-harlequin-crest", ["+2 to All Skills", "+1.5 to Life per Character Level (1-148)", "Damage Reduced by 10%", "50% Better Chance of Getting Magic Items"]),
    ("runeword-enigma", ["+750-775 Defense", "+1 to Teleport", "+45% Faster Run/Walk"]),
    ("runeword-infinity", ["Level 12 Conviction Aura When Equipped", "-45-55% to Enemy Lightning Resistance"]),
    ("unique-raven-frost", ["Cold Absorb 20%", "Cannot Be Frozen"]),
    ("rune-hel", ["Requirements -20%", "Requirements -15%"]),
    ("unique-hellfire-torch", ["+3 to Random Character Class Skills"]),
    ("unique-war-traveler", ["30-50% Better Chance of Getting Magic Items"]),
])
def test_known_stats(id, want):
    have = lines(get("lod", id))
    for w in want: assert w in have, have


def test_modes_keep_their_own_things():
    assert "runeword-authority" in WIKI["rotw"].by_id and "runeword-authority" not in WIKI["lod"].by_id
    assert not any(c.startswith("classes/warlock") for m in ("lod", "classic") for e in WIKI[m].entries for c in e.get("cats", []))
    r = web.get("/api/classic/entry/runeword-enigma")
    assert r.status_code == 404 and r.json()["detail"]["modes"] == ["lod", "rotw"]
    assert get("lod", "runeword-eternity")["modes"]["rotw"] == "differs" and get("lod", "runeword-enigma")["modes"]["rotw"] == "same"
    assert get("lod", "set-tal-rashas-wrappings")["modes"]["rotw"] == "same"


def test_monarch_page():
    e = get("lod", "base-monarch")
    facts = dict(e["facts"])
    assert facts["Defense"] == "133-148" and facts["Required Strength"] == 156 and facts["Required Level"] == 54 and e["sock"] == 4
    assert "runeword-spirit" in {l for s in e["sections"] for l in s.get("links", [])}


@pytest.mark.parametrize("mode", MODES)
def test_every_page_loads(mode):
    for e in WIKI[mode].entries:
        r = web.get(f"/api/{mode}/entry/{e['id']}")
        assert r.status_code == 200, e["id"]
        text = json.dumps(r.json())
        assert "{v}" not in text and "None" not in " ".join(lines(e)), e["id"]


def test_search():
    q = json.loads((ROOT / "tests/queries.json").read_text())
    ids = [[e["id"] for e in web.get("/api/lod/search", params={"q": t}).json()] for t, _ in q]
    top = sum(i[:1] == [w] for i, (_, w) in zip(ids, q))
    assert top >= len(q) * .88
    assert sum(w in i[:3] for i, (_, w) in zip(ids, q)) >= len(q) * .95
    for t in ("", "   ", "zzzzqqq", "'; DROP TABLE entry", "<script>", "%"): assert web.get("/api/lod/search", params={"q": t}).status_code == 200


def at(e, wording, level):
    return next(a + v[level - 1] + b for a, b, v in e["levels"] if wording in a + b + v[0])


def test_skill_numbers():
    """Well known values, with no synergies."""
    assert at(get("lod", "skill-fanaticism"), "Attack Speed", 1) == "Attack Speed: +14%" and at(get("lod", "skill-fanaticism"), "Attack Speed", 20) == "Attack Speed: +35%"
    assert at(get("lod", "skill-conviction"), "Resist", 20) == "Resist All: -125%"
    assert at(get("lod", "skill-battle-orders"), "Max Life", 1) == "Max Life: +35%"
    assert at(get("lod", "skill-blizzard"), "Cold Damage", 1) == "Cold Damage: 45-75"
    assert at(get("lod", "skill-teleport"), "Mana", 1) == "Mana Cost: 24"
    for m, n in (("classic", 150), ("lod", 210), ("rotw", 240)): assert sum(e["kind"] == "skill" for e in WIKI[m].entries) == n


def test_world():
    rows = lambda e: {r[0]: r[1:] for s in e["sections"] if s.get("table") for r in s["table"]["rows"]}
    andy = rows(get("lod", "boss-andariel"))
    assert andy["Life online"][2] == "60,031" and andy["Life"][0] == "1,024" and andy["Fire"][2] == "-50%"
    assert get("lod", "area-ancient-tunnels")["alvl"][2] == 85
    assert "area-catacombs-level-4" in {l for s in get("lod", "boss-andariel")["sections"] for l in s.get("links", [])}
    assert "merc-desert-mercenary-might" in WIKI["lod"].by_id and "merc-barbarian-frenzy" not in WIKI["classic"].by_id
    assert not any(e["sub"].startswith("Act 5") for e in WIKI["classic"].entries if e["kind"] == "area")
    assert "skill-teleport" in {l for s in get("lod", "runeword-enigma")["sections"] for l in s.get("links", [])}


def sprite(w, h, version=31): return b"SpA1" + struct.pack("<HHII", version, w, w, h) + b"\0" * 24 + bytes([255, 0, 0, 255]) * w * h


# "IAS:frames" steps as published by the community calculators
SPEEDS = [
    (dict(who="Desert Mercenary", skill="normal", weapon=dict(wsm=0, grip="2ht")), "0:15 9:14 18:13 30:12 48:11 75:10 125:9"),
    (dict(who="Barbarian", skill="normal", weapon=dict(wsm=0, grip="2hs", either=True)), "0:17 8:16 15:15 26:14 39:13 58:12 86:11 138:10"),
    (dict(who="Barbarian", skill="normal", onehand=True, weapon=dict(wsm=0, grip="2hs", either=True)), "0:15 9:14 18:13 30:12 48:11 75:10 125:9"),
    (dict(who="Warlock", skill="normal", weapon=dict(wsm=0, grip="1hs")), "0:15 9:14 18:13 30:12 48:11 75:10 125:9"),
    (dict(who="Amazon", skill="normal", weapon=dict(wsm=0, grip="1hs")), "0:13 9:12 20:11 37:10 63:9 105:8 200:7"),
    (dict(who="Amazon", skill="normal", weapon=None), "0:11 11:10 26:9 48:8 86:7 180:6"),
    (dict(who="Paladin", skill="zeal", weapon=dict(wsm=-30, grip="1hs"), buffs=dict(fanaticism=20)), "0:5, last hit 9 3:5, last hit 8 11:4, last hit 8"),
]


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_attack_speed():
    js = """const S = require(process.argv[1] + '/app/static/speed.js'), data = require(process.argv[1] + '/data/speed.json');
    const say = c => S.steps({ data, buffs: {}, ...c }).map(s => s.ias + ':' + s.text).join(' ');
    const knife = { wsm: -20, grip: '1ht' }, sword = { wsm: 0, grip: '1hs' }, frenzy = S.attack({ data, who: 'Barbarian', skill: 'frenzy', buffs: {}, weapon: knife, second: sword });
    console.log(JSON.stringify([JSON.parse(process.argv[2]).map(say), frenzy.eias, frenzy.text]))"""
    r = subprocess.run(["node", "-e", js, str(ROOT), json.dumps([c for c, _ in SPEEDS])], capture_output=True, text=True, check=True)
    have, eias, frames = json.loads(r.stdout)
    assert have == [want for _, want in SPEEDS]
    assert (eias, frames) == (-20, "22")  # both weapons averaged


def test_breakpoints_follow_the_formula():
    """Most tables can be worked out from one animation length, so check the typed ones that way."""
    def table(length, base, cap, sequence):
        out, last = [], None
        for v in range(700):
            f = -(-256 * length // (256 * (base + min(cap, 120 * v // (120 + v))) // 100)) - (not sequence)
            if f != last: out.append((v, f)); last = f
        return out
    speed = web.get("/api/speed").json()
    find = lambda who, name: next([(v, top - i) for i, v in enumerate([0] + steps)] for n, top, steps in speed["breakpoints"][who] if n == name)
    for who, n in dict(Amazon=20, Sorceress=14, Necromancer=16, Paladin=16, Barbarian=14, Assassin=17, Warlock=16).items():
        assert find(who, "Faster Cast Rate") == table(n, 100, 75, False), who
    for who, n in dict(Amazon=6, Sorceress=8, Necromancer=7, Paladin=5, Barbarian=5, Druid=7, Assassin=5, Warlock=7).items():
        assert find(who, "Faster Hit Recovery") == table(n, 50, 999, False), who


def test_runeword_filters():
    r = {e["id"]: e for e in web.get("/api/lod/list/runewords").json()}
    assert r["runeword-spirit"]["fits"] == ["Paladin Shield", "Shield", "Sword"]
    assert "Amazon Bow" in r["runeword-faith"]["fits"] and "Sword" not in r["runeword-faith"]["fits"]
    assert any("Crushing Blow" in l for l in r["runeword-destruction"]["extra"] + r["runeword-destruction"]["lines"])


def test_no_leftover_placeholders():
    assert "+2 to Combat Skills (Barbarian Only)" in json.dumps(get("lod", "unique-arreats-face"))
    for m, w in WIKI.items():
        bad = [e["id"] for e in w.entries if "%+" in json.dumps(e) or "%d" in json.dumps(e) or "%s" in json.dumps(e)]
        assert not bad, (m, bad)


def test_random():
    for m in WIKI:
        r = web.get(f"/api/{m}/random").json()
        assert r["id"] in WIKI[m].by_id and r["kind"] in ("unique", "setitem", "runeword") and "lines" in r


def test_calculator_weapons():
    w = {x["id"]: x for x in web.get("/api/lod/weapons").json()}
    assert len(w) == 300 and w["base-phase-blade"]["wsm"] == -30 and w["base-colossus-blade"]["either"] and w["base-javelin"]["thrown"]
    assert w["base-matriarchal-bow"]["only"] == "Amazon"
    assert "breakpoints-warlock" not in WIKI["lod"].by_id and "breakpoints-warlock" in WIKI["rotw"].by_id and "breakpoints-druid" not in WIKI["classic"].by_id


def test_pictures(tmp_path):
    (tmp_path / "hd/items").mkdir(parents=True); (tmp_path / "ui/shield").mkdir(parents=True)
    (tmp_path / "hd/items/items.json").write_text('[{"uit": {"asset": "shield/monarch"}}]')
    (tmp_path / "ui/shield/monarch.sprite").write_bytes(sprite(4, 6))
    (tmp_path / "unique-stormshield.png").write_bytes(b"mine")
    im = Images(tmp_path)
    data, kind = im.load(im.find({"id": "base-monarch", "code": "uit"}))
    assert data.startswith(b"\x89PNG") and kind == "image/png"
    assert im.load(im.find({"id": "unique-stormshield", "code": "uit"}))[0] == b"mine"
    assert im.find({"id": "base-aegis", "code": "uow"}) is None
    with pytest.raises(ValueError): sprite_to_png(b"junk" * 20)
    with pytest.raises(ValueError): sprite_to_png(sprite(2, 2, 61))


def test_class_pages():
    page = lambda m, c: web.get(f"/api/{m}/class/{c}").json()
    have = dict(classic=5, lod=7, rotw=8)
    for m, w in WIKI.items():
        names = [c["id"].split("/")[1] for c in next(t for t in web.get(f"/api/{m}/tree").json() if t["id"] == "classes")["children"]]
        assert len(names) == have[m]
        for c in names:
            p = page(m, c)
            assert len(p["skills"]) == 30 and len(p["builds"]) == (0 if m == "classic" else 3), (m, c)
            linked = [x["id"] for b in p["builds"] for x in b["skills"] + b["gear"]] + [r["id"] for r in p["gear"] + p["others"]]
            assert all(i in w.by_id for i in linked), (m, c)
    zon = page("lod", "amazon")
    assert zon["stats"] == [["Strength", 20], ["Dexterity", 25], ["Vitality", 20], ["Energy", 15], ["Life", 50]] and zon["life"] == [2, 3]
    assert [r["name"] for r in zon["gear"]] == ["Lycander's Aim", "Lycander's Flank", "Titan's Revenge", "Stoneraven", "Thunderstroke", "M'avina's Battle Hymn", "Blood Raven's Charge"]
    assert zon["gear"][0]["bonus"] == "+2 Amazon skills, +2 Bow and Crossbow" and len(zon["others"]) == 11
    assert [t[0] for t in page("lod", "sorceress")["breakpoints"]][1] == "Faster Cast Rate, Lightning and Chain Lightning"
    for m, c in (("lod", "warlock"), ("classic", "druid"), ("lod", "nobody")): assert web.get(f"/api/{m}/class/{c}").status_code == 404
