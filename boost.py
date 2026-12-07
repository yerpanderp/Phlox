import json
import os
import time

from engine import BUFFS, MORPH_IDS, BUF_BY_ID, MORPH_DUR
from honey import HoneyTracker

RARE = {"field_corruption", "super_smoothie", "field_boost", "inspire"}
SKIP = {"x_flame", "scorching_star", "flame_fuel"}
LINEUP_WINDOW = 5.0
SCORCH_LEN = 45.0
DROP_AFTER = 1.5
HONEY_EVERY = 0.8


def trackable(enabled):
    out = [b["id"] for b in BUFFS if enabled.get(b["id"]) and b["id"] not in RARE and b["id"] not in SKIP]
    if any(enabled.get(m) for m in MORPH_IDS):
        out.append("bear_morph")
    return out


def _sample(k, st, durs):
    if k == "bear_morph":
        best = None
        for m in MORPH_IDS:
            d = st.get(m)
            if isinstance(d, dict):
                rem = d.get("remaining")
                f = 100.0 if rem is None else 100.0 * rem / float(durs.get("bear_morph") or MORPH_DUR)
                best = f if best is None else max(best, f)
        return (None, None) if best is None else (best, None)
    d = st.get(k)
    if not isinstance(d, dict):
        return None, None
    rem = d.get("remaining")
    dur = durs.get(k) or (BUF_BY_ID[k]["dur"] if k in BUF_BY_ID else None)
    f = 100.0 if rem is None or not dur else 100.0 * rem / float(dur)
    return max(0.0, min(100.0, f)), d.get("stack")


def _enc_v(f):
    return "." if f is None else chr(40 + int(round(f / 2.0)))


def _enc_s(n):
    return "." if n is None else chr(40 + max(0, min(84, int(n))))


def _present(k, st):
    if k == "bear_morph":
        return any(m in st for m in MORPH_IDS)
    return k in st


class Boost:
    def __init__(self):
        self.active = False
        self.paused = False
        self.ending = None
        self.secs = 0.0
        self.live = False
        self.last_now = None
        self.honey = HoneyTracker()
        self.honey_next = 0.0

    def start(self, tracked, now, wall=None):
        self.active = True
        self.paused = False
        self.ending = None
        self.started = time.time() if wall is None else wall
        self.secs = 0.0
        self.last_now = now
        self.tracked = list(tracked)
        self.up = {k: 0.0 for k in self.tracked}
        self.drops = {k: 0 for k in self.tracked}
        self.was = {k: False for k in self.tracked}
        self.gone = {k: None for k in self.tracked}
        self.scorch = []
        self.xflame = []
        self.honey = HoneyTracker()
        self.honey_next = 0.0
        self.tl_v = {k: [] for k in self.tracked}
        self.tl_s = {k: [] for k in self.tracked}
        self.next_sample = 0.0

    def pause(self, on=None):
        if not self.active or self.ending is not None:
            return
        self.paused = (not self.paused) if on is None else bool(on)
        for k in self.gone:
            self.gone[k] = None

    def tick(self, now, st, live, durs=None):
        if self.last_now is None:
            self.last_now = now
        dt = max(0.0, min(1.0, now - self.last_now))
        self.last_now = now
        self.live = bool(live)
        if not self.active or self.paused or self.ending is not None or not live or not isinstance(st, dict):
            return
        self.secs += dt
        if durs:
            self.durs = durs
        if self.secs >= self.next_sample:
            self.next_sample += 1.0
            for k in self.tracked:
                f, n = _sample(k, st, durs or {})
                self.tl_v[k].append(_enc_v(f))
                self.tl_s[k].append(_enc_s(n))
        for k in self.tracked:
            on = _present(k, st)
            if on:
                self.up[k] += dt
                self.was[k] = True
                self.gone[k] = None
            elif self.was[k]:
                if self.gone[k] is None:
                    self.gone[k] = now
                elif now - self.gone[k] >= DROP_AFTER:
                    self.drops[k] += 1
                    self.was[k] = False
                    self.gone[k] = None

    def event(self, ev, now):
        if not self.active or self.paused or self.ending is not None or not self.live:
            return
        if tuple(ev) == ("pop", "scorching_star"):
            self.scorch.append(self.secs)
        elif tuple(ev) == ("pop", "x_flame"):
            self.xflame.append(self.secs)

    def want_honey(self, now):
        if not self.active or (self.paused and self.ending is None):
            return False
        if now < self.honey_next:
            return False
        self.honey_next = now + (0.35 if self.ending is not None else HONEY_EVERY)
        return True

    def feed_honey(self, value, pos, now):
        if not self.active:
            return False
        return self.honey.feed(value, pos, now)

    def end(self, now):
        if self.active and self.ending is None:
            self.ending = now
            self.end_mark = self.honey.last_t
            self.paused = False

    def ready(self, now):
        if self.ending is None:
            return False
        fresh = self.honey.last_t is not None and self.honey.last_t != self.end_mark and \
            self.honey.last_t >= self.ending
        return fresh or now - self.ending >= 1.5 or self.honey.first is None and now - self.ending >= 0.6

    def lineups(self):
        n = 0
        for s in self.scorch:
            if any(abs(x - s) <= LINEUP_WINDOW for x in self.xflame):
                n += 1
        return n

    def gap(self):
        if len(self.scorch) < 2:
            return None
        d = [b - a for a, b in zip(self.scorch, self.scorch[1:])]
        return sum(d) / len(d)

    def summary(self):
        secs = max(self.secs, 0.001)
        buffs = {k: [round(100.0 * self.up[k] / secs, 1) if self.secs > 0 else 0.0, int(self.drops[k])]
                 for k in self.tracked}
        made = self.honey.made()
        return dict(id=int(self.started * 1000), when=self.started, secs=round(self.secs, 1),
                    honey=made, spent=int(self.honey.spent), h0=self.honey.first, h1=self.honey.last,
                    pops=len(self.scorch),
                    gap=None if self.gap() is None else round(self.gap(), 1), lines=self.lineups(),
                    xpops=len(self.xflame), buffs=buffs, order=list(self.tracked),
                    durs={k: (getattr(self, "durs", {}) or {}).get("bear_morph" if k == "bear_morph" else k)
                          for k in self.tracked},
                    scorch_at=[round(x, 1) for x in self.scorch], xflame_at=[round(x, 1) for x in self.xflame],
                    tl=dict(step=1.0, v={k: "".join(self.tl_v[k]) for k in self.tracked},
                            s={k: "".join(self.tl_s[k]) for k in self.tracked
                               if any(ch != "." for ch in self.tl_s[k])}))

    def finish(self):
        rec = self.summary()
        self.active = False
        self.paused = False
        self.ending = None
        return rec


def scorch_rows(rec):
    sc = sorted(rec.get("scorch_at") or [])
    xs = sorted(rec.get("xflame_at") or [])
    out = []
    for s in sc:
        near = [x for x in xs if abs(x - s) <= LINEUP_WINDOW]
        line = min(near, key=lambda x: abs(x - s)) if near else None
        second = None
        if line is not None:
            later = [x for x in xs if x > line + 1.0 and x < s + SCORCH_LEN]
            second = later[0] if later else None
        out.append(dict(at=s, line=None if line is None else round(line - s, 1),
                        second=None if second is None else round(second - s, 1),
                        left=None if second is None else round(s + SCORCH_LEN - second, 1)))
    return out


def second_avg(rows):
    v = [r["left"] for r in rows if r["left"] is not None]
    return sum(v) / len(v) if v else None


def _known(k):
    return (k == "bear_morph" or k in BUF_BY_ID) and k not in SKIP


def _clean(b):
    b["order"] = [k for k in (b.get("order") or []) if _known(k)]
    for key in ("buffs", "durs"):
        if isinstance(b.get(key), dict):
            b[key] = {k: v for k, v in b[key].items() if _known(k)}
    tl = b.get("tl")
    if isinstance(tl, dict):
        for key in ("v", "s"):
            if isinstance(tl.get(key), dict):
                tl[key] = {k: v for k, v in tl[key].items() if _known(k)}
    return b


class History:
    def __init__(self, path):
        self.path = path
        self.items = []
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            items = data.get("boosts", []) if isinstance(data, dict) else []
            self.items = [_clean(b) for b in items if isinstance(b, dict) and "id" in b]
        except Exception:
            self.items = []

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(dict(v=1, boosts=self.items), f)
            os.replace(tmp, self.path)
            return True
        except Exception:
            return False

    def add(self, rec):
        self.items.append(rec)
        self.save()

    def delete(self, bid):
        self.items = [b for b in self.items if b.get("id") != bid]
        self.save()

    def clear(self):
        self.items = []
        self.save()

    def get(self, bid):
        return next((b for b in self.items if b.get("id") == bid), None)

    def sorted(self, how):
        if how == "honey":
            key = lambda b: (b.get("honey") or 0)
        elif how == "rate":
            key = lambda b: ((b.get("honey") or 0) / max(1.0, b.get("secs") or 1.0))
        else:
            key = lambda b: b.get("when") or 0
        return sorted(self.items, key=key, reverse=True)


def decode(rec):
    tl = rec.get("tl") or {}
    out = {}
    for k, v in (tl.get("v") or {}).items():
        vals = [None if ch == "." else (ord(ch) - 40) * 2.0 for ch in v]
        st = (tl.get("s") or {}).get(k)
        stacks = [None if ch == "." else ord(ch) - 40 for ch in st] if st else None
        out[k] = (vals, stacks)
    return float(tl.get("step") or 1.0), out


def buff_stats(vals, step, drop_min=2):
    n = len(vals)
    on = [v is not None for v in vals]
    up = sum(on)
    act = [v for v in vals if v is not None]
    avg = sum(act) / len(act) if act else None
    drops = []
    i = 0
    seen = False
    while i < n:
        if on[i]:
            seen = True
            i += 1
            continue
        j = i
        while j < n and not on[j]:
            j += 1
        if seen and j - i >= drop_min:
            drops.append((i * step, (j - i) * step if j < n else None))
        i = j
    gaps = [b for a, b in drops if b is not None]
    margin = 0
    low = False
    for v in vals:
        if v is None:
            low = False
        elif v < 15:
            low = True
        elif low and v >= 50:
            margin += 1
            low = False
    return dict(up=100.0 * up / n if n else 0.0, active=up * step, avg=avg, drops=drops,
                longest=max(gaps) if gaps else None, margin=margin)
