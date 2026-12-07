import os, time
import numpy as np
import cv2

BASE = 38

BUFFS = [
    dict(id="precision",      name="Precision",          dur=60,   kind="timer", stack=True,  voice="precision",      warn=20),
    dict(id="precise_marks",  name="Precise Marks",      dur=None, kind="marks", stack=True,  voice="precise marks",  warn=None),
    dict(id="inspire",        name="Inspire",            dur=5,    kind="timer", stack=True,  voice="inspire",        warn=2),
    dict(id="baby_love",      name="Baby Love",          dur=30,   kind="timer", stack=False, voice="baby love",      warn=5),
    dict(id="haste",          name="Haste",              dur=20,   kind="timer", stack=True,  voice="haste",          warn=5),
    dict(id="melody",         name="Melody",             dur=30,   kind="timer", stack=False, voice="melody",         warn=5),
    dict(id="focus",          name="Focus",              dur=20,   kind="timer", stack=True,  voice="focus",          warn=5),
    dict(id="red_boost",      name="Red Boost",          dur=15,   kind="timer", stack=True,  voice="red boost",      warn=5),
    dict(id="red_petal",      name="Red Petal",          dur=7.5,   kind="timer", stack=True,  voice="red petal",      warn=5),
    dict(id="pink_petal",     name="Pink Petal",         dur=7.5,   kind="timer", stack=True,  voice="pink petal",     warn=2),
    dict(id="field_boost",    name="Pepper Boost", dur=15 * 60, kind="timer", stack=True, voice="pepper boost", warn=30),
    dict(id="super_smoothie", name="Super Smoothie",     dur=20 * 60, kind="timer", stack=False, voice="smoothie",  warn=30),
    dict(id="flame_fuel",     name="Flame Fuel",         dur=15,   kind="timer", stack=False, voice="flame fuel",     warn=3),
    dict(id="x_flame",        name="X-Flame",            dur=None, kind="ability", stack=False, voice=None, warn=None, cap=25, cd=20),
    dict(id="scorching_star", name="Scorching Star",     dur=None, kind="ability", stack=False, voice="scorch", warn=None, cap=30, cd=60),
    dict(id="dark_heat",      name="Dark Heat",          dur=None, kind="count",   stack=True,  voice=None, warn=None),
    dict(id="field_corruption", name="Field Corruption", short="Corruption", dur=None, kind="pct",     stack=True,  voice="field corruption", warn=None),
]
ABILITY_IDS = ("x_flame", "scorching_star")
SCORCH_DUR = 45.0
MORPHS = [
    dict(id="mother_bear",  name="Mother Bear",  voice="mother bear morph"),
    dict(id="science_bear", name="Science Bear", voice="science bear morph"),
    dict(id="panda_bear",   name="Panda Bear",   voice="panda bear morph"),
    dict(id="polar_bear",   name="Polar Bear",   voice="polar bear morph"),
    dict(id="brown_bear",   name="Brown Bear",   voice="brown bear morph"),
    dict(id="black_bear",   name="Black Bear",   voice="black bear morph"),
]
MORPH_DUR = 30
MAX_MORPH_TILES = 3
IGNORE_IDS = {"scarlet_petal", "puffshroom", "white_petal", "coconut_haste", "blue_boost", "other_petal"}
MORPH_IDS = {m["id"] for m in MORPHS}
RESYNC_IDS = {"precision"}
FILL_IDS = {"precision": "strict", "super_smoothie": "soft", "field_boost": "soft", "haste": "white", "melody": "white",
            "focus": "bg", "red_boost": "bg", "flame_fuel": "bg", "baby_love": "bg"}
WHITE_IDS = ("haste", "melody")
FILL_COLOR = {"super_smoothie": (80, 196, 249), "field_boost": (82, 184, 195)}
ALL_IDS = [b["id"] for b in BUFFS] + [m["id"] for m in MORPHS]

THRESH = {i: (0.62, 0.10) for i in ALL_IDS}
THRESH.update({
    "scarlet_petal": (0.58, 0.10),
    "precise_marks": (0.60, 0.10),
    "inspire": (0.70, 0.10),
    "red_petal": (0.58, 0.10),
    "pink_petal": (0.55, 0.10),
    "super_smoothie": (0.66, 0.09),
    "field_boost": (0.55, 0.10),
    "black_bear": (0.55, 0.10),
})
for _m in ("mother_bear", "science_bear", "panda_bear", "polar_bear", "brown_bear", "black_bear"):
    THRESH[_m] = (0.50, 0.05)


def row_candidates(band, lo, hi, k=6):
    g = band.astype(np.int16)
    rowe = np.abs(np.diff(g, axis=0)).sum(axis=2).sum(axis=1).astype(np.int64)
    cands = []
    for c in range(lo, hi + 1):
        if len(rowe) <= c:
            continue
        s = rowe[:-c] + rowe[c:]
        for y in np.argsort(s)[::-1][:6]:
            cands.append((int(s[y]), int(y) + 1, c))
    cands.sort(reverse=True)
    out = []
    edges = {}
    strong = [int(i) + 1 for i in np.argsort(rowe)[::-1][:2]] if len(rowe) else []
    for sc, y, c in cands:
        if any(abs(y - e) <= 1 or abs(y + c - e) <= 1 for e in strong) and \
                (edges.get(y, 0) >= 2 or edges.get(y + c, 0) >= 2):
            continue
        if all(abs(y - y2) > 6 or abs(c - c2) > 3 for _, y2, c2 in out) and \
                sum(abs(y - y2) <= 6 for _, y2, _c in out) < 2:
            out.append((sc, y, c))
            for e in (y, y + c):
                for d in (-1, 0, 1):
                    edges[e + d] = edges.get(e + d, 0) + 1
        if len(out) >= k:
            break
    return out


def find_row(band, cell_guess):
    g = band.astype(np.int16)
    rowe = np.abs(np.diff(g, axis=0)).sum(axis=2).sum(axis=1).astype(np.int64)
    best = None
    lo, hi = max(14, cell_guess - 4), cell_guess + 4
    for c in range(lo, hi + 1):
        if len(rowe) <= c:
            continue
        s = rowe[:-c] + rowe[c:]
        y = int(np.argmax(s))
        if best is None or s[y] > best[0]:
            best = (s[y], y + 1, c)
    if best is None:
        return None
    return best[1], best[2]


def find_columns(row, size, around=None):
    g = row.astype(np.int16)
    e = np.abs(np.diff(g, axis=1)).sum(axis=2).sum(axis=0).astype(np.float64)
    if e.size == 0:
        return None
    e = np.minimum(e, np.percentile(e, 98))
    W = len(e)
    Ps = np.arange(size - 1.0, size + 1.01, 0.05) if around is None else \
        np.array([around[0]])
    best = None
    for P in Ps:
        nk = int(W / P)
        if nk < 1:
            continue
        phs = np.arange(0, P, 0.5)
        pos = np.round(phs[:, None] + np.arange(nk)[None, :] * P).astype(int)
        valid = pos < W
        vals = np.where(valid, e[np.minimum(pos, W - 1)], 0.0)
        sc = vals.sum(axis=1) / np.maximum(1, valid.sum(axis=1))
        i = int(np.argmax(sc))
        if best is None or sc[i] > best[0]:
            best = (sc[i], P, phs[i])
    if best is None:
        return None
    _, P, ph = best
    return P, (ph + 1) % P


BANDS = [(2, 8), (8, 14), (14, 20), (20, 26), (26, 32), (32, 37)]


def _prep(cell):
    if cell.shape[:2] != (BASE, BASE):
        cell = cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(cell, (0, 0), 0.9).astype(np.float32)


def _cols(b0):
    if b0 < 20:
        return (2, 36)
    return (2, 12) if b0 < 26 else (2, 10)


def feats(cell):
    c = _prep(cell)
    st, ch, flat = [], [], []
    for b0, b1 in BANDS:
        x0, x1 = _cols(b0)
        p = c[b0:b1, x0:x1]
        v = p.reshape(-1, 3)
        v = v - v.mean(axis=0)
        n = np.sqrt((v * v).sum(axis=0))
        sd = np.sqrt((v * v).mean(axis=0))
        good = n > 1e-3
        st.append((v / np.where(good, n, 1.0)).T * good[:, None])
        flat.extend((~good) | (sd < 1.5))
        w = (x1 - x0) // 2
        m = p[:, :w].reshape(-1, 3).mean(axis=0) + 6
        ch.append(m / m.sum())
        m = p[:, w:].reshape(-1, 3).mean(axis=0) + 6
        ch.append(m / m.sum())
    return np.concatenate([a.ravel() for a in st]), np.array(ch), np.array(flat)


def feats_batch(cells):
    C = np.stack([_prep(c) for c in cells])
    N = len(C)
    st, ch, flat = [], [], []
    for b0, b1 in BANDS:
        x0, x1 = _cols(b0)
        p = C[:, b0:b1, x0:x1]
        v = p.reshape(N, -1, 3)
        v = v - v.mean(axis=1, keepdims=True)
        n = np.sqrt((v * v).sum(axis=1))
        sd = np.sqrt((v * v).mean(axis=1))
        good = n > 1e-3
        st.append(np.transpose(v / np.where(good, n, 1.0)[:, None, :], (0, 2, 1)) * good[:, :, None])
        flat.append((~good) | (sd < 1.5))
        w = (x1 - x0) // 2
        for seg in (p[:, :, :w], p[:, :, w:]):
            m = seg.reshape(N, -1, 3).mean(axis=1) + 6
            ch.append(m / m.sum(axis=1, keepdims=True))
    return (np.concatenate([a.reshape(N, -1) for a in st], axis=1),
            np.stack(ch, axis=1), np.concatenate(flat, axis=1))


def score(fa, fb):
    both = float((fa[2] & fb[2]).sum())
    s = (float(fa[0] @ fb[0]) + both) / (len(BANDS) * 3)
    cd = float(np.abs(fa[1] - fb[1]).sum(axis=1).mean())
    return s, cd


GW, GH = 8, 11


def text_components(cell, thr=165, dark_thr=150, ring_ratio=0.3):
    c = cell.astype(np.int16)
    mn = c.min(axis=2)
    mx = c.max(axis=2)
    white = ((mn >= thr) & (mx - mn < 70)).astype(np.uint8)
    h, w = white.shape
    white[:int(h * 0.5)] = 0
    dark = (mx < dark_thr).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(white, 8)
    comps = []
    for i in range(1, n):
        x, y, cw, ch, area = st[i]
        if ch < int(h * 0.15) or area < 5:
            continue
        if cw > w * 0.30 or ch > h * 0.40:
            continue
        if y + ch < h * 0.75:
            continue
        m = (lab == i).astype(np.uint8)
        ring = cv2.dilate(m, np.ones((3, 3), np.uint8)) - m
        if ring.sum() == 0 or (dark & ring).sum() / ring.sum() < ring_ratio:
            continue
        g = c[y:y + ch, x:x + cw].min(axis=2).astype(np.float32)
        g = np.clip((g - 60) / (243 - 60), 0, 1)
        comps.append((int(x), int(y), int(cw), int(ch), g))
    comps.sort(key=lambda t: t[0])
    return comps


def enclosed_components(cell, dark_thr=215):
    c = cell.astype(np.int16)
    h, w = c.shape[:2]
    y0, x0 = int(h * 0.45), int(w * 0.30)
    r = c[y0:, x0:]
    mn = r.min(axis=2)
    light = (mn >= dark_thr).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(light, 4)
    H, W = light.shape
    comps = []
    for i in range(1, n):
        x, y, cw, ch, area = st[i]
        if x == 0 or y == 0 or x + cw >= W or y + ch >= H:
            continue
        if ch < int(h * 0.15) or area < 5 or cw > w * 0.30 or ch > h * 0.40:
            continue
        if y0 + y + ch < h * 0.75:
            continue
        m = (lab == i).astype(np.uint8)
        ring = cv2.dilate(m, np.ones((3, 3), np.uint8)) - m
        if ring.sum() == 0 or (mn[ring > 0] < 120).mean() < 0.5:
            continue
        g = r[y:y + ch, x:x + cw].min(axis=2).astype(np.float32)
        g = np.clip((g - 60) / (243 - 60), 0, 1) * (lab[y:y + ch, x:x + cw] == i)
        comps.append((int(x0 + x), int(y0 + y), int(cw), int(ch), g))
    if comps:
        top = min(cc[1] for cc in comps)
        comps = [cc for cc in comps if cc[1] <= top + 1]
    comps.sort(key=lambda t: t[0])
    return comps


def glyph_vec(g):
    v = cv2.resize(g, (GW, GH), interpolation=cv2.INTER_AREA).reshape(-1)
    v = v - v.mean()
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else v


def read_stack(cell, glyphs, min_conf=0.55, comps=None):
    if cell.shape[:2] != (BASE, BASE):
        cell = cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_CUBIC)
    if comps is None:
        comps = text_components(cell)
    if not comps:
        return None
    maxh = max(c[3] for c in comps)
    ds = [c for c in comps if c[3] >= 0.8 * maxh]
    s = ""
    for x, y, w, h, g in ds:
        if w > h * 1.05:
            return None
        v = glyph_vec(g)
        best, bd = -1.0, None
        for d, M in glyphs.items():
            sc = float((M @ v).max())
            if sc > best:
                best, bd = sc, d
        if best < min_conf:
            return None
        s += bd
    try:
        return int(s)
    except ValueError:
        return None


def _blur(c):
    if c.shape[:2] != (BASE, BASE):
        c = cv2.resize(c, (BASE, BASE), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(c, (0, 0), 1.0).astype(np.int16)


def row_changed(cur, ref, T=60, mask=None):
    d = np.abs(_blur(cur) - _blur(ref)).sum(axis=2) > T
    out = np.empty(BASE)
    for y in range(BASE):
        cols = slice(1, 37) if y < 20 else slice(1, 11)
        if mask is not None and mask[y, cols].sum() >= 4:
            m = mask[y, cols]
            out[y] = d[y, cols][m].mean()
        else:
            out[y] = d[y, cols].mean()
    return out


def drained(rows, thr=0.15):
    flags = rows[1:37] > thr
    n = len(flags)
    best = (-1e9, 0)
    for b in range(n + 1):
        sc = flags[:b].sum() - 0.4 * (~flags[:b]).sum() + (~flags[b:]).sum() - flags[b:].sum()
        if sc > best[0]:
            best = (sc, b)
    return best[1] / n


def ncc(a, b):
    a = _blur(a).astype(np.float32).ravel()
    b = _blur(b).astype(np.float32).ravel()
    a -= a.mean(); b -= b.mean()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-6))


def fill_line(cell, color=None):
    c = cell.astype(np.float32)
    H, W = c.shape[:2]
    if color is None:
        patch = c[H - 4:H - 1, 1:max(3, W // 4)].reshape(-1, 3)
        color = np.median(patch, axis=0)
    d = np.sqrt(((c - color) ** 2).sum(axis=2))
    filled = (d < 28).sum(axis=1) >= max(2, int(W * 0.12))
    if filled[-6:].sum() < 3:
        return None, color
    k = 0
    while k < H and not filled[k]:
        k += 1
    while k < H - 3 and filled[k:].mean() < 0.85:
        k += 1
        while k < H and not filled[k]:
            k += 1
    return k, color


def _tight_fill(cell, color, k):
    if color is None:
        return True
    c = cell[k:].astype(np.float32).reshape(-1, 3)
    d = np.sqrt(((c - color) ** 2).sum(axis=1))
    near = d[d < 28]
    return len(near) >= 0.3 * len(d) and float(np.median(near)) < 12


def fill_line_soft(cell, color):
    c = cell.astype(np.float32)
    H = c.shape[0]
    d = np.sqrt(((c - np.asarray(color, np.float32)) ** 2).sum(axis=2))
    filled = (d < 45).sum(axis=1) >= 2
    if filled[-3:].sum() < 2:
        return None, color
    k = H
    while k > 0:
        if filled[k - 1]:
            k -= 1
            continue
        j = k - 1
        while j > 0 and not filled[j - 1] and k - j < 4:
            j -= 1
        if j >= 2 and filled[j - 1] and filled[j - 2] and not filled[j]:
            k = j
            continue
        break
    return k, color


def _bg_focus(c):
    B, G, R = c[..., 0], c[..., 1], c[..., 2]
    return (G > 190) & (G - R > 90) & (G - B > 90)


def _bg_red_boost(c):
    B, G, R = c[..., 0], c[..., 1], c[..., 2]
    return (G > 215) & (G - R > 45) & (G - B > 30)


def _bg_flame_fuel(c):
    B, G, R = c[..., 0], c[..., 1], c[..., 2]
    return (R > 130) & (R - G > 90) & (R - B > 90)


def _bg_baby_love(c):
    B, G, R = c[..., 0], c[..., 1], c[..., 2]
    return (B > 180) & (G > 180) & (B - R > 35) & (G - R > 35)


BG_PRED = {"focus": _bg_focus, "red_boost": _bg_red_boost, "flame_fuel": _bg_flame_fuel, "baby_love": _bg_baby_love}


def _sym_focus(c):
    return c.astype(np.int16).sum(axis=2) < 200


def _sym_red_boost(c):
    c = c.astype(np.int16)
    B, G, R = c[..., 0], c[..., 1], c[..., 2]
    return (R > 150) & (R - G > 60) & (R - B > 50)


SYMBOLS = {"focus": (_sym_focus, 0.50, 18), "red_boost": (_sym_red_boost, 0.60, 0)}


def fill_line_bg(cell, bid, ref):
    c = cell if cell.shape[:2] == (BASE, BASE) else cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_AREA)
    cnt = BG_PRED[bid](c.astype(np.int16)).sum(axis=1)
    info = ref >= 4
    filled = (cnt >= 0.5 * ref) & info
    idx = np.flatnonzero(info)
    if len(idx) == 0:
        return None
    for j, i in enumerate(idx):
        if filled[i] and (j + 1 >= len(idx) or filled[idx[j + 1]]):
            return int(i)
    return BASE


def fill_line_love(cell, ref, loose=False):
    c = cell if cell.shape[:2] == (BASE, BASE) else cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_AREA)
    cnt = _bg_baby_love(c.astype(np.int16)).sum(axis=1)
    strong = ref >= (4 if loose else 12)
    filled = (cnt >= 0.5 * ref) & strong
    if not filled.any():
        return None
    idx = np.flatnonzero(strong)
    for j, i in enumerate(idx):
        if filled[i] and (j + 1 >= len(idx) or filled[idx[j + 1]]):
            if j > 0 and idx[j] - idx[j - 1] > 1:
                return None
            return int(i)
    return None


def looks_like_bear_face(cell):
    c = cell if cell.shape[:2] == (BASE, BASE) else cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_AREA)
    face = c[8:36, 3:35].astype(np.int16)
    if float(np.abs(face - face[:, ::-1]).mean()) > 4.5:
        return False
    g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.int16)[10:36, 6:32]
    return int((g < np.median(g) - 35).sum()) >= 20


def read_pct(cell, glyphs):
    if cell.shape[:2] != (BASE, BASE):
        cell = cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_CUBIC)
    comps = text_components(cell)
    if not comps:
        return None
    merged = []
    for x, y, w, h, g in comps:
        if merged and x < merged[-1][0] + merged[-1][2] - 1:
            px, py, pw, ph, _ = merged[-1]
            x0, y0 = min(px, x), min(py, y)
            x1, y1 = max(px + pw, x + w), max(py + ph, y + h)
            merged[-1] = (x0, y0, x1 - x0, y1 - y0, None)
        else:
            merged.append((x, y, w, h, g))
    c = cell.astype(np.int16)
    out = []
    for x, y, w, h, g in merged:
        if g is None:
            g = c[y:y + h, x:x + w].min(axis=2).astype(np.float32)
            g = np.clip((g - 60) / (243 - 60), 0, 1)
        out.append((x, y, w, h, g))
    maxh = max(o[3] for o in out)
    if any(0.4 * maxh <= o[3] < 0.8 * maxh for o in out):
        return None
    v = read_stack(cell, glyphs, comps=out)
    return v if v is not None and 1 <= v <= 100 else None


def looks_like_corruption(cell):
    c = cell.astype(np.int16)
    b, g, r = c[..., 0], c[..., 1], c[..., 2]
    lo = np.minimum(r, b)
    mag = (lo > 100) & (g * 10 < lo * 6) & (np.abs(r - b) < lo // 2)
    dark = c.max(axis=2) < 60
    m = float(mag.mean())
    if m < 0.012 or m > 0.25 or float(dark.mean()) < 0.4:
        return False
    q = max(2, mag.shape[0] // 5)
    if min(float(mag[:q].mean()), float(mag[:, :q].mean()), float(mag[:, -q:].mean())) < 0.035:
        return False
    m8 = cv2.blur(mag.astype(np.float32), (8, 8))
    return float(m8.max()) <= 0.55


def looks_pink(cell):
    c = cell if cell.shape[:2] == (BASE, BASE) else cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_AREA)
    r = cv2.cvtColor(c[6:32, 6:32], cv2.COLOR_BGR2HSV).astype(np.int16)
    h, sat, val = r[..., 0] * 2, r[..., 1], r[..., 2]
    ok = (sat > 55) & (val > 110)
    pink = float((ok & (h >= 298) & (h <= 346)).mean())
    viol = float((ok & (h >= 220) & (h < 298)).mean())
    if pink < 0.2 or not ok.any():
        return False
    med = float(np.median(h[ok & (h >= 200)])) if (ok & (h >= 200)).any() else 0.0
    return med >= 300 and pink >= 0.9 * viol


def is_white_petal(cell):
    hsv = cv2.cvtColor(cell, cv2.COLOR_BGR2HSV)
    m = hsv[..., 2] > 150
    if m.sum() < 80:
        return False
    rg = (cell[..., 2].astype(np.int16) - cell[..., 1])[m].mean()
    return rg < 20 and hsv[..., 1][m].mean() < 35


def red_vs_scarlet(cell):
    c = cell.astype(np.float32)
    B, G, R = c[:, :, 0], c[:, :, 1], c[:, :, 2]
    leaf = (R > 2 * G) & (R > 1.5 * B) & (R > 60)
    best = -1.0
    for y in range(3, min(34, c.shape[0])):
        m = leaf[y]
        if m.sum() >= 3:
            best = max(best, float(R[y][m].mean()))
    if best < 0:
        return None
    return "red_petal" if best >= 160 else "scarlet_petal"


def _white_mask(c):
    mn = c.min(axis=2)
    mx = c.max(axis=2)
    return (mn >= 200) & (mx - mn < 35)


class WhiteIcon:

    def __init__(self, tpl, sym_max=200, skip_number=True):
        t = cv2.resize(tpl, (BASE, BASE), interpolation=cv2.INTER_AREA) if tpl.shape[:2] != (BASE, BASE) else tpl
        t = t.astype(np.int16)
        S = t.min(axis=2) < sym_max
        S[:3] = False
        S[:, :3] = False
        S[:, 35:] = False
        S[35:] = False
        num = np.zeros((BASE, BASE), bool)
        if skip_number:
            num[19:, 14:] = True
        S &= ~num
        S = cv2.morphologyEx(S.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
        B = ~cv2.dilate(S.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        B[:2] = False
        B[:, :2] = False
        B[:, 36:] = False
        B[36:] = False
        B &= ~num
        self.S, self.B, self.t = S, B, t
        self.tg = t.mean(axis=2).astype(np.float32)
        self.shape_mask = np.zeros((BASE, BASE), bool)
        self.shape_mask[2:36, 2:36] = True
        self.shape_mask &= ~num
        self.nS = max(1, int(S.sum()))
        self.rowsB = B.sum(axis=1)

    def _live_from_mask(self, W):
        ok = self.rowsB >= 4
        fr = (W & self.B).sum(axis=1) / np.maximum(self.rowsB, 1)
        ys = np.where(ok)[0]
        lv = (fr[ys] >= 0.6).astype(np.float32)
        suff = np.cumsum(lv[::-1])[::-1] / np.arange(len(lv), 0, -1)
        hit = np.where((lv > 0) & (suff >= 0.8))[0]
        return int(ys[hit[0]]) if len(hit) else None

    def _live(self, cc):
        return self._live_from_mask(_white_mask(cc))

    def analyse(self, cell, min_n=25):
        c = cell if cell.shape[:2] == (BASE, BASE) else cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_AREA)
        pad = cv2.copyMakeBorder(c, 1, 1, 1, 1, cv2.BORDER_REPLICATE).astype(np.int16)
        Wp = _white_mask(pad)
        G = pad.mean(axis=2)
        best = (0.0, None)
        for dy, dx in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            first = self._live_from_mask(Wp[1 + dy:1 + dy + BASE, 1 + dx:1 + dx + BASE])
            if first is None:
                continue
            Sl = self.S.copy()
            Sl[:first] = False
            if int(Sl.sum()) < min_n:
                continue
            cc = pad[1 + dy:1 + dy + BASE, 1 + dx:1 + dx + BASE]
            R = self.shape_mask.copy()
            R[:first] = False
            a = G[1 + dy:1 + dy + BASE, 1 + dx:1 + dx + BASE][R]
            b = self.tg[R]
            a = a - a.mean()
            b = b - b.mean()
            ncc = float(a @ b / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))
            col = float((np.abs(cc[Sl] - self.t[Sl]).max(axis=1) < 60).mean())
            m = min(ncc, col)
            if m > best[0] + 0.02 or (abs(m - best[0]) <= 0.02 and best[1] is not None and first < best[1]):
                best = (m, first)
            if dy == 0 and dx == 0 and m >= 0.93:
                break
        return best


class Library:
    def __init__(self, asset_dir):
        self._cache = {}
        self.templates = {}
        self.fresh = {}
        tdir = os.path.join(asset_dir, "templates")
        for bid in os.listdir(tdir):
            L = []
            for f in sorted(os.listdir(os.path.join(tdir, bid))):
                im = cv2.imread(os.path.join(tdir, bid, f))
                if im is None:
                    continue
                im = cv2.resize(im, (BASE, BASE), interpolation=cv2.INTER_AREA)
                L.append((feats(im), im))
                if f.startswith("fresh_") or f.startswith("clip"):
                    self.fresh.setdefault(bid, []).append(im)
            if L:
                self.templates[bid] = L
        self.morph_ids, mt = [], []
        for bid in sorted(MORPH_IDS) + ["puffshroom"]:
            for _, im in self.templates.get(bid, []):
                self.morph_ids.append(bid)
                mt.append(_blur(im)[14:36, 4:34].astype(np.float32))
        self.morph_tpl = np.stack(mt) if mt else None
        self.masks = {}
        mdir = os.path.join(asset_dir, "masks")
        if os.path.isdir(mdir):
            for f in os.listdir(mdir):
                m = cv2.imread(os.path.join(mdir, f), cv2.IMREAD_GRAYSCALE)
                if m is not None:
                    self.masks[os.path.splitext(f)[0]] = m > 127
        self.sym = {}
        sdir = os.path.join(asset_dir, "symbols")
        for bid, (fn, _, _) in SYMBOLS.items():
            im = cv2.imread(os.path.join(sdir, bid + ".png"))
            if im is not None:
                self.sym[bid] = fn(cv2.resize(im, (BASE, BASE), interpolation=cv2.INTER_AREA))
        self.bg_ref = {}
        for bid, pred in BG_PRED.items():
            fr = self.fresh.get(bid)
            if fr:
                cnt = np.stack([pred(f.astype(np.int16)).sum(axis=1) for f in fr])
                self.bg_ref[bid] = cnt.max(axis=0) if bid == "baby_love" else np.median(cnt, axis=0)
        self.white = {}
        wdir = os.path.join(asset_dir, "white")
        for wid, kw in (("haste", dict(sym_max=200, skip_number=True)), ("melody", dict(sym_max=120, skip_number=False))):
            im = cv2.imread(os.path.join(wdir, wid + ".png"))
            if im is not None:
                self.white[wid] = WhiteIcon(im, **kw)
        self.glyphs = {}
        gdir = os.path.join(asset_dir, "glyphs")
        for d in os.listdir(gdir):
            vs = []
            for f in os.listdir(os.path.join(gdir, d)):
                g = cv2.imread(os.path.join(gdir, d, f), cv2.IMREAD_GRAYSCALE)
                if g is not None:
                    vs.append(glyph_vec(g.astype(np.float32) / 255.0))
            if vs:
                self.glyphs[d] = np.stack(vs)

    def classify(self, cell, enabled, sens=0.0):
        key = (hash(cell.tobytes()), sens, len(enabled))
        hit = self._cache.get(key, 0)
        if hit != 0:
            return hit
        res = self._classify(cell, enabled, sens)
        if len(self._cache) > 1500:
            self._cache.clear()
        self._cache[key] = res
        return res

    def _enabled_mask(self, enabled):
        key = frozenset(enabled)
        hit = getattr(self, "_en_cache", None)
        if hit is None or hit[0] != key:
            hit = (key, np.array([(b in enabled) or (b in IGNORE_IDS) for b in self.m_ids]))
            self._en_cache = hit
        return hit[1]

    def classify_many(self, cells, enabled, sens=0.0):
        if not cells:
            return []
        if not hasattr(self, "m_ids"):
            self._build_matrix()
        N = len(cells)
        F0, F1, F2 = feats_batch(cells)
        S = (F0.astype(np.float32) @ self.m_st.T + F2.astype(np.float32) @ self.m_flat_f.T) / (len(BANDS) * 3)
        en = self._enabled_mask(enabled)
        cand = (S >= self.m_ths + sens) & en[None]
        OK = np.zeros_like(cand)
        VAL = np.full(S.shape, -1e9, np.float32)
        ii, jj = np.nonzero(cand)
        if len(ii):
            cd = np.abs(self.m_ch[jj] - F1[ii].astype(np.float32)).sum(axis=2).mean(axis=1)
            good = cd <= self.m_thc[jj] - sens * 0.1
            OK[ii[good], jj[good]] = True
            VAL[ii[good], jj[good]] = S[ii[good], jj[good]] - 2.0 * cd[good]
        best_morph = [None] * N
        if self.morph_tpl is not None:
            A = np.stack([_blur(c)[14:36, 4:34] for c in cells]).astype(np.float32)
            T = self.morph_tpl
            Ac = A[:, ::2, ::2].reshape(N, -1)
            Tc = getattr(self, "_morph_coarse", None)
            if Tc is None:
                Tc = self._morph_coarse = T[:, ::2, ::2].reshape(len(T), -1)
            Tf = getattr(self, "_morph_flat", None)
            if Tf is None:
                Tf = self._morph_flat = T.reshape(len(T), -1)
            Af = A.reshape(N, -1)
            for i in range(N):
                dc = np.abs(Tc - Ac[i][None]).mean(axis=1)
                top = np.argpartition(dc, min(3, len(dc) - 1))[:3]
                de = np.abs(Tf[top] - Af[i][None]).mean(axis=1)
                k = int(top[int(np.argmin(de))])
                best_morph[i] = (self.morph_ids[k], float(de.min()))
        out = []
        lim = 13.0 - sens * 20
        for i in range(N):
            res = None
            if OK[i].any():
                j = int(np.argmax(VAL[i]))
                res = (str(self.m_ids[j]), float(S[i, j]), None)
            if best_morph[i] is not None:
                mid, md = best_morph[i]
                if md <= lim and mid == "puffshroom":
                    out.append(("puffshroom", round(1.0 - md / 50.0, 2), None))
                    continue
                if md <= lim and mid in enabled:
                    out.append((mid, round(1.0 - md / 50.0, 2), None))
                    continue
            if res is not None and res[0] in MORPH_IDS:
                res = None
            out.append(res)
        return out

    def morph_match(self, cell):
        if self.morph_tpl is None:
            return None, 1e9
        a = _blur(cell)[14:36, 4:34].astype(np.float32)
        d = np.abs(self.morph_tpl - a[None]).mean(axis=(1, 2, 3))
        i = int(np.argmin(d))
        return self.morph_ids[i], float(d[i])

    def _classify(self, cell, enabled, sens):
        res = self._classify_struct(cell, enabled, sens)
        mid, md = self.morph_match(cell)
        lim = 13.0 - sens * 20
        if md <= lim and mid == "puffshroom":
            return "puffshroom", round(1.0 - md / 50.0, 2), None
        if md <= lim and mid in enabled:
            return mid, round(1.0 - md / 50.0, 2), None
        if res is not None and res[0] in MORPH_IDS:
            return None
        return res

    def _build_matrix(self):
        ids, st, ch, ths, thc, fl = [], [], [], [], [], []
        for bid, L in self.templates.items():
            for tf, _ in L:
                ids.append(bid); st.append(tf[0]); ch.append(tf[1]); fl.append(tf[2])
                th = THRESH.get(bid, (0.62, 0.10))
                ths.append(th[0]); thc.append(th[1])
        self.m_ids = np.array(ids)
        self.m_st = np.stack(st).astype(np.float32)
        self.m_ch = np.stack(ch).astype(np.float32)
        self.m_ths = np.array(ths, np.float32)
        self.m_thc = np.array(thc, np.float32)
        self.m_flat = np.stack(fl)
        self.m_flat_f = self.m_flat.astype(np.float32)

    def _classify_struct(self, cell, enabled, sens):
        if not hasattr(self, "m_ids"):
            self._build_matrix()
        f = feats(cell)
        both = (self.m_flat & f[2][None]).sum(axis=1)
        s = (self.m_st @ f[0].astype(np.float32) + both) / (len(BANDS) * 3)
        cd = np.abs(self.m_ch - f[1][None].astype(np.float32)).sum(axis=2).mean(axis=1)
        ok = (s >= self.m_ths + sens) & (cd <= self.m_thc - sens * 0.1)
        ok &= np.array([(b in enabled) or (b in IGNORE_IDS) for b in self.m_ids])
        if not ok.any():
            return None
        val = np.where(ok, s - 2.0 * cd, -1e9)
        i = int(np.argmax(val))
        return str(self.m_ids[i]), float(s[i]), None


class Abilities:
    SIZE = 38
    PRESENT = 0.80

    def __init__(self, asset_dir):
        adir = os.path.join(asset_dir, "abilities")
        m = np.ones((38, 38), bool)
        m[19:, 17:] = False
        yy, xx = np.mgrid[:38, :38]
        self.mask = m & (((yy - 19) ** 2 + (xx - 19) ** 2) <= 15 ** 2)
        self.cv_mask = (self.mask * 255).astype(np.uint8)
        self.tpl = {}
        self.raw = {}
        for aid in ABILITY_IDS:
            ims = [cv2.imread(os.path.join(adir, f)) for f in sorted(os.listdir(adir)) if f.startswith(aid)]
            ims = [i for i in ims if i is not None]
            self.raw[aid] = ims
            self.tpl[aid] = np.stack([self._vec(i) for i in ims]) if ims else None
        self.raw_small = {aid: [cv2.resize(t, (19, 19), interpolation=cv2.INTER_AREA) for t in self.raw[aid][:4]]
                          for aid in ABILITY_IDS}
        self.cv_mask_small = cv2.resize(self.cv_mask, (19, 19), interpolation=cv2.INTER_NEAREST)
        self.want = set(ABILITY_IDS)
        self.search_gap = 1.0
        self.glyphs = None
        self.cd_glyphs = {}
        cdir = os.path.join(asset_dir, "cdglyphs")
        if os.path.isdir(cdir):
            for d in os.listdir(cdir):
                vs = []
                for f in os.listdir(os.path.join(cdir, d)):
                    g = cv2.imread(os.path.join(cdir, d, f), cv2.IMREAD_GRAYSCALE)
                    if g is not None:
                        vs.append(glyph_vec((g > 127).astype(np.float32)))
                if vs:
                    self.cd_glyphs[d] = np.stack(vs)
        self.pos = {a: None for a in ABILITY_IDS}
        self.last_seen = {a: None for a in ABILITY_IDS}
        self.missing_since = {a: None for a in ABILITY_IDS}
        self.cd_start = {a: None for a in ABILITY_IDS}
        self.count = {a: None for a in ABILITY_IDS}
        self.hist = {a: [] for a in ABILITY_IDS}
        self.below_since = {a: None for a in ABILITY_IDS}
        self.cd_hist = {a: [] for a in ABILITY_IDS}
        self.seen_cd = {a: False for a in ABILITY_IDS}
        self.pop_at = {a: None for a in ABILITY_IDS}
        self.row_ref = {a: None for a in ABILITY_IDS}
        self.anchor = {a: None for a in ABILITY_IDS}
        self.saved = {}
        self.unconf = {}
        self.band_key = None
        self.seeded = None
        self.pops = []
        self.search_t = -1e9
        self.paused = False
        self.cd = {b["id"]: b["cd"] for b in BUFFS if b["kind"] == "ability"}
        self.cap = {b["id"]: b["cap"] for b in BUFFS if b["kind"] == "ability"}
        self.debug = {}

    def _vec(self, c):
        c = cv2.GaussianBlur(c, (0, 0), 1.0).astype(np.float32)[self.mask]
        c = c - c.mean(0)
        return (c / (np.linalg.norm(c) + 1e-6)).ravel()

    def _score(self, cell, aid):
        if self.tpl[aid] is None or cell.shape[:2] != (38, 38):
            return -1.0
        return float((self.tpl[aid] @ self._vec(cell)).max())

    def _search(self, band, ids=ABILITY_IDS):
        small = cv2.resize(band, (band.shape[1] // 2, band.shape[0] // 2), interpolation=cv2.INTER_AREA)
        for aid in ids:
            if not self.raw[aid]:
                continue
            best = None
            for t in self.raw_small[aid]:
                r = cv2.matchTemplate(small, t, cv2.TM_CCOEFF_NORMED, mask=self.cv_mask_small)
                r = np.nan_to_num(r, nan=-1, posinf=-1, neginf=-1)
                _, m, _, loc = cv2.minMaxLoc(r)
                if best is None or m > best[0]:
                    best = (m, loc)
            if best is None:
                continue
            fine = None
            for y in range(best[1][1] * 2 - 3, best[1][1] * 2 + 4):
                for x in range(best[1][0] * 2 - 3, best[1][0] * 2 + 4):
                    if x < 0 or y < 0:
                        continue
                    sc = self._score(band[y:y + 38, x:x + 38], aid)
                    if fine is None or sc > fine[0]:
                        fine = (sc, x, y)
            if fine and fine[0] >= 0.88:
                self.pos[aid] = (fine[1], fine[2])
                self.anchor[aid] = (fine[1], fine[2], fine[0])
                self.unconf.pop(aid, None)

    def _read(self, band, x, y):
        r = band[y + 20:y + 42, x + 8:x + 44].astype(np.int16)
        if r.shape[0] < 16 or r.shape[1] < 30:
            return None
        mn = r.min(axis=2); mx = r.max(axis=2)
        white = ((mn >= 170) & (mx - mn < 60)).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(white, 8)
        comps = sorted(tuple(int(v) for v in st[i][:4]) for i in range(1, n)
                       if 8 <= st[i][3] <= 16 and st[i][2] <= 12 and st[i][4] >= 8)
        if not comps:
            return None
        H = max(c[3] for c in comps)
        comps = [c for c in comps if c[3] >= 0.8 * H]
        s = ""
        for cx, cy, w, h in comps:
            if w <= 3:
                s += "1"
                continue
            g = np.clip((r[cy:cy + h, cx:cx + w].min(axis=2).astype(np.float32) - 60) / 183, 0, 1)
            v = glyph_vec(g)
            best = max((float((M @ v).max()), d) for d, M in self.glyphs.items())
            if best[0] < 0.5:
                return None
            s += best[1]
        try:
            return int(s)
        except ValueError:
            return None

    def _read_cd(self, band, x, y):
        r = band[max(0, y + 14):y + 46, max(0, x - 8):x + 48].astype(np.int16)
        if r.size == 0:
            return None
        R, G, B = r[..., 2], r[..., 1], r[..., 0]
        m = ((R >= 150) & (R - G >= 55) & (R - B >= 40)).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
        comps = [tuple(int(v) for v in st[i][:4]) for i in range(1, n) if st[i][3] >= 8 and st[i][4] >= 6
                 and st[i][3] <= 18 and st[i][2] <= 12]
        if not comps:
            return None
        H = max(c[3] for c in comps)
        top = min(c[1] for c in comps if c[3] >= 0.9 * H)
        ds = sorted(c for c in comps if c[3] >= 0.9 * H and c[1] <= top + 1)
        s = ""
        for cx, cy, w, h in ds:
            if w <= 3:
                s += "1"
                continue
            v = glyph_vec((lab[cy:cy + h, cx:cx + w] > 0).astype(np.float32))
            best = max((float((M @ v).max()), d) for d, M in (self.cd_glyphs or self.glyphs).items())
            if best[0] < 0.45:
                return None
            s += best[1]
        try:
            return int(s) if 0 < len(s) <= 2 else None
        except ValueError:
            return None

    def feed(self, band, now, glyphs):
        before = dict(self.cd_start)
        self._feed(band, now, glyphs)
        for aid in ABILITY_IDS:
            if before[aid] is None and self.cd_start[aid] is not None:
                self.pop_at[aid] = self.cd_start[aid]
                self.count[aid] = 0
                self.hist[aid] = []
                self.below_since[aid] = None
                if now - self.cd_start[aid] < 5:
                    self.pops.append(aid)

    def _feed(self, band, now, glyphs):
        self.glyphs = glyphs
        self.paused = False
        if band is None:
            return
        self.band_key = "%dx%d" % (band.shape[1], band.shape[0])
        self._seed(now)
        for aid, t0 in list(self.unconf.items()):
            if now - t0 > 60:
                self.unconf.pop(aid, None)
                if self.last_seen[aid] is None and self.cd_start[aid] is None:
                    self.pos[aid] = None
                    self.anchor[aid] = None
        want = [a for a in ABILITY_IDS if a in self.want and (self.pos[a] is None or a in self.unconf)]
        if want and now - self.search_t > self.search_gap:
            self.search_t = now
            self._search(band, want)
            self.search_gap = 1.0 if all(self.pos[a] is not None for a in want) else min(5.0, self.search_gap * 1.6)
        self._row_scan(band, now)
        self._same_row()
        for aid in ABILITY_IDS:
            p = self.pos[aid]
            if p is None:
                continue
            a = self.anchor[aid]
            rad = 6 if a is not None and a[2] <= 0.80 else 2
            if a is not None and (abs(p[0] - a[0]) > rad or abs(p[1] - a[1]) > rad):
                p = self.pos[aid] = (a[0], a[1])
                self.hist[aid] = []
            best = None
            sc0 = self._score(band[p[1]:p[1] + 38, p[0]:p[0] + 38], aid)
            if sc0 >= self.PRESENT + 0.06:
                best = (sc0, p[0], p[1])
            else:
                for dx in range(-rad, rad + 1):
                    for dy in range(-rad, rad + 1):
                        x, y = p[0] + dx, p[1] + dy
                        if x < 0 or y < 0:
                            continue
                        if a is not None and (abs(x - a[0]) > rad or abs(y - a[1]) > rad):
                            continue
                        sc = sc0 if (dx, dy) == (0, 0) else self._score(band[y:y + 38, x:x + 38], aid)
                        if best is None or sc > best[0]:
                            best = (sc, x, y)
            self.debug[aid] = round(best[0], 2) if best else None
            present = bool(best and best[0] >= self.PRESENT)
            if present and self.cd_start[aid] is not None:
                cdv = self._read_cd(band, p[0], p[1])
                left = self.cd[aid] - (now - self.cd_start[aid])
                self.back_run = getattr(self, "back_run", {})
                if cdv is not None and 1 <= cdv <= self.cd[aid]:
                    present = False
                    self.back_run[aid] = 0
                elif left > 2.5:
                    v0 = self._read(band, best[1], best[2])
                    if v0 is not None and v0 <= 3:
                        self.back_run[aid] = self.back_run.get(aid, 0) + 1
                    else:
                        self.back_run[aid] = 0
                    if self.back_run[aid] < 8:
                        present = False
                    else:
                        self.seen_cd[aid] = True
            if present:
                getattr(self, "back_run", {}).pop(aid, None)
                self.unconf.pop(aid, None)
            if present and self.cd_start[aid] is None and self.last_seen[aid] is not None and \
                    self._cd_check(aid, band, best[1], best[2], now):
                continue
            if present:
                self.row_ref[aid] = self._row_strip(band, best[1], best[2])
                self.pos[aid] = (best[1], best[2])
                if best[0] >= 0.92 and (a is None or best[0] >= a[2] - 0.02):
                    self.anchor[aid] = (best[1], best[2], best[0])
                self.last_seen[aid] = now
                self.missing_since[aid] = None
                if self.cd_start[aid] is not None:
                    really = self.seen_cd[aid] or (now - self.cd_start[aid]) >= self.cd[aid] - 2
                    self.cd_start[aid] = None
                    self.seen_cd[aid] = False
                    self.cd_hist[aid] = []
                    if really:
                        self.count[aid] = 0
                        self.hist[aid] = []
                v = self._read(band, best[1], best[2])
                if v is not None and 0 <= v < self.cap[aid]:
                    self.hist[aid] = (self.hist[aid] + [v])[-6:]
                    vals, counts = np.unique(self.hist[aid], return_counts=True)
                    cand, n = int(vals[np.argmax(counts)]), int(counts.max())
                    cur = self.count[aid]
                    h = self.hist[aid]
                    last2 = h[-2:]
                    if v < (cur if cur is not None else -1):
                        self.below_since[aid] = self.below_since.get(aid) or now
                    else:
                        self.below_since[aid] = None
                    if cur is None:
                        if n >= 2:
                            self.count[aid] = cand
                    elif len(last2) == 2 and last2[0] == last2[1] and last2[1] > cur and \
                            (last2[1] - cur <= 4 or (len(h) >= 4 and len(set(h[-4:])) == 1)):
                        self.count[aid] = last2[1]
                    elif len(h) >= 3 and len(set(h[-3:])) == 1 and h[-1] < cur and \
                            self.below_since.get(aid) is not None and now - self.below_since[aid] >= 2.0:
                        self.count[aid] = h[-1]
                        self.below_since[aid] = None
                    elif cand < cur and n >= 6 and len(h) >= 6 and self.low_ok(aid, cand):
                        self.count[aid] = cand
            else:
                if p is None:
                    continue
                cdv = self._read_cd(band, p[0], p[1])
                accepted = False
                if cdv is not None and 2 <= cdv <= self.cd[aid]:
                    self.cd_hist[aid] = [(t, v) for t, v in self.cd_hist[aid] if now - t <= 3.0] + [(now, cdv)]
                    h = self.cd_hist[aid]
                    if len(h) >= 3:
                        ok = all(abs((h[j][1] - (h[j + 1][0] - h[j][0])) - h[j + 1][1]) <= 1.2
                                 for j in range(len(h) - 3, len(h) - 1))
                        if ok:
                            start = now - (self.cd[aid] - cdv) - 0.5
                            if self.cd_start[aid] is None or abs(self.cd_start[aid] - start) > 1.5:
                                self.cd_start[aid] = start
                            self.seen_cd[aid] = True
                            self.missing_since[aid] = self.missing_since[aid] or now
                            self.unconf.pop(aid, None)
                            accepted = True
                if accepted:
                    continue
                if self.last_seen[aid] is None:
                    continue
                covered = self._covered(aid, band, p)
                if covered and self.cd_start[aid] is None:
                    if self.missing_since[aid] is None:
                        self.missing_since[aid] = now
                    continue
                if self.missing_since[aid] is None:
                    self.missing_since[aid] = now
                elif self.cd_start[aid] is None and now - self.missing_since[aid] >= 0.8 and \
                        (self.count[aid] is None or self.count[aid] >= self.cap[aid] - 8):
                    self.cd_start[aid] = self.missing_since[aid]
                elif self.cd_start[aid] is not None and \
                        now - self.cd_start[aid] > self.cd[aid] + 20:
                    self.pos[aid] = None
                    self.anchor[aid] = None
                    self.cd_start[aid] = None
                    self.count[aid] = None

    PITCH = 40

    def _seed(self, now):
        if self.seeded == self.band_key:
            return
        self.seeded = self.band_key
        got = self.saved.get(self.band_key) if isinstance(self.saved, dict) else None
        if not isinstance(got, dict):
            return
        for aid in ABILITY_IDS:
            v = got.get(aid)
            if self.pos[aid] is None and isinstance(v, (list, tuple)) and len(v) == 2:
                self.pos[aid] = (int(v[0]), int(v[1]))
                self.anchor[aid] = (int(v[0]), int(v[1]), 0.80)
                self.unconf[aid] = now

    def export(self):
        return {a: [int(v[0]), int(v[1])] for a, v in self.anchor.items()
                if v is not None and v[2] >= 0.9 and a not in self.unconf}

    def _row_scan(self, band, now):
        miss = [a for a in ABILITY_IDS if self.pos[a] is None and a in self.want]
        found = [a for a in ABILITY_IDS if self.anchor[a] is not None]
        if not miss:
            self.scan_hist = {}
            return
        if not found:
            self._band_scan(band, now, miss)
            return
        if now - getattr(self, "scan_t", -1e9) < 0.3:
            return
        self.scan_t = now
        ox, oy = self.anchor[found[0]][:2]
        hist = getattr(self, "scan_hist", {})
        taken = {self.anchor[a][0] for a in found}
        seen = set()
        for k in range(-14, 15):
            if k == 0:
                continue
            x = ox + k * self.PITCH
            if x < 0 or x + 38 > band.shape[1] or any(abs(x - tx) < 20 for tx in taken):
                continue
            cdv = self._read_cd(band, x, oy)
            if cdv is None:
                continue
            seen.add(x)
            h = [(t, v) for t, v in hist.get(x, []) if now - t <= 4.0] + [(now, cdv)]
            hist[x] = h
            if len(h) < 4:
                continue
            ok = all(abs((h[j][1] - (h[j + 1][0] - h[j][0])) - h[j + 1][1]) <= 1.2 for j in range(len(h) - 4, len(h) - 1))
            if not ok or h[-1][0] - h[-4][0] < 0.8:
                continue
            for aid in miss:
                if aid == "scorching_star" and self.cd["x_flame"] < cdv <= self.cd[aid]:
                    self.pos[aid] = (x, oy)
                    self.anchor[aid] = (x, oy, 0.80)
                    self.cd_start[aid] = now - (self.cd[aid] - cdv) - 0.5
                    self.seen_cd[aid] = True
                    self.missing_since[aid] = now
                    self.cd_hist[aid] = list(h)
                    hist.pop(x, None)
                    break
        self.scan_hist = {x: v for x, v in hist.items() if x in seen}

    def _band_scan(self, band, now, miss):
        if "scorching_star" not in miss or now - getattr(self, "bscan_t", -1e9) < 0.4:
            return
        self.bscan_t = now
        r = band.astype(np.int16)
        R, G, B = r[..., 2], r[..., 1], r[..., 0]
        m = ((R >= 150) & (R - G >= 55) & (R - B >= 40)).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
        guesses = []
        for i in range(1, n):
            cx, cy, w, h, a = (int(v) for v in st[i])
            if not (8 <= h <= 18 and w <= 12 and a >= 6):
                continue
            g = (cx - 12, cy - 20)
            if all(abs(g[0] - q[0]) > 20 or abs(g[1] - q[1]) > 12 for q in guesses):
                guesses.append(g)
        hist = getattr(self, "bscan_hist", {})
        seen = set()
        for gx, gy in guesses[:12]:
            hit = None
            for dy in (0, -4, 4, -8, 8):
                for dx in (0, -4, 4, -8, 8):
                    x, y = gx + dx, gy + dy
                    if x < 0 or y < 0 or y + 38 > band.shape[0] or x + 38 > band.shape[1]:
                        continue
                    v = self._read_cd(band, x, y)
                    if v is not None and 2 <= v <= self.cd["scorching_star"]:
                        hit = (x, y, v)
                        break
                if hit:
                    break
            if hit is None:
                continue
            x, y, v = hit
            key = (x // 16, y // 16)
            seen.add(key)
            h = [(t, vv, xx, yy) for t, vv, xx, yy in hist.get(key, []) if now - t <= 4.0] + [(now, v, x, y)]
            hist[key] = h
            if len(h) < 4 or h[-1][0] - h[-4][0] < 0.8 or v <= self.cd["x_flame"]:
                continue
            if not all(abs((h[j][1] - (h[j + 1][0] - h[j][0])) - h[j + 1][1]) <= 1.2 for j in range(len(h) - 4, len(h) - 1)):
                continue
            aid = "scorching_star"
            self.pos[aid] = (x, y)
            self.anchor[aid] = (x, y, 0.80)
            self.cd_start[aid] = now - (self.cd[aid] - v) - 0.5
            self.seen_cd[aid] = True
            self.missing_since[aid] = now
            self.cd_hist[aid] = [(t, vv) for t, vv, _, _ in h]
            hist = {}
            break
        self.bscan_hist = {k: v for k, v in hist.items() if k in seen}

    def _same_row(self):
        a, b = (self.anchor[k] for k in ABILITY_IDS)
        if a is None or b is None or abs(a[1] - b[1]) <= 3:
            return
        good, bad = (0, 1) if a[2] >= b[2] else (1, 0)
        ids = ABILITY_IDS
        g, w = self.anchor[ids[good]], self.anchor[ids[bad]]
        self.anchor[ids[bad]] = (w[0], g[1], w[2] - 0.05)
        self.pos[ids[bad]] = (w[0], g[1])
        self.hist[ids[bad]] = []
        self.count[ids[bad]] = None

    @staticmethod
    def _row_strip(band, x, y):
        y0, y1 = max(0, y), min(band.shape[0], y + 38)
        left = band[y0:y1, max(0, x - 160):max(0, x - 4)]
        right = band[y0:y1, x + 42:x + 202]
        g = [cv2.cvtColor(np.ascontiguousarray(a), cv2.COLOR_BGR2GRAY) for a in (left, right) if a.size]
        return g

    def _covered(self, aid, band, p):
        ref = self.row_ref.get(aid)
        if not ref:
            return False
        cur = self._row_strip(band, p[0], p[1])
        diffs = [float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())
                 for a, b in zip(ref, cur) if a.shape == b.shape and a.size]
        return bool(diffs) and min(diffs) > 45

    def _cd_check(self, aid, band, x, y, now):
        cdv = self._read_cd(band, x, y)
        if cdv is None or not 2 <= cdv <= self.cd[aid]:
            return False
        self.cd_hist[aid] = [(t, v) for t, v in self.cd_hist[aid] if now - t <= 3.0] + [(now, cdv)]
        h = self.cd_hist[aid]
        if len(h) < 3:
            return False
        if not all(abs((h[j][1] - (h[j + 1][0] - h[j][0])) - h[j + 1][1]) <= 1.2
                   for j in range(len(h) - 3, len(h) - 1)):
            return False
        self.cd_start[aid] = now - (self.cd[aid] - cdv) - 0.5
        self.seen_cd[aid] = True
        self.missing_since[aid] = now
        return True

    def low_ok(self, aid, cand):
        self.low_run = getattr(self, "low_run", {})
        k = (aid, cand)
        self.low_run[k] = self.low_run.get(k, 0) + 1
        for kk in list(self.low_run):
            if kk[0] == aid and kk != k:
                self.low_run[kk] = 0
        return self.low_run[k] >= 12

    def hold(self, now):
        self.paused = True
        for aid in ABILITY_IDS:
            if self.missing_since[aid] is None and self.last_seen[aid] is not None:
                self.last_seen[aid] = now

    def state(self, now):
        st = {}
        for aid in ABILITY_IDS:
            if self.last_seen[aid] is None and self.cd_start[aid] is None:
                continue
            if self.cd_start[aid] is not None:
                rem = max(0.0, self.cd[aid] - (now - self.cd_start[aid]))
                if rem > 0:
                    st[aid] = dict(remaining=None, cooldown=rem, stack=None, estimated=False)
                    continue
                st[aid] = dict(remaining=None, cooldown=None, stack=0, estimated=False)
                continue
            st[aid] = dict(remaining=None, cooldown=None, stack=self.count[aid], estimated=False)
        return st


class Track:
    def __init__(self, bid, now, dur):
        self.id = bid
        self.dur = dur
        self.first_seen = now
        self.last_seen = now
        self.start = now
        self.slot = None
        self.cell = None
        self.ref = None
        self.ref_due = now + 0.4
        self.estimated = False
        self.checked_start = False
        self.stack = None
        self.stack_hist = []
        self.frac_hist = []
        self.full_frames = 0
        self.warned = False
        self.low_since = None
        self.resumed_at = -1e9
        self.hits = 1
        self.confirmed = False
        self.sync_hist = []
        self.resume_check = False
        self.fill_ok = False
        self.fill_prev = None
        self.fill_pending = None
        self.fill_marks = []
        self.fill_color = None

    def remaining(self, now):
        if not self.dur:
            return None
        return max(0.0, self.dur - (now - self.start))


class Engine:
    APPEAR_HITS = 2
    LOST_AFTER = 1.0
    WARN_HOLD = 0.5
    RESUME_WITHIN = 6.0
    RECHECK = 1.0

    def __init__(self, asset_dir):
        self.lib = Library(asset_dir)
        self.tracks = {}
        self.ghosts = {}
        self.last_warn = {}
        self.grid = None
        self.grid_time = -1e9
        self.wide_time = -1e9
        self.cal_time = -1e9
        self.lut = None
        self.grid_hits = 0
        self.icon_px = None
        self.sens = 0.0
        self.enabled = set(ALL_IDS)
        self.durations = {}
        self.morph_slots = [None] * MAX_MORPH_TILES
        self.morph_last = {}
        self.appear_last = {}
        self.precise_prev = None
        self.last_debug = []
        self.last_band = None
        self.log = []
        self.paused_since = None
        self.last_bottom = None
        self.abilities = Abilities(asset_dir)
        self._slot_cache = {}
        self.rec = None
        self.runners = []
        self.warn_at = {}

    def _grid_cells(self, band, grid):
        top, h, P, ph = grid
        row = band[top:top + h]
        out = []
        k = 0
        while True:
            x = int(round(ph + k * P))
            if x + h > row.shape[1] or k > 60:
                break
            out.append(row[:, x:x + h])
            k += 1
        return out

    def _cells(self, band, now):
        recheck = 2.0 if self.grid_hits >= 3 else (0.5 if self.grid_hits > 0 else 0.3)
        if self.grid is None or now - self.grid_time > recheck:
            wide = now - self.wide_time > (3.0 if self.grid_hits <= 1 else 15.0) and self.grid_hits < 4
            if wide:
                self.wide_time = now
            if self.icon_px:
                lo = hi = int(self.icon_px)
            elif self.grid is not None and self.grid_hits > 0 and not wide:
                lo = hi = self.grid[1]
            else:
                lo, hi = 22, 90
            keep = self.grid is not None and self.grid_hits > 0 and not wide
            cands = row_candidates(band, max(14, lo - 2), hi + 2)
            if keep:
                near = [c for c in cands if abs(c[1] - self.grid[0]) <= 3 and c[2] == self.grid[1]]
                cands = near[:1] or cands
            best = None
            cur_hits = None
            if self.grid is not None and self.grid_hits > 0:
                cur_hits = self._grid_hits(band, self.grid)
            for sc, top, h in cands:
                if top + h > band.shape[0]:
                    continue
                cr = find_columns(band[top:top + h], h,
                                  around=(self.grid[2], None) if keep and h == self.grid[1] else None)
                if cr is None:
                    continue
                grid = (top, h, cr[0], cr[1])
                hits = self._grid_hits(band, grid)
                key = (hits, sc)
                if best is None or key > best[0]:
                    best = (key, grid)
            if best is None:
                return [] if self.grid is None else self._grid_cells(band, self.grid)
            if cur_hits is not None and best[0][0] < cur_hits + 2:
                self.grid_hits = max(cur_hits, 1)
            elif best[0][0] > 0 or self.grid is None:
                self.grid = best[1]
                self.grid_hits = best[0][0]
            else:
                self.grid_hits = 0
            self.grid_time = now
        return self._grid_cells(band, self.grid)

    def _grid_hits(self, band, grid):
        gc = [c for c in self._grid_cells(band, grid)[:40] if c.std() >= 6]
        gc = [c if c.shape[:2] == (BASE, BASE) else cv2.resize(c, (BASE, BASE), interpolation=cv2.INTER_AREA) for c in gc]
        res = self.lib.classify_many(gc, ALL_SET, 0.0)
        hits = sum(r is not None for r in res)
        hits += sum(1 for c, r in zip(gc, res) if r is None and self._white_label(c, ALL_SET) is not None)
        return hits

    def invalidate_grid(self):
        self.grid = None
        self.grid_hits = 0
        self._slot_cache = {}

    def dur_for(self, bid):
        nominal = MORPH_DUR if bid in MORPH_IDS else BUF_BY_ID[bid]["dur"]
        if not nominal:
            return nominal
        if bid in MORPH_IDS:
            return float(self.durations.get("bear_morph", nominal))
        return float(self.durations.get(bid, nominal))

    def _frac(self, tr, cell):
        mask = self.lib.masks.get(tr.id)
        fresh = self.lib.fresh.get(tr.id)
        if fresh and tr.id in RESYNC_IDS:
            return min(drained(row_changed(cell, f, mask=mask)) for f in fresh)
        if tr.ref is not None:
            return drained(row_changed(cell, tr.ref, mask=mask))
        if not fresh:
            return 0.0
        return min(drained(row_changed(cell, f, mask=mask)) for f in fresh)

    def _restart(self, tr, now, cell, why):
        tr.start = now
        tr.estimated = False
        tr.ref = None
        tr.ref_due = now + 0.25
        tr.frac_hist = []
        tr.full_frames = 0
        tr.sync_hist = []
        tr.warned = False
        tr.low_since = None
        tr.fresh_since = None
        tr.fill_marks = []
        self.log.append((now, why, tr.id))

    def _fill_timer(self, tr, raw, now, dur, kind="strict"):
        H = BASE if kind in ("white", "bg") else raw.shape[0]
        if H < 12:
            return False
        sp = dur / H
        if kind == "white":
            W = self.lib.white.get(tr.id)
            if W is None:
                return False
            conf, k = W.analyse(raw, min_n=8)
            col = None
            if k is not None and conf < 0.8:
                return tr.fill_ok
        elif kind == "bg":
            ref = self.lib.bg_ref.get(tr.id)
            if ref is None:
                return False
            if tr.id == "baby_love":
                k = fill_line_love(raw, ref)
                if k is None and not tr.fill_ok:
                    k = fill_line_love(raw, ref, loose=True)
            else:
                k = fill_line_bg(raw, tr.id, ref)
            col = None
        elif kind == "strict":
            k, col = fill_line(raw, tr.fill_color)
            if k is not None and k <= H // 2:
                _, fresh_col = fill_line(raw, None)
                tr.fill_color = fresh_col if tr.fill_color is None else tr.fill_color * 0.8 + fresh_col * 0.2
        else:
            k, col = fill_line_soft(raw, FILL_COLOR[tr.id])
        if k is None:
            return tr.fill_ok
        if kind == "strict" and tr.fill_ok:
            implied = (now - tr.start) / sp
            if k > implied + 5:
                far = [h for h in getattr(tr, "fill_far", []) if now - h[0] <= 8.0] + [(now, k)]
                tr.fill_far = far
                ks = [h[1] for h in far]
                if now - far[0][0] >= 5.0 and len(far) >= 12 and max(ks) - min(ks) <= 4:
                    self.log.append((now, 'fill resync %.1f->%d' % (implied, k), tr.id))
                    tr.start = now - max(0.0, k - 0.5) * sp
                    tr.fill_far = []
                    tr.fill_marks = []
                    tr.fill_odd = []
                    tr.fill_pending = None
                    tr.fill_prev = (now, k)
                return True
            tr.fill_far = []
        prev, tr.fill_prev = tr.fill_prev, (now, k)
        if kind == "soft" and prev is not None and now - prev[0] <= 1.0 and tr.fill_ok:
            return self._fill_soft(tr, now, k, prev, sp)
        if prev is None or now - prev[0] > 1.0:
            implied = (now - tr.start) / sp
            if tr.id == "baby_love" and tr.fill_ok and k <= 2 and implied - k >= 4 and now - tr.start > 1.2:
                self._restart(tr, now, None, 'refresh')
                tr.ref_due = now
                tr.start = now - max(0.0, k - 0.5) * sp
                tr.estimated = False
                tr.fill_ok = True
                tr.checked_start = True
                tr.fill_prev = (now, k)
                return True
            if not tr.fill_ok:
                if kind == "white":
                    tr.first_ks = getattr(tr, "first_ks", []) + [k]
                    if now - tr.first_seen < 1.0:
                        km = min(tr.first_ks)
                        tr.start = tr.first_seen if km <= 4 else now - (km - 0.5) * sp
                        tr.estimated = km > 4
                        tr.fill_prev = None
                        return True
                    kmin = min(tr.first_ks)
                    tr.start = tr.first_seen if kmin <= 2 else now - (k - 0.5) * sp
                    tr.estimated = kmin > 2
                else:
                    tr.start = now - max(0.0, k - 0.5) * sp if kind in ("strict", "bg") else now - k * sp
                    tr.estimated = k > 1
                tr.fill_marks = []
            elif abs(implied - k) > 1.5:
                if kind in ("strict", "white", "bg"):
                    tr.fill_gapcheck = (now, k)
            tr.fill_ok = True
            tr.checked_start = True
            tr.fill_pending = None
            return True
        gc = getattr(tr, "fill_gapcheck", None)
        if gc is not None:
            tr.fill_gapcheck = None
            if kind in ("strict", "white", "bg") and abs(k - gc[1]) <= 1 and abs((now - tr.start) / sp - k) > 1.5:
                self.log.append((now, 'fill resync %.1f->%d' % ((now - tr.start) / sp, k), tr.id))
                tr.start = now if (kind == "white" and k <= 2) else now - max(0.0, k - 0.5) * sp
                tr.fill_marks = []
                return True
        tp, kp = prev
        confirm = {"strict": 0.0, "white": 0.25, "bg": 0.15}.get(kind, 1.0)
        pend = tr.fill_pending
        if pend is not None:
            p_t, p_tp, p_k = pend
            if k > p_k + (3 if kind == "white" else 1):
                tr.fill_pending = None
            elif now - p_t >= confirm:
                tr.fill_pending = None
                if now - tr.start > 1.2:
                    if kind == "white":
                        start = (p_tp + p_t) / 2
                    else:
                        start = (p_tp + p_t) / 2 if p_k <= 1 else p_t - (p_k - 0.5) * sp
                    if kind == "strict" and start <= tr.start + 1.0:
                        return True
                    self._restart(tr, now, None, 'refresh')
                    tr.ref_due = now
                    tr.start = start
                    tr.estimated = False
                return True
            else:
                return True
        if kind in ("strict", "bg") and pend is None:
            implied = (now - tr.start) / sp
            hist = getattr(tr, "fill_odd", [])
            if k <= implied - 3 and (kind != "strict" or _tight_fill(raw, tr.fill_color, k)):
                hist = [h for h in hist if h[1] <= h[2] - 3 and now - h[0] <= 2.0] + [(now, k, implied)]
                tr.fill_odd = hist
                if len(hist) >= 4 and now - hist[0][0] >= 0.6 and max(h[1] for h in hist) - min(h[1] for h in hist) <= 1:
                    t0, k0, _ = hist[0]
                    self._restart(tr, now, None, 'refresh (missed)')
                    tr.ref_due = now
                    tr.start = t0 - max(0.0, k0 - 0.5) * sp
                    tr.estimated = False
                    tr.fill_odd = []
                    return True
            elif kind == "strict" and k >= implied + 3:
                hist = [h for h in hist if h[1] >= h[2] + 3 and now - h[0] <= 4.0] + [(now, k, implied)]
                tr.fill_odd = hist
                if len(hist) >= 8 and now - hist[0][0] >= 2.0 and max(h[1] for h in hist) - min(h[1] for h in hist) <= 2:
                    tr.start = now - max(0.0, k - 0.5) * sp
                    tr.fill_marks = []
                    tr.fill_odd = []
                    self.log.append((now, 'fill resync %.1f->%d' % (implied, k), tr.id))
                    return True
            else:
                tr.fill_odd = []
        if kind == "white":
            implied = (now - tr.start) / sp
            hist = getattr(tr, "fill_odd", [])
            if k <= implied - 5 and k <= 6:
                hist = [h for h in hist if now - h[0] <= 2.0] + [(now, k)]
                tr.fill_odd = hist
                if len(hist) >= 3 and now - hist[0][0] >= 0.5 and max(h[1] for h in hist) - min(h[1] for h in hist) <= 2 \
                        and now - tr.start > 1.2:
                    t0, k0 = hist[0]
                    self._restart(tr, now, None, 'refresh (missed)')
                    tr.ref_due = now
                    tr.start = t0 - max(0.0, k0 - 2) * sp
                    tr.estimated = False
                    tr.fill_odd = []
                    return True
            else:
                tr.fill_odd = []
            if k <= 3 and kp - k >= 4:
                tr.fill_pending = (now, tp, k)
                return True
        elif k < kp and (k <= 1 or kp - k >= 2):
            tr.fill_pending = (now, tp, k)
            return True
        if k == kp + 1 and k >= (4 if kind == "white" else 2) and (kind != "white" or tr.estimated):
            tr.fill_marks = (tr.fill_marks + [(tp + now) / 2 - (k - 0.5) * sp])[-8:]
            tr.start = float(np.median(tr.fill_marks))
            tr.estimated = False
        return True

    def _fill_soft(self, tr, now, k, prev, sp):
        implied = (now - tr.start) / sp
        tp, kp = prev
        hist = getattr(tr, "fill_odd", [])
        if k <= implied - 2:
            hist = [h for h in hist if h[1] <= h[2] - 2 and now - h[0] <= 3.0] + [(now, k, implied)]
            tr.fill_odd = hist
            if len(hist) >= 4 and now - hist[0][0] >= 1.0 and max(h[1] for h in hist) - min(h[1] for h in hist) <= 1:
                t0, k0, _ = hist[0]
                self._restart(tr, now, None, 'refresh')
                tr.ref_due = now
                tr.start = t0 - k0 * sp
                tr.estimated = False
                tr.fill_odd = []
            return True
        if k >= implied + 2:
            hist = [h for h in hist if h[1] >= h[2] + 2 and now - h[0] <= 6.0] + [(now, k, implied)]
            tr.fill_odd = hist
            if len(hist) >= 10 and now - hist[0][0] >= 3.0 and max(h[1] for h in hist) - min(h[1] for h in hist) <= 1:
                tr.start = now - k * sp
                tr.fill_marks = []
                tr.fill_odd = []
                self.log.append((now, 'fill resync %.1f->%d' % (implied, k), tr.id))
            return True
        tr.fill_odd = []
        if k == kp + 1 and abs(kp - implied) <= 1.5:
            tr.fill_marks = (tr.fill_marks + [(tp + now) / 2 - (k - 0.5) * sp])[-8:]
            tr.start = float(np.median(tr.fill_marks))
            tr.estimated = False
        return True

    def _symbol_label(self, cell):
        best = None
        for bid, (fn, thr, r0) in SYMBOLS.items():
            ref = self.lib.sym.get(bid)
            if ref is None or bid not in self.enabled:
                continue
            m = fn(cell)
            a, b = m[r0:], ref[r0:]
            sc = (a & b).sum() / max((a | b).sum(), 1)
            if sc < thr:
                continue
            if sc < thr + 0.15 and BG_PRED[bid](cell.astype(np.int16)).sum() < 15:
                continue
            if best is None or sc > best[1]:
                best = (bid, float(sc), None)
        return best

    def _white_label(self, cell, enabled=None):
        enabled = self.enabled if enabled is None else enabled
        c = cell
        bot = c[30:36, 3:13].astype(np.int16)
        if not (((bot.min(axis=2) >= 200) & (bot.max(axis=2) - bot.min(axis=2) < 35)).mean() >= 0.3):
            return None
        best = None
        for wid in WHITE_IDS:
            if wid not in enabled or wid not in self.lib.white:
                continue
            m, first = self.lib.white[wid].analyse(c)
            if first is not None and first <= 30 and m >= 0.80 + self.sens and (best is None or m > best[1]):
                best = (wid, round(m, 2), None)
        return best

    COCONUT_RATE = 5.0

    def _resolve_runners(self, labels, found, cells, now):
        W = self.lib.white["haste"]
        free = sorted(i for i, (b, _) in labels.items() if b == "haste")
        if "haste" in found and found["haste"] not in free:
            free = sorted(free + [found["haste"]])
        seen = []
        for r in sorted(self.runners, key=lambda r: r["slot"]):
            cand = [i for i in free if r["slot"] - 4 <= i <= r["slot"] + 4]
            if not cand:
                continue
            i = min(cand, key=lambda i: abs(i - r["slot"]))
            free.remove(i)
            r["slot"], r["t"] = i, now
            seen.append(r)
        for i in free:
            r = dict(slot=i, first=now, t=now, k0=None, t0=None, k=None, kind="probe")
            self.runners.append(r)
            seen.append(r)
        for r in seen:
            _, k = W.analyse(cells[r["slot"]], min_n=8)
            if k is not None:
                r["k"] = k
                if r["k0"] is None:
                    r["k0"], r["t0"] = k, now
        self.runners = [r for r in self.runners if now - r["t"] <= 1.5]
        lost = [r for r in self.runners if r["kind"] == "haste" and r not in seen]
        has_haste = any(r["kind"] == "haste" for r in seen)
        for r in sorted(self.runners, key=lambda r: r["first"]):
            if r["kind"] != "probe" or r not in seen:
                continue
            if lost and not has_haste:
                old = lost.pop(0)
                self.runners.remove(old)
                r["kind"], r["first"] = "haste", old["first"]
                has_haste = True
                continue
            if r["k0"] is not None and r["k"] is not None and now - r["t0"] >= 0.6:
                rate = (r["k"] - r["k0"]) / (now - r["t0"])
                r["kind"] = "coconut" if (rate >= self.COCONUT_RATE or has_haste) else "haste"
            elif now - r["first"] >= 1.2:
                r["kind"] = "coconut" if has_haste else "haste"
            if r["kind"] != "probe":
                self.log.append((now, "runner -> " + r["kind"], "haste"))
            has_haste = has_haste or r["kind"] == "haste"
        found.pop("haste", None)
        for r in seen:
            if r["kind"] == "haste":
                found["haste"] = r["slot"]
                self.runner_first = r["first"]
                labels[r["slot"]] = ("haste", labels.get(r["slot"], ("", 1.0))[1])
            else:
                labels[r["slot"]] = ("coconut_haste" if r["kind"] == "coconut" else "haste?", 0.0)

    def _luts(self, band):
        x = np.arange(256, dtype=np.float32) / 255
        out = [None]
        for g in (1.6, 2.2, 0.7, 0.5):
            out.append(np.clip(x ** g * 255, 0, 255).astype(np.uint8))
        lo, hi = np.percentile(band[::4, ::4], (2, 98))
        if hi - lo > 20 and (lo > 25 or hi < 230):
            out.append(np.clip((np.arange(256) - lo) * 255.0 / (hi - lo), 0, 255).astype(np.uint8))
        return out

    def _best_hits(self, band):
        best = 0
        for sc, top, h in row_candidates(band, 20, 92):
            if top + h > band.shape[0]:
                continue
            cr = find_columns(band[top:top + h], h)
            if cr is not None:
                best = max(best, self._grid_hits(band, (top, h, cr[0], cr[1])))
        return best

    def _calibrate(self, band, now):
        gap = 4.0 if self.grid_hits < 3 else 60.0
        if self.grid_hits >= 6 or now - self.cal_time < gap:
            return
        self.cal_time = now
        luts = self._luts(band)
        score = {}
        for i, lut in enumerate(luts):
            score[i] = self._best_hits(band if lut is None else cv2.LUT(band, lut))
        cur = next((i for i, l in enumerate(luts) if l is not None and self.lut is not None
                    and np.array_equal(l, self.lut)), 0)
        best = max(score, key=lambda i: (score[i], i == cur, i == 0))
        if best != cur and score[best] >= 3 and score[best] >= score[cur] + 2 and score[cur] <= 4:
            self.lut = luts[best]
            self.invalidate_grid()

    def feed(self, band, now):
        events = []
        while self.abilities.pops:
            events.append(("pop", self.abilities.pops.pop(0)))
        self._calibrate(band, now)
        if self.lut is not None:
            band = cv2.LUT(band, self.lut)
        self.last_band = band
        raw_cells = self._cells(band, now)
        cells = [c if c.shape[:2] == (BASE, BASE) else cv2.resize(c, (BASE, BASE), interpolation=cv2.INTER_AREA)
                 for c in raw_cells]
        labels = {}
        found = {}
        cache = self._slot_cache
        ckey = (self.sens, len(self.enabled))
        results, todo = {}, []
        for idx, cell in enumerate(cells):
            thumb = cv2.resize(cell, (10, 10), interpolation=cv2.INTER_AREA).astype(np.int16)
            prev = cache.get(idx)
            tol, age = (8.0, 2.0) if (prev is not None and prev[1] is None) else (6.0, self.RECHECK)
            if prev is not None and prev[3] == ckey and now - prev[2] < age and \
                    float(np.abs(thumb - prev[0]).mean()) < tol:
                results[idx] = prev[1]
            elif cell.std() < 6:
                results[idx] = None
                cache[idx] = (thumb, None, now, ckey)
            else:
                todo.append((idx, thumb))
        for (idx, thumb), r in zip(todo, self.lib.classify_many([cells[i] for i, _ in todo], self.enabled, self.sens)):
            if r is not None and r[0] in ("red_petal", "scarlet_petal"):
                r = (red_vs_scarlet(cells[idx]) or r[0], r[1], None)
            if r is not None and r[0] == "pink_petal" and is_white_petal(cells[idx]):
                r = ("white_petal", r[1], None)
            if r is not None and r[0] == "pink_petal" and not looks_pink(cells[idx]):
                r = ("other_petal", r[1], None)
            if r is None and "field_corruption" in self.enabled and looks_like_corruption(cells[idx]):
                r = ("field_corruption", 0.9, None)
            if r is None:
                r = self._white_label(cells[idx])
            if r is None:
                r = self._symbol_label(cells[idx])
            results[idx] = r
            cache[idx] = (thumb, r, now, ckey)
        for idx in range(len(cells)):
            r = results.get(idx)
            if r is None:
                continue
            bid, s, _ = r
            labels[idx] = (bid, s)
            if bid in IGNORE_IDS:
                continue
            if bid not in found or s > labels[found[bid]][1]:
                found[bid] = idx
        for bid in found:
            tr = self.tracks.get(bid)
            if tr is not None:
                tr.last_cls = now
        for bid, tr in self.tracks.items():
            if bid in found or tr.cell is None or tr.slot is None:
                continue
            if now - getattr(tr, "last_cls", tr.first_seen) > (2.0 if bid in MORPH_IDS else 20.0):
                continue
            if bid in WHITE_IDS and bid in self.lib.white:
                bestw = None
                for j in range(max(0, tr.slot - 2), min(len(cells), tr.slot + 2)):
                    if j in labels and labels[j][0] != bid:
                        continue
                    m, first = self.lib.white[bid].analyse(cells[j], min_n=8)
                    if m >= 0.65 and first is not None and (bestw is None or m > bestw[0]):
                        bestw = (m, j)
                if bestw is None:
                    rem = tr.remaining(now)
                    if rem is not None and 0 < rem < 0.45 * (tr.dur or 1):
                        for j in (tr.slot, tr.slot - 1):
                            if 0 <= j < len(cells) and (j not in labels or labels[j][0] == bid):
                                strip = cells[j][34:38, 2:14].astype(np.int16)
                                wf = ((strip.min(axis=2) >= 200) & (strip.max(axis=2) - strip.min(axis=2) < 35)).mean()
                                if wf >= 0.5:
                                    bestw = (0.5, j)
                                    break
                if bestw:
                    found[bid] = bestw[1]
                    labels[bestw[1]] = (bid, round(bestw[0], 2))
                continue
            best = None
            for j in range(max(0, tr.slot - 2), min(len(cells), tr.slot + 2)):
                if j in labels:
                    continue
                if bid == "pink_petal" and (is_white_petal(cells[j]) or not looks_pink(cells[j])):
                    continue
                s = ncc(cells[j], tr.cell)
                if s > 0.88 and (best is None or s > best[0]):
                    best = (s, j)
            if best:
                found[bid] = best[1]
                labels[best[1]] = (bid, round(best[0], 2))
        if "haste" in self.enabled and "haste" in self.lib.white:
            self._resolve_runners(labels, found, cells, now)
        self.last_debug = sorted((i, b, round(s, 2)) for i, (b, s) in labels.items())

        for bid, idx in found.items():
            cell = cells[idx]
            dur = self.dur_for(bid)
            is_morph = bid in MORPH_IDS
            tr = self.tracks.get(bid)
            if tr is None:
                g = self.ghosts.pop(bid, None)
                if g is not None and now - g.last_seen < self.RESUME_WITHIN and \
                        (not g.dur or g.remaining(now) > 0):
                    tr = g
                    tr.resumed_at = now
                    self.log.append((now, 'resume', bid))
                else:
                    if is_morph and not looks_like_bear_face(cell):
                        continue
                    t0 = now
                    if bid == "haste":
                        t0 = min(now, getattr(self, "runner_first", now))
                    tr = Track(bid, t0, dur)
                    self.log.append((now, 'new', bid))
                self.tracks[bid] = tr
            else:
                tr.hits += 1
            tr.last_seen = now
            tr.slot = idx
            tr.cell = cell
            tr.dur = dur

            if dur and not tr.checked_start and now >= tr.ref_due:
                tr.checked_start = True
                f0 = 0.0 if (is_morph or bid in ("inspire", "baby_love")) else self._frac(tr, cell)
                if f0 >= 0.2:
                    tr.start = now - f0 * dur
                    tr.estimated = True
                    self.log.append((now, 'estimate %.2f' % f0, bid))
                else:
                    tr.ref = cell.copy()
            elif dur and tr.ref is None and not tr.estimated and now >= tr.ref_due:
                tr.ref = cell.copy()

            if bid in STACKED:
                tkey = hash((cell[18:].min(axis=2) > 200).tobytes())
                sc = getattr(tr, "stack_cache", None)
                if sc is not None and sc[0] == tkey:
                    v = sc[1]
                elif bid == "field_corruption":
                    v = read_pct(cell, self.lib.glyphs)
                    tr.stack_cache = (tkey, v)
                else:
                    v = read_stack(cell, self.lib.glyphs)
                    if bid in WHITE_IDS:
                        enc = enclosed_components(cell)
                        if v is None and enc:
                            v = read_stack(cell, self.lib.glyphs, comps=enc)
                        if v is None and not text_components(cell) and not enc:
                            v = 1
                    elif v is None and bid != "field_corruption" and not text_components(cell):
                        v = 1
                    tr.stack_cache = (tkey, v)
                if v is not None and tr.stack is not None and len(str(v)) < len(str(tr.stack)) and \
                        (bid in WHITE_IDS or bid == "field_corruption"):
                    if getattr(tr, "short_since", None) is None:
                        tr.short_since = now
                    if now - tr.short_since < 2.0:
                        v = None
                elif v is not None:
                    tr.short_since = None
                if v is not None and 0 < v <= (100 if bid == "field_corruption" else 999):
                    tr.stack_hist = (tr.stack_hist + [v])[-5:]
                    vals, counts = np.unique(tr.stack_hist, return_counts=True)
                    cand = int(vals[np.argmax(counts)])
                    if (tr.stack is None and bid != "field_corruption") or counts.max() >= 3:
                        peak = getattr(tr, "stack_peak", None)
                        again = bid in WHITE_IDS and peak is not None and cand <= peak[0] and now - peak[1] <= (dur or 0)
                        fp = getattr(tr, "fill_prev", None)
                        live_fill = tr.fill_ok and fp is not None and now - fp[0] <= 1.0
                        if tr.stack is not None and cand > tr.stack and dur and not again and \
                                (not live_fill if bid in WHITE_IDS else not tr.fill_ok):
                            began = now - 0.2 if bid in WHITE_IDS else now
                            self._restart(tr, now, cell, 'stack')
                            tr.start = began
                        tr.stack = cand
                        if peak is None or cand >= peak[0] or now - peak[1] > (dur or 0):
                            tr.stack_peak = (cand, now)

            fill = bid in FILL_IDS and dur and idx < len(raw_cells) and \
                self._fill_timer(tr, raw_cells[idx], now, dur, FILL_IDS[bid])
            if dur and not is_morph and not fill and bid not in WHITE_IDS and tr.checked_start and \
                    (tr.ref is not None or tr.estimated):
                f = self._frac(tr, cell)
                tr.frac_hist = (tr.frac_hist + [f])[-5:]
                fs = float(np.median(tr.frac_hist))
                expected = (now - tr.start) / dur
                tr.full_frames = tr.full_frames + 1 if fs <= 0.04 else 0
                if f <= 0.04:
                    if getattr(tr, "fresh_since", None) is None:
                        tr.fresh_since = now
                else:
                    tr.fresh_since = None
                if tr.full_frames >= 3 and expected >= 0.17:
                    began = getattr(tr, "fresh_since", None)
                    self._restart(tr, now, cell, 'refresh')
                    if began is not None and 0 <= now - began <= 1.5:
                        tr.start = began
                elif tr.resume_check:
                    tr.sync_hist = [(t, v) for t, v in tr.sync_hist if now - t <= 2.5] + [(now, f)]
                    vals = np.array([v for _, v in tr.sync_hist])
                    need = 6 if tr.resume_check else 15
                    span = now - tr.sync_hist[0][0]
                    if len(vals) >= need and span >= (0.5 if tr.resume_check else 2.0):
                        med = float(np.median(vals))
                        q1, q3 = np.percentile(vals, [25, 75])
                        diff = vals - expected
                        lim = 0.08 if tr.resume_check else 0.2
                        steady = (q3 - q1) <= 0.15
                        same_side = max((diff > lim * 0.6).mean(), (diff < -lim * 0.6).mean()) >= 0.85
                        readable = med >= 0.15 or expected >= 0.3
                        if abs(med - expected) > lim and steady and same_side and readable:
                            tr.start = now - med * dur
                            self.log.append((now, 'resync %.2f->%.2f' % (expected, med), bid))
                            tr.sync_hist = []
                            tr.resume_check = False
                        elif tr.resume_check:
                            tr.resume_check = False
            if not tr.confirmed and tr.hits >= (3 if is_morph else self.APPEAR_HITS):
                tr.confirmed = True
                if bid == "field_corruption" and now - self.appear_last.get(bid, -1e9) > self.RESUME_WITHIN:
                    events.append(("appear", bid))
                if bid == "pink_petal":
                    events.append(("got", bid))
                if is_morph and now - self.morph_last.get(bid, -1e9) > self.RESUME_WITHIN:
                    events.append(("morph", bid))

        if self.rec is not None:
            self._record(now, found, raw_cells)
        self._housekeep(now, events)
        self._update_morph_slots()
        return self.state(now), events

    def start_rec(self, folder):
        os.makedirs(folder, exist_ok=True)
        self.rec = {"dir": folder, "t0": None, "log": open(os.path.join(folder, "log.csv"), "w"), "dirs": set()}
        self.rec["log"].write("t,what,file,slot,stack,remaining,cooldown,x,y,grid_top,grid_h,grid_pitch,grid_phase\n")

    def stop_rec(self):
        if self.rec is not None:
            self.rec["log"].close()
            self.rec = None

    def _rec_t(self, now):
        R = self.rec
        if R["t0"] is None:
            R["t0"] = now
        return now - R["t0"]

    def _rec_save(self, sub, t, img):
        R = self.rec
        d = os.path.join(R["dir"], sub)
        if sub not in R["dirs"]:
            os.makedirs(d, exist_ok=True)
            R["dirs"].add(sub)
        name = "%s/%07d.png" % (sub, int(t * 1000))
        cv2.imwrite(os.path.join(R["dir"], name), img)
        return name

    def _record(self, now, found, raw_cells):
        R = self.rec
        t = self._rec_t(now)
        g = self.grid or (0, 0, 0, 0)
        for bid, idx in found.items():
            tr = self.tracks.get(bid)
            if tr is None or idx >= len(raw_cells):
                continue
            name = self._rec_save(bid, t, raw_cells[idx])
            rem = tr.remaining(now) if tr.dur else None
            R["log"].write("%.3f,%s,%s,%d,%s,%s,,,,%d,%d,%.3f,%.3f\n" % (
                t, bid, name, idx, tr.stack, "" if rem is None else "%.2f" % rem, g[0], g[1], g[2], g[3] or 0))
        R["log"].write("%.3f,frame,,,,,,,,,,,\n" % t)
        R["log"].flush()

    def _record_bottom(self, now, band):
        R = self.rec
        t = self._rec_t(now)
        A = self.abilities
        st = A.state(now)
        for aid in ABILITY_IDS:
            p = A.pos.get(aid)
            a = st.get(aid) or {}
            name = ""
            if p is not None:
                x0, y0 = max(0, p[0] - 12), max(0, p[1] - 12)
                name = self._rec_save(aid, t, band[y0:p[1] + 50, x0:p[0] + 50])
            R["log"].write("%.3f,%s,%s,,%s,,%s,%s,%s,,,,\n" % (
                t, aid, name, a.get("stack"), "" if a.get("cooldown") is None else "%.2f" % a["cooldown"],
                "" if p is None else p[0], "" if p is None else p[1]))
        R["log"].flush()

    def feed_bottom(self, band, now):
        self.last_bottom = band
        self.abilities.feed(band, now, self.lib.glyphs)
        if self.rec is not None:
            self._record_bottom(now, band)

    def hold(self, now):
        events = []
        for bid, tr in list(self.tracks.items()):
            rem = tr.remaining(now)
            if tr.dur and rem is not None and rem <= 0:
                del self.tracks[bid]
                continue
            tr.last_seen = now
            if bid in RESYNC_IDS:
                tr.resume_check = True
                tr.frac_hist = []
                tr.full_frames = 0
        self.paused_since = now
        self.abilities.hold(now)
        self._housekeep(now, events)
        self._update_morph_slots()
        return self.state(now), events

    def _housekeep(self, now, events):
        if len(self.log) > 600:
            del self.log[:-300]
        for bid, tr in list(self.tracks.items()):
            gone = now - tr.last_seen > self.LOST_AFTER
            rem = tr.remaining(now)
            if gone and bid in WHITE_IDS and tr.confirmed and rem is not None and 0 < rem <= 4.0 \
                    and now - tr.last_seen < 5.0:
                gone = False
            if bid == "precise_marks":
                cur = None if (gone or not tr.confirmed) else tr.stack
                n = max(1, min(3, int(self.warn_at.get("precise_marks", 3) or 3)))
                if self.precise_prev is not None and self.precise_prev >= n and (cur is None or cur < n):
                    events.append(("warn", bid))
                if cur is not None or gone:
                    self.precise_prev = cur
            if bid in MORPH_IDS and tr.confirmed:
                self.morph_last[bid] = tr.last_seen
            if bid == "field_corruption" and tr.confirmed:
                self.appear_last[bid] = tr.last_seen
            if gone:
                if tr.confirmed:
                    self.ghosts[bid] = tr
                del self.tracks[bid]
                continue
            if not tr.confirmed:
                continue
            b = BUF_BY_ID.get(bid)
            wa = self.warn_at.get(bid, b["warn"] if b else None)
            if b and wa and rem is not None:
                if bid == "field_boost" and tr.stack not in (None, 4):
                    continue
                if rem <= wa and not tr.warned and rem > 0.3:
                    if tr.low_since is None:
                        tr.low_since = now
                    again = now - self.last_warn.get(bid, -1e9) > min(8.0, (tr.dur or 16) * 0.5)
                    if now - tr.low_since >= self.WARN_HOLD and now - tr.resumed_at > 0.8 and again \
                            and self._looks_low(tr):
                        tr.warned = True
                        self.last_warn[bid] = now
                        events.append(("warn", bid))
                elif rem > wa:
                    tr.low_since = None
                    if rem > wa + 1.5:
                        tr.warned = False

    @staticmethod
    def _looks_low(tr):
        if tr.id in FILL_IDS or tr.id in WHITE_IDS or not tr.frac_hist:
            return True
        return float(np.median(tr.frac_hist)) >= 0.5

    def _update_morph_slots(self):
        active = [b for b, t in self.tracks.items() if b in MORPH_IDS and t.confirmed]
        self.morph_slots = [s if s in active else None for s in self.morph_slots]
        for b in active:
            if b not in self.morph_slots and None in self.morph_slots:
                self.morph_slots[self.morph_slots.index(None)] = b

    def state(self, now):
        st = {}
        for bid, tr in self.tracks.items():
            if not tr.confirmed:
                continue
            if bid == "field_boost" and tr.stack not in (None, 4):
                continue
            st[bid] = dict(remaining=tr.remaining(now), stack=tr.stack, estimated=tr.estimated)
        st["_morph_slots"] = list(self.morph_slots)
        st.update(self.abilities.state(now))
        p = self.abilities.pop_at.get("scorching_star")
        st["_scorch"] = max(0.0, p + SCORCH_DUR - now) if p is not None and now - p < SCORCH_DUR else 0.0
        return st

    def report(self):
        return dict(
            grid=None if self.grid is None else [float(x) for x in self.grid],
            seen=[dict(slot=i, buff=b, score=s) for i, b, s in self.last_debug],
            tracks={b: dict(remaining=None if t.remaining(time.monotonic()) is None else round(t.remaining(time.monotonic()), 1),
                            stack=t.stack, estimated=t.estimated, slot=t.slot,
                            frac=None if not t.frac_hist else round(t.frac_hist[-1], 2))
                    for b, t in self.tracks.items()},
            log=[list(map(str, x)) for x in self.log[-40:]],
        )


BUF_BY_ID = {b["id"]: b for b in BUFFS}


def evaluate_lineup(st, cfg):
    parts = []
    limits = []

    def timer_ok(bid):
        d = st.get(bid)
        if d and d.get("remaining") is not None:
            limits.append(d["remaining"])
        return d is not None

    if cfg.get("precise_marks", True):
        pm = st.get("precise_marks")
        pm_n = (pm or {}).get("stack") or 0
        need = int(cfg.get("precise_marks_min", 2))
        parts.append(("Precise Marks", pm is not None and pm_n >= need, "x%d" % pm_n if pm else "--"))
    if cfg.get("red_petal", True):
        parts.append(("Red Petal", timer_ok("red_petal"), ""))
    if cfg.get("pink_petal", True):
        parts.append(("Pink Petal", timer_ok("pink_petal"), ""))
    if cfg.get("baby_love", True):
        parts.append(("Baby Love", timer_ok("baby_love"), ""))
    if cfg.get("morphs", True):
        active = [m for m in st.get("_morph_slots", []) if m and m in st]
        need = int(cfg.get("morph_min", 1))
        ok = len(active) >= need
        if cfg.get("need_mother", False):
            ok = ok and "mother_bear" in active
        if ok:
            rem = sorted(st[m]["remaining"] for m in active if st[m].get("remaining") is not None)
            if rem:
                limits.append(rem[-need] if len(rem) >= need else rem[0])
        parts.append(("Bear morphs", ok, "%d" % len(active)))
    if cfg.get("inspire", True):
        d = st.get("inspire")
        n = (d or {}).get("stack") or 0
        ok = d is not None and n >= int(cfg.get("inspire_min", 1))
        if ok and d.get("remaining") is not None:
            limits.append(d["remaining"])
        parts.append(("Inspire", ok, "x%d" % n if d else "--"))
    if cfg.get("haste", False):
        d = st.get("haste")
        n = (d or {}).get("stack") or 0
        ok = d is not None and n >= int(cfg.get("haste_min", 1))
        if ok and d.get("remaining") is not None:
            limits.append(d["remaining"])
        parts.append(("Haste", ok, "x%d" % n if d else "--"))
    if cfg.get("melody", False):
        parts.append(("Melody", timer_ok("melody"), ""))
    if cfg.get("dark_heat", False):
        d = st.get("dark_heat")
        n = (d or {}).get("stack") or 0
        parts.append(("Dark Heat", d is not None and n >= int(cfg.get("dark_heat_min", 10)), "x%d" % n if d else "--"))
    met = sum(1 for p in parts if p[1])
    ready = met == len(parts)
    return dict(ready=ready, met=met, total=len(parts), parts=parts,
                valid_for=(min(limits) if (ready and limits) else None))
ALL_SET = set(ALL_IDS)
STACKED = {b["id"] for b in BUFFS if b["stack"]}
