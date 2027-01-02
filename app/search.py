"""Search: plain matching for names and stats, plus the trained model for typos and loose descriptions."""
import math
import re
from collections import Counter, defaultdict

import numpy as np

from .textmodel import close, content, entry_text, features, grams, stem, words

PRIOR = {"runeword": .3, "unique": .25, "rune": .3, "set": .15, "setitem": .1, "gem": .1, "base": .05, "craft": 0, "cube": 0, "skill": .25, "boss": .25, "area": .15, "merc": .1, "monster": .05, "tool": .2, "class": .35}
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", re.sub(r"['’]", "", s.lower())).strip()


ASKING = re.compile(r"^(where|how|what|whats|which)\b")
FILLER = set("where how what whats which is are the a an i do does can to from for get make find farm drop drops dropped need needed required level of".split())


def asked(q):
    """The thing a question is about, so "where does shako drop" searches for "shako". Anything else is left as typed."""
    nq = norm(q)
    if not ASKING.match(nq): return q
    return " ".join(w for w in nq.split() if w not in FILLER) or q


def shorthand(e):
    """Names people build themselves: a runeword by its runes, ptopaz for a Perfect Topaz, a set by its owner."""
    if e["kind"] == "runeword":
        rs = [r.replace("rune-", "") for r in e["runes"]]
        return [" ".join(rs), "".join(rs)]
    if e["kind"] == "set" and (owner := re.match(r"(.+?)['’]s? ", e["name"])):  # "natalya set" is how people say Natalya's Odium
        return [norm(f"{owner[1]} set"), norm(f"{owner[1]}s set")]
    if e["kind"] == "gem" and e["name"].startswith("Perfect "): return ["p" + e["name"].split()[1].lower(), "p " + e["name"].split()[1].lower()]
    return []


class Model:
    def __init__(self, path):
        z = np.load(path)
        self.words, self.entries = z["words"].astype("f4"), z["entries"].astype("f4")
        self.row = {i: n for n, i in enumerate(z["ids"].tolist())}

    def scores(self, text, rows):
        f = features(text)
        if not f: return np.zeros(len(rows))
        z = self.entries[rows] @ self.words[f].mean(0) * 4
        z = np.exp(z - z.max())
        return z  # 1.0 for the entry it likes best


class Index:
    def __init__(self, entries, model):
        self.entries, self.model = entries, model
        self.rows = np.array([model.row.get(e["id"], 0) for e in entries])
        self.known = np.array([e["id"] in model.row for e in entries])
        self.names = [[norm(e["name"])] + [norm(a) for a in e.get("aka", [])] + shorthand(e) for e in entries]
        self.grams = [[grams(n) for n in ns] for ns in self.names]
        self.prior = np.array([PRIOR.get(e["kind"], 0) - (1.2 if e.get("out") else 0) for e in entries])  # a rune beats the recipe that makes it
        self.post = defaultdict(dict)  # word -> {entry: weight}
        for i, e in enumerate(entries):
            title = set(content(words(e["name"])))
            count = Counter(content(words(entry_text(e))))
            for w, c in count.items(): self.post[w][i] = 1.25 if w in title else 1 if c else 0
        n = len(entries)
        self.idf = {w: math.log(1 + n / (1 + len(p))) for w, p in self.post.items()}

    def search(self, q, limit=60):
        q = asked(q)
        nq = norm(q)
        if not nq: return []
        n = len(self.entries)
        score = np.zeros(n)
        qg = grams(nq)
        for i, (ns, gs) in enumerate(zip(self.names, self.grams)):
            best = 0
            for k, (name, g) in enumerate(zip(ns, gs)):
                if name == nq: s = 7 if k == 0 else 7.4  # a nickname means the famous item, not its base
                elif len(nq) > 1 and name.startswith(nq): s = 3.6 + len(nq) / len(name)
                elif len(nq) > 2 and f" {nq}" in name: s = 3.1 + len(nq) / len(name)
                else:
                    d = 2 * len(qg & g) / (len(qg) + len(g))
                    s = 3.4 * close(nq, name) ** 3 if d > .3 else d
                best = max(best, s)
            score[i] = best
        ws = content(words(q))
        if ws:
            total = sum(self.idf.get(w, 4) for w in ws)
            cover = np.zeros(n)
            for k, w in enumerate(ws):
                hits = dict(self.post.get(w, {}))
                if k == len(ws) - 1 and len(w) > 2:  # still typing the last word
                    for x, p in self.post.items():
                        if x != w and x.startswith(w):
                            for i in p: hits[i] = max(hits.get(i, 0), .8)
                for i, v in hits.items(): cover[i] += v * self.idf.get(w, 4)
            score += 3.2 * (cover / total) ** 1.5
        score += 2.2 * self.model.scores(q, self.rows) * self.known
        score += self.prior
        order = np.argsort(-score, kind="stable")[:limit]
        top = score[order[0]]
        floor = max(1.1, top * .42)
        qs = set(ws)
        return [(self.entries[i], float(score[i]), self.why(self.entries[i], qs)) for i in order if score[i] >= floor]

    @staticmethod
    def why(e, qs):
        """The stat lines that made this a match."""
        hits = []
        for l in [e.get("desc", "")]:
            c = len(qs & set(content(words(l))))
            if c: hits.append((c, l))
        for s in e.get("sections", []):
            for l in s.get("lines", []):
                c = len(qs & set(content(words(l))))
                if c: hits.append((c, l))
        return [l for _, l in sorted(hits, key=lambda h: -h[0])[:2]]
