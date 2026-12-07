import os
import re
import cv2
import numpy as np

TW, TH = 7, 10
NUM_RE = re.compile(r"\d{1,3}(,\d{3})*")


def fmt_honey(v):
    if v is None:
        return "--"
    v = float(v)
    neg = v < 0
    v = abs(v)
    for size, suf in ((1e15, "Q"), (1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if v >= size:
            s = "%.2f%s" % (int(v / size * 100) / 100.0, suf)
            break
    else:
        s = "%d" % int(v)
    return ("-" if neg else "") + s


def _soft(img):
    c = img.astype(np.float32)
    b, g, r = c[..., 0], c[..., 1], c[..., 2]
    return np.clip(((r + g) / 2 - 110) / 110, 0, 1) * np.clip((r - b + 5) / 30, 0, 1)


def _mask(img):
    c = img.astype(np.int16)
    b, g, r = c[..., 0], c[..., 1], c[..., 2]
    return (((r + g) // 2 > 168) & (r - b > 18) & (g - b > 8)).astype(np.uint8)


def _vec(p):
    v = cv2.resize(p, (TW, TH), interpolation=cv2.INTER_AREA).reshape(-1).astype(np.float32)
    v = v - v.mean()
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else v


def _lines(img):
    m = _mask(img)
    n, _, st, _ = cv2.connectedComponentsWithStats(m, 8)
    st = st[1:]
    st = st[st[:, 4] >= 2][:, :4].astype(np.int32)
    if len(st) == 0 or len(st) > 1500:
        return []
    st = st[np.argsort(st[:, 0], kind="stable")]
    X, Y, Wd, Hh = st[:, 0], st[:, 1], st[:, 2], st[:, 3]
    done = set()
    seen = set()
    out = []
    for si in np.nonzero((Hh >= 6) & (Hh <= 40) & (Wd <= Hh * 5))[0]:
        H, top = int(Hh[si]), int(Y[si])
        rk = (H, top)
        if rk in done:
            continue
        done.add(rk)
        tol = max(1, int(H * 0.2))
        bot = top + H
        full = (np.abs(Hh - H) <= tol) & (np.abs(Y - top) <= tol)
        small = (Hh <= H * 0.7) & (Y >= top + H * 0.3) & (Y + Hh <= bot + H * 0.5) & (Wd <= H * 0.8)
        idx = np.nonzero(full | small)[0]
        if len(idx) == 0:
            continue
        row = [tuple(int(v) for v in st[i]) for i in idx]
        seeds = [i for i, j in enumerate(idx) if full[j]]
        used = set()
        for k in seeds:
            if k in used:
                continue
            line = [row[k]]
            lo = k
            for c in row[k + 1:]:
                if c[0] - (line[-1][0] + line[-1][2]) > H * 0.9:
                    break
                line.append(c)
            left = []
            for c in reversed(row[:k]):
                first = left[-1] if left else row[k]
                if first[0] - (c[0] + c[2]) > H * 0.9:
                    break
                left.append(c)
            line = list(reversed(left)) + line
            ls = set(line)
            for j, c in enumerate(row):
                if c in ls:
                    used.add(j)
            key = (H, top, line[0], line[-1])
            if key in seen:
                continue
            seen.add(key)
            out.append((H, top, line))
    return out


def _split(mp, H, top, line):
    dw = [c[2] for c in line if c[3] > H * 0.7 and c[2] <= H * 0.95]
    dw = int(np.median(dw)) if dw else int(H * 0.65)
    merged = []
    for c in line:
        if merged and c[0] < merged[-1][0] + merged[-1][2] and c[3] > H * 0.7:
            x0 = min(merged[-1][0], c[0])
            x1 = max(merged[-1][0] + merged[-1][2], c[0] + c[2])
            y0 = min(merged[-1][1], c[1])
            y1 = max(merged[-1][1] + merged[-1][3], c[1] + c[3])
            merged[-1] = (x0, y0, x1 - x0, y1 - y0)
        else:
            merged.append(c)
    tall = [c for c in merged if c[3] > H * 0.45]
    parts = []
    for x, y, w, h in merged:
        if h <= H * 0.7:
            prv = [c for c in tall if c[0] + c[2] <= x + 1 and c[0] < x]
            nxt = [c for c in tall if c[0] >= x + w - 1 and c[0] > x]
            gap = (nxt[0][0] if nxt else x + w + 3) - ((prv[-1][0] + prv[-1][2]) if prv else x - 3)
            if gap < H * 1.05 and w <= H * 0.5:
                parts.append(None)
            else:
                parts.append((int(round(x + w / 2.0 - dw / 2.0)), dw))
            continue
        if w > H * 0.95:
            n = int(round((w + 1) / (H * 0.78)))
            if n < 2 or n > 5:
                return None
            col = mp[top:top + H, x:x + w].sum(axis=0)
            cuts = [x]
            for k in range(1, n):
                e = int(round(w * k / n))
                lo, hi = max(1, e - 2), min(w - 1, e + 2)
                cuts.append(x + lo + int(np.argmin(col[lo:hi + 1])))
            cuts.append(x + w)
            for a, b in zip(cuts, cuts[1:]):
                parts.append((a, b - a))
        else:
            parts.append((x, w))
    return parts


def _patch(mp, H, top, pt):
    x, w = pt
    cw = max(3, int(round(H * 0.8)))
    x0 = int(round(x + w / 2.0 - cw / 2.0))
    p = np.zeros((H, cw), np.float32)
    a, b = max(0, x0), min(mp.shape[1], x0 + cw)
    if b > a:
        p[:, a - x0:b - x0] = mp[top:top + H, a:b]
    return p


class HoneyReader:
    MIN_CONF = 0.6
    MIN_MARGIN = 0.03

    def __init__(self, asset_dir):
        self.tpl = {}
        try:
            z = np.load(os.path.join(asset_dir, "honey.npz"))
            d, v = z["d"], z["v"].astype(np.float32)
            for k in range(10):
                if (d == k).any():
                    self.tpl[str(k)] = v[d == k]
        except Exception:
            self.tpl = {}

    def _read_line(self, mp, H, top, line):
        parts = _split(mp, H, top, line)
        if parts is None:
            return None, 0.0
        s, conf, low = "", 1.0, 1.0
        for pt in parts:
            if pt is None:
                s += ","
                continue
            v = _vec(_patch(mp, H, top, pt))
            sc = sorted(((float((M @ v).max()), d) for d, M in self.tpl.items()), reverse=True)
            best, bd = sc[0]
            margin = best - sc[1][0] if len(sc) > 1 else 1.0
            conf = min(conf, best)
            low = min(low, margin)
            s += bd
        if "," not in s and len(s) > 3:
            s = self._commas(s, [p for p in parts if p is not None], H)
        if low < self.MIN_MARGIN:
            conf = min(conf, 0.0)
        return s, conf

    @staticmethod
    def _commas(s, parts, H):
        gaps = [b[0] - (a[0] + a[1]) for a, b in zip(parts, parts[1:])]
        if not gaps:
            return s
        base = float(np.median(gaps))
        cut = [i + 1 for i, g in enumerate(gaps) if g >= base + max(2.0, H * 0.25)]
        if not cut:
            return s
        out, last = [], 0
        for c in cut:
            out.append(s[last:c])
            last = c
        out.append(s[last:])
        return ",".join(out)

    def read(self, img, near=None):
        if not self.tpl or img is None or img.size == 0:
            return None
        mp = None
        best = None
        for H, top, line in _lines(img):
            x0 = line[0][0]
            if near is not None:
                nx, ny, nh = near
                if abs(x0 - nx) > max(4, nh * 0.6) or abs(top - ny) > max(3, nh * 0.5) or abs(H - nh) > max(2, nh * 0.25):
                    continue
            if mp is None:
                mp = _soft(img)
            s, conf = self._read_line(mp, H, top, line)
            if not s or conf < self.MIN_CONF or len(s) < 5 or not NUM_RE.fullmatch(s) or s[0] == "0":
                continue
            key = (len(s), round(conf, 3), H, -x0)
            if best is None or key > best[0]:
                best = (key, int(s.replace(",", "")), (x0, top, H), conf)
        if best is None:
            return None
        return best[1], best[2], best[3]


class HoneyTracker:
    def __init__(self):
        self.first = None
        self.last = None
        self.last_t = None
        self.spent = 0
        self.pos = None
        self.prev = None
        self.low = []
        self.misses = 0

    def feed(self, value, pos, t):
        if value is None:
            self.misses += 1
            if self.misses >= 8 and self.first is None:
                self.pos = None
            return False
        self.misses = 0
        p = self.prev
        ref = self.last if self.last is not None else (p[0] if p is not None else None)
        if ref is not None and len(str(value)) <= len(str(ref)) - 2:
            return False
        self.prev = (value, t, pos)
        if p is None or t - p[1] > 4.0:
            return False
        pv = p[0]
        if len(str(value)) != len(str(pv)) or value < pv or value - pv > pv * 0.002 + 2e6:
            return False
        if self.last is None:
            self.first = self.last = value
            self.last_t = t
            self.pos = pos
            return True
        L = self.last
        if value >= L:
            jump = value - L
            if jump > L * 0.05 + 5e7 and t - self.last_t < 30:
                self.low.append(value)
                if len(self.low) < 3 or max(self.low[-3:]) - min(self.low[-3:]) > max(self.low[-3:]) * 0.002 + 2e6:
                    return False
            self.low = []
            self.last, self.last_t = value, t
            return True
        self.low.append(value)
        tail = self.low[-3:]
        if len(tail) == 3 and max(tail) - min(tail) <= max(tail) * 0.002 + 2e6:
            self.spent += L - min(tail)
            self.last, self.last_t = max(tail), t
            self.low = []
            return True
        return False

    def made(self):
        if self.first is None or self.last is None:
            return None
        return max(0, self.last - self.first + self.spent)
