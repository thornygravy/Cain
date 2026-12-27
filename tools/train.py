"""Trains Cain's search model on the wiki itself. CPU only, a few minutes, no downloads.

    python tools/train.py [cain.db] [app/model.npz]

It's a small two-table network: every word and letter triple gets a 48-number vector, every wiki entry gets one too, and training
pulls a query's average towards the entries it could mean. The queries are made up on the fly from the entries: names with typos,
nicknames, half names, and loose descriptions ("fcr amulet", "armor teleport"). tests/queries.json is never used here.
"""
import json, random, re, sqlite3, sys, time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.textmodel import BUCKETS, DIM, KIND_WORDS, STOP, features, words  # noqa: E402

rnd = random.Random(7)
SLOT_WORDS = {"body": ["armor", "body armor", "chest"], "helm": ["helm", "helmet"], "glove": ["gloves"], "boot": ["boots"], "belt": ["belt"], "ring": ["ring"], "amulet": ["amulet", "ammy"],
              "shield": ["shield"], "charm": ["charm"], "jewel": ["jewel"]}


def typo(s):
    if len(s) < 4: return s
    i, r = rnd.randrange(1, len(s) - 1), rnd.random()
    if r < .3: return s[:i] + s[i + 1:]
    if r < .55: return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    if r < .8: return s[:i] + rnd.choice("abcdefghijklmnopqrstuvwxyz") + s[i + 1:]
    return s[:i] + s[i] + s[i:]


def query(e):
    r = rnd.random()
    if e.get("aka") and r < .2: return rnd.choice(e["aka"])
    if r < .5:
        ws = re.sub(r"['’:()]", "", e["name"].lower()).split()
        if len(ws) > 1 and rnd.random() < .4: ws = rnd.sample(ws, rnd.randint(1, len(ws) - 1))
        if rnd.random() < .55: i = rnd.randrange(len(ws)); ws[i] = typo(ws[i])
        if rnd.random() < .2: ws.append(rnd.choice([KIND_WORDS[e["kind"]], e.get("type", "")]))
        return " ".join(ws)
    out = []
    for l in rnd.sample(e["_lines"], min(len(e["_lines"]), rnd.choice([1, 1, 1, 2, 2, 3]))):
        ws = [w for w in words(re.sub(r"\(.*?\)|[\d.+%-]+", " ", l)) if w not in STOP]
        if len(ws) > 2 and rnd.random() < .5: ws = [w for w in ws if rnd.random() < .7] or ws
        out.append(" ".join(ws))
    if rnd.random() < .7: out.append(rnd.choice(SLOT_WORDS.get(e.get("slot"), []) + [e.get("type", "").lower(), e.get("sub", "").lower(), KIND_WORDS[e["kind"]]]))
    if e["kind"] == "runeword": out.append(rnd.choice(["runeword", "", "", e["_slot"]]))
    rnd.shuffle(out)
    return " ".join(out)


def main(db, out, steps=12000, batch=256, lr=.01):
    ents = {}
    for mode in ("lod", "rotw", "classic"):
        for (d,) in sqlite3.connect(db).execute("SELECT data FROM entry WHERE mode=?", (mode,)):
            e = json.loads(d)
            ents.setdefault(e["id"], e)
    ids = sorted(ents)
    es = [ents[i] for i in ids]
    for e in es:
        e["_lines"] = [l for s in e.get("sections", []) for l in s.get("lines", [])] + e.get("find", []) or [e.get("sub") or e["name"]]
        if e["kind"] in ("monster", "boss", "area"): e["_lines"] = e.get("tags", []) + [e.get("sub") or e["name"]]
        e["_slot"] = {"runewords/body": "armor", "runewords/helm": "helm", "runewords/shield": "shield"}.get(e.get("cats", [""])[0], "weapon")
    weight = [{"unique": 3, "runeword": 6, "setitem": 2, "set": 2, "rune": 2, "skill": 4, "boss": 3, "area": 2, "merc": 3}.get(e["kind"], 1) for e in es]
    rng = np.random.default_rng(7)
    E, D = rng.normal(0, .1, (BUCKETS, DIM)).astype("f4"), rng.normal(0, .1, (len(es), DIM)).astype("f4")
    ms = [np.zeros_like(x) for x in (E, D, E, D)]
    t0, avg = time.time(), None
    for step in range(1, steps + 1):
        ys = rnd.choices(range(len(es)), weight, k=batch)
        fs = [features(query(es[y])) or [0] for y in ys]
        rows = np.repeat(np.arange(batch), [len(f) for f in fs])
        cols = np.concatenate(fs)
        inv = (1 / np.array([len(f) for f in fs], "f4"))[:, None]
        q = np.zeros((batch, DIM), "f4"); np.add.at(q, rows, E[cols]); q *= inv
        z = q @ D.T * 4
        z -= z.max(1, keepdims=True); p = np.exp(z); p /= p.sum(1, keepdims=True)
        loss = -np.log(p[np.arange(batch), ys] + 1e-9).mean(); avg = loss if avg is None else .99 * avg + .01 * loss
        p[np.arange(batch), ys] -= 1; p *= 4 / batch
        gD, gq = p.T @ q, (p @ D) * inv
        gE = np.zeros_like(E); np.add.at(gE, cols, gq[rows])
        rate = lr * min(1, step / 200) * (1 - step / steps * .95)
        for x, g, m, v in ((E, gE, ms[0], ms[2]), (D, gD, ms[1], ms[3])):
            m *= .9; m += .1 * g; v *= .999; v += .001 * g * g
            x -= rate * (m / (1 - .9 ** step)) / (np.sqrt(v / (1 - .999 ** step)) + 1e-7)
        if step % 1000 == 0: print(f"{step}: loss {avg:.3f}  {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(out, words=E.astype("f2"), entries=D.astype("f2"), ids=np.array(ids))
    print(f"{len(ids)} entries, {Path(out).stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0] if a else ROOT / "cain.db", a[1] if len(a) > 1 else ROOT / "app/model.npz")
