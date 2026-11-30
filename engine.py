"""
Buff detection + tracking engine for the BSS Buff Monitor.
Made by: YerpandDerp and Wynox
Pure numpy/OpenCV so it can be tested without Windows.

How it works
------------
1. Find the buff bar row and the icon grid (icons are 38px at 1920x1080).
2. Recognise each icon against saved pictures of every tracked buff, taken
   from real boost footage at every stage of its timer.
3. Follow each buff from frame to frame (icons slide left as others expire).
4. Timers are steady countdowns from the buff's duration. A timer restarts
   when the icon is back to 100% colour, or when a new stack is picked up.
   The coloured part of an icon drains from the top down; we measure how
   many rows no longer look like the icon did when it was fresh.
5. If the app starts while a buff is already part-way, we estimate the time
   left once from how drained it looks, then go exact at the next refresh.
"""
import os, time
import numpy as np
import cv2

BASE = 38  # icon size in pixels at the reference (1920x1080) setup

# ----------------------------------------------------------------- buff table
# kind: timer | morph | marks
BUFFS = [
    # id               name                 dur    kind     stack  voice_text            warn_at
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
    # counters (no timer). X-Flame / Scorching Star live in the ability-token row at the bottom
    dict(id="x_flame",        name="X-Flame",            dur=None, kind="ability", stack=False, voice=None, warn=None, cap=25, cd=20),
    dict(id="scorching_star", name="Scorching Star",     dur=None, kind="ability", stack=False, voice=None, warn=None, cap=30, cd=60),
    dict(id="dark_heat",      name="Dark Heat",          dur=None, kind="count",   stack=True,  voice=None, warn=None),
]
ABILITY_IDS = ("x_flame", "scorching_star")
MORPHS = [
    dict(id="mother_bear",  name="Mother Bear",  voice="mother bear morph"),
    dict(id="science_bear", name="Science Bear", voice="science bear morph"),
    dict(id="panda_bear",   name="Panda Bear",   voice="panda bear morph"),
    dict(id="polar_bear",   name="Polar Bear",   voice="polar bear morph"),
    dict(id="brown_bear",   name="Brown Bear",   voice="brown bear morph"),
    dict(id="black_bear",   name="Black Bear",   voice="black bear morph"),
]
MORPH_DUR = 30
MAX_MORPH_TILES = 3        # bear morph indicators that can show at once
IGNORE_IDS = {"scarlet_petal", "puffshroom", "white_petal", "coconut_haste", "blue_boost"}   # recognised only so they are never mistaken for tracked buffs
MORPH_IDS = {m["id"] for m in MORPHS}
RESYNC_IDS = {"precision"}
# icons whose colour fill drains one pixel row at a time: timed from the fill line (measured on real captures)
#   strict: thin bright fill seen across most of the icon (Precision)
#   soft:   fill mostly hidden behind the picture, only a few pixels per row show (Super Smoothie, Field Boost)
FILL_IDS = {"precision": "strict", "super_smoothie": "soft", "field_boost": "soft", "haste": "white", "melody": "white",
            "focus": "bg", "red_boost": "bg"}
WHITE_IDS = ("haste", "melody")    # white icons whose background drains (goes see-through) from the top
FILL_COLOR = {"super_smoothie": (80, 196, 249), "field_boost": (82, 184, 195)}   # BGR of the fill, live captures
ALL_IDS = [b["id"] for b in BUFFS] + [m["id"] for m in MORPHS]

# per-buff recognition thresholds (structure score, max colour distance)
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
    THRESH[_m] = (0.50, 0.05)      # plain bear faces have little texture; colour must match closely


# ======================================================================= grid
def row_candidates(band, lo, hi, k=4):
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
    for sc, y, c in cands:
        if all(abs(y - y2) > 6 or abs(c - c2) > 3 for _, y2, c2 in out):
            out.append((sc, y, c))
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
    """Find icon pitch + offset. around=(P, ph) limits the search near a previous answer."""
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


# =============================================================== recognition
BANDS = [(2, 8), (8, 14), (14, 20), (20, 26), (26, 32), (32, 37)]


def _prep(cell):
    if cell.shape[:2] != (BASE, BASE):
        cell = cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(cell, (0, 0), 0.9).astype(np.float32)


def _cols(b0):
    # skip the stack number in the bottom-right (2-3 digit numbers reach far left)
    if b0 < 20:
        return (2, 36)
    return (2, 12) if b0 < 26 else (2, 10)


def feats(cell):
    # same features as before, computed for all three colour channels at once (much less CPU)
    c = _prep(cell)
    st, ch, flat = [], [], []
    for b0, b1 in BANDS:
        x0, x1 = _cols(b0)
        p = c[b0:b1, x0:x1]
        v = p.reshape(-1, 3)
        v = v - v.mean(axis=0)
        n = np.sqrt((v * v).sum(axis=0))
        sd = np.sqrt((v * v).mean(axis=0))          # std of a zero-mean column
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
    """feats() for many icons at once: one stack of numpy work instead of one per icon."""
    C = np.stack([_prep(c) for c in cells])                    # (N, 38, 38, 3)
    N = len(C)
    st, ch, flat = [], [], []
    for b0, b1 in BANDS:
        x0, x1 = _cols(b0)
        p = C[:, b0:b1, x0:x1]
        v = p.reshape(N, -1, 3)
        v = v - v.mean(axis=1, keepdims=True)
        n = np.sqrt((v * v).sum(axis=1))                       # (N, 3)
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
    # plain patches carry no shape: two plain patches count as a match
    both = float((fa[2] & fb[2]).sum())
    s = (float(fa[0] @ fb[0]) + both) / (len(BANDS) * 3)
    cd = float(np.abs(fa[1] - fb[1]).sum(axis=1).mean())
    return s, cd


# ===================================================================== OCR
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
    """Stack numbers on a white icon (Haste): the white digits touch the white background, so
    find them as white areas fully enclosed by their dark outline instead."""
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
            continue                                   # touches the edge: background, not a digit
        if ch < int(h * 0.15) or area < 5 or cw > w * 0.30 or ch > h * 0.40:
            continue
        if y0 + y + ch < h * 0.75:
            continue
        m = (lab == i).astype(np.uint8)
        ring = cv2.dilate(m, np.ones((3, 3), np.uint8)) - m
        if ring.sum() == 0 or (mn[ring > 0] < 120).mean() < 0.5:
            continue                                   # not outlined in black (e.g. white between the runner's legs)
        g = r[y:y + ch, x:x + cw].min(axis=2).astype(np.float32)
        g = np.clip((g - 60) / (243 - 60), 0, 1) * (lab[y:y + ch, x:x + cw] == i)
        comps.append((int(x0 + x), int(y0 + y), int(cw), int(ch), g))
    if comps:
        top = min(cc[1] for cc in comps)
        comps = [cc for cc in comps if cc[1] <= top + 1]   # the 'x' starts lower than the digits
    comps.sort(key=lambda t: t[0])
    return comps


def glyph_vec(g):
    v = cv2.resize(g, (GW, GH), interpolation=cv2.INTER_AREA).reshape(-1)
    v = v - v.mean()
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else v


def read_stack(cell, glyphs, min_conf=0.55, comps=None):
    """Returns int stack count, or None if no number could be read."""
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


# =================================================================== veil
def _blur(c):
    if c.shape[:2] != (BASE, BASE):
        c = cv2.resize(c, (BASE, BASE), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(c, (0, 0), 1.0).astype(np.int16)


def row_changed(cur, ref, T=60, mask=None):
    """Per row: fraction of pixels that no longer match the fresh icon.
    Works whether the drained part looks lighter or darker. `mask` marks the
    pixels that actually drain (the icon's background, not its symbol)."""
    d = np.abs(_blur(cur) - _blur(ref)).sum(axis=2) > T
    out = np.empty(BASE)
    for y in range(BASE):
        cols = slice(1, 37) if y < 20 else slice(1, 11)                 # skip the stack number
        if mask is not None and mask[y, cols].sum() >= 4:
            m = mask[y, cols]
            out[y] = d[y, cols][m].mean()
        else:
            out[y] = d[y, cols].mean()
    return out


def drained(rows, thr=0.15):
    """Fraction (0..1) of the icon drained from the top down."""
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
    """Precision-style icons: the coloured fill drains from the top, leaving the game showing through.
    Returns (rows drained from the top, fill colour) on the icon's own pixel grid, or (None, color)."""
    c = cell.astype(np.float32)
    H, W = c.shape[:2]
    if color is None:                                   # fill colour: bottom-left corner (drains last)
        patch = c[H - 4:H - 1, 1:max(3, W // 4)].reshape(-1, 3)
        color = np.median(patch, axis=0)
    d = np.sqrt(((c - color) ** 2).sum(axis=2))
    filled = (d < 28).sum(axis=1) >= max(2, int(W * 0.12))
    if filled[-6:].sum() < 3:                          # no fill at the bottom: not readable
        return None, color
    k = 0
    while k < H and not filled[k]:
        k += 1
    # ignore stray matches above the real line: rows below k must be (almost) all filled
    while k < H - 3 and filled[k:].mean() < 0.85:
        k += 1
        while k < H and not filled[k]:
            k += 1
    return k, color


def _tight_fill(cell, color, k):
    """The rows below the line really are the icon's own fill (not something purple behind a
    see-through icon): those pixels sit very close to the learned colour."""
    if color is None:
        return True
    c = cell[k:].astype(np.float32).reshape(-1, 3)
    d = np.sqrt(((c - color) ** 2).sum(axis=1))
    near = d[d < 28]
    return len(near) >= 0.3 * len(d) and float(np.median(near)) < 12


def fill_line_soft(cell, color):
    """Like fill_line, for icons whose picture covers most of the fill (only a few pixels per row show).
    Walks up from the bottom through rows with at least 2 fill-coloured pixels, stepping over short
    gaps (outlines in the picture). Returns (rows drained from the top, color) or (None, color)."""
    c = cell.astype(np.float32)
    H = c.shape[0]
    d = np.sqrt(((c - np.asarray(color, np.float32)) ** 2).sum(axis=2))
    filled = (d < 45).sum(axis=1) >= 2
    if filled[-3:].sum() < 2:
        return None, color                              # nothing at the bottom: empty or not readable
    k = H
    while k > 0:
        if filled[k - 1]:
            k -= 1
            continue
        # a gap: step over it (up to 3 rows) only if at least 2 filled rows sit right above it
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
    return (G > 190) & (G - R > 90) & (G - B > 90)          # vivid green behind the eye


def _bg_red_boost(c):
    B, G, R = c[..., 0], c[..., 1], c[..., 2]
    return (G > 215) & (G - R > 45) & (G - B > 30)          # light green behind the red flower


# icons whose coloured background drains (goes see-through) from the top: which pixels are still "fresh"
BG_PRED = {"focus": _bg_focus, "red_boost": _bg_red_boost}


def _sym_focus(c):
    return c.astype(np.int16).sum(axis=2) < 200              # the dark eye


def _sym_red_boost(c):
    c = c.astype(np.int16)
    B, G, R = c[..., 0], c[..., 1], c[..., 2]
    return (R > 150) & (R - G > 60) & (R - B > 50)           # the red flower


# these icons' picture stays solid while the background drains, so the picture's outline recognises
# them at any drain level (the normal matcher only knows them fresh). (mask, min overlap, rows used)
SYMBOLS = {"focus": (_sym_focus, 0.50, 18), "red_boost": (_sym_red_boost, 0.60, 0)}


def fill_line_bg(cell, bid, ref):
    """Row (0-37) where the fresh background starts, read on a 38px icon. Rows that are all picture
    (no background when fresh, from ref) can't tell, so the line jumps over them. None = can't read."""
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


def looks_like_bear_face(cell):
    """A morph icon that has just popped is a bear face seen from the front: left/right symmetric
    with dark eyes and nose. Plain game scenery that happens to be bear-coloured is neither."""
    c = cell if cell.shape[:2] == (BASE, BASE) else cv2.resize(cell, (BASE, BASE), interpolation=cv2.INTER_AREA)
    face = c[8:36, 3:35].astype(np.int16)
    if float(np.abs(face - face[:, ::-1]).mean()) > 4.5:
        return False
    g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.int16)[10:36, 6:32]
    return int((g < np.median(g) - 35).sum()) >= 20


def is_white_petal(cell):
    """White petals have the same shape as pink ones but almost no colour.
    Pink petal pixels are clearly redder than green (R-G about +40..+65); white ones are about 0."""
    hsv = cv2.cvtColor(cell, cv2.COLOR_BGR2HSV)
    m = hsv[..., 2] > 150
    if m.sum() < 80:
        return False
    rg = (cell[..., 2].astype(np.int16) - cell[..., 1])[m].mean()
    return rg < 20 and hsv[..., 1][m].mean() < 35


def red_vs_scarlet(cell):
    """Red Bloom petal is a brighter red than Scarlet Bloom. The dark drain shade grows
    from the top, so judge by the brightest leaf row (the unshaded part)."""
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



# ============================================================ white icons
def _white_mask(c):
    mn = c.min(axis=2)
    mx = c.max(axis=2)
    return (mn >= 200) & (mx - mn < 35)


class WhiteIcon:
    """Haste / Melody: a grey or black symbol on a white background. As the buff runs out the
    background drains from the top down (the game shows through, darker), the symbol stays.
    They're recognised by the symbol (colour + shape) in the rows that are still white, and timed
    from how many rows are still white (one row every dur/38 seconds)."""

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
            num[19:, 14:] = True                     # stack number (bottom right)
        S &= ~num
        S = cv2.morphologyEx(S.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
        B = ~cv2.dilate(S.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)   # background away from the symbol
        B[:2] = False
        B[:, :2] = False
        B[:, 36:] = False
        B[36:] = False
        B &= ~num
        self.S, self.B, self.t = S, B, t
        self.tg = t.mean(axis=2).astype(np.float32)
        self.shape_mask = np.zeros((BASE, BASE), bool)
        self.shape_mask[2:36, 2:36] = True
        self.shape_mask &= ~num                        # the stack number isn't part of the shape
        self.nS = max(1, int(S.sum()))
        self.rowsB = B.sum(axis=1)

    def _live_from_mask(self, W):
        """First row (0..38) from which the background is still white all the way down; None if not white at all."""
        ok = self.rowsB >= 4
        fr = (W & self.B).sum(axis=1) / np.maximum(self.rowsB, 1)
        ys = np.where(ok)[0]
        lv = (fr[ys] >= 0.6).astype(np.float32)
        suff = np.cumsum(lv[::-1])[::-1] / np.arange(len(lv), 0, -1)        # share of live rows from here down
        hit = np.where((lv > 0) & (suff >= 0.8))[0]
        return int(ys[hit[0]]) if len(hit) else None

    def _live(self, cc):
        return self._live_from_mask(_white_mask(cc))

    def analyse(self, cell, min_n=25):
        """-> (match 0..1, first white row or None). match is how well the symbol fits in the white rows."""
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
            # shape: correlation of the still-white rows with the fresh icon (brightness-proof),
            # colour: the symbol pixels themselves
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
                break                                   # lined up already: no need to look around
        return best


# ================================================================= library
class Library:
    def __init__(self, asset_dir):
        self._cache = {}
        self.templates = {}   # id -> list of (feats, image)
        self.fresh = {}       # id -> pictures of the icon at 100% (for start-up estimates)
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
        # bear faces have little texture, so morphs are matched on colour/shape of the
        # lower face (the part that drains last) by plain pixel distance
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
        self.sym = {}         # outline masks for SYMBOLS
        sdir = os.path.join(asset_dir, "symbols")
        for bid, (fn, _, _) in SYMBOLS.items():
            im = cv2.imread(os.path.join(sdir, bid + ".png"))
            if im is not None:
                self.sym[bid] = fn(cv2.resize(im, (BASE, BASE), interpolation=cv2.INTER_AREA))
        self.bg_ref = {}      # per-row count of fresh background pixels for BG_PRED icons
        for bid, pred in BG_PRED.items():
            fr = self.fresh.get(bid)
            if fr:
                self.bg_ref[bid] = np.median(np.stack([pred(f.astype(np.int16)).sum(axis=1) for f in fr]), axis=0)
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
        """returns (id, score, template image) or None. sens shifts thresholds (+ = stricter)."""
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
        """classify() for a list of icons in one go. Same answers, far less CPU."""
        if not cells:
            return []
        if not hasattr(self, "m_ids"):
            self._build_matrix()
        N = len(cells)
        F0, F1, F2 = feats_batch(cells)
        # shape score: both parts as one matrix product (was an (N, M, K) boolean array per frame)
        S = (F0.astype(np.float32) @ self.m_st.T + F2.astype(np.float32) @ self.m_flat_f.T) / (len(BANDS) * 3)
        en = self._enabled_mask(enabled)
        cand = (S >= self.m_ths + sens) & en[None]
        # colour distance only for the pairs whose shape already fits (a handful instead of N x M)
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
            # coarse pass on every 2nd pixel, then the exact distance for the 3 closest templates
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
            return "puffshroom", round(1.0 - md / 50.0, 2), None   # ignored: never a bear
        if md <= lim and mid in enabled:
            return mid, round(1.0 - md / 50.0, 2), None
        if res is not None and res[0] in MORPH_IDS:     # bears only count by the colour/face match
            return None                       # looked bear-ish but the colours are wrong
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



# ================================================================ abilities
class Abilities:
    """X-Flame and Scorching Star tokens in the bottom ability row.
    Shows their count (e.g. 20/25). When a token pops it disappears for its
    cooldown (20s / 60s); the tile counts that down instead."""
    SIZE = 38
    PRESENT = 0.80

    def __init__(self, asset_dir):
        adir = os.path.join(asset_dir, "abilities")
        m = np.ones((38, 38), bool)
        m[19:, 17:] = False                                    # ignore the count digits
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
        self.want = set(ABILITY_IDS)      # abilities ticked in the menu (others aren't searched for)
        self.search_gap = 1.0
        self.glyphs = None
        self.pos = {a: None for a in ABILITY_IDS}           # top-left of the token in the band
        self.last_seen = {a: None for a in ABILITY_IDS}
        self.missing_since = {a: None for a in ABILITY_IDS}
        self.cd_start = {a: None for a in ABILITY_IDS}
        self.count = {a: None for a in ABILITY_IDS}
        self.hist = {a: [] for a in ABILITY_IDS}
        self.cd_hist = {a: [] for a in ABILITY_IDS}
        self.seen_cd = {a: False for a in ABILITY_IDS}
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
        # rough search at half size (about 8x less work), then a fine check at full size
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
        """Read the red 'NNs' cooldown text shown where a popped token was."""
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
        ds = sorted(c for c in comps if c[3] >= 0.9 * H and c[1] <= top + 1)   # the 's' is shorter
        s = ""
        for cx, cy, w, h in ds:
            if w <= 3:
                s += "1"
                continue
            v = glyph_vec((lab[cy:cy + h, cx:cx + w] > 0).astype(np.float32))
            best = max((float((M @ v).max()), d) for d, M in self.glyphs.items())
            if best[0] < 0.45:
                return None
            s += best[1]
        try:
            return int(s) if 0 < len(s) <= 2 else None
        except ValueError:
            return None

    def feed(self, band, now, glyphs):
        self.glyphs = glyphs
        self.paused = False
        if band is None:
            return
        want = [a for a in ABILITY_IDS if a in self.want and self.pos[a] is None]
        if want and now - self.search_t > self.search_gap:
            self.search_t = now
            self._search(band, want)
            # not on screen (not equipped?): look less and less often, up to every 5s
            self.search_gap = 1.0 if all(self.pos[a] is not None for a in want) else min(5.0, self.search_gap * 1.6)
        for aid in ABILITY_IDS:
            p = self.pos[aid]
            if p is None:
                continue
            best = None
            sc0 = self._score(band[p[1]:p[1] + 38, p[0]:p[0] + 38], aid)
            if sc0 >= self.PRESENT + 0.06:          # still right where it was: no need to look around
                best = (sc0, p[0], p[1])
            else:
                for dx in (-2, -1, 0, 1, 2):
                    for dy in (-2, -1, 0, 1, 2):
                        x, y = p[0] + dx, p[1] + dy
                        if x < 0 or y < 0:
                            continue
                        sc = sc0 if (dx, dy) == (0, 0) else self._score(band[y:y + 38, x:x + 38], aid)
                        if best is None or sc > best[0]:
                            best = (sc, x, y)
            self.debug[aid] = round(best[0], 2) if best else None
            present = bool(best and best[0] >= self.PRESENT)
            if present and self.cd_start[aid] is not None:
                # while cooling down the token stays on screen, faded, with a red 'NNs' on it -
                # it can still match the picture, so the countdown text decides; and with seconds
                # still to go it has to look normal for ~1s in a row before the cooldown is over
                cdv = self._read_cd(band, p[0], p[1])
                left = self.cd[aid] - (now - self.cd_start[aid])
                self.back_run = getattr(self, "back_run", {})
                if cdv is not None and 1 <= cdv <= self.cd[aid]:
                    present = False
                    self.back_run[aid] = 0
                elif left > 2.5:
                    self.back_run[aid] = self.back_run.get(aid, 0) + 1
                    if self.back_run[aid] < 8:
                        present = False
            if present:
                getattr(self, "back_run", {}).pop(aid, None)
            if present:
                self.pos[aid] = (best[1], best[2])
                self.last_seen[aid] = now
                self.missing_since[aid] = None
                if self.cd_start[aid] is not None:          # back after a cooldown
                    really = self.seen_cd[aid] or (now - self.cd_start[aid]) >= self.cd[aid] - 2
                    self.cd_start[aid] = None
                    self.seen_cd[aid] = False
                    self.cd_hist[aid] = []
                    if really:                               # a real pop: count starts again at 0
                        self.count[aid] = 0
                        self.hist[aid] = []
                v = self._read(band, best[1], best[2])
                if v is not None and 0 <= v < self.cap[aid]:
                    self.hist[aid] = (self.hist[aid] + [v])[-6:]
                    vals, counts = np.unique(self.hist[aid], return_counts=True)
                    cand, n = int(vals[np.argmax(counts)]), int(counts.max())
                    cur = self.count[aid]
                    last2 = self.hist[aid][-2:]
                    # counts only go up until the token pops, so a lower read is almost
                    # always a dropped digit; only accept one if it's read every time
                    if cur is None:
                        if n >= 2:
                            self.count[aid] = cand
                    elif len(last2) == 2 and last2[0] == last2[1] and last2[1] > cur:
                        self.count[aid] = last2[1]             # two matching reads: go up now
                    elif cand < cur and n >= 6 and len(self.hist[aid]) >= 6 and self.low_ok(aid, cand):
                        self.count[aid] = cand
            else:
                if p is None:
                    continue
                cdv = self._read_cd(band, p[0], p[1])
                accepted = False
                if cdv is not None and 2 <= cdv <= self.cd[aid]:
                    self.cd_hist[aid] = [(t, v) for t, v in self.cd_hist[aid] if now - t <= 3.0] + [(now, cdv)]
                    # three reads in a row that agree with a clock ticking down -> trust the game's number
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
                            accepted = True
                if accepted:
                    continue
                if self.last_seen[aid] is None:
                    continue
                if self.missing_since[aid] is None:
                    self.missing_since[aid] = now
                elif self.cd_start[aid] is None and now - self.missing_since[aid] >= 0.8 and \
                        (self.count[aid] is None or self.count[aid] >= self.cap[aid] - 3):
                    self.cd_start[aid] = self.missing_since[aid]  # gone with no readable text: assume it popped
                    # (only when it was nearly full - a token can't pop at 0 or 5)
                elif self.cd_start[aid] is not None and \
                        now - self.cd_start[aid] > self.cd[aid] + 20:
                    self.pos[aid] = None                          # long gone: look for it again
                    self.cd_start[aid] = None
                    self.count[aid] = None

    def low_ok(self, aid, cand):
        # a lower count is only believed if it's been read the same way for a while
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
                continue                                         # never seen yet
            if self.cd_start[aid] is not None:
                rem = max(0.0, self.cd[aid] - (now - self.cd_start[aid]))
                if rem > 0:
                    st[aid] = dict(remaining=None, cooldown=rem, stack=None, estimated=False)
                    continue
                st[aid] = dict(remaining=None, cooldown=None, stack=0, estimated=False)
                continue
            st[aid] = dict(remaining=None, cooldown=None, stack=self.count[aid], estimated=False)
        return st


# ================================================================= tracker
class Track:
    def __init__(self, bid, now, dur):
        self.id = bid
        self.dur = dur
        self.first_seen = now
        self.last_seen = now
        self.start = now           # when the current countdown began
        self.slot = None           # where the icon sits in the bar
        self.cell = None           # last picture of the icon
        self.ref = None            # picture of the icon at 100% (fresh)
        self.ref_due = now + 0.4   # grab the fresh picture after the pop-in animation
        self.estimated = False     # timer guessed from the drain (app opened mid-buff)
        self.checked_start = False
        self.stack = None
        self.stack_hist = []
        self.frac_hist = []
        self.full_frames = 0
        self.warned = False
        self.hits = 1
        self.confirmed = False
        self.sync_hist = []
        self.resume_check = False
        self.fill_ok = False       # timed from the fill line (FILL_IDS)
        self.fill_prev = None      # (time, rows drained) last frame
        self.fill_pending = None   # a refill seen once, waiting for one more frame to confirm
        self.fill_marks = []       # start-time estimates from each row crossing this cycle
        self.fill_color = None

    def remaining(self, now):
        if not self.dur:
            return None
        return max(0.0, self.dur - (now - self.start))


class Engine:
    """feed(band_bgr, now) -> (state dict, list of voice events)"""
    APPEAR_HITS = 2        # frames a buff must be seen before it counts
    LOST_AFTER = 1.0       # grey the tile after the icon has been gone this long
    RESUME_WITHIN = 6.0    # a buff that comes back this soon keeps its timer (detection blip)
    RECHECK = 1.0          # an unchanged icon is fully re-recognised at least this often

    def __init__(self, asset_dir):
        self.lib = Library(asset_dir)
        self.tracks = {}
        self.ghosts = {}
        self.grid = None
        self.grid_time = -1e9
        self.grid_hits = 0
        self.icon_px = None      # None = auto-detect icon size
        self.sens = 0.0
        self.enabled = set(ALL_IDS)
        self.durations = {}      # user-set durations (seconds) from the menu
        self.morph_slots = [None] * MAX_MORPH_TILES
        self.morph_last = {}
        self.precise_prev = None
        self.last_debug = []
        self.last_band = None
        self.log = []
        self.paused_since = None
        self.last_bottom = None
        self.abilities = Abilities(asset_dir)
        self._slot_cache = {}    # slot -> (thumbnail, label, time, settings) from the last full check
        self.rec = None          # calibration recorder (F6), see start_rec()
        self.runners = []        # Haste-looking icons on the bar: real Haste vs Coconut Haste (see _resolve_runners)
        self.warn_at = {}        # user-set warning times (seconds left) from the menu

    # -------------------------------------------------------------- grid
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
        # a bar we've locked onto doesn't move: re-check it every 2s (it was every 0.5s, a big share of the CPU)
        recheck = 2.0 if self.grid_hits >= 3 else (0.5 if self.grid_hits > 0 else 0.3)
        if self.grid is None or now - self.grid_time > recheck:
            if self.icon_px:
                lo = hi = int(self.icon_px)
            elif self.grid is not None and self.grid_hits > 0:
                lo = hi = self.grid[1]
            else:
                lo, hi = 22, 72
            keep = self.grid is not None and self.grid_hits > 0
            cands = row_candidates(band, max(14, lo - 2), hi + 2)
            if keep:
                near = [c for c in cands if abs(c[1] - self.grid[0]) <= 3 and c[2] == self.grid[1]]
                cands = near[:1] or cands
            best = None
            cur_hits = None
            if keep:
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
            if keep and cur_hits is not None and best[0][0] < cur_hits + 2:
                # the grid we have still works about as well: keep it (one odd frame - an effect,
                # a menu - mustn't move it, that greyed every tile for a second or two)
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

    # -------------------------------------------------------------- helpers
    def dur_for(self, bid):
        nominal = MORPH_DUR if bid in MORPH_IDS else BUF_BY_ID[bid]["dur"]
        if not nominal:
            return nominal
        if bid in MORPH_IDS:
            return float(self.durations.get("bear_morph", nominal))
        return float(self.durations.get(bid, nominal))

    def _frac(self, tr, cell):
        """How drained the icon is (0 = fresh, 1 = about to vanish)."""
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
        tr.ref_due = now + 0.25          # take the new 100% picture a moment later
        tr.frac_hist = []
        tr.full_frames = 0
        tr.sync_hist = []
        tr.warned = False
        tr.fresh_since = None
        tr.fill_marks = []
        self.log.append((now, why, tr.id))

    def _fill_timer(self, tr, raw, now, dur, kind="strict"):
        """Exact timing for icons whose fill drains one pixel row at a time.
        With an icon H pixels tall, row k empties at (k - 0.5) * dur / H seconds after the buff
        (re)started - measured on real captures (Precision to ~0.05s, Super Smoothie and Field Boost
        to within a frame or two). Every row crossing pins the start time, a refill means a refresh
        (even a quick re-proc at max stacks), and after tabbing back in the line puts the timer
        right again within one row."""
        H = BASE if kind in ("white", "bg") else raw.shape[0]
        if H < 12:
            return False
        sp = dur / H
        if kind == "white":
            W = self.lib.white.get(tr.id)
            if W is None:
                return False
            _, k = W.analyse(raw, min_n=8)
            col = None
        elif kind == "bg":
            ref = self.lib.bg_ref.get(tr.id)
            if ref is None:
                return False
            k, col = fill_line_bg(raw, tr.id, ref), None
        elif kind == "strict":
            k, col = fill_line(raw, tr.fill_color)
            if k is not None and k <= H // 2:            # bottom still full: refresh the colour sample
                _, fresh_col = fill_line(raw, None)
                tr.fill_color = fresh_col if tr.fill_color is None else tr.fill_color * 0.8 + fresh_col * 0.2
        else:
            k, col = fill_line_soft(raw, FILL_COLOR[tr.id])
        if k is None:
            return tr.fill_ok
        prev, tr.fill_prev = tr.fill_prev, (now, k)
        if kind == "soft" and prev is not None and now - prev[0] <= 1.0 and tr.fill_ok:
            return self._fill_soft(tr, now, k, prev, sp)
        if prev is None or now - prev[0] > 1.0:           # first look, or back after tabbing out / a gap
            implied = (now - tr.start) / sp               # the row the running timer says we should be on
            if not tr.fill_ok:
                if kind == "white":
                    # the icon pops in with a little zoom, so the first frames can look part-drained:
                    # for the first second treat it as fresh, then decide from the fullest it looked
                    tr.first_ks = getattr(tr, "first_ks", []) + [k]
                    if now - tr.first_seen < 1.0:
                        km = min(tr.first_ks)
                        tr.start = tr.first_seen if km <= 4 else now - (km - 0.5) * sp
                        tr.estimated = km > 4
                        tr.fill_prev = None                   # come back here next frame
                        return True
                    kmin = min(tr.first_ks)
                    # the top 2 rows can't be judged: 2 or less means it's (nearly) full
                    tr.start = tr.first_seen if kmin <= 2 else now - (k - 0.5) * sp
                    tr.estimated = kmin > 2
                else:
                    tr.start = now - max(0.0, k - 0.5) * sp if kind in ("strict", "bg") else now - k * sp
                    tr.estimated = k > 1
                tr.fill_marks = []
            elif abs(implied - k) > 1.5:
                # the timer kept running while we couldn't see; one odd first frame must not move it.
                # Precision: the next frame has to agree. Long buffs: the checks in _fill_soft decide.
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
        # long buffs: a refill must hold for a second; white icons: a quarter second (a white wall
        # behind a see-through icon can look like a refill for a frame)
        confirm = {"strict": 0.0, "white": 0.25, "bg": 0.15}.get(kind, 1.0)
        pend = tr.fill_pending
        if pend is not None:
            p_t, p_tp, p_k = pend
            if k > p_k + (3 if kind == "white" else 1):   # it went away again: not a refill
                tr.fill_pending = None
            elif now - p_t >= confirm:
                tr.fill_pending = None
                if now - tr.start > 1.2:                  # (a refill right after one is the pop animation)
                    self._restart(tr, now, None, 'refresh')
                    tr.ref_due = now                      # (fill timing doesn't need a fresh picture)
                    # the top row of Precision never reads as filled, so 0 and 1 both mean "just refilled"
                    if kind == "white":
                        tr.start = (p_tp + p_t) / 2
                    else:
                        tr.start = (p_tp + p_t) / 2 if p_k <= 1 else p_t - (p_k - 0.5) * sp
                    tr.estimated = False
                return True
            else:
                return True
        if kind in ("strict", "bg") and pend is None:
            # safety net: the icon and the timer disagree for a while (a refill was missed because
            # the see-through part looked filled, or the timer got pushed wrong): trust a steady icon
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
            if k <= 2 and kp >= 4:                        # back to full: a refresh (confirmed shortly)
                tr.fill_pending = (now, tp, k)
                return True
        elif k < kp and (k <= 1 or kp - k >= 2):          # refilled: a refresh (confirmed shortly)
            tr.fill_pending = (now, tp, k)
            return True
        if k == kp + 1 and k >= (4 if kind == "white" else 2) and (kind != "white" or tr.estimated):
            # clean crossing into row k between tp and now (white icons: only to firm up a guess made
            # when the app opened mid-buff - their rows don't drain evenly enough to steer a known timer)
            tr.fill_marks = (tr.fill_marks + [(tp + now) / 2 - (k - 0.5) * sp])[-8:]
            tr.start = float(np.median(tr.fill_marks))
            tr.estimated = False
        return True

    def _fill_soft(self, tr, now, k, prev, sp):
        """Long buffs (one row every ~25-30s): every reading is checked against the running timer,
        so a single odd frame (an overlay, a dimmed icon) can't restart a 20-minute timer."""
        implied = (now - tr.start) / sp                   # rows the running timer says are drained
        tp, kp = prev
        hist = getattr(tr, "fill_odd", [])
        if k <= implied - 2:                              # looks refilled (drank another one?)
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
        if k >= implied + 2:                              # timer is behind the icon (missed something)
            hist = [h for h in hist if h[1] >= h[2] + 2 and now - h[0] <= 6.0] + [(now, k, implied)]
            tr.fill_odd = hist
            if len(hist) >= 10 and now - hist[0][0] >= 3.0 and max(h[1] for h in hist) - min(h[1] for h in hist) <= 1:
                tr.start = now - k * sp
                tr.fill_marks = []
                tr.fill_odd = []
                self.log.append((now, 'fill resync %.1f->%d' % (implied, k), tr.id))
            return True
        tr.fill_odd = []
        if k == kp + 1 and abs(kp - implied) <= 1.5:      # clean crossing into row k between tp and now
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
            # and some of its own background colour still showing (or a very clear outline)
            if sc < thr + 0.15 and BG_PRED[bid](cell.astype(np.int16)).sum() < 15:
                continue
            if best is None or sc > best[1]:
                best = (bid, float(sc), None)
        return best

    # -------------------------------------------------------------- white icons (Haste, Melody)
    def _white_label(self, cell, enabled=None):
        """Haste / Melody recognised by their symbol (they aren't in the template library)."""
        enabled = self.enabled if enabled is None else enabled
        c = cell
        # quick reject: these icons always have white background at the bottom while they're up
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

    COCONUT_RATE = 5.0      # rows/s: Coconut Haste drains its whole icon in ~2s (19 rows/s), Haste in 20s (1.9 rows/s)

    def _resolve_runners(self, labels, found, cells, now):
        """Coconut Haste has the same running-man icon as Haste but only lasts ~2s.
        Every new running-man icon is watched for ~0.6s: if it drains far too fast it's Coconut Haste
        and is ignored from then on. Icons only slide left as others expire, so each one is followed
        by its slot."""
        W = self.lib.white["haste"]
        free = sorted(i for i, (b, _) in labels.items() if b == "haste")
        if "haste" in found and found["haste"] not in free:
            free = sorted(free + [found["haste"]])
        seen = []
        for r in sorted(self.runners, key=lambda r: r["slot"]):
            cand = [i for i in free if r["slot"] - 3 <= i <= r["slot"] + 1]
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
        has_haste = any(r["kind"] == "haste" for r in self.runners)
        for r in sorted(self.runners, key=lambda r: r["first"]):
            if r["kind"] != "probe" or r not in seen:
                continue
            if r["k0"] is not None and r["k"] is not None and now - r["t0"] >= 0.6:
                rate = (r["k"] - r["k0"]) / (now - r["t0"])
                r["kind"] = "coconut" if (rate >= self.COCONUT_RATE or has_haste) else "haste"
            elif now - r["first"] >= 1.2:                    # couldn't measure it: believe it's Haste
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

    # -------------------------------------------------------------- main
    def feed(self, band, now):
        events = []
        self.last_band = band
        raw_cells = self._cells(band, now)
        cells = [c if c.shape[:2] == (BASE, BASE) else cv2.resize(c, (BASE, BASE), interpolation=cv2.INTER_AREA)
                 for c in raw_cells]
        labels = {}          # slot -> (bid, score)
        found = {}           # bid -> slot
        cache = self._slot_cache
        ckey = (self.sens, len(self.enabled))
        results, todo = {}, []
        for idx, cell in enumerate(cells):
            # CPU saver: an icon that looks the same as the last time this slot was
            # recognised keeps its label (re-checked at least every RECHECK seconds)
            thumb = cv2.resize(cell, (10, 10), interpolation=cv2.INTER_AREA).astype(np.int16)
            prev = cache.get(idx)
            # a drained-a-bit icon (or a buff we don't track) changes its thumbnail slowly; a different
            # icon sliding into the slot changes it a lot. Unknown icons get the longest leash: most
            # of a busy bar is buffs Phlox doesn't track, and re-checking them was most of the CPU.
            tol, age = (8.0, 2.0) if (prev is not None and prev[1] is None) else (6.0, self.RECHECK)
            if prev is not None and prev[3] == ckey and now - prev[2] < age and \
                    float(np.abs(thumb - prev[0]).mean()) < tol:
                results[idx] = prev[1]
            elif cell.std() < 6:                  # empty sky / flat area
                results[idx] = None
                cache[idx] = (thumb, None, now, ckey)
            else:
                todo.append((idx, thumb))
        for (idx, thumb), r in zip(todo, self.lib.classify_many([cells[i] for i, _ in todo], self.enabled, self.sens)):
            if r is not None and r[0] in ("red_petal", "scarlet_petal"):
                r = (red_vs_scarlet(cells[idx]) or r[0], r[1], None)   # Scarlet Bloom is a darker red: ignore it
            if r is not None and r[0] == "pink_petal" and is_white_petal(cells[idx]):
                r = ("white_petal", r[1], None)                       # same shape, no colour: not a pink petal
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
        for bid in found:                                   # properly recognised this frame
            tr = self.tracks.get(bid)
            if tr is not None:
                tr.last_cls = now
        # buffs we already follow but weren't recognised this frame: look for
        # the same icon near where it was (icons only slide left)
        for bid, tr in self.tracks.items():
            if bid in found or tr.cell is None or tr.slot is None:
                continue
            # only for a short while after it was last really recognised: chained "looks like last
            # frame" matches can otherwise drift onto the game behind the bar (a Brown Bear tile
            # that lived on a patch of trees). Morph icons barely change, so they get less slack.
            if now - getattr(tr, "last_cls", tr.first_seen) > (2.0 if bid in MORPH_IDS else 20.0):
                continue
            if bid in WHITE_IDS and bid in self.lib.white:
                # the background behind these goes see-through, so the last picture won't match:
                # look for the symbol in the rows that are still white instead
                bestw = None
                for j in range(max(0, tr.slot - 2), min(len(cells), tr.slot + 2)):
                    if j in labels and labels[j][0] != bid:
                        continue
                    m, first = self.lib.white[bid].analyse(cells[j], min_n=8)
                    if m >= 0.65 and first is not None and (bestw is None or m > bestw[0]):
                        bestw = (m, j)
                if bestw is None:
                    # nearly run out: only a thin white strip is left at the bottom of the icon.
                    # While the timer says it's in its last stretch, that strip keeps it alive.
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
                if bid == "pink_petal" and is_white_petal(cells[j]):
                    continue                              # a white petal next door is not our pink one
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
                    tr = g                                # came back after a blip: same timer
                    self.log.append((now, 'resume', bid))
                else:
                    if is_morph and not looks_like_bear_face(cell):
                        continue                          # a flat/lopsided patch of game behind the bar
                    t0 = now
                    if bid == "haste":
                        t0 = min(now, getattr(self, "runner_first", now))   # it was watched for Coconut Haste first
                    tr = Track(bid, t0, dur)
                    self.log.append((now, 'new', bid))
                self.tracks[bid] = tr
            else:
                tr.hits += 1
            tr.last_seen = now
            tr.slot = idx
            tr.cell = cell
            tr.dur = dur

            # ---- first proper look: fresh pop, or already part-way (app opened mid-buff)?
            if dur and not tr.checked_start and now >= tr.ref_due:
                tr.checked_start = True
                # bear morph icons barely change as they drain, so they always count from the pop
                f0 = 0.0 if (is_morph or bid in ("inspire", "baby_love")) else self._frac(tr, cell)
                if f0 >= 0.2:
                    tr.start = now - f0 * dur
                    tr.estimated = True
                    self.log.append((now, 'estimate %.2f' % f0, bid))
                else:
                    tr.ref = cell.copy()
            elif dur and tr.ref is None and not tr.estimated and now >= tr.ref_due:
                tr.ref = cell.copy()                      # 100% picture after a restart

            # ---- stack number (3 of the last 5 reads must agree before it changes)
            if bid in STACKED:
                # the number only needs reading again when the white text pixels change
                tkey = hash((cell[18:].min(axis=2) > 200).tobytes())
                sc = getattr(tr, "stack_cache", None)
                if sc is not None and sc[0] == tkey:
                    v = sc[1]
                else:
                    v = read_stack(cell, self.lib.glyphs)
                    if bid in WHITE_IDS:
                        enc = enclosed_components(cell)
                        if v is None and enc:
                            v = read_stack(cell, self.lib.glyphs, comps=enc)
                        if v is None and not text_components(cell) and not enc:
                            v = 1                             # no number shown = x1
                    elif v is None and not text_components(cell):
                        v = 1                                 # no number shown = x1
                    tr.stack_cache = (tkey, v)
                if v is not None and 0 < v <= 999:
                    tr.stack_hist = (tr.stack_hist + [v])[-5:]
                    vals, counts = np.unique(tr.stack_hist, return_counts=True)
                    cand = int(vals[np.argmax(counts)])
                    if tr.stack is None or counts.max() >= 3:
                        if tr.stack is not None and cand > tr.stack and dur and (not tr.fill_ok or bid in WHITE_IDS):
                            began = now - 0.2 if bid in WHITE_IDS else now   # the number is voted on over a few frames
                            self._restart(tr, now, cell, 'stack')     # new stack -> full timer
                            tr.start = began
                        tr.stack = cand

            # ---- fill-line timing (Precision): exact, replaces the drain/refresh guesswork below
            fill = bid in FILL_IDS and dur and idx < len(raw_cells) and \
                self._fill_timer(tr, raw_cells[idx], now, dur, FILL_IDS[bid])
            # ---- refresh: icon back to 100% colour after time had passed
            if dur and not is_morph and not fill and bid not in WHITE_IDS and tr.checked_start and \
                    (tr.ref is not None or tr.estimated):
                f = self._frac(tr, cell)
                tr.frac_hist = (tr.frac_hist + [f])[-5:]
                fs = float(np.median(tr.frac_hist))
                expected = (now - tr.start) / dur
                tr.full_frames = tr.full_frames + 1 if fs <= 0.04 else 0
                # remember when the icon first looked fresh again, so the restart isn't late
                if f <= 0.04:
                    if getattr(tr, "fresh_since", None) is None:
                        tr.fresh_since = now
                else:
                    tr.fresh_since = None
                if tr.full_frames >= 3 and expected >= 0.17:
                    began = getattr(tr, "fresh_since", None)
                    self._restart(tr, now, cell, 'refresh')
                    if began is not None and 0 <= now - began <= 1.5:
                        tr.start = began                      # backdate to the first fresh-looking frame
                elif tr.resume_check:     # only after Roblox was minimised: steady otherwise
                    # timer and drain disagree (missed refresh, app was minimised...):
                    # if the icon clearly and steadily says otherwise for ~2.5s, trust the icon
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
                if is_morph and now - self.morph_last.get(bid, -1e9) > self.RESUME_WITHIN:
                    events.append(("morph", bid))

        if self.rec is not None:
            self._record(now, found, raw_cells)
        self._housekeep(now, events)
        self._update_morph_slots()
        return self.state(now), events

    # -------------------------------------------------------------- calibration recorder (F6)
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
        """F6: save every tracked buff icon exactly as captured (lossless PNG) each frame, plus what we thought."""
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
        """F6: the ability tokens (X-Flame, Scorching Star) with a little room around them."""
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
        """The ability-token row near the bottom of the window."""
        self.last_bottom = band
        self.abilities.feed(band, now, self.lib.glyphs)
        if self.rec is not None:
            self._record_bottom(now, band)

    def hold(self, now):
        """Roblox is minimised: keep every timer counting down, nothing can be seen."""
        events = []
        for bid, tr in list(self.tracks.items()):
            rem = tr.remaining(now)
            if tr.dur and rem is not None and rem <= 0:
                del self.tracks[bid]
                continue
            tr.last_seen = now
            if bid in RESYNC_IDS:
                tr.resume_check = True            # re-check against the icon when we're back
                tr.frac_hist = []
                tr.full_frames = 0
        self.paused_since = now
        self.abilities.hold(now)
        self._housekeep(now, events)
        self._update_morph_slots()
        return self.state(now), events

    def _housekeep(self, now, events):
        if len(self.log) > 600:                       # only the last 40 go into a report: don't grow forever
            del self.log[:-300]
        # ---- expire / warnings
        for bid, tr in list(self.tracks.items()):
            gone = now - tr.last_seen > self.LOST_AFTER
            rem = tr.remaining(now)
            if bid == "precise_marks":
                cur = None if (gone or not tr.confirmed) else tr.stack
                n = max(1, min(3, int(self.warn_at.get("precise_marks", 3) or 3)))   # warn when it drops under xN
                if self.precise_prev is not None and self.precise_prev >= n and (cur is None or cur < n):
                    events.append(("warn", bid))
                if cur is not None or gone:
                    self.precise_prev = cur
            if bid in MORPH_IDS and tr.confirmed:
                self.morph_last[bid] = tr.last_seen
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
                    tr.warned = True
                    events.append(("warn", bid))
                elif rem > wa + 1.5:
                    tr.warned = False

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
        return st

    def report(self):
        """Everything needed to debug one moment (used by the F4 report hotkey)."""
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
    """st: engine state dict. cfg: lineup settings.
    Returns dict(ready, met, total, valid_for, parts=[(name, ok, detail)])."""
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
