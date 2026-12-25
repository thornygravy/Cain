import json
import os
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
    assert top >= len(q) * .9
    for t in ("", "   ", "zzzzqqq", "'; DROP TABLE entry", "<script>", "%"): assert web.get("/api/lod/search", params={"q": t}).status_code == 200


def sprite(w, h, version=31): return b"SpA1" + struct.pack("<HHII", version, w, w, h) + b"\0" * 24 + bytes([255, 0, 0, 255]) * w * h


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
