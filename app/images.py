"""Item pictures from a folder you mount at /images. Nothing here ships with Cain: the art belongs to Blizzard.

Two ways to fill the folder:
  1. The `data` folder extracted from your own Diablo II: Resurrected install (see the README). Cain reads the game's
     .sprite files directly.
  2. Your own pictures named after an entry, like unique-harlequin-crest.png. These win over the game's.
"""
import json
import re
import struct
import zlib
from functools import lru_cache
from pathlib import Path

TYPES = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif"}
flat = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


def png(w, h, rgba):
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    rows = b"".join(b"\0" + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b"")


def sprite_to_png(raw):
    """D2R's .sprite: a 40 byte header (magic, version, frame width, width, height), then plain RGBA."""
    if raw[:4] != b"SpA1" or len(raw) < 40: raise ValueError("not a sprite")
    version, frame = struct.unpack_from("<HH", raw, 4)
    w, h = struct.unpack_from("<II", raw, 8)
    if version != 31 or not 0 < w <= 4096 or not 0 < h <= 4096 or len(raw) < 40 + w * h * 4: raise ValueError(f"unsupported sprite (version {version})")
    body, frame = raw[40:40 + w * h * 4], frame or w
    if frame < w:  # several frames side by side: the first is the item
        body = b"".join(body[y * w * 4:(y * w + frame) * 4] for y in range(h)); w = frame
    return png(w, h, body)


class Images:
    def __init__(self, folder):
        self.own, self.sprites, self.code, self.special = {}, {}, {}, {}
        root = Path(folder)
        if not root.is_dir(): return
        for p in root.rglob("*"):
            ext = p.suffix.lower()
            if ext in TYPES: self.own[p.stem.lower()] = p
            elif ext == ".sprite" and ".lowend" not in p.name:
                self.sprites[p.stem.lower()] = p
                self.sprites["/".join(p.with_suffix("").parts[-2:]).lower()] = p
            elif p.name.lower() in ("items.json", "uniques.json", "sets.json"): self.read(p)

    def read(self, path):
        try: rows = json.loads(path.read_text("utf-8-sig"))
        except (OSError, ValueError): return
        for row in rows if isinstance(rows, list) else [rows]:
            for k, v in row.items() if isinstance(row, dict) else []:
                asset = v.get("asset") or v.get("normal") if isinstance(v, dict) else None
                if asset: (self.code if path.name.lower() == "items.json" else self.special)[k.lower() if path.name.lower() == "items.json" else flat(k)] = asset.lower()

    def __len__(self):
        return len(self.own) + len(self.sprites)

    def find(self, e):
        if e["id"] in self.own: return self.own[e["id"]]
        if not self.sprites: return None
        for asset in (self.special.get(flat(e.get("key", "") or "-")), self.code.get((e.get("code") or "").lower())):
            if asset:
                p = self.sprites.get("/".join(asset.split("/")[-2:])) or self.sprites.get(asset.split("/")[-1])
                if p: return p

    @lru_cache(maxsize=512)
    def load(self, path):
        ext = path.suffix.lower()
        if ext in TYPES: return path.read_bytes(), TYPES[ext]
        return sprite_to_png(path.read_bytes()), "image/png"
