"""Colour themes for the menu and the tiles.  Made by: YerpandDerp and Wynox

Every theme sets the same keys:
  menu:  bg frame panel card accent accent_hi on_accent text muted dim good warn
         active_bg active_fg active_hover off_bg off_hover input input_line pause_bg
         title_bg title_fg menu_bg  motif motif_color
  tiles: t_bg t_bg_off t_border t_border_off t_bar t_bar_bg t_warn t_text t_name
         t_name_off t_grey t_stroke t_badge t_badge_fg t_head t_head_fg
"""


def _hx(c):
    return "#%02x%02x%02x" % c


def _make(**k):
    t = dict(k)
    # tile colours default to the menu colours if a theme doesn't set them
    t.setdefault("t_bar", t["accent"])
    t.setdefault("t_border", t["accent"])
    t.setdefault("t_badge", t["accent"])
    t.setdefault("t_badge_fg", t["on_accent"])
    t.setdefault("t_head", t["accent"])
    t.setdefault("t_head_fg", t["on_accent"])
    return t


THEMES = {
    "Classic Red": _make(
        bg="#140909", frame="#c8151b", panel="#231010", card="#2f1414", accent="#e0262d",
        accent_hi="#ff3b41", on_accent="#ffffff", text="#ffffff", muted="#c9a9a9", dim="#7d6060",
        good="#5be37d", warn="#ffd640", active_bg="#ffffff", active_fg="#e0262d", active_hover="#ffe9e9",
        off_bg="#3d1d1d", off_hover="#4a2424", input="#140808", input_line="#5a2a2a", pause_bg="#4a2020",
        title_bg="#0e0606", title_fg="#ffd9d9", menu_bg="#2a1212", motif="sparkle", motif_color="#ff6a6f",
        t_bg=(38, 14, 14), t_bg_off=(30, 22, 22), t_border_off=(70, 40, 40), t_bar_bg=(60, 30, 30),
        t_warn=(255, 214, 64), t_text=(255, 255, 255), t_name=(255, 220, 220), t_name_off=(120, 104, 104),
        t_grey=(120, 104, 104), t_stroke=(20, 4, 4)),
    "Christmas": _make(
        bg="#08180f", frame="#b3121e", panel="#0f2a1b", card="#163a26", accent="#d42a2a",
        accent_hi="#ff4d4d", on_accent="#ffffff", text="#fffaf0", muted="#cfe3d3", dim="#6f8f78",
        good="#7be08f", warn="#f6c945", active_bg="#f6c945", active_fg="#7a0d14", active_hover="#ffe08a",
        off_bg="#1d4a31", off_hover="#245a3c", input="#071610", input_line="#2f6a48", pause_bg="#5a1418",
        title_bg="#061209", title_fg="#f6e7b0", menu_bg="#163a26", motif="snow", motif_color="#e8f4ff",
        t_bg=(16, 46, 30), t_bg_off=(20, 32, 26), t_border=(214, 42, 42), t_border_off=(52, 80, 62),
        t_bar=(246, 201, 69), t_bar_bg=(30, 70, 46), t_warn=(255, 236, 140), t_text=(255, 252, 240),
        t_name=(232, 245, 232), t_name_off=(110, 140, 118), t_grey=(110, 140, 118), t_stroke=(6, 24, 14),
        t_badge=(214, 42, 42), t_badge_fg=(255, 255, 255), t_head=(214, 42, 42), t_head_fg=(255, 255, 255)),
    "Thanksgiving": _make(
        bg="#1c1008", frame="#c8641c", panel="#2a180b", card="#3a2311", accent="#e07a26",
        accent_hi="#ff9a3c", on_accent="#ffffff", text="#fff4e3", muted="#e6cba8", dim="#93724f",
        good="#a8d86a", warn="#ffd25a", active_bg="#ffe3b8", active_fg="#8a3b0c", active_hover="#fff0d8",
        off_bg="#4a2d16", off_hover="#5a371c", input="#140b05", input_line="#6a4220", pause_bg="#5a2a10",
        title_bg="#120a04", title_fg="#ffd9a8", menu_bg="#3a2311", motif="leaf", motif_color="#e8892f",
        t_bg=(46, 26, 12), t_bg_off=(34, 24, 18), t_border=(224, 122, 38), t_border_off=(84, 58, 36),
        t_bar=(217, 160, 58), t_bar_bg=(74, 45, 22), t_warn=(255, 210, 90), t_text=(255, 244, 227),
        t_name=(246, 220, 190), t_name_off=(140, 112, 84), t_grey=(140, 112, 84), t_stroke=(24, 12, 4)),
    "Blue": _make(
        bg="#07101d", frame="#1f6fe0", panel="#0e1b30", card="#152741", accent="#2f86ff",
        accent_hi="#5aa2ff", on_accent="#ffffff", text="#ffffff", muted="#b3c6e3", dim="#5d7498",
        good="#5be3a0", warn="#ffd640", active_bg="#ffffff", active_fg="#1f6fe0", active_hover="#e6f0ff",
        off_bg="#1b3152", off_hover="#223c63", input="#060d18", input_line="#2a4a78", pause_bg="#16305a",
        title_bg="#050b15", title_fg="#cfe2ff", menu_bg="#152741", motif="bubble", motif_color="#6fb2ff",
        t_bg=(16, 30, 54), t_bg_off=(20, 26, 38), t_border_off=(44, 62, 92), t_bar_bg=(30, 50, 84),
        t_warn=(255, 214, 64), t_text=(255, 255, 255), t_name=(214, 230, 255), t_name_off=(100, 118, 148),
        t_grey=(100, 118, 148), t_stroke=(4, 10, 22)),
    "White": _make(
        bg="#eceef4", frame="#c9cede", panel="#ffffff", card="#f2f4f9", accent="#5b6ee1",
        accent_hi="#7a8bf0", on_accent="#ffffff", text="#1d2133", muted="#555c75", dim="#9aa1b5",
        good="#1fa864", warn="#d68a00", active_bg="#1d2133", active_fg="#ffffff", active_hover="#33395a",
        off_bg="#e1e4ee", off_hover="#d5d9e6", input="#ffffff", input_line="#b9bfd3", pause_bg="#ffe8c2",
        title_bg="#dfe2ec", title_fg="#1d2133", menu_bg="#ffffff", motif="sparkle", motif_color="#9aa8f5",
        t_bg=(250, 251, 255), t_bg_off=(226, 229, 238), t_border=(91, 110, 225), t_border_off=(190, 195, 212),
        t_bar=(91, 110, 225), t_bar_bg=(214, 219, 236), t_warn=(230, 140, 0), t_text=(29, 33, 51),
        t_name=(60, 66, 92), t_name_off=(150, 156, 176), t_grey=(150, 156, 176), t_stroke=(255, 255, 255),
        t_badge=(91, 110, 225), t_badge_fg=(255, 255, 255), t_head=(91, 110, 225), t_head_fg=(255, 255, 255)),
    "Bee Swarm": _make(
        bg="#191306", frame="#f2b200", panel="#241b08", card="#33270c", accent="#f7c21a",
        accent_hi="#ffd84d", on_accent="#2a1f05", text="#fffbea", muted="#f0dca0", dim="#9c8a52",
        good="#8be36a", warn="#ff8a3a", active_bg="#2a1f05", active_fg="#ffd84d", active_hover="#3a2c08",
        off_bg="#3e3010", off_hover="#4a3a14", input="#120d04", input_line="#6a5418", pause_bg="#4a3008",
        title_bg="#120d04", title_fg="#ffd84d", menu_bg="#33270c", motif="hex", motif_color="#f7c21a",
        t_bg=(40, 30, 8), t_bg_off=(32, 28, 18), t_border=(247, 194, 26), t_border_off=(84, 70, 34),
        t_bar=(247, 194, 26), t_bar_bg=(70, 54, 16), t_warn=(255, 138, 58), t_text=(255, 251, 234),
        t_name=(255, 232, 160), t_name_off=(140, 124, 80), t_grey=(140, 124, 80), t_stroke=(26, 18, 2),
        t_badge=(247, 194, 26), t_badge_fg=(42, 31, 5), t_head=(247, 194, 26), t_head_fg=(42, 31, 5)),
    "Pink": _make(
        bg="#1e0a16", frame="#ff5fa2", panel="#2a1021", card="#3a162d", accent="#ff6fb0",
        accent_hi="#ff94c6", on_accent="#ffffff", text="#ffffff", muted="#f5c6dc", dim="#9a6680",
        good="#7be3b0", warn="#ffe066", active_bg="#ffffff", active_fg="#e04590", active_hover="#ffe8f3",
        off_bg="#4a1d39", off_hover="#5a2446", input="#160710", input_line="#7a2d5a", pause_bg="#5a1a3e",
        title_bg="#16060f", title_fg="#ffd1e6", menu_bg="#3a162d", motif="star", motif_color="#ff9ccb",
        t_bg=(46, 16, 36), t_bg_off=(34, 22, 30), t_border=(255, 111, 176), t_border_off=(92, 50, 76),
        t_bar=(255, 111, 176), t_bar_bg=(82, 32, 62), t_warn=(255, 224, 102), t_text=(255, 255, 255),
        t_name=(255, 214, 234), t_name_off=(150, 106, 130), t_grey=(150, 106, 130), t_stroke=(30, 6, 20)),
    "Valentine's": _make(
        bg="#24050d", frame="#c2185b", panel="#350a17", card="#470f20", accent="#ff3366",
        accent_hi="#ff6b8e", on_accent="#ffffff", text="#fff0f4", muted="#f7c0cf", dim="#a0606f",
        good="#7be3b0", warn="#ffe066", active_bg="#ffd1dc", active_fg="#a3123f", active_hover="#ffe4ea",
        off_bg="#5a1428", off_hover="#6a1a31", input="#1a030a", input_line="#8a2444", pause_bg="#6a0f26",
        title_bg="#1a030a", title_fg="#ffc2d1", menu_bg="#470f20", motif="heart", motif_color="#ff5c84",
        t_bg=(56, 10, 26), t_bg_off=(40, 20, 26), t_border=(255, 51, 102), t_border_off=(100, 40, 58),
        t_bar=(255, 107, 142), t_bar_bg=(90, 22, 44), t_warn=(255, 224, 102), t_text=(255, 240, 244),
        t_name=(255, 205, 218), t_name_off=(160, 96, 112), t_grey=(160, 96, 112), t_stroke=(30, 2, 10)),
}



# ------------------------------------------------------------- more themes, built from a few base colours
def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mixh(a, b, t):
    a, b = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def _quick(bg, panel, card, accent, accent_hi, text, muted, dim, motif, motif_color,
           on_accent="#ffffff", good="#5be37d", warn="#ffd640", bar=None, light=False):
    """A full theme from its main colours (menu + tiles), so every theme stays consistent."""
    dark = "#000000"
    tile_bg = _mixh(card, bg, 0.35)
    return _make(
        bg=bg, frame=accent, panel=panel, card=card, accent=accent, accent_hi=accent_hi, on_accent=on_accent,
        text=text, muted=muted, dim=dim, good=good, warn=warn,
        active_bg=text if not light else "#1d2133", active_fg=accent if not light else "#ffffff",
        active_hover=_mixh(text, accent, 0.12),
        off_bg=_mixh(card, accent, 0.18), off_hover=_mixh(card, accent, 0.28),
        input=_mixh(bg, dark, 0.25) if not light else "#ffffff", input_line=_mixh(card, accent, 0.35),
        pause_bg=_mixh(card, warn, 0.25), title_bg=_mixh(bg, dark, 0.3) if not light else _mixh(bg, dark, 0.06),
        title_fg=_mixh(text, accent, 0.2), menu_bg=card, motif=motif, motif_color=motif_color,
        t_bg=_rgb(tile_bg), t_bg_off=_rgb(_mixh(tile_bg, "#808080", 0.12)), t_border=_rgb(accent),
        t_border_off=_rgb(_mixh(tile_bg, dim, 0.45)), t_bar=_rgb(bar or accent_hi),
        t_bar_bg=_rgb(_mixh(tile_bg, accent, 0.22)), t_warn=_rgb(warn), t_text=_rgb(text),
        t_name=_rgb(_mixh(text, muted, 0.4)), t_name_off=_rgb(dim), t_grey=_rgb(dim),
        t_stroke=_rgb(_mixh(bg, dark, 0.5)) if not light else (255, 255, 255),
        t_badge=_rgb(accent), t_badge_fg=_rgb(on_accent), t_head=_rgb(accent), t_head_fg=_rgb(on_accent))


THEMES.update({
    # seasons / holidays
    "Halloween": _quick("#120a16", "#1d1124", "#2a1733", "#ff7a1a", "#ff9a45", "#fff3e6", "#d9c2e6", "#7a6488",
                        "star", "#ff9a45", warn="#b8ff5a", bar="#ff9a45"),
    "Spring Bloom": _quick("#0f1a14", "#16261d", "#1f3428", "#ff8fb8", "#ffb0cf", "#f6fff8", "#c9e6d3", "#6f8f7c",
                           "sparkle", "#ffd1e3", good="#8de38a", bar="#9be37a"),
    "Summer Beach": _quick("#061a1f", "#0b2a31", "#113843", "#22c3c9", "#52dde0", "#f2fffe", "#bfe7e6", "#5f8f93",
                           "bubble", "#ffe08a", warn="#ffcf5a", bar="#ffcf5a"),
    "Winter Frost": _quick("#0b1320", "#121e30", "#1a2a42", "#8fd3ff", "#b8e4ff", "#f3fbff", "#c4d8ea", "#6a7f98",
                           "snow", "#dff3ff", on_accent="#0b1a2c", bar="#d6f0ff"),
    # Bee Swarm places
    "Pepper Patch": _quick("#150707", "#220c0b", "#311210", "#ff3b2f", "#ff6a55", "#fff1ec", "#f0c2b8", "#8a5a52",
                           "leaf", "#5fd16a", good="#6fe07a", bar="#ff6a55"),
    "Sunflower Field": _quick("#14140a", "#202010", "#2d2c15", "#ffd21f", "#ffe15c", "#fffbe6", "#e8e0b0", "#8a8456",
                              "sparkle", "#ffe15c", on_accent="#2a2100", good="#a6e05a"),
    "Mountain Top": _quick("#0e1216", "#161c22", "#1f272f", "#9fb4c8", "#c3d3e2", "#f4f8fb", "#c2ccd6", "#6b7886",
                           "snow", "#e8f0f8", on_accent="#0e1216", bar="#e8f0f8"),
    "Royal Jelly": _quick("#140a1c", "#1f102b", "#2c173c", "#b65cff", "#cf8cff", "#fbf3ff", "#dcc4ee", "#7f6696",
                          "hex", "#e0b3ff", warn="#ffd640", bar="#f5c542"),
    # moods
    "Midnight Galaxy": _quick("#070818", "#0e1026", "#161936", "#7c8cff", "#a3aeff", "#f1f3ff", "#c2c6ee", "#646a9a",
                              "star", "#c9d0ff", bar="#a3aeff"),
    "Forged Ember": _quick("#0d0a08", "#17110d", "#211813", "#ff7a2a", "#ff9c52", "#fff4ec", "#e3c8b6", "#86705f",
                           "hex", "#ffb347", warn="#ffd25a", bar="#ffb347"),
})

THEME_NAMES = list(THEMES)


def get(name):
    return THEMES.get(name) or THEMES["Classic Red"]


def tile_colors(t):
    def rgb(v):
        if isinstance(v, str):
            v = v.lstrip("#")
            return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
        return tuple(v)
    keys = ("t_bg", "t_bg_off", "t_border", "t_border_off", "t_bar", "t_bar_bg", "t_warn", "t_text", "t_name",
            "t_name_off", "t_grey", "t_stroke", "t_badge", "t_badge_fg", "t_head", "t_head_fg")
    return {k: rgb(t[k]) for k in keys}


# ------------------------------------------------------------- little motifs
def draw_motif(cv, kind, x, y, s, color):
    """Small decorations for the title bar (drawn shapes, so no special fonts needed)."""
    import math
    if kind == "snow":
        for a in range(3):
            ang = a * math.pi / 3
            dx, dy = math.cos(ang) * s, math.sin(ang) * s
            cv.create_line(x - dx, y - dy, x + dx, y + dy, fill=color, width=2, capstyle="round")
        cv.create_oval(x - 2, y - 2, x + 2, y + 2, fill=color, outline="")
    elif kind == "heart":
        r = s * 0.55
        cv.create_oval(x - 2 * r, y - r * 1.2, x, y + r * 0.6, fill=color, outline="")
        cv.create_oval(x, y - r * 1.2, x + 2 * r, y + r * 0.6, fill=color, outline="")
        cv.create_polygon(x - 2 * r + 1, y, x + 2 * r - 1, y, x, y + 2 * r, fill=color, outline="")
    elif kind == "leaf":
        cv.create_oval(x - s, y - s * 0.55, x + s, y + s * 0.55, fill=color, outline="")
        cv.create_line(x - s, y + s * 0.2, x + s * 0.9, y - s * 0.1, fill="#5a2a0a", width=1)
    elif kind == "hex":
        pts = []
        for k in range(6):
            ang = math.pi / 6 + k * math.pi / 3
            pts += [x + math.cos(ang) * s, y + math.sin(ang) * s]
        cv.create_polygon(pts, fill="", outline=color, width=2)
    elif kind == "star":
        pts = []
        for k in range(10):
            r = s if k % 2 == 0 else s * 0.45
            ang = -math.pi / 2 + k * math.pi / 5
            pts += [x + math.cos(ang) * r, y + math.sin(ang) * r]
        cv.create_polygon(pts, fill=color, outline="")
    elif kind == "bubble":
        cv.create_oval(x - s, y - s, x + s, y + s, outline=color, width=2)
        cv.create_oval(x - s * 0.45, y - s * 0.55, x - s * 0.1, y - s * 0.2, fill=color, outline="")
    else:  # sparkle
        cv.create_polygon(x, y - s, x + s * 0.25, y - s * 0.25, x + s, y, x + s * 0.25, y + s * 0.25,
                          x, y + s, x - s * 0.25, y + s * 0.25, x - s, y, x - s * 0.25, y - s * 0.25,
                          fill=color, outline="")


# ------------------------------------------------------------- the simple themes picked in Settings (V1.4)
THEMES.update({
    "Red": THEMES["Classic Red"],
    "Green": _quick("#07120b", "#0d1d13", "#14291b", "#25b552", "#45d873", "#ffffff", "#b8d9c2", "#5f8a6c",
                    "sparkle", "#6fe08f", good="#8be36a", bar="#45d873"),
    "Purple": _quick("#100a18", "#1a1026", "#241735", "#9b5cff", "#b585ff", "#ffffff", "#d3c2ea", "#7a6894",
                     "star", "#c9a4ff", bar="#b585ff"),
    "Orange": _quick("#160c05", "#23140a", "#311d0f", "#ff7a1a", "#ff9a45", "#ffffff", "#ecc9ad", "#8f6e55",
                     "sparkle", "#ffb070", bar="#ff9a45"),
    "Yellow": _quick("#141205", "#211e0a", "#2e2a10", "#f5c518", "#ffd84d", "#fffbe8", "#e6dcae", "#8c8458",
                     "sparkle", "#ffe15c", on_accent="#231c00", warn="#ff8a3a", bar="#ffd84d"),
    "Black": _quick("#000000", "#080808", "#121212", "#f2f2f2", "#ffffff", "#ffffff", "#b4b4b4", "#666666",
                    "sparkle", "#ffffff", on_accent="#000000", bar="#ffffff"),
    "Gray": _quick("#17181b", "#212226", "#2b2d32", "#8e949e", "#b6bcc6", "#ffffff", "#c3c7ce", "#737882",
                   "sparkle", "#d0d4da", on_accent="#ffffff", bar="#c9ced6"),
    "White": _quick("#e9ebf0", "#f5f6f8", "#ffffff", "#2f3542", "#4a5263", "#1b1f29", "#4f5666", "#8e94a3",
                    "sparkle", "#9aa1b2", on_accent="#ffffff", good="#1f9d55", warn="#c77700",
                    bar="#2f3542", light=True),
})
# Blue is already defined above

PICKER = ["Red", "Blue", "Green", "Purple", "Orange", "Yellow", "Black", "White", "Gray"]
THEME_NAMES = list(THEMES)


def picker_name(name):
    """The Settings theme a saved name belongs to (old themes fall back to Red)."""
    return name if name in PICKER else "Red"
