"""Cain: an offline Diablo II: Resurrected wiki."""
import json
import os
import random
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from .images import Images
from .search import Index, Model

HERE = Path(__file__).resolve().parent
VERSION = "0.6.2"
MODES = ("classic", "lod", "rotw")
DB = os.environ.get("CAIN_DB", str(HERE.parent / "cain.db"))
DEFAULT_MODE = os.environ.get("CAIN_DEFAULT_MODE", "lod").lower()
if DEFAULT_MODE not in MODES: DEFAULT_MODE = "lod"

BRIEF = ("id", "kind", "name", "sub", "slot", "level", "runes", "sock", "num", "tags", "type", "tier", "cats", "ings", "out", "aka", "res", "alvl", "wp", "tab", "need", "who")


class Wiki:
    def __init__(self, mode, rows, tree, model):
        self.mode, self.entries = mode, rows
        self.by_id = {e["id"]: e for e in rows}
        self.index = Index(rows, model)
        for e in rows:  # the kinds of item each runeword really fits, from its list of bases
            if e["kind"] == "runeword": e["fits"] = sorted({self.by_id[b]["type"] for s in e["sections"] if s["title"] == "Bases That Work" for b in s["links"]})
        self.tree = [t for t in (self.count(*n) for n in tree) if t]

    def count(self, id, label, kids):
        n = sum(any(c == id or c.startswith(id + "/") for c in e.get("cats", [])) for e in self.entries)
        return {"id": id, "name": label, "count": n, "children": [k for k in (self.count(*c) for c in kids) if k]} if n else None

    def in_cat(self, cat):
        return [e for e in self.entries if any(c == cat or c.startswith(cat + "/") for c in e.get("cats", []))]


def load():
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    tree = json.loads(db.execute("SELECT value FROM meta WHERE key='tree'").fetchone()[0])
    model = Model(HERE / "model.npz")
    out = {m: Wiki(m, [json.loads(d) for (d,) in db.execute("SELECT data FROM entry WHERE mode=? ORDER BY name", (m,))], tree, model) for m in MODES}
    db.close()
    return out


def stored(key):
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try: return json.loads(db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()[0])
    finally: db.close()


WIKI, SPEED, CLASSES = load(), stored("speed"), stored("classes")
IMAGES = Images(os.environ.get("CAIN_IMAGES", "/images"))
app = FastAPI(title="Cain", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def headers(request: Request, call_next):
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'self'"
    if not request.url.path.startswith("/api/image/"): r.headers["Cache-Control"] = "no-cache"
    return r


def wiki(mode) -> Wiki:
    if mode not in WIKI: raise HTTPException(404, "No such game mode")
    return WIKI[mode]


def brief(e):
    b = {k: e[k] for k in BRIEF if e.get(k)}
    lines = [l for s in e.get("sections", []) if not s.get("dim") for l in s.get("lines", [])]
    b["lines"] = lines if e["kind"] in ("runeword", "rune", "gem") else lines[:4]
    if e["kind"] == "runeword": b["fits"], b["extra"] = e["fits"], [l for s in e["sections"] if s.get("dim") for l in s["lines"]]
    if e["kind"] == "skill": b["lines"] = [e["desc"]]
    if e["kind"] in ("rune", "gem"): b["sections"] = [s for s in e["sections"] if s.get("lines")]
    if e["kind"] == "base": b["facts"] = e.get("facts", [])
    if len(IMAGES): b["img"] = IMAGES.find(e) is not None
    return b


def shown(e):
    """What a reader would notice changing between game modes."""
    facts = [[k, str(v).replace("/Warlock", "")] for k, v in e.get("facts", [])]  # a new class on a shield's list isn't a change to the shield
    return e["name"], e.get("sub"), facts, e.get("tags"), [s.get("lines") or s.get("table") for s in e.get("sections", []) if s.get("lines") or s.get("table")], e.get("levels")


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/api/meta")
def meta():
    return {"version": VERSION, "default_mode": DEFAULT_MODE, "images": len(IMAGES), "counts": {m: len(w.entries) for m, w in WIKI.items()}}


@app.get("/api/speed")
def speed():
    """Animation lengths and breakpoints for the calculators."""
    return SPEED


@app.get("/api/{mode}/weapons")
def weapons(mode: str):
    """Just what the attack speed calculator needs to know about each weapon."""
    return [{"id": e["id"], "name": e["name"], "slot": e["slot"], "type": e["type"], "only": next((t[:-5] for t in e.get("tags", []) if t.endswith(" Only")), None), **e["hold"]}
            for e in wiki(mode).entries if e.get("hold")]


@app.get("/api/{mode}/tree")
def tree(mode: str):
    return wiki(mode).tree


@app.get("/api/{mode}/random")
def surprise(mode: str):
    return brief(random.choice([e for e in wiki(mode).entries if e["kind"] in ("unique", "setitem", "runeword")]))


@app.get("/api/{mode}/class/{name}")
def class_page(mode: str, name: str):
    w = wiki(mode)
    page = CLASSES[mode].get(name)
    if not page: raise HTTPException(404, "No such class in this game mode")
    return {**page, "skills": [brief(e) for e in w.in_cat(f"classes/{name}/skills")]}


@app.get("/api/{mode}/list/{cat:path}")
def listing(mode: str, cat: str):
    rows = wiki(mode).in_cat(cat)
    if not rows: raise HTTPException(404, "Nothing here in this game mode")
    return [brief(e) for e in rows]


@app.get("/api/{mode}/entry/{id}")
def entry(mode: str, id: str):
    w = wiki(mode)
    e = w.by_id.get(id)
    if not e:
        there = [m for m in MODES if id in WIKI[m].by_id]
        raise HTTPException(404, {"message": "Not in this game mode", "modes": there})
    links = {l for s in e.get("sections", []) for l in s.get("links", [])} | set(e.get("runes", [])) | {i["id"] for i in e.get("ings", []) if i.get("id")} | {x for x in (e.get("base"), e.get("out"), e.get("set")) if x}
    same = lambda m: shown(WIKI[m].by_id[id]) == shown(e)
    return {**{k: v for k, v in e.items() if k != "find"}, "img": IMAGES.find(e) is not None, "refs": {l: brief(w.by_id[l]) for l in links if l in w.by_id},
            "modes": {m: ("same" if same(m) else "differs") for m in MODES if m != mode and id in WIKI[m].by_id}}


@app.get("/api/{mode}/search")
def search(mode: str, q: str = Query("", max_length=120), limit: int = Query(60, ge=1, le=100)):
    return [{**brief(e), "why": why, "score": round(s, 2)} for e, s, why in wiki(mode).index.search(q, limit)]


@app.get("/api/image/{id}")
def image(id: str):
    e = next((WIKI[m].by_id[id] for m in ("rotw", "lod", "classic") if id in WIKI[m].by_id), None)
    path = e and IMAGES.find(e)
    if not path: raise HTTPException(404, "No picture")
    try: data, kind = IMAGES.load(path)
    except (OSError, ValueError): raise HTTPException(404, "Can't read that picture")
    return Response(data, media_type=kind, headers={"Cache-Control": "max-age=86400"})


@app.get("/")
def index():
    return FileResponse(HERE / "static/index.html")


app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
