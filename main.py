import os, sys, json, time, threading, queue, ctypes, traceback, math
import ctypes.wintypes as wt

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
import cv2
cv2.setNumThreads(1)
import tkinter as tk
import tkinter.font
from PIL import Image, ImageTk, ImageDraw, ImageColor
import mss

from engine import evaluate_lineup
from engine import Engine, BUFFS, MORPHS, BUF_BY_ID, MORPH_IDS, MORPH_DUR, MAX_MORPH_TILES, SCORCH_DUR
from overlay_render import Renderer, KEY, flatten_on_key, smiley_banner
from macro import BoostMacro, roblox_active
from honey import HoneyReader, fmt_honey
from boost import Boost, History, trackable, scorch_rows, second_avg

APP_NAME = "Phlox"
HIDDEN_IDS = {"flame_fuel"}
VERSION = "V1.5"
CREDIT = "Made by: YerpandDerp and Wynox"
DISCORD_URL = "https://discord.gg/9qT85VsCF"
GITHUB_URL = "https://github.com/yerpanderp/Phlox"
WATERMARK = CREDIT
MAX_FPS = 15
MENU_W, MENU_H = 720, 500
MIN_W, MIN_H = MENU_W, MENU_H

if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE_DIR, "assets")
_APPDATA = os.environ.get("APPDATA", os.path.expanduser("~"))
CFG_DIR = os.path.join(_APPDATA, "Phlox")
OLD_CFG_DIR = os.path.join(_APPDATA, "BSSBuffMonitor")
CFG_FILE = os.path.join(CFG_DIR, "settings.json")
BOOSTS_FILE = os.path.join(CFG_DIR, "boosts.json")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

import themes
from updater import Updater
from themes import THEME_NAMES, draw_motif
import decor

MOTIF = "sparkle"
MOTIF_COLOR = "#ff6a6f"


def _mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(int(round(x + (y - x) * t)) for x, y in zip(ca, cb))


def apply_theme(name):
    global C_BG, C_FRAME, C_PANEL, C_CARD, C_ROWLINE, C_RED, C_RED_HI, C_WHITE, C_ON, C_MUTED, C_DIM
    global C_GREEN, C_YELLOW, C_ACT_BG, C_ACT_FG, C_ACT_HOV, C_OFF_BG, C_OFF_HOV, C_INPUT, C_INPUT_LINE
    global C_PAUSE_BG, C_TITLE_BG, C_TITLE_FG, C_MENU_BG, MOTIF, MOTIF_COLOR
    t = themes.get(name)
    C_BG, C_FRAME, C_PANEL, C_CARD = t["bg"], t["frame"], t["panel"], t["card"]
    C_ROWLINE = t["card"]
    C_RED, C_RED_HI, C_ON = t["accent"], t["accent_hi"], t["on_accent"]
    C_WHITE, C_MUTED, C_DIM = t["text"], t["muted"], t["dim"]
    C_GREEN, C_YELLOW = t["good"], t["warn"]
    C_ACT_BG, C_ACT_FG, C_ACT_HOV = t["active_bg"], t["active_fg"], t["active_hover"]
    C_OFF_BG, C_OFF_HOV = t["off_bg"], t["off_hover"]
    C_INPUT, C_INPUT_LINE, C_PAUSE_BG = t["input"], t["input_line"], t["pause_bg"]
    C_TITLE_BG, C_TITLE_FG, C_MENU_BG = t["title_bg"], t["title_fg"], t["menu_bg"]
    MOTIF, MOTIF_COLOR = t["motif"], t["motif_color"]
    global C_LINE
    C_LINE = _mix(t["card"], t["text"], 0.12)


apply_theme("Classic Red")

FONT_HEAVY = "Archivo Black"
FONT_BODY = "Poppins"


def load_fonts():
    fdir = os.path.join(ASSETS, "fonts")
    for f in os.listdir(fdir):
        if f.lower().endswith(".ttf"):
            try:
                gdi32.AddFontResourceExW(os.path.join(fdir, f), 0x10, 0)
            except Exception:
                pass


DEFAULTS = dict(
    hotkey=dict(vk=0x72, mods=0, label="F3"),
    volume=80,
    voice_master=True,
    voice_away=False,
    auto_update=True,
    adaptive_scan_beta=False,
    tour_done=False,
    voice={**{b["id"]: b["id"] not in ("inspire", "baby_love", "pink_petal", "flame_fuel") for b in BUFFS if b["voice"]},
           **{m["id"]: True for m in MORPHS}},
    capture="window",
    monitor=1,
    resolution="Auto",
    icon_px=0,
    strictness=0.0,
    fps=10,
    tile_style="classic",
    show_timer=True,
    warn_tint=True,
    grey_inactive=True,
    show_credit=True,
    hide_away=True,
    keep_pressing=False,
    buff_order=[],
    presets=dict(names=["Preset 1"], data={}, current="Preset 1"),
    win=None,
    tile=72,
    cols=2,
    off_x=24,
    off_y=0,
    opacity=95,
    show_names=True,
    theme="Red",
    lineup=dict(enabled=True, precise_marks=True, precise_marks_min=2,
                red_petal=True, pink_petal=True, baby_love=True, morphs=True, morph_min=1,
                need_mother=False, inspire=True, inspire_min=1, dark_heat=False, dark_heat_min=10,
                haste=False, haste_min=1, melody=False,
                banner=True, voice=True, scorch_only=False),
    macro=dict(hotkey=dict(vk=0x70, mods=0, label="F1"), scorch_only=False, slots=[True] * 7, intervals=[1.0] * 7,
               indicator=True,
               coconut=dict(enabled=False, slot=7, at=6.0, until10=True, every=1.0)),
    flash_marks=True,
    menu_on_top=False,
    debug=False,
    durations=dict(precision=60, inspire=5, baby_love=30, red_petal=7.5, pink_petal=7.5, field_boost=900, flame_fuel=15,
                   super_smoothie=1200, bear_morph=30, haste=20, melody=30, focus=20, red_boost=15),
    warn_at={b["id"]: b["warn"] for b in BUFFS if b["voice"] and b["kind"] == "timer" and b["warn"]},
    morph_tiles=3,
    show_tiles=True,
    hide_hotkey=None,
    report_hotkey=dict(vk=0x73, mods=0, label="F4"),
    boost_hotkey=None,
    xflame=dict(enabled=True, warn=2.5, spicy=False, voice=True),
    voice_pack="Robot voice",
    pink_voice="low",
    voice_pitch=0,
    voice_rate=1,
    layout=dict(mode="auto", pos={}, size={}, snap=True),
    enabled=None,
)
RESOLUTIONS = ["Auto", "1280x720", "1366x768", "1600x900", "1920x1080", "2560x1440", "3840x2160"]


def _migrate_cfg():
    try:
        old = os.path.join(OLD_CFG_DIR, "settings.json")
        if not os.path.exists(CFG_FILE) and os.path.exists(old):
            os.makedirs(CFG_DIR, exist_ok=True)
            with open(old, "rb") as a, open(CFG_FILE, "wb") as b:
                b.write(a.read())
    except Exception:
        pass


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


def load_settings():
    _migrate_cfg()
    s = json.loads(json.dumps(DEFAULTS))
    try:
        with open(CFG_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
        for k, v in saved.items():
            if k in s:
                if isinstance(s[k], dict) and isinstance(v, dict):
                    s[k].update(v)
                else:
                    s[k] = v
    except Exception:
        pass
    return s


def save_settings(s):
    try:
        write_json(CFG_FILE, s)
    except Exception:
        pass


EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)


def find_roblox_client():
    found = []

    def cb(h, _l):
        if user32.IsWindowVisible(h):
            n = user32.GetWindowTextLengthW(h)
            if 0 < n < 64:
                b = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(h, b, n + 1)
                if b.value == "Roblox":
                    found.append(h)
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    if found and all(user32.IsIconic(h) for h in found):
        return "minimized"
    for h in found:
        if user32.IsIconic(h):
            continue
        r = wt.RECT()
        user32.GetClientRect(h, ctypes.byref(r))
        pt = wt.POINT(0, 0)
        user32.ClientToScreen(h, ctypes.byref(pt))
        if r.right > 200 and r.bottom > 200:
            return (pt.x, pt.y, r.right, r.bottom)
    return None


GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOPMOST = 0x00000008
HWND_TOPMOST = -1
SWP_NOMOVE, SWP_NOSIZE, SWP_NOACTIVATE = 0x0002, 0x0001, 0x0010


def reading_order(pos, dims):
    keys = sorted(pos, key=lambda k: (pos[k][1], pos[k][0]))
    rows, cur, top = [], [], None
    for k in keys:
        h = dims[k][1]
        if top is None or pos[k][1] > top + h / 2:
            if cur:
                rows.append(cur)
            cur, top = [], pos[k][1]
        cur.append(k)
    if cur:
        rows.append(cur)
    return [k for r in rows for k in sorted(r, key=lambda k: pos[k][0])], (max(len(r) for r in rows) if rows else 1)


def tidy_positions(pos, dims, gap, cols=None):
    if not pos:
        return {}
    order, first_row = reading_order(pos, dims)
    cols = max(1, min(cols or first_row, len(order)))
    tw = max(d[0] for d in dims.values())
    th = max(d[1] for d in dims.values())
    x0 = max(pos[k][0] + dims[k][0] for k in pos) - (cols * tw + (cols - 1) * gap)
    y0 = min(p[1] for p in pos.values())
    out = {}
    for i, k in enumerate(order):
        r, c = divmod(i, cols)
        out[k] = (x0 + c * (tw + gap), y0 + r * (th + gap))
    return out


def make_click_through(widget):
    hwnd = user32.GetParent(widget.winfo_id()) or widget.winfo_id()
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    style |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_TOPMOST
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
    return hwnd


def force_topmost(hwnd):
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)


class _BLEND(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


class _BIH(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16),
                ("biCompression", ctypes.c_uint32), ("biSizeImage", ctypes.c_uint32),
                ("biXPelsPerMeter", ctypes.c_int32), ("biYPelsPerMeter", ctypes.c_int32),
                ("biClrUsed", ctypes.c_uint32), ("biClrImportant", ctypes.c_uint32)]


class _BMI(ctypes.Structure):
    _fields_ = [("bmiHeader", _BIH), ("bmiColors", ctypes.c_uint32 * 3)]


class LayeredPainter:
    def __init__(self):
        vp = ctypes.c_void_p
        self.u = ctypes.WinDLL("user32")
        self.g = ctypes.WinDLL("gdi32")
        self.u.GetDC.restype = vp
        self.u.GetDC.argtypes = [vp]
        self.u.ReleaseDC.argtypes = [vp, vp]
        self.g.CreateCompatibleDC.restype = vp
        self.g.CreateCompatibleDC.argtypes = [vp]
        self.g.CreateDIBSection.restype = vp
        self.g.CreateDIBSection.argtypes = [vp, ctypes.POINTER(_BMI), ctypes.c_uint, ctypes.POINTER(vp), vp,
                                            ctypes.c_uint32]
        self.g.SelectObject.restype = vp
        self.g.SelectObject.argtypes = [vp, vp]
        self.g.DeleteObject.argtypes = [vp]
        self.g.DeleteDC.argtypes = [vp]
        self.u.UpdateLayeredWindow.argtypes = [vp, vp, ctypes.POINTER(wt.POINT), ctypes.POINTER(wt.SIZE), vp,
                                               ctypes.POINTER(wt.POINT), ctypes.c_uint32, ctypes.POINTER(_BLEND),
                                               ctypes.c_uint32]
        self.u.UpdateLayeredWindow.restype = ctypes.c_int

    def paint(self, hwnd, rgba, x, y, opacity, keep=False):
        hit = getattr(self, "_kept", None)
        if keep and hit is not None and hit[0] is rgba:
            bgra = hit[1]
        else:
            a = np.asarray(rgba.convert("RGBA"), dtype=np.uint16)
            alpha = a[:, :, 3:4]
            bgra = np.empty(a.shape[:2] + (4,), np.uint8)
            bgra[:, :, 0] = (a[:, :, 2] * alpha[:, :, 0] // 255)
            bgra[:, :, 1] = (a[:, :, 1] * alpha[:, :, 0] // 255)
            bgra[:, :, 2] = (a[:, :, 0] * alpha[:, :, 0] // 255)
            bgra[:, :, 3] = alpha[:, :, 0]
            bgra = np.ascontiguousarray(bgra)
            if keep:
                self._kept = (rgba, bgra)
        h, w = bgra.shape[:2]
        screen = self.u.GetDC(None)
        mem = self.g.CreateCompatibleDC(screen)
        bmi = _BMI()
        bmi.bmiHeader.biSize = ctypes.sizeof(_BIH)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bits = ctypes.c_void_p()
        hbmp = self.g.CreateDIBSection(screen, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        ok = 0
        if hbmp and bits.value:
            ctypes.memmove(bits.value, bgra.ctypes.data, w * h * 4)
            old = self.g.SelectObject(mem, hbmp)
            blend = _BLEND(0, 0, max(0 if keep else 30, min(255, int(opacity))), 1)
            ok = self.u.UpdateLayeredWindow(hwnd, screen, ctypes.byref(wt.POINT(x, y)), ctypes.byref(wt.SIZE(w, h)),
                                            mem, ctypes.byref(wt.POINT(0, 0)), 0, ctypes.byref(blend), 2)
            self.g.SelectObject(mem, old)
            self.g.DeleteObject(hbmp)
        self.g.DeleteDC(mem)
        self.u.ReleaseDC(None, screen)
        return bool(ok)


VOICES_DIR = os.path.join(CFG_DIR, "voices")
SOUND_EXT = (".wav", ".mp3", ".ogg", ".m4a", ".wma")


def voice_key(text):
    return "".join(ch for ch in text.lower() if ch.isalnum())


def voice_packs():
    try:
        return sorted(d for d in os.listdir(VOICES_DIR) if os.path.isdir(os.path.join(VOICES_DIR, d)))
    except OSError:
        return []


def voice_lines():
    lines = [b["voice"] for b in BUFFS if b["voice"] and b["id"] not in HIDDEN_IDS] + [m["voice"] for m in MORPHS]
    lines += ["pink petal low", "go for smiley", "dark flames", "boost started", "boost ended", "report saved"]
    out = []
    for ln in lines:
        if ln not in out:
            out.append(ln)
    return out


HOWTO = """HOW TO MAKE A VOICE PACK

1. Make a new folder in this voices folder. The folder name is the pack name (for example: My Voice).
2. Put a sound file in it for each line you want to replace. Name each file after the line it says.
   You can use .wav or .mp3 (also .ogg .m4a .wma).
3. In Phlox go to Settings > Voice and pick your pack.

Any line you don't make a file for is said by the robot voice instead, so you can make just a few.
Spaces in names can be written as spaces, underscores or nothing: "red boost.wav", "red_boost.wav"
and "redboost.wav" all work.

Keep the sounds short (about a second) so they don't pile up.

Lines Phlox can say:
%s
"""


def ensure_voices_dir():
    try:
        os.makedirs(VOICES_DIR, exist_ok=True)
        p = os.path.join(VOICES_DIR, "HOW TO MAKE A VOICE PACK.txt")
        txt = HOWTO % "\n".join("   %s" % ln for ln in voice_lines())
        old = None
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                old = f.read()
        if old != txt:
            with open(p, "w", encoding="utf-8") as f:
                f.write(txt)
    except OSError:
        pass


class Voice(threading.Thread):

    def __init__(self):
        super().__init__(daemon=True)
        self.q = queue.Queue()
        self.volume = 80
        self.pitch = 0
        self.rate = 1
        self.pack = None
        self.ok = True
        self._files = {}
        self._files_for = None

    def say(self, text):
        if self.q.qsize() > 5:
            try:
                self.q.get_nowait()
            except queue.Empty:
                pass
        self.q.put(text)

    def _pack_file(self, text):
        pack = self.pack
        if not pack:
            return None
        folder = os.path.join(VOICES_DIR, pack)
        try:
            stamp = os.stat(folder).st_mtime
        except OSError:
            return None
        if self._files_for != (folder, stamp):
            files = {}
            try:
                for f in os.listdir(folder):
                    stem, ext = os.path.splitext(f)
                    if ext.lower() in SOUND_EXT:
                        files.setdefault(voice_key(stem), os.path.join(folder, f))
            except OSError:
                pass
            self._files, self._files_for = files, (folder, stamp)
        return self._files.get(voice_key(text))

    def _play(self, path):
        mci = ctypes.windll.winmm.mciSendStringW
        alias = "phloxv"
        mci("close %s" % alias, None, 0, 0)
        if mci('open "%s" type mpegvideo alias %s' % (path, alias), None, 0, 0) != 0:
            if mci('open "%s" alias %s' % (path, alias), None, 0, 0) != 0:
                return False
        mci("setaudio %s volume to %d" % (alias, int(max(0, min(100, self.volume)) * 10)), None, 0, 0)
        ok = mci("play %s wait" % alias, None, 0, 0) == 0
        mci("close %s" % alias, None, 0, 0)
        return ok

    def run(self):
        sp = None
        try:
            import comtypes
            import comtypes.client
            comtypes.CoInitialize()
            sp = comtypes.client.CreateObject("SAPI.SpVoice", dynamic=True)
        except Exception:
            traceback.print_exc()
            sp = None
        eng = None
        if sp is None:
            try:
                import pyttsx3
                eng = pyttsx3.init()
            except Exception:
                self.ok = False
        while True:
            text = self.q.get()
            try:
                f = self._pack_file(text)
                if f and self._play(f):
                    continue
                if sp is not None:
                    sp.Volume = int(max(0, min(100, self.volume)))
                    sp.Rate = int(max(-10, min(10, self.rate)))
                    p = int(max(-10, min(10, self.pitch)))
                    if p:
                        sp.Speak('<pitch absmiddle="%d">%s</pitch>' % (p, text.replace("<", " ").replace("&", " ")), 8)
                    else:
                        sp.Speak(text, 0)
                elif eng is not None:
                    eng.setProperty("volume", self.volume / 100.0)
                    eng.setProperty("rate", 175 + 12 * int(self.rate))
                    eng.say(text)
                    eng.runAndWait()
            except Exception:
                traceback.print_exc()


WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x4000


VK_F4 = 0x73
VK_F6 = 0x75


HK_IDS = {"toggle": 1, "report": 2, "macro": 3, "record": 4, "hide": 5, "boost": 6}


class HotkeyThread(threading.Thread):
    def __init__(self, keys, out_q):
        super().__init__(daemon=True)
        self.keys = dict(keys)
        self.keys["record"] = dict(vk=VK_F6, mods=0, label="F6")
        self.out_q = out_q
        self.tid = None
        self.status = {}

    def run(self):
        self.tid = ctypes.windll.kernel32.GetCurrentThreadId()
        names = {}
        for name, hk in self.keys.items():
            if not hk:
                continue
            i = HK_IDS[name]
            self.status[name] = bool(user32.RegisterHotKey(None, i, int(hk["mods"]) | MOD_NOREPEAT, int(hk["vk"])))
            names[i] = name
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                self.out_q.put((names.get(msg.wParam, "none"),))
        for i in names:
            user32.UnregisterHotKey(None, i)

    def stop(self):
        if self.tid:
            user32.PostThreadMessageW(self.tid, WM_QUIT, 0, 0)


def keysym_to_vk(keysym):
    k = keysym
    if k.startswith("F") and k[1:].isdigit():
        n = int(k[1:])
        if 1 <= n <= 24:
            return 0x6F + n
    if len(k) == 1 and k.isalpha():
        return ord(k.upper())
    if len(k) == 1 and k.isdigit():
        return ord(k)
    if k.startswith("KP_") and k[3:].isdigit():
        return 0x60 + int(k[3:])
    table = {"Insert": 0x2D, "Delete": 0x2E, "Home": 0x24, "End": 0x23, "Prior": 0x21, "Next": 0x22,
             "Pause": 0x13, "Scroll_Lock": 0x91, "grave": 0xC0, "minus": 0xBD, "equal": 0xBB,
             "bracketleft": 0xDB, "bracketright": 0xDD, "backslash": 0xDC, "semicolon": 0xBA,
             "apostrophe": 0xDE, "comma": 0xBC, "period": 0xBE, "slash": 0xBF, "space": 0x20,
             "Tab": 0x09, "Caps_Lock": 0x14, "Up": 0x26, "Down": 0x28, "Left": 0x25, "Right": 0x27}
    return table.get(k)


def _fg_rect():
    try:
        h = user32.GetForegroundWindow()
        if not h:
            return None
        cls = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, cls, 64)
        if cls.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
            return None
        r = wt.RECT()
        if not user32.GetWindowRect(h, ctypes.byref(r)):
            return None
        return r.left, r.top, r.right, r.bottom
    except Exception:
        return None


def _covers(reg):
    fr = _fg_rect()
    if fr is None:
        return False
    l, t = reg["left"], reg["top"]
    r, b = l + reg["width"], t + reg["height"]
    return fr[0] < r and fr[2] > l and fr[1] < b and fr[3] > t


def phlox_active():
    try:
        h = user32.GetForegroundWindow()
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        return pid.value == os.getpid()
    except Exception:
        return False


class Scanner(threading.Thread):
    def __init__(self, app):
        super().__init__(daemon=True)
        self.app = app
        self.engine = Engine(ASSETS)
        saved = app.s.get("ability_pos")
        self.engine.abilities.saved = dict(saved) if isinstance(saved, dict) else {}
        self.honey = HoneyReader(ASSETS)
        self.stop_evt = threading.Event()
        self.region = None
        self.region_time = 0
        self.roblox_found = False
        self.minimized = False
        self.away = False
        self.bottom = None

    def capture_region(self, sct):
        s = self.app.s
        now = time.time()
        if now - self.region_time < 0.5:
            return None if self.minimized else self.region
        reg = None
        self.minimized = False
        if s["capture"] == "window":
            c = find_roblox_client()
            if c == "minimized":
                self.minimized = True
                self.roblox_found = True
                self.region_time = now
                return None
            self.roblox_found = c is not None
            if c:
                x, y, w, h = c
                reg = dict(left=x, top=y, width=w, height=max(120, min(h, int(h * 0.22))))
                self.bottom = dict(left=x, top=y + int(h * 0.78), width=w, height=max(60, int(h * 0.19)))
        if reg is None:
            mons = sct.monitors[1:]
            i = max(0, min(len(mons) - 1, int(s["monitor"]) - 1))
            m = mons[i]
            w, h = m["width"], m["height"]
            if s["resolution"] != "Auto":
                try:
                    rw, rh = [int(v) for v in s["resolution"].split("x")]
                    w, h = min(w, rw), min(h, rh)
                except Exception:
                    pass
            reg = dict(left=m["left"], top=m["top"], width=w, height=max(120, int(h * 0.22)))
            self.bottom = dict(left=m["left"], top=m["top"] + int(h * 0.78), width=w, height=max(60, int(h * 0.19)))
        if reg != self.region:
            self.engine.invalidate_grid()
        self.region, self.region_time = reg, now
        return reg

    def _grab_band(self, sct, reg, e, now):
        g = e.grid
        prev = getattr(self, "_band", None)
        full = (g is None or e.grid_hits < 3 or now - e.grid_time > 1.8 or prev is None or
                prev.shape[0] != reg["height"] or prev.shape[1] != reg["width"] or
                getattr(self, "_band_reg", None) != reg or self.want_full)
        if full:
            self.want_full = False
            self._band = np.ascontiguousarray(np.asarray(sct.grab(reg))[:, :, :3])
            self._band_reg = dict(reg)
            return self._band
        top, h = int(g[0]), int(g[1])
        y0 = max(0, top - 3)
        y1 = min(reg["height"], top + h + 3)
        strip = np.asarray(sct.grab(dict(left=reg["left"], top=reg["top"] + y0, width=reg["width"],
                                         height=y1 - y0)))[:, :, :3]
        band = prev.copy()
        band[y0:y1] = strip
        self._band = band
        return band

    def run(self):
        self.want_full = True
        with mss.mss() as sct:
            while not self.stop_evt.is_set():
                t0 = time.perf_counter()
                st = None
                app = self.app
                if not app.tracking:
                    time.sleep(0.1)
                    continue
                try:
                    reg = self.capture_region(sct)
                    e = self.engine
                    e.sens = float(app.s["strictness"])
                    e.icon_px = int(app.s["icon_px"]) or None
                    e.durations = dict(app.s["durations"])
                    e.warn_at = {k: float(v) for k, v in app.s.get("warn_at", {}).items()}
                    e.abilities.want = {a for a in ("x_flame", "scorching_star") if app.enabled.get(a, True)}
                    self.away = bool(reg is not None and app.s["capture"] == "window" and
                                     not roblox_active() and _covers(reg))
                    if reg is None or self.away:
                        st, ev = e.hold(time.monotonic())
                    else:
                        now = time.monotonic()
                        img = self._grab_band(sct, reg, e, now)
                        if self.bottom is not None and e.abilities.want:
                            bot = np.asarray(sct.grab(self.bottom))[:, :, :3]
                            e.feed_bottom(np.ascontiguousarray(bot), now)
                        st, ev = e.feed(img, now)
                        if app.boost.want_honey(now):
                            self._read_honey(sct, reg, e, now)
                    app.q.put(("state", st, ev, list(e.last_debug), self.roblox_found))
                except Exception:
                    traceback.print_exc()
                    time.sleep(0.5)
                dt = time.perf_counter() - t0
                time.sleep(max(0.0, 1.0 / self._rate(st) - dt))

    def _read_honey(self, sct, reg, e, now):
        h = reg["height"]
        if e.grid is not None:
            h = int(max(20, min(h, e.grid[0] + 6)))
        img = np.ascontiguousarray(np.asarray(sct.grab(dict(left=reg["left"], top=reg["top"], width=reg["width"],
                                                            height=h)))[:, :, :3])
        r = self.honey.read(img, near=self.app.boost.honey.pos)
        if r is None:
            self.app.q.put(("honey", None, None, now))
        else:
            self.app.q.put(("honey", r[0], r[1], now))

    def _rate(self, st):
        full = max(2, int(self.app.s["fps"]))
        if not self.app.s.get("adaptive_scan_beta", False):
            return full
        idle = max(3, int(round(full / 2.5)))
        if self.away or self.minimized or not isinstance(st, dict):
            return idle
        if self.app.boost.active:
            return full
        for k in ("x_flame", "scorching_star"):
            v = st.get(k)
            if isinstance(v, dict) and v.get("stack") is not None:
                return full
        now = time.monotonic()
        sig = tuple(sorted((k, v.get("stack")) for k, v in st.items()
                           if isinstance(v, dict) and k[0] != "_"))
        if sig != getattr(self, "_sig", None):
            self._sig, self._calm_since = sig, now
        if now - self._calm_since < 3.0 or self.engine.grid_hits < 3:
            return full
        warn_at = self.app.s.get("warn_at", {})
        for k, v in st.items():
            if not isinstance(v, dict) or k[0] == "_":
                continue
            rem = v.get("remaining")
            if rem is not None:
                b = BUF_BY_ID.get(k)
                wa = warn_at.get(k, b["warn"] if b else None) or 5
                if rem <= float(wa) + 3:
                    return full
            if v.get("cooldown") is not None and v["cooldown"] <= 3:
                return full
        return idle


_AA_SS = 4
_AA_CACHE = {}


def _aa_photo(kind, w, h, fill, r=0, outline=None, width=0):
    key = (kind, w, h, fill, r, outline, width)
    img = _AA_CACHE.get(key)
    if img is not None:
        return img
    S = _AA_SS
    W, H = max(1, w) * S, max(1, h) * S
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fc = ImageColor.getrgb(fill) if fill else None
    oc = ImageColor.getrgb(outline) if outline else None
    lw = int(round(width * S)) if oc else 0
    if kind == "rr":
        rad = max(0, min(r * S, W / 2, H / 2))
        d.rounded_rectangle((0, 0, W - 1, H - 1), radius=rad, fill=fc, outline=oc, width=lw)
    else:
        d.ellipse((0, 0, W - 1, H - 1), fill=fc, outline=oc, width=lw)
    img = ImageTk.PhotoImage(im.resize((max(1, w), max(1, h)), Image.LANCZOS))
    if len(_AA_CACHE) >= 300:
        _AA_CACHE.pop(next(iter(_AA_CACHE)))
    _AA_CACHE[key] = img
    return img


def _aa_put(cv, x0, y0, img):
    refs = cv.__dict__.setdefault("_aa_refs", [])
    refs.append(img)
    if len(refs) > 64:
        del refs[:-64]
    return cv.create_image(int(round(x0)), int(round(y0)), image=img, anchor="nw")


def round_rect(cv, x0, y0, x1, y1, r, fill=None, outline="", width=1, **_kw):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    img = _aa_photo("rr", x1 - x0, y1 - y0, fill, int(round(r)), outline or None, width if outline else 0)
    return _aa_put(cv, x0, y0, img)


def aa_oval(cv, x0, y0, x1, y1, fill=None, outline="", width=1):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    img = _aa_photo("ov", x1 - x0, y1 - y0, fill, 0, outline or None, width if outline else 0)
    return _aa_put(cv, x0, y0, img)


class Pill(tk.Canvas):

    def __init__(self, master, text, command=None, w=None, h=34, bg=None, fg=None,
                 hover=None, font=(FONT_BODY, 10, "bold"), parent_bg=None):
        bg = C_RED if bg is None else bg
        fg = C_ON if fg is None else fg
        hover = C_RED_HI if hover is None else hover
        parent_bg = C_PANEL if parent_bg is None else parent_bg
        self.fnt = font
        tw = tk.font.Font(font=font).measure(text) if w is None else 0
        w = w or tw + 34
        super().__init__(master, width=w, height=h, bg=parent_bg, highlightthickness=0, cursor="hand2")
        self.w, self.h, self.cmd = w, h, command
        self.colors = [bg, fg, hover]
        self.text = text
        self._hover = False
        self._down = False
        self.draw()
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)

    def _set_hover(self, v):
        self._hover = v
        if not v:
            self._down = False
        self.draw()

    def _press(self, _e=None):
        self._down = True
        self.draw()

    def _release(self, _e=None):
        was = self._down
        self._down = False
        self.draw()
        if was and self._hover and self.cmd:
            self.cmd()

    def set(self, text=None, bg=None, fg=None, hover=None):
        if text is not None: self.text = text
        if bg is not None: self.colors[0] = bg
        if fg is not None: self.colors[1] = fg
        if hover is not None: self.colors[2] = hover
        self.draw()

    def draw(self):
        self.delete("all")
        bg, fg, hv = self.colors
        d = 1 if self._down else 0
        round_rect(self, 1 + d, 1 + d, self.w - 2 - d, self.h - 2 - d, (self.h - 3) // 2,
                   fill=hv if self._hover else bg, outline="")
        self.create_text(self.w // 2, self.h // 2 + d, text=self.text, fill=fg, font=self.fnt)


_CORNER_CACHE = {}


def _aa_corner(fill, outline, r, q, width=1):
    key = (fill, outline, r, q, width)
    img = _CORNER_CACHE.get(key)
    if img is None:
        S = _AA_SS
        im = Image.new("RGBA", (2 * r * S, 2 * r * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 2 * r * S - 1, 2 * r * S - 1), radius=r * S,
                            fill=ImageColor.getrgb(fill) if fill else None,
                            outline=ImageColor.getrgb(outline) if outline else None, width=int(width * S))
        im = im.resize((2 * r, 2 * r), Image.LANCZOS)
        box = {"nw": (0, 0, r, r), "ne": (r, 0, 2 * r, r), "sw": (0, r, r, 2 * r), "se": (r, r, 2 * r, 2 * r)}[q]
        img = _CORNER_CACHE[key] = ImageTk.PhotoImage(im.crop(box))
    return img


_UI_ICON_CACHE = {}


def ui_icon(name, size, color):
    key = (name, size, color)
    img = _UI_ICON_CACHE.get(key)
    if img is None:
        try:
            src = Image.open(os.path.join(ASSETS, "ui", name + ".png")).convert("RGBA")
        except Exception:
            src = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        a = src.getchannel("A").resize((size, size), Image.LANCZOS)
        im = Image.new("RGBA", (size, size), ImageColor.getrgb(color) + (255,))
        im.putalpha(a)
        img = _UI_ICON_CACHE[key] = ImageTk.PhotoImage(im)
    return img


class RoundCard(tk.Canvas):

    def __init__(self, master, fill=None, outline=None, bg=None, r=10, width=1):
        self.fill = C_CARD if fill is None else fill
        self.outline = C_LINE if outline is None else outline
        self.r, self.bw = r, width
        bg = C_PANEL if bg is None else bg
        super().__init__(master, bg=bg, highlightthickness=0, height=2 * r)
        self.pad = 2 + width
        self.inner = tk.Frame(self, bg=self.fill)
        self._win = self.create_window(self.pad, 4 + width, window=self.inner, anchor="nw")
        self._wh = (0, 0)
        self.inner.bind("<Configure>", self._fit, add="+")
        self.bind("<Configure>", self._fit, add="+")

    def _fit(self, _e=None):
        try:
            w = self.winfo_width()
            h = self.inner.winfo_reqheight() + 2 * (4 + self.bw)
        except tk.TclError:
            return
        if int(self.cget("height")) != h:
            self.config(height=h)
        if w > 2 * self.r:
            self.itemconfigure(self._win, width=w - 2 * self.pad)
        if (w, h) != self._wh:
            self._wh = (w, h)
            self.draw()

    def set_outline(self, color, width=None):
        self.outline = color
        if width is not None and width != self.bw:
            self.bw = width
            self.pad = 2 + width
            self.coords(self._win, self.pad, 4 + width)
            self._wh = (0, 0)
            self._fit()
        self.draw()

    def draw(self):
        self.delete("frame")
        w, h = self._wh
        if w < 2 * self.r or h < 2 * self.r:
            return
        r, f, o, b = self.r, self.fill, self.outline, self.bw
        self.create_rectangle(r, 0, w - r, h, fill=f, outline="", tags="frame")
        self.create_rectangle(0, r, w, h - r, fill=f, outline="", tags="frame")
        if o and b:
            for i in range(b):
                self.create_line(r, i, w - r, i, fill=o, tags="frame")
                self.create_line(r, h - 1 - i, w - r, h - 1 - i, fill=o, tags="frame")
                self.create_line(i, r, i, h - r, fill=o, tags="frame")
                self.create_line(w - 1 - i, r, w - 1 - i, h - r, fill=o, tags="frame")
        for q, x, y in (("nw", 0, 0), ("ne", w - r, 0), ("sw", 0, h - r), ("se", w - r, h - r)):
            img = _aa_corner(f, o if b else None, r, q, b)
            self.__dict__.setdefault("_imgs", {})[q] = img
            self.create_image(x, y, image=img, anchor="nw", tags="frame")
        self.tag_lower("frame")


class RoundEntry(tk.Canvas):

    def __init__(self, master, var, width=5, bg=None, r=6, h=22):
        bg = C_CARD if bg is None else bg
        fnt = (FONT_BODY, 9, "bold")
        w = tkinter.font.Font(font=fnt).measure("0") * width + 12
        super().__init__(master, width=w, height=h, bg=bg, highlightthickness=0)
        self.r, self._focus, self._dim = r, False, False
        self.ent = tk.Entry(self, textvariable=var, width=width, justify="center", bg=C_INPUT, fg=C_WHITE,
                            insertbackground=C_WHITE, relief="flat", bd=0, font=fnt, disabledbackground=C_INPUT,
                            disabledforeground=C_DIM, highlightthickness=0)
        self.create_window(w // 2, h // 2, window=self.ent, width=w - 2 * r, height=h - 6)
        self.ent.bind("<FocusIn>", lambda e: self._paint(True), add="+")
        self.ent.bind("<FocusOut>", lambda e: self._paint(False), add="+")
        self._paint(False)

    def _paint(self, focus):
        self._focus = focus
        self.delete("bg")
        w, h = int(self.cget("width")), int(self.cget("height"))
        line = C_RED if focus and not self._dim else C_INPUT_LINE
        i = round_rect(self, 0, 0, w, h, self.r, fill=C_INPUT, outline=line, width=1)
        self.addtag_withtag("bg", i)
        self.tag_lower("bg")

    def set_dim(self, dim):
        self._dim = bool(dim)
        self.ent.config(state="disabled" if dim else "normal")
        self._paint(self._focus)

    def get(self):
        return self.ent.get()


class Check(tk.Canvas):

    def __init__(self, master, value=True, command=None, size=26, parent_bg=None):
        parent_bg = C_CARD if parent_bg is None else parent_bg
        self.sz = size = max(18, int(size * 0.85))
        self.wd = int(size * 1.8)
        super().__init__(master, width=self.wd, height=size, bg=parent_bg, highlightthickness=0, cursor="hand2")
        self.v, self.cmd = value, command
        self.pos = 1.0 if value else 0.0
        self._hover = False
        self._anim = None
        self.draw()
        self.bind("<Button-1>", self.toggle)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))

    def _set_hover(self, v):
        self._hover = v
        self.draw()

    def toggle(self, _e=None):
        self.v = not self.v
        self._slide()
        if self.cmd:
            self.cmd(self.v)

    def _slide(self):
        if self._anim:
            self.after_cancel(self._anim)
        self._from, self._t0 = self.pos, time.perf_counter()
        self._step()

    def _step(self):
        target = 1.0 if self.v else 0.0
        k = min(1.0, (time.perf_counter() - self._t0) / 0.18)
        e = 1 - (1 - k) ** 3
        self.pos = self._from + (target - self._from) * e
        self.draw()
        self._anim = self.after(12, self._step) if k < 1.0 else None

    def draw(self):
        self.delete("all")
        s, w, p = self.sz, self.wd, self.pos
        h = max(14, s - 4)
        y0 = (s - h) // 2
        off_track = _mix(C_PANEL, "#000000", 0.08 if sum(ImageColor.getrgb(C_PANEL)) > 500 else 0.35)
        on_col = C_RED_HI if self._hover else C_RED
        off_ring = _mix(C_INPUT_LINE, C_WHITE, 0.12) if self._hover else C_INPUT_LINE
        track = _mix(off_track, on_col, p)
        ring = _mix(off_ring, on_col, p)
        img = _pill_photo(w - 2, h, track, ring, 1.5)
        self._img = img
        self.create_image(1, y0, image=img, anchor="nw")
        r = (h - 6) / 2
        cy = y0 + h / 2
        lo, hi = 1 + 3 + r, w - 1 - 3 - r
        cx = lo + p * (hi - lo)
        knob = _mix(_mix(C_DIM, C_WHITE, 0.15) if self._hover else C_DIM, C_ON, p)
        if p > 0.5:
            aa_oval(self, cx - r, cy - r + 1, cx + r, cy + r + 1, fill=_mix(track, "#000000", 0.3))
        aa_oval(self, cx - r, cy - r, cx + r, cy + r, fill=knob)


_PILL_CACHE = {}


def _pill_photo(w, h, fill, outline, ow):
    key = (w, h, fill, outline, ow)
    hit = _PILL_CACHE.get(key)
    if hit is None:
        if len(_PILL_CACHE) > 400:
            _PILL_CACHE.clear()
        ss = 4
        im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=h * ss // 2, fill=outline)
        k = int(round(ow * ss))
        d.rounded_rectangle([k, k, w * ss - 1 - k, h * ss - 1 - k], radius=(h * ss - 2 * k) // 2, fill=fill)
        hit = _PILL_CACHE[key] = ImageTk.PhotoImage(im.resize((w, h), Image.LANCZOS))
    return hit


class Slider(tk.Frame):

    def __init__(self, master, label, frm, to, value, command, res=1, fmt="{}", bg=None, inline=None):
        bg = C_CARD if bg is None else bg
        super().__init__(master, bg=bg)
        self.fmt, self.cmd = fmt, command
        self.lo, self.hi, self.res = float(frm), float(to), float(res)
        self.value = self._snap(float(value))
        if inline:
            self.cv = tk.Canvas(self, width=inline, height=22, bg=bg, highlightthickness=0, cursor="hand2")
            self.cv.pack(side="left")
            self.val_lbl = tk.Label(self, text=fmt.format(self._out(self.value)), bg=bg, fg=C_RED_HI,
                                    font=(FONT_HEAVY, 9), width=4, anchor="w")
            self.val_lbl.pack(side="left", padx=(4, 0))
        else:
            top = tk.Frame(self, bg=bg)
            top.pack(fill="x")
            if label:
                tk.Label(top, text=label, bg=bg, fg=C_WHITE, font=(FONT_BODY, 10, "bold")).pack(side="left")
            self.val_lbl = tk.Label(top, text=fmt.format(self._out(self.value)), bg=bg, fg=C_RED_HI,
                                    font=(FONT_HEAVY, 10))
            self.val_lbl.pack(side="right")
            self.cv = tk.Canvas(self, height=22, bg=bg, highlightthickness=0, cursor="hand2")
            self.cv.pack(fill="x", pady=(2, 0))
        self._hover = self._drag = False
        self.enabled = True
        self._bg = bg
        self._entry = None
        self.val_lbl.config(cursor="xterm")
        self.val_lbl.bind("<Button-1>", self._edit)
        self.cv.bind("<Configure>", lambda e: self._draw() if e.width > 30 else None)
        self.cv.bind("<Enter>", lambda e: self._set_hover(True))
        self.cv.bind("<Leave>", lambda e: self._set_hover(False))
        self.cv.bind("<ButtonPress-1>", self._press)
        self.cv.bind("<B1-Motion>", self._move)
        self.cv.bind("<ButtonRelease-1>", self._up)

    def _edit(self, _e=None):
        if not self.enabled or self._entry is not None:
            return
        try:
            info = dict(self.val_lbl.pack_info())
        except Exception:
            info = {}
        var = tk.StringVar(value=str(self._out(self.value)))
        ent = tk.Entry(self.val_lbl.master, textvariable=var, width=6, justify="center", bg=C_INPUT, fg=C_WHITE,
                       insertbackground=C_WHITE, relief="flat", font=(FONT_BODY, 9, "bold"), highlightthickness=1,
                       highlightbackground=C_INPUT_LINE, highlightcolor=C_RED)
        self.val_lbl.pack_forget()
        info.pop("in", None)
        ent.pack(**info)
        self._entry = ent

        def done(apply):
            if self._entry is None:
                return
            txt = var.get()
            self._entry = None
            try:
                ent.destroy()
            except tk.TclError:
                pass
            self.val_lbl.pack(**info)
            if apply:
                num = "".join(ch for ch in txt.replace(",", ".") if ch.isdigit() or ch in ".-")
                try:
                    v = float(num)
                except ValueError:
                    return
                self._set(v)

        ent.bind("<Return>", lambda e: done(True))
        ent.bind("<KP_Enter>", lambda e: done(True))
        ent.bind("<Escape>", lambda e: done(False))
        ent.bind("<FocusOut>", lambda e: done(True))
        ent.focus_set()
        ent.select_range(0, "end")

    def _snap(self, v):
        v = min(self.hi, max(self.lo, v))
        if self.res > 0:
            v = self.lo + round((v - self.lo) / self.res) * self.res
        return round(min(self.hi, max(self.lo, v)), 6)

    @staticmethod
    def _out(v):
        return int(v) if float(v).is_integer() else v

    def _geom(self):
        w = max(40, self.cv.winfo_width())
        return 10, w - 10

    def _draw(self):
        cv = self.cv
        cv.delete("all")
        x0, x1 = self._geom()
        cy = 11
        f = 0.0 if self.hi == self.lo else (self.value - self.lo) / (self.hi - self.lo)
        kx = x0 + f * (x1 - x0)
        acc = C_RED if self.enabled else _mix(C_INPUT_LINE, C_DIM, 0.5)
        round_rect(cv, x0 - 3, cy - 3, x1 + 3, cy + 3, 3, fill=C_INPUT_LINE, outline="")
        if kx > x0:
            round_rect(cv, x0 - 3, cy - 3, kx + 3, cy + 3, 3, fill=acc, outline="")
        r = 8 if ((self._hover or self._drag) and self.enabled) else 7
        aa_oval(cv, kx - r, cy - r + 1, kx + r, cy + r + 1, fill=_mix(acc, "#000000", 0.4))
        aa_oval(cv, kx - r, cy - r, kx + r, cy + r, fill="#ffffff" if self.enabled else _mix(C_CARD, C_DIM, 0.6),
                outline=acc, width=2)

    def set_enabled(self, on):
        self.enabled = bool(on)
        self.cv.config(cursor="hand2" if on else "arrow")
        for w in [self] + list(self.winfo_children()):
            for ch in [w] + list(w.winfo_children()):
                if isinstance(ch, tk.Label):
                    try:
                        ch.config(fg=(C_RED_HI if ch is self.val_lbl else C_WHITE) if on else C_DIM)
                    except tk.TclError:
                        pass
        self._draw()

    def _set_hover(self, v):
        self._hover = v
        self._draw()

    def _set_from_x(self, x):
        x0, x1 = self._geom()
        f = min(1.0, max(0.0, (x - x0) / max(1, x1 - x0)))
        self._set(self.lo + f * (self.hi - self.lo))

    def _set(self, v):
        v = self._snap(v)
        if v == self.value:
            return
        self.value = v
        self.val_lbl.config(text=self.fmt.format(self._out(v)))
        self._draw()
        self.cmd(self._out(v))

    def _press(self, e):
        if not self.enabled:
            return
        self._drag = True
        self._set_from_x(e.x)
        self._draw()

    def _move(self, e):
        if self._drag and self.enabled:
            self._set_from_x(e.x)

    def _up(self, _e=None):
        self._drag = False
        self._draw()

    def set_value(self, v):
        self.value = self._snap(float(v))
        self.val_lbl.config(text=self.fmt.format(self._out(self.value)))
        self._draw()


class Dropdown(tk.Frame):

    def __init__(self, master, label, options, value, command, bg=None):
        bg = C_CARD if bg is None else bg
        super().__init__(master, bg=bg)
        if label:
            tk.Label(self, text=label, bg=bg, fg=C_WHITE, font=(FONT_BODY, 10, "bold")).pack(side="left")
        self.var = tk.StringVar(value=value)
        self.options, self.command, self.bg = list(options), command, bg
        self.fnt = (FONT_BODY, 9, "bold")
        w = max(tk.font.Font(font=self.fnt).measure(str(o)) for o in self.options) + 46
        self.cv = tk.Canvas(self, width=w, height=28, bg=bg, highlightthickness=0, cursor="hand2")
        self.cv.pack(side="right")
        self._hover = False
        self.cv.bind("<Enter>", lambda e: self._set_hover(True))
        self.cv.bind("<Leave>", lambda e: self._set_hover(False))
        self.cv.bind("<ButtonRelease-1>", self._open)
        self.menu = tk.Menu(self, tearoff=0, bg=C_MENU_BG, fg=C_WHITE, activebackground=C_RED,
                            activeforeground=C_ON, font=(FONT_BODY, 10), bd=0, relief="flat", activeborderwidth=4)
        for o in self.options:
            self.menu.add_command(label=str(o), command=lambda v=o: self._pick(v))
        self.draw()

    def _set_hover(self, v):
        self._hover = v
        self.draw()

    def draw(self):
        cv = self.cv
        cv.delete("all")
        w, h = int(cv.cget("width")), int(cv.cget("height"))
        round_rect(cv, 0, 0, w, h, 8, fill=_mix(self.bg, C_WHITE, 0.12 if self._hover else 0.07), outline=C_LINE, width=1)
        cv.create_text(12, h / 2, text=self.var.get(), anchor="w", fill=C_WHITE, font=self.fnt)
        self._img = ui_icon("chevron-down", 14, C_MUTED)
        cv.create_image(w - 16, h / 2, image=self._img)

    def _open(self, _e=None):
        try:
            self.menu.tk_popup(self.cv.winfo_rootx(), self.cv.winfo_rooty() + int(self.cv.cget("height")) + 2)
        finally:
            self.menu.grab_release()

    def _pick(self, v):
        self.var.set(v)
        self.draw()
        self.command(v)


class ThemedScroll(tk.Canvas):

    def __init__(self, master, command, bg):
        super().__init__(master, width=12, bg=bg, highlightthickness=0, bd=0)
        self.command = command
        self.lo, self.hi = 0.0, 1.0
        self._drag = None
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._move)

    def set(self, lo, hi):
        self.lo, self.hi = float(lo), float(hi)
        self._draw()

    def _draw(self):
        self.delete("all")
        h = max(1, self.winfo_height())
        if self.hi - self.lo >= 0.999:
            return
        y0, y1 = self.lo * h, max(self.lo * h + 24, self.hi * h)
        round_rect(self, 2, 2, 10, h - 2, 4, fill=C_CARD, outline="")
        round_rect(self, 2, y0 + 1, 10, y1 - 1, 4, fill=C_RED, outline="")

    def _press(self, e):
        h = max(1, self.winfo_height())
        f = e.y / h
        if not (self.lo <= f <= self.hi):
            self.command("moveto", max(0.0, f - (self.hi - self.lo) / 2))
        self._drag = (e.y, self.lo)

    def _move(self, e):
        if self._drag:
            h = max(1, self.winfo_height())
            self.command("moveto", max(0.0, self._drag[1] + (e.y - self._drag[0]) / h))


class LayoutEditor:
    SNAP = 10

    def __init__(self, app, on_close):
        self.app = app
        self.on_close = on_close
        s = app.s
        self.mx, self.my, self.mw, self.mh = app._monitor_rect()
        self.S = int(s["tile"])
        self.show_name = bool(s["show_names"])
        self.tw, self.th = Renderer.tile_size(self.S, self.show_name)
        self.keys = app.tile_keys()
        saved = app.tile_sizes() if s["layout"].get("mode") == "custom" else {}
        self.size = {k: saved.get(k, self.S) for k in self.keys}
        raw = app.layout_positions(self.keys)
        self.pos = {k: list(self._clamp(*v, k=k)) for k, v in raw.items()}
        if any(list(v) != self.pos[k] for k, v in raw.items()):
            self._fit()
        self.snap = bool(s["layout"].get("snap", True))
        self.sel = self.keys[0] if self.keys else None
        self.drag = None

        w = tk.Toplevel(app.root)
        self.win = w
        w.overrideredirect(True)
        w.geometry("%dx%d+%d+%d" % (self.mw, self.mh, self.mx, self.my))
        w.attributes("-topmost", True)
        try:
            w.attributes("-alpha", 0.9)
        except Exception:
            pass
        cv = tk.Canvas(w, bg="#0c0c12", highlightthickness=0, width=self.mw, height=self.mh)
        cv.pack(fill="both", expand=True)
        self.cv = cv
        self._imgs = {}
        self._specs = {sp["tk"]: sp for sp in app._specs(preview=True)}
        self._draw_grid()
        for k in self.keys:
            if not self._specs.get(k):
                continue
            self._make_img(k)
            x, y = self.pos[k]
            cv.create_image(x, y, image=self._imgs[k], anchor="nw", tags=("tile", "t_" + k))
        self.sel_rect = cv.create_rectangle(0, 0, 0, 0, outline=C_RED_HI, width=2, dash=(4, 3))
        self.handle = cv.create_rectangle(0, 0, 0, 0, fill=C_RED_HI, outline="#ffffff", width=1, tags="handle")
        self.size_lbl = cv.create_text(0, 0, text="", fill="#ffffff", font=(FONT_BODY, 9, "bold"), anchor="nw")
        self._mark_sel()
        cv.tag_bind("handle", "<ButtonPress-1>", self._handle_press)
        cv.tag_bind("handle", "<B1-Motion>", self._handle_move)
        cv.tag_bind("handle", "<ButtonRelease-1>", self._release)
        cv.tag_bind("handle", "<Enter>", lambda e: cv.config(cursor="size_nw_se"))
        cv.tag_bind("handle", "<Leave>", lambda e: cv.config(cursor="arrow"))
        cv.bind("<MouseWheel>", self._wheel)
        cv.bind("<Button-4>", lambda e: self._wheel(e, 120))
        cv.bind("<Button-5>", lambda e: self._wheel(e, -120))
        cv.tag_bind("tile", "<ButtonPress-1>", self._press)
        cv.tag_bind("tile", "<B1-Motion>", self._move)
        cv.tag_bind("tile", "<ButtonRelease-1>", self._release)
        cv.tag_bind("tile", "<Enter>", lambda e: cv.config(cursor="fleur"))
        cv.tag_bind("tile", "<Leave>", lambda e: cv.config(cursor="arrow"))
        self._build_toolbar()
        w.bind("<Escape>", lambda e: self.cancel())
        w.bind("<Return>", lambda e: self.done())
        for key, dx, dy in (("Left", -1, 0), ("Right", 1, 0), ("Up", 0, -1), ("Down", 0, 1)):
            w.bind("<%s>" % key, lambda e, a=dx, b=dy: self._nudge(a, b, 1))
            w.bind("<Shift-%s>" % key, lambda e, a=dx, b=dy: self._nudge(a, b, 10))
        w.after(50, lambda: (w.focus_force(), w.lift()))

    def _draw_grid(self):
        self.cv.delete("grid")
        if not self.snap:
            return
        col = "#1d1d27"
        for x in range(0, self.mw, self.SNAP * 4):
            self.cv.create_line(x, 0, x, self.mh, fill=col, tags="grid")
        for y in range(0, self.mh, self.SNAP * 4):
            self.cv.create_line(0, y, self.mw, y, fill=col, tags="grid")
        self.cv.tag_lower("grid")

    def _dim(self, k):
        return Renderer.tile_size(self.size.get(k, self.S), self.show_name)

    def _make_img(self, k):
        sz = self.size.get(k, self.S)
        big = self.app.renderer.tile(dict(self._specs[k]), sz, self.show_name, False)
        self._imgs[k] = ImageTk.PhotoImage(big.resize(self._dim(k), Image.LANCZOS))

    def _mark_sel(self):
        if self.sel in self.pos:
            x, y = self.pos[self.sel]
            tw, th = self._dim(self.sel)
            self.cv.coords(self.sel_rect, x - 3, y - 3, x + tw + 3, y + th + 3)
            self.cv.coords(self.handle, x + tw - 2, y + th - 2, x + tw + 8, y + th + 8)
            self.cv.coords(self.size_lbl, x, y + th + 6)
            self.cv.itemconfigure(self.size_lbl, text="%dpx" % self.size.get(self.sel, self.S))
        else:
            self.cv.coords(self.sel_rect, 0, 0, 0, 0)
            self.cv.coords(self.handle, 0, 0, 0, 0)
            self.cv.itemconfigure(self.size_lbl, text="")
        self.cv.tag_raise(self.sel_rect)
        self.cv.tag_raise(self.handle)
        self.cv.tag_raise(self.size_lbl)
        self.cv.tag_raise("barbg")

    def _place(self, k):
        x, y = self.pos[k]
        self.cv.coords("t_" + k, x, y)

    def _clamp(self, x, y, k=None):
        tw, th = self._dim(k) if k is not None else (self.tw, self.th)
        return (max(0, min(self.mw - tw, int(x))), max(0, min(self.mh - th, int(y))))

    def _resize(self, k, sz):
        sz = max(App.SIZE_MIN, min(App.SIZE_MAX, int(sz)))
        if k not in self.size or sz == self.size[k] or k not in self._imgs:
            return
        self.size[k] = sz
        self._make_img(k)
        self.cv.itemconfigure("t_" + k, image=self._imgs[k])
        self.pos[k] = list(self._clamp(*self.pos[k], k=k))
        self._place(k)
        self._mark_sel()

    def _wheel(self, e, delta=None):
        delta = e.delta if delta is None else delta
        k = None
        for item in reversed(self.cv.find_overlapping(e.x, e.y, e.x, e.y)):
            for t in self.cv.gettags(item):
                if t.startswith("t_"):
                    k = t[2:]
                    break
            if k:
                break
        if k is None:
            return
        self.sel = k
        self._resize(k, self.size[k] + (4 if delta > 0 else -4))

    def _handle_press(self, e):
        if self.sel in self.size:
            self.drag = dict(handle=True, key=self.sel, x0=e.x, y0=e.y, s0=self.size[self.sel])

    def _handle_move(self, e):
        d = self.drag
        if not d or not d.get("handle"):
            return
        tw0, _ = Renderer.tile_size(d["s0"], self.show_name)
        grow = ((e.x - d["x0"]) + (e.y - d["y0"])) / 2.0
        self._resize(d["key"], d["s0"] * (tw0 + grow) / max(1, tw0))

    def _snap(self, v):
        return int(round(v / self.SNAP) * self.SNAP) if self.snap else int(v)

    def _key_at(self):
        for t in self.cv.gettags("current"):
            if t.startswith("t_"):
                return t[2:]
        return None

    def _press(self, e):
        k = self._key_at()
        if k is None or (self.drag and self.drag.get("handle")):
            return
        self.sel = k
        group = bool(e.state & 0x0001)
        self.drag = dict(key=k, x0=e.x, y0=e.y, group=group,
                         start={kk: tuple(v) for kk, v in self.pos.items()})
        self.cv.tag_raise("t_" + k)
        self.cv.tag_raise("barbg")
        self._mark_sel()

    def _move(self, e):
        d = self.drag
        if not d:
            return
        if d.get("handle"):
            return
        dx, dy = e.x - d["x0"], e.y - d["y0"]
        if d["group"]:
            st = d["start"]
            dx = max(-min(p[0] for p in st.values()), min(min(self.mw - self._dim(k)[0] - p[0]
                                                              for k, p in st.items()), dx))
            dy = max(-min(p[1] for p in st.values()), min(min(self.mh - self._dim(k)[1] - p[1]
                                                              for k, p in st.items()), dy))
            sx, sy = d["start"][d["key"]]
            dx = self._snap(sx + dx) - sx
            dy = self._snap(sy + dy) - sy
            for k, (x, y) in d["start"].items():
                self.pos[k] = list(self._clamp(x + dx, y + dy, k=k))
                self._place(k)
        else:
            sx, sy = d["start"][d["key"]]
            self.pos[d["key"]] = list(self._clamp(self._snap(sx + dx), self._snap(sy + dy), k=d["key"]))
            self._place(d["key"])
        self._mark_sel()

    def _release(self, _e):
        self.drag = None

    def _nudge(self, dx, dy, step):
        if self.sel not in self.pos:
            return
        x, y = self.pos[self.sel]
        self.pos[self.sel] = list(self._clamp(x + dx * step, y + dy * step, k=self.sel))
        self._place(self.sel)
        self._mark_sel()

    def _arrange(self, cols):
        if not self.keys:
            return
        gap = max(3, self.S // 10)
        self.tw = max(self._dim(k)[0] for k in self.keys)
        self.th = max(self._dim(k)[1] for k in self.keys)
        x0 = min(p[0] for p in self.pos.values())
        y0 = min(p[1] for p in self.pos.values())
        n = len(self.keys)
        cols = max(1, min(cols, n))
        rows = (n + cols - 1) // cols
        x0 = min(x0, self.mw - cols * (self.tw + gap))
        y0 = min(y0, self.mh - rows * (self.th + gap))
        for i, k in enumerate(self.keys):
            r, c = divmod(i, cols)
            self.pos[k] = list(self._clamp(x0 + c * (self.tw + gap), y0 + r * (self.th + gap), k=k))
            self._place(k)
        self._mark_sel()

    def _fit(self):
        gap = max(3, self.S // 10)
        self.tw = max([self._dim(k)[0] for k in self.keys] or [self.tw])
        self.th = max([self._dim(k)[1] for k in self.keys] or [self.th])
        n = len(self.keys)
        rows = max(1, (self.mh - 40) // (self.th + gap))
        cols = max(1, -(-n // rows))
        rows = -(-n // cols)
        x0 = max(0, self.mw - cols * (self.tw + gap) - 24)
        y0 = max(0, (self.mh - rows * (self.th + gap)) // 2)
        for i, k in enumerate(self.keys):
            r, c = divmod(i, cols)
            self.pos[k] = list(self._clamp(x0 + c * (self.tw + gap), y0 + r * (self.th + gap), k=k))

    def tidy(self):
        if not self.keys:
            return
        dims = {k: self._dim(k) for k in self.keys}
        new = tidy_positions({k: tuple(self.pos[k]) for k in self.keys}, dims, max(3, self.S // 10))
        for k, (x, y) in new.items():
            self.pos[k] = list(self._clamp(x, y, k=k))
            self._place(k)
        self._mark_sel()

    def column(self):
        self._arrange(1)

    def row(self):
        self._arrange(len(self.keys))

    def grid(self):
        self._arrange(int(self.app.s["cols"]))

    def reset(self):
        for k in self.keys:
            self._resize(k, self.S)
        d = self.app.layout_positions(self.keys, default=True)
        for k in self.keys:
            self.pos[k] = list(d[k])
            self._place(k)
        self._mark_sel()

    def toggle_snap(self):
        self.snap = not self.snap
        self.snap_pill.set(text="Snap: on" if self.snap else "Snap: off")
        self._draw_grid()

    def _build_toolbar(self):
        bar = tk.Frame(self.cv, bg=C_PANEL, padx=8, pady=6)
        grip = tk.Label(bar, text="⠇⠇", bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 12, "bold"), cursor="fleur")
        grip.pack(side="left", padx=(0, 8))
        tk.Label(bar, text="Edit layout", bg=C_PANEL, fg=C_WHITE, font=(FONT_BODY, 11, "bold")).pack(side="left")
        tk.Label(bar, text="drag to move · scroll or drag the corner to resize · Shift+drag moves all", bg=C_PANEL, fg=C_DIM,
                 font=(FONT_BODY, 8)).pack(side="left", padx=(8, 14))
        for text, cmd in (("Tidy up", self.tidy), ("Column", self.column), ("Row", self.row), ("Grid", self.grid),
                          ("Reset", self.reset)):
            Pill(bar, text, command=cmd, h=30, bg=C_CARD, fg=C_WHITE, hover=_mix(C_CARD, C_WHITE, 0.12),
                 parent_bg=C_PANEL, font=(FONT_BODY, 9, "bold")).pack(side="left", padx=2)
        self.snap_pill = Pill(bar, "Snap: on" if self.snap else "Snap: off", command=self.toggle_snap, w=92, h=30,
                              bg=C_CARD, fg=C_WHITE, hover=_mix(C_CARD, C_WHITE, 0.12), parent_bg=C_PANEL,
                              font=(FONT_BODY, 9, "bold"))
        self.snap_pill.pack(side="left", padx=(2, 12))
        Pill(bar, "Cancel", command=self.cancel, h=30, bg=_mix(C_CARD, C_WHITE, 0.06), fg=C_MUTED,
             hover=_mix(C_CARD, C_WHITE, 0.14), parent_bg=C_PANEL, font=(FONT_BODY, 9, "bold")).pack(side="left", padx=2)
        Pill(bar, "Done", command=self.done, h=30, parent_bg=C_PANEL, font=(FONT_BODY, 9, "bold")).pack(side="left", padx=2)
        self.bar_win = self.cv.create_window(self.mw // 2, 18, window=bar, anchor="n")
        bar.bind("<Configure>", lambda e: self._bar_bg(), add="+")
        grip.bind("<ButtonPress-1>", lambda e: setattr(self, "_bar_drag", (e.x_root, e.y_root,
                                                                           *self.cv.coords(self.bar_win))))
        grip.bind("<B1-Motion>", self._bar_move)

    def _bar_move(self, e):
        x0, y0, bx, by = self._bar_drag
        self.cv.coords(self.bar_win, bx + e.x_root - x0, by + e.y_root - y0)
        self._bar_bg()

    def _bar_bg(self):
        self.cv.delete("barbg")
        bb = self.cv.bbox(self.bar_win)
        if not bb:
            return
        i = round_rect(self.cv, bb[0] - 5, bb[1] - 5, bb[2] + 5, bb[3] + 5, 12, fill=C_PANEL, outline=C_LINE, width=1)
        self.cv.addtag_withtag("barbg", i)
        self.cv.tag_raise("barbg")

    def done(self):
        L = self.app.s["layout"]
        L["pos"] = {k: [int(v[0]), int(v[1])] for k, v in self.pos.items()}
        sizes = dict(L.get("size") or {})
        for k, v in self.size.items():
            if v == self.S:
                sizes.pop(k, None)
            else:
                sizes[k] = int(v)
        L["size"] = sizes
        L["mode"] = "custom"
        L["snap"] = self.snap
        self.app.save_soon()
        self._close(True)

    def cancel(self):
        self._close(False)

    def _close(self, saved):
        try:
            self.win.destroy()
        except Exception:
            pass
        self.on_close(saved)


class App:
    TILE_ORDER = ["precision", "precise_marks", "inspire", "baby_love", "haste", "melody", "focus", "red_boost",
                  "red_petal", "pink_petal",
                  "_morph0", "_morph1", "_morph2", "_morph3", "_morph4", "_morph5", "_morph6", "field_boost", "super_smoothie",
                  "flame_fuel", "x_flame", "scorching_star", "dark_heat", "field_corruption"]

    def __init__(self):
        load_fonts()
        self.s = load_settings()
        self.enabled = {b["id"]: True for b in BUFFS}
        self.enabled.update({m["id"]: True for m in MORPHS})
        saved = self.s.get("enabled")
        if isinstance(saved, dict):
            self.enabled.update({k: bool(v) for k, v in saved.items() if k in self.enabled})
        for k in HIDDEN_IDS:
            self.enabled[k] = True
        self.s["fps"] = max(4, min(MAX_FPS, int(self.s.get("fps", 10))))
        self.s["morph_tiles"] = max(1, min(MAX_MORPH_TILES, int(self.s.get("morph_tiles", 3))))
        lay = self.s.setdefault("layout", {})
        old_morphs = ["_morph%d" % i for i in range(MAX_MORPH_TILES, 7)]
        if any(k in (lay.get("pos") or {}) for k in old_morphs):
            lay["pos"] = {}
            lay["size"] = {k: v for k, v in (lay.get("size") or {}).items() if k not in old_morphs}
        Renderer.STYLE = self.s.get("tile_style", "classic") if self.s.get("tile_style") in ("classic", "ring", "square") else "classic"
        Renderer.SHOW_TIMER = bool(self.s.get("show_timer", True))
        Renderer.WARN_TINT = bool(self.s.get("warn_tint", True))
        self.tracking = True
        self.q = queue.Queue()
        self.state = {}
        self.debug = []
        self.roblox_found = False
        self.blink = False
        self.preview = False
        self._save_after = None

        self.s["theme"] = themes.picker_name(self.s.get("theme", "Red"))
        apply_theme(self.s["theme"])
        self.root = tk.Tk()
        try:
            self.root.tk.call("tk", "scaling", 96 / 72.0)
        except tk.TclError:
            pass
        self.root.title("%s %s  -  %s" % (APP_NAME, VERSION, WATERMARK))
        self.root.configure(bg=C_FRAME)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        win = self.s.get("win")
        if isinstance(win, list) and len(win) == 4 and -50 < win[0] < sw - 100 and -20 < win[1] < sh - 100:
            ww = max(MIN_W, min(sw, int(win[2] or MENU_W)))
            wh = max(MIN_H, min(sh, int(win[3] or MENU_H)))
            self.root.geometry("%dx%d+%d+%d" % (ww, wh, win[0], win[1]))
        else:
            self.root.geometry("%dx%d+120+60" % (MENU_W, MENU_H))
        self.root.resizable(False, False)
        self.root.overrideredirect(True)
        self.root.bind("<Map>", self._on_map)
        self.root.after(30, self._fix_taskbar)
        try:
            ico = ImageTk.PhotoImage(Image.open(os.path.join(ASSETS, "icons", "phlox_logo.png")).resize((64, 64)))
            self.root.iconphoto(True, ico)
            try:
                self.root.iconbitmap(default=os.path.join(ASSETS, "Phlox.ico"))
            except Exception:
                pass
            self._ico = ico
        except Exception:
            pass
        self.root.attributes("-topmost", bool(self.s["menu_on_top"]))
        self.renderer = Renderer(ASSETS)
        self.renderer.set_theme(self.s["theme"])
        self.icon_imgs = {}
        self.shell = None
        self.boost = Boost()
        self.history = History(BOOSTS_FILE)
        self.boost_view = None
        self.boost_pick = None
        self.boost_sort = "new"
        self._xf_pop = None
        self._xf_said = True
        self.macro = BoostMacro(self._macro_settings, self._coconut_need)
        self.macro.gate = self._macro_gate
        self.macro.always_on = bool(self.s.get("keep_pressing", False))
        self.macro.start()
        self.editor = None
        self._mon_t = 0.0
        self._mon_cache = (0, 0, 1920, 1080)
        self.hotkey = None
        self.scanner = None
        self.updater = Updater(VERSION)
        self._update_go = False
        self._update_next = time.time() + 4.0 if self.s.get("auto_update", True) else float("inf")
        self._build_menu()
        self._build_edge()
        self._build_overlay()
        self.lineup = None
        self._lu_was_ready = False
        self._lu_voice_t = 0.0
        self._build_banner()

        self.voice = Voice()
        self._apply_voice()
        self.voice.start()
        threading.Thread(target=ensure_voices_dir, daemon=True).start()
        self._start_hotkey()
        self.scanner = Scanner(self)
        self.scanner.start()

        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.root.after(50, self._tick)
        self.root.after(500, self._blink)
        self._tour_step = None
        if not self.s.get("tour_done"):
            self.root.after(700, self.start_tour)

    def enabled_ids(self):
        return [k for k, v in self.enabled.items() if v]

    def save_soon(self):
        if self._save_after:
            self.root.after_cancel(self._save_after)
        self._save_after = self.root.after(600, lambda: save_settings(self.s))

    def icon_small(self, key, size=34):
        k = (key, size)
        if k not in self.icon_imgs:
            p = os.path.join(ASSETS, "icons", key + ".png")
            src = Image.open(p).convert("RGBA")
            base = Image.new("RGBA", src.size, C_CARD)
            base.alpha_composite(src)
            im = base.convert("RGB").resize((size, size), Image.LANCZOS)
            self.icon_imgs[k] = ImageTk.PhotoImage(im)
        return self.icon_imgs[k]

    TABS = [("Home", None), None, ("Indicators", None), ("Lineup", None), ("Boosts", "NEW"), None, ("Layout", None), None,
            ("Hotbar", None), None, ("Settings", None)]
    TAB_ICONS = {"Home": "home", "Indicators": "bolt", "Lineup": "target", "Layout": "layout-grid",
                 "Hotbar": "keyboard", "Settings": "settings", "Boosts": "chart-bar"}

    def _decor_img(self, i, size):
        im = ImageTk.PhotoImage(decor.sprite(self.s.get("theme", "Classic Red"), i, size))
        self._decor_refs.append(im)
        return im

    def _flower(self, size, angle=14, alpha=1.0, bg=None):
        try:
            src = Image.open(os.path.join(ASSETS, "icons", "phlox_flower.png")).convert("RGBA")
        except Exception:
            src = Image.open(os.path.join(ASSETS, "icons", "phlox_logo.png")).convert("RGBA")
        im = src.rotate(-angle, resample=Image.BICUBIC, expand=True)
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        s = max(im.size)
        sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
        im = sq.resize((size, size), Image.LANCZOS)
        if size <= 48:
            from PIL import ImageFilter
            im = im.filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=0))
        if bg is not None:
            base = Image.new("RGBA", im.size, ImageColor.getrgb(bg) + (255,))
            a = im.getchannel("A").point(lambda v: int(v * alpha))
            im.putalpha(a)
            base.alpha_composite(im)
            im = base.convert("RGB")
        return ImageTk.PhotoImage(im)

    def _build_menu(self, tab="Home"):
        self._decor_refs = []
        self.root.configure(bg=C_LINE)
        self.shell = tk.Frame(self.root, bg=C_PANEL)
        self.shell.pack(fill="both", expand=True, padx=1, pady=1)
        r = self.shell
        self._build_titlebar(r)
        main = tk.Frame(r, bg=C_PANEL)
        main.pack(fill="both", expand=True)
        self.C_SIDE = _mix(C_PANEL, C_TITLE_BG, 0.55)
        side = tk.Frame(main, bg=self.C_SIDE, width=150)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Frame(main, bg=C_LINE, width=1).pack(side="left", fill="y")
        self.tab_btns = {}
        self.pages = {}
        self._scrollers = {}
        try:
            self.root.bind_all("<MouseWheel>", self._on_wheel)
        except Exception:
            pass
        self._tab_open = None
        tk.Frame(side, bg=self.C_SIDE, height=8).pack(fill="x")
        for t in self.TABS:
            if t is None:
                tk.Frame(side, bg=_mix(self.C_SIDE, C_LINE, 0.8), height=1).pack(fill="x", padx=16, pady=5)
                continue
            name, tag = t
            cv = tk.Canvas(side, height=32, bg=self.C_SIDE, highlightthickness=0, cursor="hand2")
            cv.pack(fill="x", padx=8, pady=1)
            cv.bind("<Button-1>", lambda e, n=name: self.show_tab(n))
            cv.bind("<Enter>", lambda e, n=name: self._tab_hover(n, True))
            cv.bind("<Leave>", lambda e, n=name: self._tab_hover(n, False))
            cv.bind("<Configure>", lambda e, n=name: self._draw_tab(n))
            self.tab_btns[name] = dict(cv=cv, tag=tag, hover=False)
        self.hint = tk.Label(side, text="", bg=self.C_SIDE, fg=C_MUTED, font=(FONT_BODY, 8), wraplength=128,
                             justify="left", anchor="w")
        self.hint.pack(side="bottom", fill="x", padx=12, pady=(0, 10))

        body = tk.Frame(main, bg=C_PANEL)
        body.pack(side="left", fill="both", expand=True)
        for t in self.TABS:
            if t:
                self.pages[t[0]] = tk.Frame(body, bg=C_PANEL)
        self._build_home_page(self.pages["Home"])
        self._build_indicators_page(self.pages["Indicators"])
        self._build_lineup_page(self.pages["Lineup"])
        self._build_boosts_page(self.pages["Boosts"])
        self._build_layout_page(self.pages["Layout"])
        self._build_hotbar_page(self.pages["Hotbar"])
        self._build_settings_page(self.pages["Settings"])
        self.show_tab(tab if tab in self.pages else "Home")
        self._build_grip()
        self._warm_list = [n for n in self.pages if n != self._tab_open]
        self.root.after(60, self._prewarm)

    def _prewarm(self):
        todo = getattr(self, "_warm_list", None)
        if not todo:
            return
        name = todo.pop(0)
        try:
            pg = self.pages.get(name)
            if pg is not None and pg.winfo_exists():
                self._place_page(name)
                top = self.pages.get(self._tab_open)
                if top is not None:
                    top.tkraise()
                pg.update_idletasks()
        except tk.TclError:
            pass
        self.root.after(25, self._prewarm)

    def _draw_tab(self, name):
        b = self.tab_btns[name]
        cv = b["cv"]
        cv.delete("all")
        w = max(cv.winfo_width(), 100)
        on = self._tab_open == name
        if on:
            round_rect(cv, 0, 1, w, 31, 8, fill=_mix(self.C_SIDE, C_RED, 0.22))
            cv.create_rectangle(0, 7, 3, 25, fill=C_RED, outline="")
        elif b["hover"]:
            round_rect(cv, 0, 1, w, 31, 8, fill=_mix(self.C_SIDE, C_WHITE, 0.06))
        col = C_WHITE if on else (C_MUTED if b["hover"] else C_DIM)
        ic = ui_icon(self.TAB_ICONS.get(name, "dots"), 16, C_RED_HI if on else col)
        b["img"] = ic
        cv.create_image(14, 16, image=ic, anchor="w")
        cv.create_text(39, 16, text=name, anchor="w", fill=col, font=(FONT_BODY, 10, "bold" if on else "normal"))
        if b["tag"]:
            f = (FONT_BODY, 7, "bold")
            tw = tk.font.Font(font=f).measure(b["tag"]) + 10
            round_rect(cv, w - tw - 6, 9, w - 6, 23, 4, fill=_mix(self.C_SIDE, C_YELLOW, 0.2))
            cv.create_text(w - 6 - tw / 2, 16, text=b["tag"], fill=C_YELLOW, font=f)

    def _tab_hover(self, name, on):
        self.tab_btns[name]["hover"] = on
        self._draw_tab(name)

    def _place_page(self, name):
        pg = self.pages[name]
        if not getattr(pg, "_placed", False):
            right = 16 if name == "Home" else 8
            pg.place(x=16, y=12, relwidth=1.0, relheight=1.0, width=-(16 + right), height=-22)
            pg._placed = True
        return pg

    def show_tab(self, name):
        pg = self._place_page(name)
        pg.tkraise()
        self._tab_open = name
        for n in self.tab_btns:
            self._draw_tab(n)

    def _card_box(self, parent, pady=(0, 0), fill=None, outline=None, bg=None):
        card = RoundCard(parent, fill=fill, outline=outline, bg=bg)
        card.pack(fill="x", pady=pady)
        return card.inner

    def _head(self, parent, text, reset=None, top=12):
        h = tk.Frame(parent, bg=C_PANEL)
        h.pack(fill="x", pady=(top, 5))
        tk.Label(h, text=text, bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8, "bold")).pack(side="left", padx=2)
        if reset:
            lb = tk.Label(h, text="Reset", bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8, "underline"), cursor="hand2")
            lb.pack(side="right", padx=4)
            lb.bind("<Button-1>", lambda e: reset())
        return h

    def _row(self, box, last=False, h=34):
        outer = tk.Frame(box, bg=C_CARD)
        outer.pack(fill="x")
        r = tk.Frame(outer, bg=C_CARD, padx=12)
        r.pack(fill="x")
        tk.Frame(r, bg=C_CARD, height=h, width=1).pack(side="left")
        if not last:
            tk.Frame(outer, bg=_mix(C_CARD, C_LINE, 0.7), height=1).pack(fill="x", padx=8)
        r.bind("<Enter>", lambda e, w=r: self._row_hover(w, True), add="+")
        r.bind("<Leave>", lambda e, w=r: self.root.after(15, lambda: self._row_hover_check(w)), add="+")
        return r

    C_ROW_HOVER = None

    def _row_hover(self, r, on):
        hov = _mix(C_CARD, C_WHITE, 0.045)
        if getattr(r, "_hov", False) == on:
            return
        r._hov = on
        old, new = (C_CARD, hov) if on else (hov, C_CARD)

        def paint(w):
            try:
                if str(w.cget("bg")).lower() == old.lower():
                    w.config(bg=new)
            except tk.TclError:
                pass
            if isinstance(w, tk.Frame):
                for ch in w.winfo_children():
                    paint(ch)
        paint(r)

    def _row_hover_check(self, r):
        try:
            x, y = r.winfo_pointerxy()
            w = r.winfo_containing(x, y)
        except (tk.TclError, KeyError):
            w = None
        while w is not None and w is not r:
            w = getattr(w, "master", None)
        if w is None:
            self._row_hover(r, False)

    def _label(self, parent, text, sub=None, bg=None):
        bg = C_CARD if bg is None else bg
        f = tk.Frame(parent, bg=bg)
        f.pack(side="left", fill="x", expand=True, pady=5)
        lbl = tk.Label(f, text=text, bg=bg, fg=C_WHITE, font=(FONT_BODY, 10), anchor="w")
        lbl.pack(fill="x")
        sl = None
        if sub:
            sl = tk.Label(f, text=sub, bg=bg, fg=C_DIM, font=(FONT_BODY, 8), anchor="w")
            sl.pack(fill="x")
        return f, lbl, sl

    def _numbox(self, parent, value, on_set, width=5, bg=None):
        bg = C_CARD if bg is None else bg
        var = tk.StringVar(value=value)
        box = RoundEntry(parent, var, width, bg)
        ent = box.ent
        ent.bind("<KeyRelease>", lambda e: on_set(var, False))
        ent.bind("<FocusOut>", lambda e: on_set(var, True), add="+")
        ent.bind("<Return>", lambda e: (on_set(var, True), self.root.focus_set()))
        return box, var

    def _seg(self, parent, options, value, command, bg=None, w=None, small=False):
        bg = C_CARD if bg is None else bg
        f = (FONT_BODY, 8 if small else 9, "bold")
        fnt = tk.font.Font(font=f)
        widths = [w or (fnt.measure(str(o)) + (7 if small else 18)) for o in options]
        W, H = sum(widths) + 2, 24
        cv = tk.Canvas(parent, width=W, height=H, bg=bg, highlightthickness=0, cursor="hand2")
        state = {"v": value, "dim": False}

        def draw():
            cv.delete("all")
            dim = state["dim"]
            round_rect(cv, 0, 0, W, H, 7, fill=C_INPUT, outline=C_INPUT_LINE, width=1)
            x = 1
            for o, ww in zip(options, widths):
                on = o == state["v"]
                if on:
                    round_rect(cv, x + 1, 2, x + ww - 1, H - 2, 6,
                               fill=_mix(C_INPUT, C_DIM, 0.45) if dim else C_RED)
                col = (C_INPUT if dim else C_ON) if on else (_mix(C_INPUT, C_DIM, 0.6) if dim else C_MUTED)
                cv.create_text(x + ww / 2, H / 2, text=str(o), fill=col, font=f)
                x += ww

        def set_dim(v):
            state["dim"] = bool(v)
            cv.config(cursor="arrow" if v else "hand2")
            draw()

        def click(e):
            if state["dim"]:
                return
            x = 1
            for o, ww in zip(options, widths):
                if x <= e.x < x + ww:
                    if o != state["v"]:
                        state["v"] = o
                        draw()
                        command(o)
                    return
                x += ww
        cv.bind("<Button-1>", click)
        cv.set_value = lambda v: (state.__setitem__("v", v), draw())
        cv.set_dim = set_dim
        draw()
        return cv

    def _tick_box(self, parent, value, command, bg=None):
        bg = C_CARD if bg is None else bg
        cv = tk.Canvas(parent, width=20, height=20, bg=bg, highlightthickness=0, cursor="hand2")
        state = {"v": bool(value)}

        def draw():
            cv.delete("all")
            if state["v"]:
                round_rect(cv, 2, 2, 18, 18, 4, fill=C_RED)
                cv.create_line(6, 10, 9, 13, 14, 7, fill=C_ON, width=2, capstyle="round", joinstyle="round")
            else:
                round_rect(cv, 2, 2, 18, 18, 4, fill=bg, outline=_mix(C_CARD, C_WHITE, 0.3), width=1.5)

        def click(_e=None):
            state["v"] = not state["v"]
            draw()
            command(state["v"])
        cv.bind("<Button-1>", click)
        draw()
        return cv

    def _speaker(self, parent, on, command, bg=None):
        bg = C_CARD if bg is None else bg
        cv = tk.Canvas(parent, width=26, height=22, bg=bg, highlightthickness=0, cursor="hand2")
        state = {"v": bool(on), "h": False}

        def draw():
            cv.delete("all")
            if state["h"]:
                round_rect(cv, 0, 0, 26, 22, 6, fill=_mix(bg, C_WHITE, 0.08))
            col = C_RED_HI if state["v"] else C_DIM
            img = ui_icon("volume" if state["v"] else "volume-off", 18, col)
            state["img"] = img
            cv.create_image(13, 11, image=img)

        def click(_e=None):
            state["v"] = not state["v"]
            draw()
            command(state["v"])
        cv.bind("<Button-1>", click)
        cv.bind("<Enter>", lambda e: (state.__setitem__("h", True), draw()))
        cv.bind("<Leave>", lambda e: (state.__setitem__("h", False), draw()))
        draw()
        return cv

    def _build_titlebar(self, parent):
        bar = tk.Canvas(parent, height=50, bg=C_TITLE_BG, highlightthickness=0)
        bar.pack(fill="x")
        self.titlebar = bar
        try:
            self._tb_icon = self._flower(30)
        except Exception:
            self._tb_icon = None

        def draw(_e=None):
            bar.delete("all")
            w = max(bar.winfo_width(), 400)
            if self._tb_icon:
                bar.create_image(28, 25, image=self._tb_icon)
            fh = (FONT_HEAVY, 14)
            bar.create_text(50, 19, text=APP_NAME, anchor="w", fill=C_WHITE, font=fh)
            nx = 50 + tk.font.Font(font=fh).measure(APP_NAME) + 6
            bar.create_text(nx, 21, text=VERSION, anchor="w", fill=C_RED_HI, font=(FONT_BODY, 8, "bold"))
            bar.create_text(50, 36, text=CREDIT, anchor="w", fill=C_DIM, font=(FONT_BODY, 8))
            bar.create_line(0, 49, w, 49, fill=C_LINE)
            x = w - 250
            for tag, label in (("dot_track", "Track"), ("dot_macro", "Macro")):
                bar.create_oval(x, 21, x + 8, 29, fill=C_DIM, outline="", tags=tag)
                bar.create_text(x + 12, 25, text=label, anchor="w", fill=C_DIM, font=(FONT_BODY, 8))
                x += 58
            self._tb_imgs = []
            for tag, cx in (("pin", w - 110), ("min", w - 72), ("close", w - 30)):
                bar.create_rectangle(cx - 17, 9, cx + 17, 41, fill=C_TITLE_BG, outline="", tags=(tag, tag + "bg"))
                name = {"pin": "pin", "min": "minus", "close": "x"}[tag]
                on = tag == "pin" and bool(self.s.get("menu_on_top"))
                img = ui_icon(name, 18, C_RED_HI if on else C_MUTED)
                self._tb_imgs.append(img)
                bar.create_image(cx, 25, image=img, tags=tag)
                bar.tag_bind(tag, "<Enter>", lambda e, t=tag: bar.itemconfigure(
                    t + "bg", fill=C_RED if t == "close" else _mix(C_TITLE_BG, C_WHITE, 0.08)))
                bar.tag_bind(tag, "<Leave>", lambda e, t=tag: bar.itemconfigure(t + "bg", fill=C_TITLE_BG))
            bar.tag_bind("pin", "<ButtonRelease-1>", lambda e: self._toggle_pin())
            bar.tag_bind("min", "<ButtonRelease-1>", lambda e: self._minimize())
            bar.tag_bind("close", "<ButtonRelease-1>", lambda e: self.quit())
            self._paint_dots(force=True)

        self._tb_draw = draw
        bar.bind("<Configure>", draw)
        bar.bind("<ButtonPress-1>", self._drag_start)
        bar.bind("<B1-Motion>", self._drag_move)
        bar.bind("<ButtonRelease-1>", lambda e: self._remember_window())

    def _paint_dots(self, force=False):
        key = (self.tracking, self.macro.running, self.macro.waiting)
        if not force and key == getattr(self, "_dots_seen", None):
            return
        self._dots_seen = key
        try:
            self.titlebar.itemconfigure("dot_track", fill=C_GREEN if self.tracking else C_DIM)
            self.titlebar.itemconfigure("dot_macro", fill=(C_YELLOW if self.macro.waiting else C_GREEN)
                                        if self.macro.running else C_DIM)
        except tk.TclError:
            pass

    def _toggle_pin(self):
        v = not bool(self.s.get("menu_on_top"))
        self.s["menu_on_top"] = v
        self.root.attributes("-topmost", v)
        self.save_soon()
        self._tb_draw()
        self.hint.config(text="menu stays on top" if v else "menu no longer on top")

    def _drag_start(self, e):
        w = self.titlebar.winfo_width()
        if e.x > w - 130:
            self._drag = None
            return
        self._drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def _drag_move(self, e):
        if getattr(self, "_drag", None):
            self.root.geometry("+%d+%d" % (e.x_root - self._drag[0], e.y_root - self._drag[1]))

    def _build_grip(self):
        g = tk.Canvas(self.shell, width=18, height=18, bg=C_PANEL, highlightthickness=0, cursor="size_nw_se")
        for i in range(3):
            o = 5 + i * 4
            g.create_line(17, o, o, 17, fill=C_DIM, width=1)
        g.place(relx=1.0, rely=1.0, x=-3, y=-3, anchor="se")
        g.bind("<ButtonPress-1>", self._grip_press)
        g.bind("<B1-Motion>", self._grip_move)
        g.bind("<ButtonRelease-1>", self._grip_release)
        self.grip = g

    def _grip_press(self, e):
        self._grip = (e.x_root, e.y_root, self.root.winfo_width(), self.root.winfo_height())

    def _grip_move(self, e):
        st = getattr(self, "_grip", None)
        if not st:
            return
        x, y, w, h = st
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        nw = max(MIN_W, min(sw, w + e.x_root - x))
        nh = max(MIN_H, min(sh, h + e.y_root - y))
        self.root.geometry("%dx%d" % (nw, nh))
        if not getattr(self, "_shape_job", None):
            self._shape_job = self.root.after(40, self._reshape)

    def _reshape(self):
        self._shape_job = None
        self._apply_shape()

    def _grip_release(self, e):
        self._grip = None
        self.root.after(10, self._apply_shape)
        self._remember_window()

    def _remember_window(self):
        try:
            if self.root.state() == "normal":
                self.s["win"] = [self.root.winfo_x(), self.root.winfo_y(),
                                 self.root.winfo_width(), self.root.winfo_height()]
                self.save_soon()
        except tk.TclError:
            pass

    def _fix_taskbar(self):
        try:
            hwnd = user32.GetParent(self.root.winfo_id())
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | 0x00040000
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            ws = user32.GetWindowLongW(hwnd, -16)
            user32.SetWindowLongW(hwnd, -16, ws | 0x00020000)
            self.root.withdraw()
            self.root.after(10, self._show_focused)
        except Exception:
            pass

    EDGE_R = 12

    def _build_edge(self):
        self.edge = None
        try:
            self.edge_painter = LayeredPainter()
        except Exception:
            return
        e = tk.Toplevel(self.root)
        e.overrideredirect(True)
        e.configure(bg="#010101")
        e.geometry("1x1+-200+-200")
        e.withdraw()
        self.edge = e
        self.edge_hwnd = None
        self._edge_img = None
        self._edge_shown = False
        self.root.bind("<Configure>", self._edge_follow, add="+")

    def _edge_picture(self, w, h):
        k = getattr(self, "_edge_img", None)
        if k is not None and k[0] == (w, h):
            return k[1]
        S, R = 4, self.EDGE_R
        im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=R * S,
                                             outline=ImageColor.getrgb(C_LINE) + (255,), width=int(2.5 * S))
        im = im.resize((w, h), Image.LANCZOS)
        self._edge_img = ((w, h), im)
        return im

    def _apply_shape(self):
        if getattr(self, "edge", None) is None:
            return
        try:
            hwnd = user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            w, h = self.root.winfo_width(), self.root.winfo_height()
            if w < 50 or not hwnd:
                return
            R = self.EDGE_R - 1
            rgn = gdi32.CreateRoundRectRgn(1, 1, w, h, 2 * R, 2 * R)
            user32.SetWindowRgn(hwnd, rgn, True)
            self.edge.deiconify()
            self.edge.update_idletasks()
            ehwnd = user32.GetParent(self.edge.winfo_id()) or self.edge.winfo_id()
            style = user32.GetWindowLongW(ehwnd, GWL_EXSTYLE)
            style = (style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE) & ~WS_EX_TOPMOST
            user32.SetWindowLongW(ehwnd, GWL_EXSTYLE, style)
            setp = getattr(user32, "SetWindowLongPtrW", None) or user32.SetWindowLongW
            setp(ehwnd, -8, hwnd)
            self.edge_hwnd = ehwnd
            self._edge_shown = True
            self._edge_follow()
        except Exception:
            traceback.print_exc()

    def _edge_follow(self, _e=None, alpha=None):
        if _e is not None and _e.widget is not self.root:
            return
        if not getattr(self, "edge_hwnd", None) or not self._edge_shown:
            return
        try:
            a = float(self.root.attributes("-alpha")) if alpha is None else alpha
            w, h = self.root.winfo_width(), self.root.winfo_height()
            self.edge_painter.paint(self.edge_hwnd, self._edge_picture(w, h), self.root.winfo_x(),
                                    self.root.winfo_y(), int(255 * a), keep=True)
        except Exception:
            pass

    ANIM_SLIDE = 22

    def _animate(self, a0, a1, dy0, dy1, ms, done=None):
        if getattr(self, "_anim_job", None):
            try:
                self.root.after_cancel(self._anim_job)
            except Exception:
                pass
        if getattr(self, "_anim_base", None) is None:
            self._anim_base = (self.root.winfo_x(), self.root.winfo_y())
        bx, by = self._anim_base
        t0 = time.perf_counter()

        def step():
            t = min(1.0, (time.perf_counter() - t0) * 1000.0 / ms)
            e = 1 - (1 - t) ** 3
            try:
                al = a0 + (a1 - a0) * e
                self.root.attributes("-alpha", al)
                self.root.geometry("+%d+%d" % (bx, by + int(round(dy0 + (dy1 - dy0) * e))))
                self.root.update_idletasks()
                self._edge_follow(alpha=al)
            except tk.TclError:
                return
            if t < 1.0:
                self._anim_job = self.root.after(12, step)
            else:
                self._anim_job = None
                try:
                    self.root.geometry("+%d+%d" % (bx, by))
                except tk.TclError:
                    pass
                self._anim_base = None
                if done:
                    done()
        step()

    def _show_focused(self):
        try:
            self.root.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
        self.root.deiconify()
        self.root.update_idletasks()
        self._apply_shape()
        self._animate(0.0, 1.0, self.ANIM_SLIDE, 0, 240)
        try:
            self.root.lift()
            self.root.focus_force()
            if not self.s.get("menu_on_top"):
                self.root.attributes("-topmost", True)
                self.root.after(300, lambda: self.root.attributes("-topmost", bool(self.s.get("menu_on_top"))))
        except tk.TclError:
            pass

    def _minimize(self):
        if getattr(self, "_anim_job", None):
            return
        self._animate(1.0, 0.0, 0, 0, 150, self._minimize_now)

    def _minimize_now(self):
        try:
            hwnd = user32.GetParent(self.root.winfo_id())
            if hwnd:
                try:
                    self.root.attributes("-alpha", 0.0)
                    self._hidden_for_min = True
                except tk.TclError:
                    pass
                self._min_direct = True
                try:
                    user32.ShowWindow(hwnd, 6)
                finally:
                    self._min_direct = False
                return
        except Exception:
            pass
        self.root.attributes("-alpha", 1.0)
        self.root.overrideredirect(False)
        self.root.iconify()

    def _reveal_check(self):
        if not getattr(self, "_hidden_for_min", False):
            return
        try:
            hwnd = user32.GetParent(self.root.winfo_id())
            if hwnd and user32.IsIconic(hwnd):
                self._shown_since = None
                return
            now = time.time()
            if getattr(self, "_shown_since", None) is None:
                self._shown_since = now
                self.root.update_idletasks()
                return
            if now - self._shown_since >= 0.08:
                self.root.update_idletasks()
                self._hidden_for_min = False
                self._shown_since = None
                self.root.attributes("-alpha", 1.0)
                self._edge_follow(alpha=1.0)
        except Exception:
            self._hidden_for_min = False
            try:
                self.root.attributes("-alpha", 1.0)
            except Exception:
                pass

    def _on_map(self, e):
        if e.widget is self.root and self.root.state() == "normal" and not self.root.overrideredirect():
            self.root.overrideredirect(True)
            self.root.after(10, self._fix_taskbar)

    def _set_theme(self, name):
        if name == self.s.get("theme"):
            return
        self.s["theme"] = name
        self.save_soon()
        self.root.after(30, lambda: self._rebuild(name))

    def _rebuild(self, name=None):
        name = themes.picker_name(name or self.s.get("theme", "Red"))
        self.s["theme"] = name
        cur = self._tab_open or "Home"
        apply_theme(name)
        self.renderer.set_theme(name)
        self.icon_imgs = {}
        try:
            self.root.unbind_all("<MouseWheel>")
        except Exception:
            pass
        self.shell.destroy()
        self._tour_win = None
        self._build_menu(tab=cur)
        if getattr(self, "_tour_step", None) is not None:
            self._tour_show()
        try:
            self._apply_shape()
        except Exception:
            pass
        self._paint_status()
        self._macro_seen = None
        self._home_seen = None
        self._card_seen = None

    def _tour_steps(self):
        hk = self.s["hotkey"]["label"]
        mk = self.s["macro"]["hotkey"]["label"]
        return [
            (None, "Welcome to Phlox",
             "Phlox reads the buff icons at the top of Roblox and shows your timers on screen. "
             "Quick tour? It takes about 30 seconds."),
            ("Home", "Home",
             "Press %s to start or stop tracking. If something's wrong (like Roblox not being found) "
             "it shows up here with a fix." % hk),
            ("Indicators", "Indicators",
             "Tick the buffs you want to see. You can set when each one warns you and whether it talks."),
            ("Lineup", "Lineup",
             "Pick what your lineup needs and Phlox tells you when it's ready to go for smiley."),
            ("Boosts", "Boosts",
             "Press Start boost before you go, then End boost when you're done. You get your honey made, "
             "honey per minute, buff uptime and scorch stats, and every boost is saved here."),
            ("Layout", "Layout",
             "Edit layout lets you drag your tiles anywhere. Tidy up snaps them back into a clean grid. "
             "Size goes from 20px to 150px."),
            ("Hotbar", "Hotbar",
             "The macro keeps pressing your hotbar slots for you. %s starts and stops it." % mk),
            ("Settings", "Settings",
             "Themes, hotkeys, voice packs and presets live here. If something looks off, save a report "
             "and send it in the Discord."),
            ("Home", "You're all set",
             "Open Roblox and press %s. You can replay this tour from Settings." % hk),
        ]

    def start_tour(self):
        self._tour_step = 0
        self._tour_show()

    def _tour_end(self):
        self._tour_step = None
        self.s["tour_done"] = True
        save_settings(self.s)
        w = getattr(self, "_tour_win", None)
        if w is not None:
            try:
                w.destroy()
            except tk.TclError:
                pass
        self._tour_win = None

    def _tour_go(self, d):
        if getattr(self, "_tour_step", None) is None:
            return
        steps = self._tour_steps()
        self._tour_step = (self._tour_step or 0) + d
        if self._tour_step >= len(steps):
            self._tour_end()
            return
        self._tour_show()

    def _tour_show(self):
        steps = self._tour_steps()
        i = getattr(self, "_tour_step", None)
        if i is None:
            return
        i = max(0, min(len(steps) - 1, i))
        tab, title, text = steps[i]
        if tab:
            self.show_tab(tab)
        old = getattr(self, "_tour_win", None)
        if old is not None:
            try:
                old.destroy()
            except tk.TclError:
                pass
        fill = _mix(C_PANEL, C_WHITE, 0.06)
        rc = RoundCard(self.shell, fill=fill, outline=C_RED, bg=C_PANEL, r=12, width=2)
        card = tk.Frame(rc.inner, bg=fill, padx=12, pady=6)
        card.pack(fill="both")
        self._tour_win = rc
        top = tk.Frame(card, bg=fill)
        top.pack(fill="x")
        tk.Label(top, text=title, bg=fill, fg=C_WHITE, font=(FONT_HEAVY, 13), anchor="w").pack(side="left")
        if 0 < i < len(steps) - 1:
            tk.Label(top, text="%d / %d" % (i, len(steps) - 2), bg=fill, fg=C_DIM,
                     font=(FONT_BODY, 8, "bold")).pack(side="right")
        tk.Label(card, text=text, bg=fill, fg=C_MUTED, font=(FONT_BODY, 9), anchor="w", justify="left",
                 wraplength=330).pack(fill="x", pady=(6, 10))
        bar = tk.Frame(card, bg=fill)
        bar.pack(fill="x")
        last = i == len(steps) - 1
        if not last:
            sk = tk.Label(bar, text="Skip tour", bg=fill, fg=C_DIM, font=(FONT_BODY, 8, "underline"), cursor="hand2")
            sk.pack(side="left")
            sk.bind("<Button-1>", lambda e: self._tour_end())
        Pill(bar, "Done" if last else ("Start tour" if i == 0 else "Next"), command=lambda: self._tour_go(1),
             w=96, h=28, parent_bg=fill, font=(FONT_BODY, 9, "bold")).pack(side="right")
        if i > 1:
            Pill(bar, "Back", command=lambda: self._tour_go(-1), w=64, h=28, bg=C_OFF_BG, fg=C_WHITE,
                 hover=C_OFF_HOV, parent_bg=fill, font=(FONT_BODY, 9, "bold")).pack(side="right", padx=6)
        card.update_idletasks()
        rc.config(width=card.winfo_reqwidth() + 2 * rc.pad)
        if tab is None:
            rc.place(relx=0.5, rely=0.5, anchor="center")
        else:
            rc.place(relx=1.0, rely=1.0, x=-14, y=-14, anchor="se")
        rc.tk.call("raise", rc._w)

    def _scroll_area(self, parent):
        cv = tk.Canvas(parent, bg=C_PANEL, highlightthickness=0)
        sb = ThemedScroll(parent, cv.yview, C_PANEL)
        inner = tk.Frame(cv, bg=C_PANEL)
        win = cv.create_window(0, 0, window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: self._fit_scroll(cv))
        cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width - 4))
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)

        self._scrollers[str(parent)] = cv
        return inner

    @staticmethod
    def _fit_scroll(cv):
        try:
            box = cv.bbox("all")
            cv.configure(scrollregion=box)
            if not box:
                return
            ch = max(1, cv.winfo_height())
            total = max(1, box[3] - box[1])
            top = cv.yview()[0]
            if total <= ch:
                if top > 0:
                    cv.yview_moveto(0)
            elif top > 1.0 - ch / float(total):
                cv.yview_moveto(max(0.0, 1.0 - ch / float(total)))
        except (tk.TclError, TypeError, IndexError):
            pass

    def _on_wheel(self, e):
        page = self.pages.get(self._tab_open) if self._tab_open else None
        cv = self._scrollers.get(str(page)) if page is not None else None
        if cv is None:
            return
        try:
            w = self.root.winfo_containing(e.x_root, e.y_root)
        except (tk.TclError, KeyError):
            return
        inner = None
        while w is not None and w is not cv:
            if inner is None and getattr(w, "_own_scroll", False):
                inner = w
            w = getattr(w, "master", None)
        if w is None:
            return
        if inner is not None:
            try:
                lo, hi = inner.yview()
                if hi - lo < 0.999:
                    inner.yview_scroll(-1 if e.delta > 0 else 1, "units")
                    return
            except tk.TclError:
                pass
        if cv.yview() != (0.0, 1.0):
            self._glide(cv, -e.delta / 120.0 * 70)

    def _glide(self, cv, dy):
        try:
            box = cv.bbox("all")
            total = max(1, box[3] - box[1])
            view = max(1, cv.winfo_height())
        except (tk.TclError, TypeError):
            return
        top = cv.yview()[0] * total
        gl = self.__dict__.setdefault("_glides", {})
        g = gl.get(str(cv))
        dest = (g["dest"] if g else top) + dy
        dest = max(0.0, min(float(total - view), dest))
        if g:
            g["dest"] = dest
            return
        gl[str(cv)] = g = dict(dest=dest, pos=top)

        def step():
            try:
                rem = g["dest"] - g["pos"]
                if abs(rem) < 1.0:
                    g["pos"] = g["dest"]
                else:
                    g["pos"] += rem * 0.35
                cv.yview_moveto(g["pos"] / total)
                cv.update_idletasks()
            except tk.TclError:
                gl.pop(str(cv), None)
                return
            if g["pos"] == g["dest"]:
                gl.pop(str(cv), None)
            else:
                cv.after(12, step)

        step()

    def _build_home_page(self, page):
        try:
            light = sum(ImageColor.getrgb(C_PANEL)) > 384
            self._wm_img = self._flower(130, angle=-10, alpha=0.045 if light else 0.07, bg=C_PANEL)
            wm = tk.Label(page, image=self._wm_img, bg=C_PANEL, bd=0)
            wm.place(relx=1.0, rely=1.0, x=-6, y=-6, anchor="se")
        except Exception:
            pass
        top = tk.Frame(page, bg=C_PANEL)
        top.pack(fill="x", pady=(2, 10))
        self.home_dot = tk.Canvas(top, width=14, height=14, bg=C_PANEL, highlightthickness=0)
        self.home_dot.pack(side="left")
        self.card_roblox = tk.Label(top, text="Looking for Roblox...", bg=C_PANEL, fg=C_MUTED,
                                    font=(FONT_BODY, 10, "bold"))
        self.card_roblox.pack(side="left", padx=(6, 0))
        grid = tk.Frame(page, bg=C_PANEL)
        grid.pack(fill="x")
        self.home_btns = {}
        for i, key in enumerate(("track", "macro", "tiles")):
            grid.columnconfigure(i, weight=1, uniform="b")
            cv = tk.Canvas(grid, height=112, bg=C_PANEL, highlightthickness=0, cursor="hand2")
            cv.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 0 if i == 2 else 5))
            self.home_btns[key] = dict(cv=cv, hover=False, down=False)
            cv.bind("<Configure>", lambda e, k=key: self._draw_home_btn(k))
            cv.bind("<Enter>", lambda e, k=key: self._home_hover(k, True))
            cv.bind("<Leave>", lambda e, k=key: self._home_hover(k, False))
            cv.bind("<ButtonRelease-1>", lambda e, k=key: self._home_click(k))
        links = tk.Frame(page, bg=C_PANEL)
        links.pack(side="bottom", fill="x", pady=(0, 2))
        for i, (icon, col, title, sub, url) in enumerate((
                ("discord", "#5865F2", "Discord", "Join the server", DISCORD_URL),
                ("github", C_WHITE, "GitHub", "Code and releases", GITHUB_URL))):
            links.columnconfigure(i, weight=1, uniform="lk")
            card = RoundCard(links, bg=C_PANEL)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 5 if i == 0 else 0))
            card.config(cursor="hand2")
            inn = tk.Frame(card.inner, bg=C_CARD, cursor="hand2")
            inn.pack(fill="x", padx=12, pady=10)
            ic = tk.Label(inn, image=ui_icon(icon, 30, col), bg=C_CARD, cursor="hand2")
            ic.pack(side="left", padx=(2, 12))
            tx = tk.Frame(inn, bg=C_CARD, cursor="hand2")
            tx.pack(side="left", fill="x", expand=True)
            t1 = tk.Label(tx, text=title, bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 11, "bold"), anchor="w",
                          cursor="hand2")
            t1.pack(fill="x")
            t2 = tk.Label(tx, text=sub, bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8), anchor="w", cursor="hand2")
            t2.pack(fill="x")
            ar = tk.Label(inn, image=ui_icon("arrow-right", 16, C_DIM), bg=C_CARD, cursor="hand2")
            ar.pack(side="right")
            for w in (card, card.inner, inn, ic, tx, t1, t2, ar):
                w.bind("<ButtonRelease-1>", lambda e, u=url: self._open_url(u))
                w.bind("<Enter>", lambda e, c=card, cc=col: c.set_outline(cc if cc != C_WHITE else C_MUTED))
                w.bind("<Leave>", lambda e, c=card: c.set_outline(C_LINE))
        self.warn_box = tk.Frame(page, bg=C_PANEL)
        self.warn_box.pack(fill="x", pady=(12, 0))
        self._warn_all = False
        self._home_seen = None
        self._warn_seen = None
        self._pulse = 0

    def _open_url(self, url):
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception:
            traceback.print_exc()

    def _home_hover(self, k, v):
        self.home_btns[k]["hover"] = v
        self._draw_home_btn(k)

    def _home_click(self, k):
        if not self.home_btns[k]["hover"]:
            return
        if k == "track":
            self.toggle()
        elif k == "macro":
            self.toggle_macro()
        else:
            self.toggle_tiles()
        self._draw_home_btn(k)

    def _draw_home_btn(self, k):
        b = self.home_btns.get(k)
        if not b:
            return
        cv = b["cv"]
        try:
            w = cv.winfo_width()
        except tk.TclError:
            return
        if w < 40:
            return
        cv.delete("all")
        hk = self.s["hotkey"]["label"]
        mk = self.s["macro"]["hotkey"]["label"]
        glow = 0
        if k == "track":
            on = self.tracking
            base = C_GREEN
            title, sub = ("Tracking", "%s to stop" % hk) if on else ("Start tracking", hk)
        elif k == "macro":
            on = self.macro.running
            g = getattr(self.macro, "gated", False)
            base = C_YELLOW if (on and (self.macro.waiting or g)) else C_RED_HI
            if on:
                title, sub = ("Macro waiting", "click into Roblox") if self.macro.waiting else \
                    ("Macro waiting", "for scorch") if g else ("Macro running", "%s to stop" % mk)
            else:
                title, sub = "Start macro", mk
        else:
            on = self.s.get("show_tiles", True)
            base = "#8fb4ff"
            n = len(self.tile_keys())
            title, sub = ("Hide indicators", "%d indicators" % n) if on else ("Show indicators", "hidden")
            if not on:
                base = C_DIM
        if sum(ImageColor.getrgb(C_PANEL)) > 384:
            base = _mix(base, "#000000", 0.35)
        if on and k != "tiles":
            glow = 1 + (self._pulse % 6 if self._pulse % 12 < 6 else 5 - self._pulse % 6)
        fill = _mix(C_PANEL, base, 0.30 if on and k != "tiles" else 0.16)
        if b["hover"]:
            fill = _mix(fill, base, 0.12)
        outline = _mix(C_PANEL, base, 0.45 + 0.08 * glow) if glow else _mix(C_PANEL, base, 0.38)
        round_rect(cv, 1, 1, w - 1, 111, 12, fill=fill, outline=outline, width=1 + (glow >= 4))
        col = _mix(base, "#ffffff", 0.15) if on or k == "tiles" else base
        name = {"track": "player-pause" if on else "player-play", "macro": "keyboard",
                "tiles": "eye-off" if on else "eye"}[k]
        img = ui_icon(name, 28, col)
        b["img"] = img
        cv.create_image(14, 30, image=img, anchor="w")
        cv.create_text(16, 66, text=title, anchor="w", fill=col, font=(FONT_BODY, 11, "bold"))
        cv.create_text(16, 88, text=sub, anchor="w", fill=_mix(col, C_PANEL, 0.25), font=(FONT_BODY, 9))

    def _warnings(self):
        out = []
        u = getattr(self, "updater", None)
        if u is not None:
            if u.state == "available":
                out.append(("info", "%s is out" % (u.latest.get("name") or u.latest.get("tag")),
                            "Install" if u.can_install() else "Download", self._install_update))
            elif u.state == "downloading":
                out.append(("info", "Downloading the update... %d%%" % int(u.progress * 100), None, None))
            elif u.state == "ready":
                out.append(("info", "Installing - Phlox will restart", None, None))
            elif u.state == "error" and self._update_go:
                out.append(("err", u.error or "Update failed", "Retry", self._install_update))
        sc = self.scanner
        if self.s["capture"] == "window":
            if not self.roblox_found:
                out.append(("warn", "Roblox not found - open it (windowed is fine)", None, None))
            elif sc.minimized:
                out.append(("warn", "Roblox is minimised - timers keep counting", None, None))
        e = sc.engine
        if self.tracking and self.roblox_found and not sc.minimized:
            if e.grid_hits == 0:
                self._nogrid_since = getattr(self, "_nogrid_since", None) or time.time()
                if time.time() - self._nogrid_since > 6:
                    band = e.last_band
                    if band is not None and band.size and float(band.mean()) < 6:
                        msg = "Phlox only sees black - run Roblox windowed or borderless, not fullscreen"
                    else:
                        msg = "Can't see your buff icons - keep the top of Roblox visible"
                    out.append(("err", msg, None, None))
            else:
                self._nogrid_since = None
            reg = sc.region
            if reg is not None and self.root.state() == "normal":
                rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
                rw, rh = self.root.winfo_width(), self.root.winfo_height()
                bar_bottom = reg["top"] + int(reg["height"] * 0.6)
                if rx < reg["left"] + reg["width"] and rx + rw > reg["left"] and ry < bar_bottom and ry + rh > reg["top"]:
                    out.append(("warn", "This menu is covering the top of Roblox", "Move it",
                                lambda b=bar_bottom: self.root.geometry("+%d+%d" % (self.root.winfo_x(), b + 20))))
        c = self._coconut_cfg()
        if c.get("enabled") and not self.enabled.get("haste"):
            out.append(("warn", "Coconut for Haste is on, but Haste is unticked", "Tick Haste",
                        lambda: (self._set_enabled("haste", True), self._rebuild())))
        if self.hotkey is not None:
            for slot, title, _req in self.HOTKEYS:
                hk = self._hk_get(slot)
                if hk and self.hotkey.status.get(self.HK_NAME[slot]) is False:
                    out.append(("err", "%s is used by another app" % hk["label"], "Change",
                                lambda: self.show_tab("Settings")))
        if not self.s.get("show_tiles", True):
            out.append(("info", "Indicators are hidden", "Show", self.toggle_tiles))
        return out

    def _paint_home(self):
        if not hasattr(self, "home_btns"):
            return
        self._pulse += 1
        key = (self.tracking, self.macro.running, self.macro.waiting, getattr(self.macro, "gated", False),
               self.s.get("show_tiles", True),
               self.s["hotkey"]["label"], self.s["macro"]["hotkey"]["label"], len(self.tile_keys()),
               self._pulse // 2 if (self.tracking or self.macro.running) else 0)
        if key != self._home_seen and self._tab_open == "Home":
            self._home_seen = key
            for k in self.home_btns:
                self._draw_home_btn(k)
        if self._tab_open == "Home":
            d = self.home_dot
            d.delete("all")
            col = getattr(self, "_status_col", C_DIM)
            r = 3 + (self._pulse % 10) * 0.4
            if col == C_GREEN:
                aa_oval(d, 7 - r, 7 - r, 7 + r, 7 + r, fill=_mix(C_PANEL, col, max(0.0, 0.5 - (self._pulse % 10) * 0.05)))
            aa_oval(d, 3, 3, 11, 11, fill=col)
        if self._pulse % 6 == 0:
            self._paint_warnings()

    def _paint_warnings(self):
        ws = self._warnings()
        key = (tuple((w[0], w[1], w[2]) for w in ws), self._warn_all)
        if key == self._warn_seen:
            return
        self._warn_seen = key
        for ch in self.warn_box.winfo_children():
            ch.destroy()
        if not ws:
            bg = _mix(C_PANEL, C_GREEN, 0.12)
            f = self._card_box(self.warn_box, fill=bg, outline=_mix(C_PANEL, C_GREEN, 0.3))
            tk.Label(f, image=ui_icon("circle-check", 16, C_GREEN), bg=bg).pack(side="left", padx=(8, 0))
            tk.Label(f, text="Everything's set up", bg=bg, fg=C_GREEN,
                     font=(FONT_BODY, 9, "bold"), anchor="w", padx=8, pady=3).pack(fill="x")
            return
        shown = ws if self._warn_all else ws[:2]
        cols = {"err": "#ff6b6b", "warn": C_YELLOW, "info": "#8fb4ff"}
        for lvl, text, fix, act in shown:
            col = cols[lvl]
            bg = _mix(C_PANEL, col, 0.12)
            f = self._card_box(self.warn_box, pady=(0, 5), fill=bg, outline=_mix(C_PANEL, col, 0.3))
            tk.Label(f, image=ui_icon("info-circle" if lvl == "info" else "alert-triangle", 16, col),
                     bg=bg).pack(side="left", padx=(8, 0))
            tk.Label(f, text=text, bg=bg, fg=col, font=(FONT_BODY, 9, "bold"), anchor="w",
                     padx=8, pady=3).pack(side="left", fill="x", expand=True)
            if fix:
                lb = tk.Label(f, text=fix, bg=bg, fg=C_WHITE, font=(FONT_BODY, 9, "bold underline"), cursor="hand2",
                              padx=10)
                lb.pack(side="right")
                lb.bind("<Button-1>", lambda e, a=act: (a(), setattr(self, "_warn_seen", None)))
        if len(ws) > 2:
            lb = tk.Label(self.warn_box, text=("Show less" if self._warn_all else "%d more" % (len(ws) - 2)),
                          bg=C_PANEL, fg=C_MUTED, font=(FONT_BODY, 8, "underline"), cursor="hand2", anchor="w")
            lb.pack(fill="x", padx=2)
            lb.bind("<Button-1>", lambda e: (setattr(self, "_warn_all", not self._warn_all),
                                             setattr(self, "_warn_seen", None), self._paint_warnings()))

    def _style_preview(self, style):
        old = Renderer.STYLE
        Renderer.STYLE = style
        try:
            spec = dict(key="haste", name="Haste", active=True, remaining=12.4, dur=20, stack=7, kind="timer")
            im = self.renderer.tile(spec, 52, False, False)
            im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        finally:
            Renderer.STYLE = old
        base = Image.new("RGBA", im.size, ImageColor.getrgb(C_CARD) + (255,))
        base.alpha_composite(im)
        return ImageTk.PhotoImage(base.convert("RGB"))

    def _build_indicators_page(self, page):
        inner = self._scroll_area(page)
        self._head(inner, "Buffs", reset=self._reset_buffs, top=0)
        ib = RoundCard(inner, fill=_mix(C_PANEL, C_CARD, 0.6), outline=C_INPUT_LINE, bg=C_PANEL)
        ib.pack(fill="x", pady=(0, 8))
        info = ib.inner
        gb = tk.Canvas(info, width=24, height=24, bg=info.cget("bg"), highlightthickness=0)
        round_rect(gb, 0, 0, 24, 24, 6, fill=C_INPUT, outline=C_INPUT_LINE, width=1)
        gb.create_image(12, 12, image=ui_icon("grip-vertical", 14, C_WHITE))
        gb.pack(side="left", padx=(8, 8), pady=3)
        tk.Label(info, text="Hold and drag this on any buff to change the order on screen", bg=info.cget("bg"),
                 fg=C_MUTED, font=(FONT_BODY, 9), anchor="w").pack(side="left", fill="x", expand=True)
        self.buff_box = self._card_box(inner)
        self._fill_buffs()

        self._head(inner, "Bear morphs")
        mb = self._card_box(inner)
        r = self._row(mb, last=True)
        tk.Label(r, image=self.icon_framed("black_bear"), bg=C_CARD).pack(side="left", padx=(0, 10))
        self._label(r, "Indicators to show", "Black bear fills empty ones")
        on = any(self.s["voice"].get(m["id"], True) for m in MORPHS)
        self._speaker(r, on, self._set_morph_voice).pack(side="right", padx=(8, 0))
        self._seg(r, list(range(1, MAX_MORPH_TILES + 1)), int(self.s.get("morph_tiles", 3)),
                  lambda v: self._set_morph_tiles(int(v)), w=22).pack(side="right")

        self._head(inner, "X-Flame timer")
        self._build_xflame_box(inner)
        tk.Frame(inner, bg=C_PANEL, height=10).pack(fill="x")


    def buff_ids(self):
        ids = [b["id"] for b in BUFFS if b["id"] not in HIDDEN_IDS]
        order = [k for k in (self.s.get("buff_order") or []) if k in ids]
        return order + [k for k in ids if k not in order]

    MORPH_AT = 10

    def tile_order(self):
        ids = self.buff_ids()
        morphs = ["_morph%d" % i for i in range(MAX_MORPH_TILES)]
        return ids[:self.MORPH_AT] + morphs + ids[self.MORPH_AT:]

    def _fill_buffs(self):
        for ch in self.buff_box.winfo_children():
            ch.destroy()
        self._buff_rows = []
        ids = self.buff_ids()
        for i, bid in enumerate(ids):
            r = self._buff_row(self.buff_box, BUF_BY_ID[bid], last=i == len(ids) - 1)
            self._buff_rows.append((bid, r.master))
        self._drop_line = tk.Frame(self.buff_box, bg=C_RED, height=2)

    def _grip_drag_start(self, bid, e):
        self._bdrag = dict(bid=bid, to=None)
        e.widget.config(cursor="fleur")

    def _grip_drag_move(self, e):
        d = getattr(self, "_bdrag", None)
        if not d:
            return
        y = e.y_root - self.buff_box.winfo_rooty()
        rows = self._buff_rows
        to = len(rows)
        for i, (_k, outer) in enumerate(rows):
            if y < outer.winfo_y() + outer.winfo_height() / 2:
                to = i
                break
        d["to"] = to
        ly = rows[to][1].winfo_y() if to < len(rows) else rows[-1][1].winfo_y() + rows[-1][1].winfo_height()
        self._drop_line.place(x=6, y=max(0, ly - 1), relwidth=1.0, width=-12)
        self._drop_line.lift()

    def _grip_drag_end(self, e):
        d = getattr(self, "_bdrag", None)
        self._bdrag = None
        try:
            self._drop_line.place_forget()
            e.widget.config(cursor="hand2")
        except tk.TclError:
            pass
        if not d or d["to"] is None:
            return
        ids = self.buff_ids()
        i = ids.index(d["bid"])
        to = d["to"]
        if to in (i, i + 1):
            return
        ids.insert(to, ids.pop(i))
        self.s["buff_order"] = ids
        self.renderer._last = None
        self.save_soon()
        self._fill_buffs()

    def _buff_row(self, box, b, last=False):
        bid = b["id"]
        r = self._row(box, last=last)
        grip = tk.Label(r, image=ui_icon("grip-vertical", 16, C_DIM), bg=C_CARD, cursor="hand2")
        grip.pack(side="left", padx=(0, 6))
        grip.bind("<ButtonPress-1>", lambda e, k=bid: self._grip_drag_start(k, e))
        grip.bind("<B1-Motion>", self._grip_drag_move)
        grip.bind("<ButtonRelease-1>", self._grip_drag_end)
        parts = []
        hold = {}
        tick = self._tick_box(r, self.enabled.get(bid, True),
                              lambda v, k=bid: (self._buff_tick(k, v), self._row_dim(r, hold["t"], v)))
        hold["t"] = tick
        tick.pack(side="left", padx=(0, 9))
        ic = tk.Label(r, image=self.icon_framed(bid), bg=C_CARD)
        ic.pack(side="left", padx=(0, 9))
        col = r
        if bid == "pink_petal":
            col = tk.Frame(r, bg=C_CARD)
            col.pack(side="left", pady=(4, 4))
        nm = tk.Label(col, text=b["name"].replace(" (Pepper x4)", ""), bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 10),
                      anchor="w")
        nm.pack(side="left" if col is r else "top", anchor="w")
        nm.is_name = True
        parts += [nm]
        if bid == "pink_petal":
            names = {"got": "On pickup", "low": "Running out", "both": "Both"}
            back = {v: k for k, v in names.items()}
            vf = tk.Frame(col, bg=C_CARD)
            vf.pack(side="top", anchor="w", pady=(2, 0))
            tk.Label(vf, text="Voice:", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8, "bold")).pack(side="left",
                                                                                             padx=(0, 4))
            self._seg(vf, ["On pickup", "Running out", "Both"],
                      names.get(self.s.get("pink_voice", "low"), "Running out"),
                      lambda v: self._set("pink_voice", back[v]), small=True).pack(side="left")
        tk.Frame(r, bg=C_CARD).pack(side="left", fill="x", expand=True)
        warnable = bool(b["voice"]) and b["kind"] == "timer" and b["dur"]
        wf = tk.Frame(r, bg=C_CARD, width=146, height=26)
        wf.pack(side="right", before=grip)
        wf.pack_propagate(False)
        if warnable:
            tk.Label(wf, text="left", bg=C_CARD, fg=C_MUTED, font=(FONT_BODY, 9, "bold")).pack(side="right")
            mx = max(1, int(b["dur"]) - 1)
            ent, _var = self._numbox(wf, self._fmt_num(self.s["warn_at"].get(bid, b["warn"])) + "s",
                                     lambda var, fix, k=bid, m=mx: self._set_warn(k, var, m, fix), width=5)
            ent.pack(side="right", padx=5)
            tk.Label(wf, text="Warn", bg=C_CARD, fg=C_MUTED, font=(FONT_BODY, 9, "bold")).pack(side="right")
            parts.append(wf)
        elif b["id"] == "precise_marks":
            cur = max(1, min(3, int(self.s["warn_at"].get("precise_marks", 3) or 3)))
            self._seg(wf, ["x1", "x2", "x3"], "x%d" % cur, self._set_marks_warn, w=20).pack(side="right")
            tk.Label(wf, text="Warn under", bg=C_CARD, fg=C_MUTED, font=(FONT_BODY, 9, "bold")).pack(
                side="right", padx=(0, 3))
        if b["voice"]:
            sp = self._speaker(r, self.s["voice"].get(bid, True),
                               lambda v, k=bid, f=wf: (self._set_voice(k, v), self._warn_dim(f, v)))
            sp.pack(side="right", padx=(4, 4), after=wf)
        else:
            tk.Frame(r, bg=C_CARD, width=38, height=22).pack(side="right")
        self._row_dim(r, tick, self.enabled.get(bid, True))
        if b["voice"]:
            self._warn_dim(wf, self.s["voice"].get(bid, True))
        return r

    def _warn_dim(self, wf, on):
        for ch in wf.winfo_children():
            try:
                if isinstance(ch, tk.Entry):
                    ch.config(state="normal" if on else "disabled")
                elif isinstance(ch, tk.Label):
                    ch.config(fg=C_MUTED if on else _mix(C_CARD, C_DIM, 0.5))
                elif isinstance(ch, tk.Canvas):
                    ch.config(state="normal" if on else "disabled")
                    if hasattr(ch, "set_dim"):
                        ch.set_dim(not on)
            except tk.TclError:
                pass

    def icon_framed(self, key, size=26, inner=None):
        if inner is None:
            inner = int(round(size * 0.77))
        k = ("framed", key, size, inner, C_PANEL, C_INPUT_LINE)
        if k not in self.icon_imgs:
            ss = 4
            S, I = size * ss, inner * ss
            out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
            d = ImageDraw.Draw(out)
            dark = 0.08 if sum(ImageColor.getrgb(C_PANEL)) > 500 else 0.35
            d.rounded_rectangle([0, 0, S - 1, S - 1], radius=max(5, round(size * 0.27)) * ss,
                                fill=_mix(C_PANEL, "#000000", dark), outline=C_INPUT_LINE, width=ss)
            src = Image.open(os.path.join(ASSETS, "icons", key + ".png")).convert("RGBA").resize((I, I), Image.LANCZOS)
            m = Image.new("L", (I, I), 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, I - 1, I - 1], radius=max(3, round(inner * 0.2)) * ss, fill=255)
            src.putalpha(Image.fromarray(np.minimum(np.asarray(src.getchannel("A")), np.asarray(m))))
            out.alpha_composite(src, ((S - I) // 2, (S - I) // 2))
            self.icon_imgs[k] = ImageTk.PhotoImage(out.resize((size, size), Image.LANCZOS))
        return self.icon_imgs[k]

    def _row_dim(self, r, tick, on):
        for ch in r.winfo_children():
            if ch is tick:
                continue
            if isinstance(ch, tk.Frame):
                for g in ch.winfo_children():
                    if getattr(g, "is_name", False):
                        g.config(fg=C_WHITE if on else C_DIM)
                continue
            try:
                if isinstance(ch, tk.Label) and ch.cget("image"):
                    continue
                if isinstance(ch, tk.Label):
                    ch.config(fg=C_WHITE if on else C_DIM)
            except tk.TclError:
                pass

    def _buff_tick(self, bid, v):
        self._set_enabled(bid, v)
        self._home_seen = None

    def _set_voice(self, bid, v):
        self.s["voice"][bid] = bool(v)
        self.save_soon()

    def _set_morph_voice(self, v):
        for m in MORPHS:
            self.s["voice"][m["id"]] = bool(v)
        self.save_soon()

    def _set_style(self, key):
        self.s["tile_style"] = key
        Renderer.STYLE = key
        self.renderer._last = None
        self.save_soon()
        for k, (card, b) in self._style_cards.items():
            card.set_outline(C_RED if k == key else C_LINE, 2 if k == key else 1)
            b.config(fg=C_WHITE if k == key else C_MUTED)

    def _reset_buffs(self):
        for b in BUFFS:
            self.enabled[b["id"]] = True
            if b["voice"]:
                self.s["voice"][b["id"]] = DEFAULTS["voice"].get(b["id"], True)
        self.s["enabled"] = dict(self.enabled)
        self.s["warn_at"] = json.loads(json.dumps(DEFAULTS["warn_at"]))
        self.s["buff_order"] = []
        self.renderer._last = None
        self.save_soon()
        self._rebuild()

    @staticmethod
    def _fmt_num(v):
        return ("%g" % float(v)) if v is not None else ""

    def _set_warn(self, bid, var, mx, fix=False):
        try:
            v = float(str(var.get()).strip().rstrip("sS").strip())
        except (ValueError, tk.TclError):
            if fix:
                var.set(self._fmt_num(self.s["warn_at"].get(bid, BUF_BY_ID[bid]["warn"])) + "s")
            return
        v = max(1.0, min(float(mx), v))
        self.s["warn_at"][bid] = v
        if fix:
            var.set(self._fmt_num(v) + "s")
        self.save_soon()

    def _set_enabled(self, bid, v):
        before = self.tile_keys() if self.s["layout"].get("mode") == "custom" else None
        self.enabled[bid] = v
        self.s["enabled"] = dict(self.enabled)
        self.save_soon()
        if before is not None:
            try:
                self._reflow(before)
            except Exception:
                traceback.print_exc()

    def _set_morph_tiles(self, v):
        before = self.tile_keys() if self.s["layout"].get("mode") == "custom" else None
        self._set("morph_tiles", v)
        if before is not None:
            self._reflow(before)

    def _tile_dims(self, keys):
        S = int(self.s["tile"])
        sizes = self.tile_sizes()
        sn = bool(self.s["show_names"])
        return {k: Renderer.tile_size(sizes.get(k, S), sn) for k in keys}

    def _reflow(self, before):
        after = self.tile_keys()
        if after == before:
            return
        L = self.s["layout"]
        S = int(self.s["tile"])
        gap = max(3, S // 10)
        removed = [k for k in before if k not in after]
        added = [k for k in after if k not in before]
        new = {k: list(v) for k, v in (L.get("pos") or {}).items()}
        if removed and before:
            old = self.layout_positions(before)
            dims = self._tile_dims(before)
            order, _ = reading_order(old, dims)
            cur = {k: tuple(old[k]) for k in order}
            for rk in removed:
                group = [k for k in order if dims[k] == dims[rk]]
                slots = [cur[k] for k in group]
                for k, xy in zip([k for k in group if k != rk], slots):
                    cur[k] = xy
                order = [k for k in order if k != rk]
            for k in order:
                new[k] = list(cur[k])
        for k in removed:
            new.pop(k, None)
        if added:
            placed = {k: tuple(new[k]) for k in after if k in new and k not in added}
            if placed:
                dims = self._tile_dims(list(placed) + added)
                _, cols = reading_order(placed, dims)
                tw = max(d[0] for d in dims.values())
                th = max(d[1] for d in dims.values())
                x0 = min(p[0] for p in placed.values())
                y0 = min(p[1] for p in placed.values())
                taken = list(placed.values())
                i = 0
                for k in added:
                    while True:
                        r, c = divmod(i, cols)
                        x, y = x0 + c * (tw + gap), y0 + r * (th + gap)
                        i += 1
                        if all(abs(x - a) > tw // 2 or abs(y - b) > th // 2 for a, b in taken):
                            break
                    new[k] = [x, y]
                    taken.append((x, y))
        L["pos"] = new
        self.renderer._last = None
        self.save_soon()

    def _tidy_layout(self):
        keys = self.tile_keys()
        if not keys:
            return
        S = int(self.s["tile"])
        dims = self._tile_dims(keys)
        _, _, mw, mh = self._mon_cache
        cur = self.layout_positions(keys)
        new = tidy_positions(cur, dims, max(3, S // 10))
        th = max(d[1] for d in dims.values()) + max(3, S // 10)
        rows_fit = max(1, mh // th)
        if -(-len(keys) // max(1, reading_order(cur, dims)[1])) > rows_fit:
            new = tidy_positions(cur, dims, max(3, S // 10), cols=-(-len(keys) // rows_fit))
        x1 = max(x + dims[k][0] for k, (x, y) in new.items())
        y1 = max(y + dims[k][1] for k, (x, y) in new.items())
        x0 = min(x for x, y in new.values())
        y0 = min(y for x, y in new.values())
        dx = max(-x0, min(0, mw - x1))
        dy = max(-y0, min(0, mh - y1))
        self.s["layout"]["pos"] = {k: [int(x + dx), int(y + dy)] for k, (x, y) in new.items()}
        self.renderer._last = None
        self.save_soon()
        self.hint.config(text="indicators tidied up")

    LU_ITEMS = [
        ("precise_marks", "Precise Marks", "precise_marks", ("precise_marks_min", 1, 3, "seg")),
        ("red_petal", "Red Petal", "red_petal", None),
        ("pink_petal", "Pink Petal", "pink_petal", None),
        ("baby_love", "Baby Love", "baby_love", None),
        ("morphs", "Bear morphs", "mother_bear", ("morph_min", 1, 3, "seg")),
        ("inspire", "Inspire", "inspire", ("inspire_min", 1, 10, "num")),
        ("dark_heat", "Dark Heat", "dark_heat", ("dark_heat_min", 1, 50, "num")),
        ("haste", "Haste", "haste", ("haste_min", 1, 10, "num")),
        ("melody", "Melody", "melody", None),
    ]

    def _build_lineup_page(self, page):
        inner = self._scroll_area(page)
        L = self.s["lineup"]
        self._head(inner, "Lineup detector", top=0)
        box = self._card_box(inner)
        r = self._row(box)
        cv = tk.Canvas(r, width=30, height=30, bg=C_CARD, highlightthickness=0)
        cv.pack(side="left", padx=(0, 10))
        round_rect(cv, 1, 1, 29, 29, 8, fill=_mix(C_CARD, C_RED, 0.14))
        self._lineup_img = ui_icon("target", 18, C_RED_HI)
        cv.create_image(15, 15, image=self._lineup_img)
        self._label(r, "Watch my lineup", "Tells you when everything below is up, so you know to go for smiley")
        Check(r, bool(L["enabled"]), command=self._toggle_lineup, size=22).pack(side="right")
        r = self._row(box, last=True, h=64)
        col = tk.Frame(r, bg=C_CARD)
        col.pack(side="left", fill="x", expand=True, pady=8)
        top = tk.Frame(col, bg=C_CARD)
        top.pack(fill="x")
        self.lu_status = tk.Label(top, text="--", bg=C_CARD, fg=C_DIM, font=(FONT_HEAVY, 15), anchor="w")
        self.lu_status.pack(side="left")
        self.lu_count = tk.Label(top, text="", bg=C_CARD, fg=C_MUTED, font=(FONT_BODY, 9, "bold"))
        self.lu_count.pack(side="left", padx=(10, 0), pady=(3, 0))
        self.lu_prog = tk.Canvas(col, height=8, bg=C_CARD, highlightthickness=0)
        self.lu_prog.pack(fill="x", pady=(6, 4))
        self.lu_prog.bind("<Configure>", lambda e: self._draw_lu_prog() if e.width > 30 else None)
        self._lu_prog_val = (0, 0, False)
        self.lu_sub = tk.Label(col, text="", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8), anchor="w")
        self.lu_sub.pack(fill="x")

        self._head(inner, "Needs", reset=self._reset_lineup)
        box = self._card_box(inner)
        self.lu_marks = {}
        for i, (key, label, icon, mn) in enumerate(self.LU_ITEMS):
            r = self._row(box)
            tk.Label(r, image=self.icon_framed(icon), bg=C_CARD).pack(side="left", padx=(0, 10))
            self._label(r, label)
            Check(r, bool(L.get(key, True)), command=lambda v, k=key: self._lu(k, v), size=22).pack(side="right")
            chip = tk.Label(r, text="", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8, "bold"), padx=7, pady=1)
            chip.pack(side="right", padx=(8, 10))
            self.lu_marks[label] = chip
            if mn:
                mk, lo, hi, kind = mn
                if kind == "seg":
                    self._seg(r, list(range(lo, hi + 1)), int(L.get(mk, lo)),
                              lambda v, k=mk: self._lu(k, int(v)), w=22).pack(side="right")
                else:
                    ent, _ = self._numbox(r, "x%d" % int(L.get(mk, lo)),
                                          lambda var, fix, k=mk, a=lo, b=hi: self._lu_num(k, var, a, b, fix), width=4)
                    ent.pack(side="right")
                tk.Label(r, text="at least", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8)).pack(side="right", padx=(0, 6))
            if key == "morphs":
                r = self._row(box)
                self._label(r, "      Must include Mother Bear")
                Check(r, bool(L.get("need_mother")), command=lambda v: self._lu("need_mother", v),
                      size=22).pack(side="right")

        self._head(inner, "When it's ready")
        box = self._card_box(inner)
        r = self._row(box)
        self._label(r, "Banner", "Shows \"GO FOR SMILEY\" in the middle of the screen")
        Check(r, bool(L.get("banner", True)), command=lambda v: self._lu("banner", v), size=22).pack(side="right")
        r = self._row(box)
        self._label(r, "Voice", "Says \"go for smiley\" out loud")
        Check(r, bool(L.get("voice", True)), command=lambda v: self._lu("voice", v), size=22).pack(side="right")
        r = self._row(box)
        self._label(r, "Only during scorch", "Waits for Scorching Star to pop, then tells you for the next 45s")
        Check(r, bool(L.get("scorch_only", False)), command=lambda v: self._lu("scorch_only", bool(v)),
              size=22).pack(side="right")
        r = self._row(box, last=True)
        self._label(r, "Try the banner")
        Pill(r, "Preview", command=self._preview_banner, w=90, h=26, parent_bg=C_CARD,
             font=(FONT_BODY, 9, "bold")).pack(side="right")
        self._lu_seen = None

    def _lu(self, key, v):
        self.s["lineup"][key] = v
        self._lu_seen = None
        self.save_soon()

    def _lu_num(self, key, var, lo, hi, fix):
        try:
            v = int(float(str(var.get()).strip().lstrip("xX").strip()))
        except (ValueError, tk.TclError):
            if fix:
                var.set("x%d" % int(self.s["lineup"].get(key, lo)))
            return
        v = max(lo, min(hi, v))
        if fix:
            var.set("x%d" % v)
        self._lu(key, v)

    def _toggle_lineup(self, v):
        self._lu("enabled", bool(v))

    def _reset_lineup(self):
        self.s["lineup"] = json.loads(json.dumps(DEFAULTS["lineup"]))
        self.save_soon()
        self._rebuild()

    def _draw_lu_prog(self):
        cv = getattr(self, "lu_prog", None)
        if cv is None:
            return
        try:
            cv.delete("all")
            met, total, ready = self._lu_prog_val
            if total <= 0:
                return
            w = max(40, cv.winfo_width())
            gap = 4
            seg = (w - gap * (total - 1)) / total
            for i in range(total):
                x0 = i * (seg + gap)
                fill = (C_GREEN if ready else C_YELLOW) if i < met else _mix(C_CARD, C_WHITE, 0.12)
                round_rect(cv, x0, 1, x0 + seg, 7, 3, fill=fill, outline="")
        except tk.TclError:
            pass

    def _preview_banner(self):
        self._banner_preview_until = time.time() + 3.0

    def _build_boosts_page(self, page):
        inner = self._scroll_area(page)
        self._boost_inner = inner
        card = self._card_box(inner)
        r = tk.Frame(card, bg=C_CARD, padx=12, pady=10)
        r.pack(fill="x")
        txt = tk.Frame(r, bg=C_CARD)
        txt.pack(side="left", fill="x", expand=True)
        self.bs_title = tk.Label(txt, text="", bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 11, "bold"), anchor="w")
        self.bs_title.pack(fill="x")
        self.bs_sub = tk.Label(txt, text="", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8), anchor="w", justify="left",
                               wraplength=300)
        self.bs_sub.pack(fill="x")
        self.bs_end = Pill(r, "End boost", command=self.end_boost, w=92, h=30, parent_bg=C_CARD,
                           font=(FONT_BODY, 9, "bold"))
        self.bs_pause = Pill(r, "Pause", command=self.pause_boost, w=78, h=30, parent_bg=C_CARD,
                             font=(FONT_BODY, 9, "bold"), bg=C_OFF_BG, fg=C_WHITE, hover=C_OFF_HOV)
        self.bs_start = Pill(r, "Start boost", command=self.start_boost, w=104, h=30, parent_bg=C_CARD,
                             font=(FONT_BODY, 9, "bold"))
        self._bs_seen = None
        self.boost_body = tk.Frame(inner, bg=C_PANEL)
        self.boost_body.pack(fill="x")
        self._paint_boost_status(force=True)
        self._fill_boosts()

    @staticmethod
    def _len_txt(secs):
        secs = int(secs or 0)
        if secs >= 3600:
            return "%dh %02dm" % (secs // 3600, secs % 3600 // 60)
        return "%dm %02ds" % (secs // 60, secs % 60)

    @staticmethod
    def _when_txt(t):
        lt = time.localtime(t)
        now = time.localtime()
        clock = time.strftime("%I:%M %p", lt).lstrip("0")
        if lt.tm_year == now.tm_year and lt.tm_yday == now.tm_yday:
            return "Today " + clock
        y = time.localtime(time.time() - 86400)
        if lt.tm_year == y.tm_year and lt.tm_yday == y.tm_yday:
            return "Yesterday " + clock
        return time.strftime("%b %d, ", lt).replace(" 0", " ") + clock

    @staticmethod
    def _rate_txt(b):
        h, secs = b.get("honey"), b.get("secs") or 0
        if h is None or secs < 1:
            return "--"
        return fmt_honey(h / secs * 60.0)

    def _boost_key_txt(self):
        hk = self.s.get("boost_hotkey")
        return (" or press %s" % hk["label"]) if hk else ""

    def _paint_boost_key(self):
        self._paint_boost_status(force=True)

    def _paint_boost_status(self, force=False):
        if not hasattr(self, "bs_title"):
            return
        b = self.boost
        if b.active and b.ending is not None:
            key = ("ending",)
            title, sub = "Ending boost...", "Reading your honey one last time"
        elif b.active:
            live = b.live and not b.paused
            key = ("run", int(b.secs), b.paused, live, b.honey.last)
            state = "Paused" if b.paused else ("Boost running" if live else "Waiting for Roblox")
            title = "%s · %s" % (state, self._len_txt(b.secs))
            made = b.honey.made()
            if b.paused:
                sub = "Nothing is counted while paused."
            elif not live:
                sub = "Click into Roblox. Phlox only counts while Roblox is in front."
            elif made is None:
                sub = "Looking for your honey counter at the top of Roblox..."
            else:
                sub = "Honey so far: %s" % fmt_honey(made)
        else:
            key = ("idle", len(self.history.items), self._boost_key_txt())
            title = "Ready for your next boost" if self.history.items else "No boosts yet"
            sub = "Press Start boost%s, then click into Roblox. Rare buffs (field corruption, smoothie, pepper boost, " \
                  "inspire) aren't tracked." % self._boost_key_txt()
        if key == self._bs_seen and not force:
            return
        self._bs_seen = key
        self.bs_title.config(text=title)
        self.bs_sub.config(text=sub)
        run = b.active and b.ending is None
        for p in (self.bs_start, self.bs_pause, self.bs_end):
            p.pack_forget()
        if run:
            self.bs_end.pack(side="right")
            self.bs_pause.set(text="Resume" if b.paused else "Pause")
            self.bs_pause.pack(side="right", padx=(0, 6))
        elif not b.active:
            self.bs_start.pack(side="right")

    def start_boost(self):
        if self.boost.active:
            return
        self.boost.start(trackable(self.enabled), time.monotonic())
        self.boost_view = None
        self.boost_pick = None
        self._paint_boost_status(force=True)
        self._fill_boosts()
        if self.s.get("voice_master", True) and self._voice_here():
            self.voice.say("boost started")

    def pause_boost(self):
        self.boost.pause()
        self._paint_boost_status(force=True)

    def end_boost(self):
        if self.boost.active and self.boost.ending is None:
            self.boost.end(time.monotonic())
            self._paint_boost_status(force=True)

    def boost_hotkey(self):
        if not self.boost.active:
            self.start_boost()
        elif self.boost.ending is None:
            self.end_boost()

    def _boost_tick(self):
        now = time.monotonic()
        b = self.boost
        if b.active:
            live = self.tracking and bool(self.state is not None) and roblox_active()
            durs = {bb["id"]: bb["dur"] for bb in BUFFS if bb["dur"]}
            durs.update(self.s.get("durations") or {})
            b.tick(now, self.state, live, durs)
            if b.ready(now):
                rec = b.finish()
                if rec["secs"] >= 5:
                    self.history.add(rec)
                    self.boost_view = rec["id"]
                self.boost_pick = None
                if self.s.get("voice_master", True) and self._voice_here():
                    self.voice.say("boost ended")
                self._fill_boosts()
                self.show_tab("Boosts")
        if self._tab_open == "Boosts":
            self._paint_boost_status()

    def _boost_set(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        self._fill_boosts()

    def _fill_boosts(self):
        body = getattr(self, "boost_body", None)
        if body is None:
            return
        for ch in body.winfo_children():
            ch.destroy()
        self._bsum = tk.Frame(body, bg=C_PANEL)
        self._bsum.pack(fill="x")
        self._blist = tk.Frame(body, bg=C_PANEL)
        self._blist.pack(fill="x")
        self._render_summary()
        self._render_list()

    def _boost_set(self, **kw):
        view = "boost_view" in kw and kw["boost_view"] != self.boost_view
        sort = "boost_sort" in kw and kw["boost_sort"] != self.boost_sort
        for k, v in kw.items():
            setattr(self, k, v)
        if not hasattr(self, "_bsum") or not self._bsum.winfo_exists():
            self._fill_boosts()
            return
        if view:
            self.boost_pick = None
            self._render_summary()
            self._render_list()
        elif sort:
            self._render_list()

    def _boost_viewed(self):
        items = self.history.items
        if not items:
            return None
        v = self.history.get(self.boost_view) if self.boost_view else None
        return v or max(items, key=lambda b: b.get("when") or 0)

    def _render_summary(self):
        f = self._bsum
        for ch in f.winfo_children():
            ch.destroy()
        b = self._boost_viewed()
        if b is not None:
            self._boost_summary(f, b)

    def _render_list(self):
        f = self._blist
        for ch in f.winfo_children():
            ch.destroy()
        items = self.history.items
        if not items:
            return
        view = self._boost_viewed()
        h = tk.Frame(f, bg=C_PANEL)
        h.pack(fill="x", pady=(14, 5))
        tk.Label(h, text="Past boosts · %d" % len(items), bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8, "bold")).pack(
            side="left", padx=2)
        clr = tk.Label(h, text="Clear history", bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8, "underline"),
                       cursor="hand2")
        clr.pack(side="right", padx=(8, 4))
        clr.bind("<Button-1>", lambda e, w=clr: self._clear_history(w))
        self._seg(h, ["Newest", "Most honey", "Honey/min"],
                  {"new": "Newest", "honey": "Most honey", "rate": "Honey/min"}[self.boost_sort],
                  lambda v: self._boost_set(boost_sort={"Newest": "new", "Most honey": "honey",
                                                        "Honey/min": "rate"}[v]), bg=C_PANEL).pack(side="right")
        box = self._card_box(f)
        rows = self.history.sorted(self.boost_sort)
        for i, bb in enumerate(rows):
            self._boost_row(box, bb, bb.get("id") == view.get("id"), last=i == len(rows) - 1)
        tk.Frame(f, bg=C_PANEL, height=10).pack(fill="x")

    def _boost_row(self, box, b, on, last=False):
        r = self._row(box, last=last, h=30)
        k = b.get("id")
        go = lambda e, kk=k: self._boost_set(boost_view=kk)
        fg = C_WHITE if on else C_MUTED
        parts = [(self._when_txt(b.get("when") or 0), fg, (FONT_BODY, 9, "bold" if on else "normal")),
                 (fmt_honey(b.get("honey")), C_YELLOW, (FONT_BODY, 9, "bold")),
                 (self._len_txt(b.get("secs")), C_DIM, (FONT_BODY, 9)),
                 (self._rate_txt(b) + "/min", fg, (FONT_BODY, 9))]
        for text, col, fnt in parts:
            l = tk.Label(r, text=text, bg=C_CARD, fg=col, font=fnt, anchor="w", cursor="hand2")
            l.pack(side="left", padx=(0, 12))
            l.bind("<Button-1>", go)
        if on:
            tk.Label(r, text="viewing", bg=C_CARD, fg=C_RED_HI, font=(FONT_BODY, 7, "bold")).pack(side="left")
        x = tk.Label(r, image=ui_icon("x", 14, C_DIM), bg=C_CARD, cursor="hand2")
        x.pack(side="right")
        x.bind("<Button-1>", lambda e, kk=k: self._delete_boost(kk))
        r.config(cursor="hand2")
        r.bind("<Button-1>", go)

    def _delete_boost(self, bid):
        self.history.delete(bid)
        if self.boost_view == bid:
            self.boost_view = None
            self.boost_pick = None
        if not self.history.items:
            self._fill_boosts()
            cv = self._scrollers.get(str(self.pages.get("Boosts")))
            if cv is not None:
                cv.yview_moveto(0)
        else:
            self._render_summary()
            self._render_list()
        self._paint_boost_status(force=True)

    def _clear_history(self, w):
        if time.time() - getattr(self, "_clear_armed", 0) < 3.0:
            self._clear_armed = 0
            self.history.clear()
            self.boost_view = None
            self.boost_pick = None
            self._fill_boosts()
            cv = self._scrollers.get(str(self.pages.get("Boosts")))
            if cv is not None:
                cv.yview_moveto(0)
            self._paint_boost_status(force=True)
            return
        self._clear_armed = time.time()
        w.config(text="Click again to clear all", fg=C_RED_HI)

        def disarm():
            try:
                w.config(text="Clear history", fg=C_DIM)
            except tk.TclError:
                pass
        self.root.after(3000, disarm)

    def _boost_summary(self, body, b):
        box = self._card_box(body, pady=(10, 0))
        r = tk.Frame(box, bg=C_CARD, padx=14, pady=8)
        r.pack(fill="x")
        left = tk.Frame(r, bg=C_CARD)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text="Honey made · " + self._when_txt(b.get("when") or 0), bg=C_CARD, fg=C_DIM,
                 font=(FONT_BODY, 8, "bold"), anchor="w").pack(fill="x")
        line = tk.Frame(left, bg=C_CARD)
        line.pack(fill="x")
        tk.Label(line, text=fmt_honey(b.get("honey")), bg=C_CARD, fg=C_YELLOW, font=(FONT_HEAVY, 20)).pack(side="left")
        tk.Label(line, text=self._rate_txt(b) + "/min", bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 10, "bold")).pack(
            side="left", padx=(10, 0), pady=(8, 0))
        tk.Label(r, text=self._len_txt(b.get("secs")), bg=C_CARD, fg=C_MUTED, font=(FONT_BODY, 9)).pack(
            side="right", anchor="n")
        if b.get("h0") is not None and b.get("h1") is not None:
            tk.Label(box, text="Honey at start %s  ·  at end %s" % ("{:,}".format(int(b["h0"])),
                                                                    "{:,}".format(int(b["h1"]))),
                     bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8), anchor="w").pack(fill="x", padx=14, pady=(0, 6))
        note = None
        if b.get("honey") is None:
            note = "Couldn't read your honey this boost. Make sure the honey counter at the top of Roblox isn't covered."
        elif b.get("spent"):
            note = "You spent %s during this boost. It's added back so this only counts what you made." \
                   % fmt_honey(b["spent"])
        if note:
            tk.Label(box, text=note, bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8), anchor="w", justify="left",
                     wraplength=480).pack(fill="x", padx=14, pady=(0, 8))
        box = self._card_box(body, pady=(8, 0))
        g = tk.Frame(box, bg=C_CARD, padx=12, pady=8)
        g.pack(fill="x")
        for i in range(4):
            g.columnconfigure(i, weight=1, uniform="bst")
        srows = scorch_rows(b)
        sav = second_avg(srows)
        pops = int(b.get("pops") or 0)
        gap = b.get("gap")
        lines = int(b.get("lines") or 0)
        stats = [("scorching_star", "Scorch pops", str(pops), C_WHITE),
                 (None, "Average time between scorch pops", self._len_txt(gap) if gap else "--", C_WHITE),
                 ("x_flame", "X-Flame lineups", "%d/%d" % (lines, pops),
                  C_GREEN if pops and lines / float(pops) >= 0.5 else C_YELLOW),
                 ("x_flame", "2nd X-Flame (avg left)", "--" if sav is None else "%.1fs" % sav,
                  C_DIM if sav is None else self._ideal_col(sav))]
        for i, (ic, label, val, col) in enumerate(stats):
            c = tk.Frame(g, bg=C_CARD)
            c.grid(row=0, column=i, sticky="n")
            if ic:
                tk.Label(c, image=self.icon_framed(ic, 32), bg=C_CARD).pack()
            else:
                tk.Frame(c, bg=C_CARD, height=34, width=1).pack()
            tk.Label(c, text=label, bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8), justify="center",
                     wraplength=150, height=2).pack(pady=(3, 0))
            tk.Label(c, text=val, bg=C_CARD, fg=col, font=(FONT_HEAVY, 12)).pack()
        if srows:
            self._sc_rows = srows
            self._sc_box = tk.Frame(body, bg=C_PANEL)
            self._sc_box.pack(fill="x", pady=(8, 0))
            self._render_scorch()
        order = [k for k in (b.get("order") or []) if k in (b.get("buffs") or {})]
        if not order:
            return
        h = tk.Frame(body, bg=C_PANEL)
        h.pack(fill="x", pady=(12, 5))
        tk.Label(h, text="Tracked buffs · click one", bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8, "bold")).pack(
            side="left", padx=2)
        if b.get("tl"):
            Pill(h, "Uptime graph", command=lambda bb=b: self.open_uptime(bb), w=110, h=24,
                 font=(FONT_BODY, 8, "bold")).pack(side="right")
        grid = tk.Frame(body, bg=C_PANEL)
        grid.pack(fill="x")
        cols = 5
        for i in range(cols):
            grid.columnconfigure(i, weight=1, uniform="bbf")
        self._btiles = {}
        for i, k in enumerate(order):
            up, drops = b["buffs"][k]
            cell = RoundCard(grid, bg=C_PANEL)
            cell.grid(row=i // cols, column=i % cols, sticky="ew", padx=3, pady=3)
            cell.config(cursor="hand2")
            inn = cell.inner
            ic = "black_bear" if k == "bear_morph" else k
            name = "Bear Morph" if k == "bear_morph" else BUF_BY_ID[k]["name"]
            col = C_GREEN if up >= 90 else (C_YELLOW if up >= 75 else C_RED_HI)
            w1 = tk.Label(inn, image=self.icon_framed(ic, 34), bg=C_CARD, cursor="hand2")
            w1.pack(pady=(6, 1))
            w2 = tk.Label(inn, text=name, bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 8), cursor="hand2")
            w2.pack()
            w3 = tk.Label(inn, text="%d%%" % int(round(up)), bg=C_CARD, fg=col, font=(FONT_HEAVY, 10),
                          cursor="hand2")
            w3.pack(pady=(0, 6))
            for w in (w1, w2, w3, inn, cell):
                w.bind("<Button-1>", lambda e, kk=k: self._pick_buff(kk))
            self._btiles[k] = cell
        self._bdetail = self._card_box(body, pady=(6, 0), outline=C_RED)
        self._bdetail_card = self._bdetail.master
        dn = tk.Label(self._bdetail, text="", bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 10, "bold"), anchor="w")
        dn.pack(fill="x", padx=14, pady=(8, 2))
        vals = []
        for label in ("Uptime", "Times dropped"):
            rr = tk.Frame(self._bdetail, bg=C_CARD)
            rr.pack(fill="x", padx=14, pady=1)
            tk.Label(rr, text=label, bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 9)).pack(side="left")
            v = tk.Label(rr, text="", bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 9, "bold"))
            v.pack(side="right")
            vals.append(v)
        tk.Frame(self._bdetail, bg=C_CARD, height=6).pack()
        self._bdetail_lbls = (dn, vals[0], vals[1])
        self._bview = b
        self._bdetail_card.pack_forget()
        self.boost_pick = None

    SC_IDEAL = 15.0

    def _ideal_col(self, left):
        d = abs(left - self.SC_IDEAL)
        return C_GREEN if d <= 2.0 else (C_YELLOW if d <= 5.0 else C_RED_HI)

    def _render_scorch(self):
        box = getattr(self, "_sc_box", None)
        if box is None:
            return
        for ch in box.winfo_children():
            ch.destroy()
        rows = self._sc_rows
        is_open = bool(self.s.get("scorch_open", False))
        hide = bool(self.s.get("scorch_hide", False))
        got = [r["left"] for r in rows if r["left"] is not None]
        head = RoundCard(box, bg=C_PANEL)
        head.pack(fill="x")
        hd = tk.Frame(head.inner, bg=C_CARD, padx=14, pady=7, cursor="hand2")
        hd.pack(fill="x")
        parts = [tk.Label(hd, text="Scorch statistics · %d scorch%s" % (len(rows), "" if len(rows) == 1 else "es"),
                          bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 9, "bold"), cursor="hand2")]
        if got:
            best = min(got, key=lambda v: abs(v - self.SC_IDEAL))
            worst = max(got, key=lambda v: abs(v - self.SC_IDEAL))
            parts.append(tk.Label(hd, text="best %.1fs · worst %.1fs" % (best, worst), bg=C_CARD, fg=C_DIM,
                                  font=(FONT_BODY, 8), cursor="hand2"))
        for i, w in enumerate(parts):
            w.pack(side="left", padx=(0 if i == 0 else 10, 0))
        car = tk.Label(hd, text="Hide ▴" if is_open else "Show ▾", bg=C_CARD, fg=C_RED_HI,
                       font=(FONT_BODY, 9, "bold"), cursor="hand2")
        car.pack(side="right")

        def flip(_e=None):
            self.s["scorch_open"] = not is_open
            self.save_soon()
            self._render_scorch()
            self._fit_scroll_page()
        for w in [hd, car] + parts:
            w.bind("<Button-1>", flip)
        if not is_open:
            return
        bar = tk.Frame(box, bg=C_PANEL)
        bar.pack(fill="x", pady=(6, 3))
        tk.Label(bar, text="Target is about 15s left · green mark = lineup X-Flame · gold mark = 2nd X-Flame",
                 bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8)).pack(side="left", padx=2)
        hl = tk.Label(bar, text="Show unlined scorches" if hide else "Hide unlined scorches", bg=C_PANEL,
                      fg=C_RED_HI, font=(FONT_BODY, 8, "underline"), cursor="hand2")
        hl.pack(side="right", padx=2)

        def flip_hide(_e=None):
            self.s["scorch_hide"] = not hide
            self.save_soon()
            self._render_scorch()
            self._fit_scroll_page()
        hl.bind("<Button-1>", flip_hide)
        order = sorted(range(len(rows)), key=lambda i: (rows[i]["line"] is None, i))
        if hide:
            order = [i for i in order if rows[i]["line"] is not None]
        card = RoundCard(box, bg=C_PANEL)
        card.pack(fill="x")
        RH, HH = 30, 24
        wrap = tk.Frame(card.inner, bg=C_CARD)
        wrap.pack(fill="x", padx=4, pady=4)
        hdr = tk.Canvas(wrap, height=HH, bg=C_CARD, highlightthickness=0)
        hdr.pack(fill="x", padx=(0, 12))
        body = tk.Frame(wrap, bg=C_CARD)
        body.pack(fill="x")
        cv = tk.Canvas(body, height=min(len(order), 7) * RH, bg=C_CARD, highlightthickness=0)
        sb = ThemedScroll(body, cv.yview, C_CARD)
        cv.configure(yscrollcommand=sb.set, yscrollincrement=RH)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="x", expand=True)
        cv._own_scroll = True
        dim = _mix(C_CARD, C_WHITE, 0.30)
        line = _mix(C_CARD, C_LINE, 0.7)
        track = _mix(C_CARD, C_WHITE, 0.06)
        fill_on = _mix(C_CARD, C_RED, 0.35)
        fill_off = _mix(C_CARD, C_WHITE, 0.10)

        def cols(W):
            x_bar0 = 150
            x_bar1 = max(x_bar0 + 80, W - 110)
            return x_bar0, x_bar1

        def draw(_e=None):
            W = max(320, cv.winfo_width())
            x0, x1 = cols(W)
            hdr.delete("all")
            f = (FONT_BODY, 7, "bold")
            for x, t, a in ((8, "#", "w"), (40, "TIME", "w"), (96, "LINEUP", "w"), (W - 8, "SCORCH LEFT", "e")):
                hdr.create_text(x, HH / 2, text=t, anchor=a, fill=C_DIM, font=f)
            for k, t in enumerate(("0s", "15s", "30s", "45s")):
                x = x0 + (x1 - x0) * k / 3.0
                hdr.create_text(x, HH / 2, text=t, anchor="w" if k == 0 else ("e" if k == 3 else "center"),
                                fill=C_DIM, font=f)
            cv.delete("all")
            for r, i in enumerate(order):
                d = rows[i]
                y = r * RH
                off = d["line"] is None
                fg = dim if off else C_WHITE
                cv.create_line(0, y + RH - 1, W, y + RH - 1, fill=line)
                cv.create_text(8, y + RH / 2, text="#%d" % (i + 1), anchor="w", fill=dim if off else C_RED_HI,
                               font=(FONT_HEAVY, 9))
                cv.create_text(40, y + RH / 2, text="%d:%02d" % (int(d["at"]) // 60, int(d["at"]) % 60), anchor="w", fill=fg, font=(FONT_BODY, 8))
                tag = "ln%d" % i
                cv.create_text(104, y + RH / 2, text="–" if off else "✓", fill=dim if off else C_GREEN,
                               font=(FONT_HEAVY, 11), tags=tag)
                if not off:
                    cv.tag_bind(tag, "<Enter>", lambda e, yy=y, dd=d: cv.create_text(
                        118, yy + RH / 2, text="+%.1fs" % dd["line"], anchor="w", fill=C_GREEN,
                        font=(FONT_BODY, 7, "bold"), tags="tip"))
                    cv.tag_bind(tag, "<Leave>", lambda e: cv.delete("tip"))
                by0, by1 = y + RH / 2 - 5, y + RH / 2 + 5
                round_rect(cv, x0, by0, x1, by1, 5, fill=track, outline="")
                sec = d["second"]
                fx = x1 if (off or sec is None) else x0 + (x1 - x0) * min(45.0, sec) / 45.0
                if fx - x0 > 10:
                    round_rect(cv, x0, by0, fx, by1, 5, fill=fill_off if off else fill_on, outline="")
                for k in (1, 2):
                    xx = x0 + (x1 - x0) * k / 3.0
                    cv.create_line(xx, by0, xx, by1, fill=_mix(C_CARD, C_WHITE, 0.18))
                if not off:
                    xl = x0 + (x1 - x0) * max(0.0, min(45.0, d["line"])) / 45.0
                    cv.create_rectangle(xl - 1, by0 - 3, xl + 1, by1 + 3, fill=C_GREEN, outline="")
                if sec is not None and not off:
                    xs = x0 + (x1 - x0) * min(45.0, sec) / 45.0
                    cv.create_rectangle(xs - 2, by0 - 4, xs + 2, by1 + 4, fill=C_YELLOW, outline="")
                if off:
                    txt, col = "not counted", dim
                elif d["left"] is None:
                    txt, col = "no 2nd X-Flame", dim
                else:
                    txt, col = "%.1fs" % d["left"], self._ideal_col(d["left"])
                cv.create_text(W - 8, y + RH / 2, text=txt, anchor="e", fill=col,
                               font=(FONT_HEAVY if col not in (dim,) else FONT_BODY, 9))
            cv.configure(scrollregion=(0, 0, W, len(order) * RH))
        cv.bind("<Configure>", draw)
        draw()

    def _fit_scroll_page(self):
        cv = self._scrollers.get(str(self.pages.get("Boosts")))
        if cv is not None:
            self.root.after_idle(lambda: self._fit_scroll(cv))

    def open_uptime(self, b):
        try:
            from uptime_ui import UptimeWindow
            pal = dict(panel=C_PANEL, card=C_CARD, line=C_LINE, text=C_WHITE, dim=C_DIM, muted=C_MUTED, title=C_TITLE_BG, ico=os.path.join(ASSETS, "Phlox.ico"),
                       accent=C_RED, grid=_mix(C_CARD, C_WHITE, 0.07), heavy=FONT_HEAVY, body=FONT_BODY,
                       when=self._when_txt(b.get("when") or 0), honey=fmt_honey(b.get("honey")))
            w = getattr(self, "_uptime_win", None)
            if w is not None:
                try:
                    w.win.destroy()
                except tk.TclError:
                    pass
            self._uptime_win = UptimeWindow(self, b, pal)
        except Exception:
            traceback.print_exc()
            self.hint.config(text="couldn't open the uptime graph")

    def _pick_buff(self, k):
        b = getattr(self, "_bview", None)
        if b is None:
            return
        self.boost_pick = None if self.boost_pick == k else k
        for kk, cell in self._btiles.items():
            try:
                on = kk == self.boost_pick
                cell.set_outline(C_RED if on else C_LINE, 2 if on else 1)
            except tk.TclError:
                pass
        try:
            if self.boost_pick is None:
                self._bdetail_card.pack_forget()
                return
            up, drops = b["buffs"][k]
            name = "Bear Morph" if k == "bear_morph" else BUF_BY_ID[k]["name"]
            dn, vu, vd = self._bdetail_lbls
            dn.config(text=name)
            vu.config(text="%.1f%%" % up)
            vd.config(text=str(drops))
            if not self._bdetail_card.winfo_ismapped():
                self._bdetail_card.pack(fill="x", pady=(6, 0))
        except tk.TclError:
            pass

    def _build_layout_page(self, page):
        inner = self._scroll_area(page)
        RH = 44
        box = self._card_box(inner)
        custom = self.s["layout"].get("mode") == "custom"
        r = self._row(box, h=RH)
        _f, _l, self.place_sub = self._label(r, "Placement", " ")
        self.place_seg = self._seg(r, ["Auto", "Custom"], "Custom" if custom else "Auto", self._set_placement)
        self.place_seg.pack(side="right")
        r = self._row(box, h=RH)
        _f, _l, self.move_sub = self._label(r, "Move your indicators", " ")
        Pill(r, "Edit layout", command=self.open_layout_editor, w=104, h=28, parent_bg=C_CARD,
             font=(FONT_BODY, 9, "bold")).pack(side="right")
        r = self._row(box, h=RH)
        self.tidy_row = r.master
        self._label(r, "Tidy up", "Snap them back into a neat grid, no gaps")
        Pill(r, "Tidy up", command=self._tidy_layout, w=104, h=28, parent_bg=C_CARD, bg=C_OFF_BG, fg=C_WHITE,
             hover=C_OFF_HOV, font=(FONT_BODY, 9, "bold")).pack(side="right")
        r = self._row(box, h=RH)
        self.sizes_row = r.master
        self._label(r, "Indicator sizes", "Set them all back to the Size below")
        Pill(r, "Reset sizes", command=self._reset_sizes, w=104, h=28, parent_bg=C_CARD, bg=C_OFF_BG, fg=C_WHITE,
             hover=C_OFF_HOV, font=(FONT_BODY, 9, "bold")).pack(side="right")
        self._sizes_after = None
        r = self._row(box, h=RH)
        self.snap_row = r.master
        self._label(r, "Snap to grid")
        Check(r, bool(self.s["layout"].get("snap", True)), command=self._set_snap, size=22).pack(side="right")
        r = self._row(box, last=True, h=RH)
        self._label(r, "Hide indicators when you leave Roblox", "They come back when you click into Roblox")
        Check(r, bool(self.s.get("hide_away", True)), command=lambda v: self._set("hide_away", bool(v)),
              size=22).pack(side="right")

        h = self._head(inner, "Automatic placement", top=16)
        self.auto_note = tk.Label(h, text="·  only used with Auto", bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8))
        self.auto_box = self._card_box(inner)
        self.ov_sliders = {}
        for i, (lbl, key, a, b, fmt) in enumerate([("Indicators per row", "cols", 1, 6, "{}"),
                                                    ("Distance from right edge", "off_x", 0, 4000, "{}px"),
                                                    ("Move up / down", "off_y", -700, 700, "{}px")]):
            sl = Slider(self.auto_box, lbl, a, b, self.s[key], lambda v, k=key: self._set(k, v), fmt=fmt)
            sl.pack(fill="x", padx=12, pady=(12 if i == 0 else 8, 4))
            self.ov_sliders[key] = sl
        tk.Frame(self.auto_box, bg=C_CARD, height=10).pack()

        self._head(inner, "Style", top=16)
        sty = tk.Frame(inner, bg=C_PANEL)
        sty.pack(fill="x")
        self._style_imgs = []
        self._style_cards = {}
        for i, (key, label) in enumerate((("classic", "Classic"), ("ring", "Ring"), ("square", "Square ring"))):
            sty.columnconfigure(i, weight=1, uniform="s")
            on = self.s.get("tile_style", "classic") == key
            card = RoundCard(sty, outline=C_RED if on else C_LINE, width=2 if on else 1)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 4, 0 if i == 2 else 4))
            card.config(cursor="hand2")
            f = card.inner
            f.config(cursor="hand2")
            im = self._style_preview(key)
            self._style_imgs.append(im)
            a = tk.Label(f, image=im, bg=C_CARD, cursor="hand2")
            a.pack(pady=(8, 2))
            b = tk.Label(f, text=label, bg=C_CARD, fg=C_WHITE if on else C_MUTED, font=(FONT_BODY, 9, "bold"),
                         cursor="hand2")
            b.pack(pady=(0, 7))
            for wdg in (card, f, a, b):
                wdg.bind("<Button-1>", lambda e, k=key: self._set_style(k))
            self._style_cards[key] = (card, b)
        sb = self._card_box(inner, pady=(8, 0))
        for i, (lbl, key, a, b, fmt) in enumerate([("Size", "tile", 20, 150, "{}px"),
                                                    ("Opacity", "opacity", 30, 100, "{}%")]):
            sl = Slider(sb, lbl, a, b, self.s[key], lambda v, k=key: self._set(k, v), fmt=fmt)
            sl.pack(fill="x", padx=12, pady=(12 if i == 0 else 8, 4))
            self.ov_sliders[key] = sl
        tk.Frame(sb, bg=C_CARD, height=10).pack()
        tk.Frame(sb, bg=_mix(C_CARD, C_LINE, 0.7), height=1).pack(fill="x", padx=8)
        toggles = [("Show buff names", "show_names", None), ("Show timer text", "show_timer", None),
                   ("Grey out when inactive", "grey_inactive", "Off: inactive indicators are hidden"),
                   ("Flash Precise Marks when it's low", "flash_marks", None),
                   ("Turn red at warn time", "warn_tint", "The indicator lights up orange-red when it hits its warn time"),
                   ("Show credit", "show_credit", CREDIT + ", under your indicators")]
        for i, (lbl, key, sub) in enumerate(toggles):
            r = self._row(sb, last=i == len(toggles) - 1, h=RH)
            self._label(r, lbl, sub)
            Check(r, bool(self.s.get(key, True)), command=lambda v, k=key: self._set_look(k, v),
                  size=22).pack(side="right")
        rb = tk.Frame(inner, bg=C_PANEL)
        rb.pack(fill="x", pady=(12, 10))
        lb = tk.Label(rb, text="Reset size and position", bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8, "underline"),
                      cursor="hand2")
        lb.pack(side="right", padx=4)
        lb.bind("<Button-1>", lambda e: self._reset_pos())
        self._paint_auto_box()

    def _set_placement(self, v):
        if v == "Custom":
            if not self.s["layout"].get("pos"):
                self.open_layout_editor()
                return
            self.s["layout"]["mode"] = "custom"
        else:
            self.s["layout"]["mode"] = "auto"
        self.renderer._last = None
        self.save_soon()
        self._paint_auto_box()

    def _paint_auto_box(self):
        custom = self.s["layout"].get("mode") == "custom"
        for k in ("cols", "off_x", "off_y"):
            sl = self.ov_sliders.get(k)
            if sl is not None:
                try:
                    sl.set_enabled(not custom)
                except tk.TclError:
                    pass
        try:
            self.place_sub.config(text="You place and size each indicator" if custom
                                  else "Phlox lines them up for you")
            self.move_sub.config(text="Drag to move · scroll or drag a corner to resize" if custom
                                 else "Drag them anywhere on your screen")
            if custom:
                self.tidy_row.pack(fill="x", before=self.snap_row)
                self.sizes_row.pack(fill="x", before=self.snap_row)
                self.auto_note.pack(side="left")
            else:
                self.tidy_row.pack_forget()
                self.sizes_row.pack_forget()
                self.auto_note.pack_forget()
            self.auto_box.master.set_outline(_mix(C_CARD, C_LINE, 0.5) if custom else C_LINE)
            self.ov_sliders["tile"].winfo_children()[0].winfo_children()[0].config(
                text="Size  ·  starting size" if custom else "Size")
        except (tk.TclError, AttributeError, IndexError, KeyError):
            pass

    def _reset_sizes(self):
        self.s["layout"]["size"] = {}
        self.renderer._last = None
        self.save_soon()
        self.hint.config(text="every indicator is back to the Size below")

    def _set_snap(self, v):
        self.s["layout"]["snap"] = bool(v)
        self.save_soon()

    def _set_look(self, key, v):
        self.s[key] = bool(v)
        Renderer.SHOW_TIMER = bool(self.s.get("show_timer", True))
        Renderer.WARN_TINT = bool(self.s.get("warn_tint", True))
        self.renderer._last = None
        self.save_soon()
        self._home_seen = None

    def _build_hotbar_page(self, page):
        inner = self._scroll_area(page)
        top = self._card_box(inner)
        tr = tk.Frame(top, bg=C_CARD, padx=12, pady=8)
        tr.pack(fill="x")
        _f, _l, self.hb_sub = self._label(tr, "Hotbar macro", " ")
        self._paint_keep()
        self.macro_pill = Pill(tr, "Start", command=self.toggle_macro, w=92, h=28, parent_bg=C_CARD,
                               font=(FONT_BODY, 9, "bold"))
        self.macro_pill.pack(side="right")
        self.macro_status = tk.Label(tr, text="", bg=C_CARD, fg=C_MUTED, font=(FONT_BODY, 9, "bold"))
        self.macro_status.pack(side="right", padx=10)
        self.macro_sub = tk.Label(tr)
        self._head(inner, "Slots", reset=self._reset_slots)
        self.slot_box = self._card_box(inner)
        self._fill_slots()
        ob = self._card_box(inner, pady=(12, 10))
        r = self._row(ob)
        _f, _l, self.keep_sub = self._label(r, "Keep pressing when you leave Roblox",
                                             "Careful: it will also type 1-7 into chat, Discord or any app you click into")
        self.keep_sub.config(fg=C_YELLOW)
        Check(r, bool(self.s.get("keep_pressing", False)), command=self._set_keep, size=22).pack(side="right")
        r = self._row(ob)
        self._label(r, "Only during scorch", "Presses your slots for 45s after Scorching Star pops, then waits")
        Check(r, bool(self.s["macro"].get("scorch_only", False)),
              command=lambda v: (self.s["macro"].__setitem__("scorch_only", bool(v)), self.save_soon()),
              size=22).pack(side="right")
        r = self._row(ob, last=True)
        self._label(r, "Show \"MACRO ON\" above the indicators")
        Check(r, bool(self.s["macro"].get("indicator", True)), command=self._set_indicator, size=22).pack(side="right")
        self._build_coconut(inner)
        self._paint_keep()
        self._paint_macro()

    def _build_coconut(self, inner):
        c = self._coconut_cfg()
        self._head(inner, "Coconut for Haste", reset=self._reset_coconut)
        box = self._card_box(inner)
        r = self._row(box)
        tk.Label(r, image=self.icon_framed("haste"), bg=C_CARD).pack(side="left", padx=(0, 10))
        self._label(r, "Use Coconut for Haste", "Drops a coconut to keep Haste going - catching it is up to you")
        Check(r, bool(c["enabled"]), command=lambda v: self._set_coconut("enabled", bool(v)), size=22).pack(side="right")
        r = self._row(box)
        self._label(r, "Coconut is in slot")
        self._seg(r, list(range(1, 8)), int(c.get("slot", 7)), lambda v: self._set_coconut("slot", int(v)),
                  w=22).pack(side="right")
        r = self._row(box)
        self._label(r, "Use when Haste has this much left")
        ent, _ = self._numbox(r, "%gs" % c["at"], lambda var, fix: self._set_coconut_num("at", var, 0.5, 20, float, fix))
        ent.pack(side="right")
        r = self._row(box)
        self._label(r, "Also use when Haste isn't x10")
        Check(r, bool(c["until10"]), command=lambda v: self._set_coconut("until10", bool(v)), size=22).pack(side="right")
        r = self._row(box, last=True)
        self._label(r, "Use every")
        ent, _ = self._numbox(r, "%gs" % c["every"], lambda var, fix: self._set_coconut_num("every", var, 0.2, 30, float, fix))
        ent.pack(side="right")
        tk.Label(inner, text="Needs the hotbar macro running and tracking on, with Haste ticked.", bg=C_PANEL,
                 fg=C_DIM, font=(FONT_BODY, 8), anchor="w").pack(fill="x", pady=(6, 0), padx=2)

    def _set_keep(self, v):
        self.s["keep_pressing"] = bool(v)
        self.macro.always_on = bool(v)
        self.save_soon()
        self._paint_keep()

    def _paint_keep(self):
        on = bool(self.s.get("keep_pressing", False))
        try:
            self.hb_sub.config(text="Presses keys in any app" if on else "Only presses while Roblox is the active window")
        except (tk.TclError, AttributeError):
            pass
        try:
            if on:
                self.keep_sub.pack(fill="x")
            else:
                self.keep_sub.pack_forget()
        except (tk.TclError, AttributeError):
            pass

    def _fill_slots(self):
        for ch in self.slot_box.winfo_children():
            ch.destroy()
        m = self.s["macro"]
        c = self._coconut_cfg()
        coco = int(c.get("slot", 7)) if c.get("enabled") else None
        for i in range(7):
            r = self._row(self.slot_box, last=i == 6)
            locked = coco == i + 1
            if locked:
                lk = tk.Label(r, image=ui_icon("lock", 18, C_YELLOW), bg=C_CARD, width=20)
                lk.pack(side="left", padx=(0, 9))
            else:
                self._tick_box(r, m["slots"][i], lambda v, k=i: self._set_slot(k, v)).pack(side="left", padx=(0, 9))
            badge = tk.Canvas(r, width=22, height=22, bg=C_CARD, highlightthickness=0)
            round_rect(badge, 0, 0, 22, 22, 6, fill=_mix(C_CARD, C_RED, 0.25))
            badge.create_text(11, 11, text=str(i + 1), fill=C_WHITE, font=(FONT_BODY, 9, "bold"))
            badge.pack(side="left", padx=(0, 9))
            _f, _l, sub = self._label(r, "Slot %d" % (i + 1), "Used by Coconut for Haste" if locked else None)
            if locked:
                sub.config(fg=C_YELLOW)
                tk.Label(r, text="—", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 9), width=6).pack(side="right")
            else:
                ent, _v = self._numbox(r, "%gs" % m["intervals"][i], lambda var, fix, k=i: self._set_interval(k, var, fix))
                ent.pack(side="right")
            tk.Label(r, text="every", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 9)).pack(side="right", padx=6)

    def _reset_slots(self):
        self.s["macro"]["slots"] = [True] * 7
        self.s["macro"]["intervals"] = [1.0] * 7
        self.save_soon()
        self._fill_slots()

    def _set_slot(self, i, v):
        self.s["macro"]["slots"][i] = bool(v)
        self.save_soon()

    def _set_interval(self, i, var, fix=False):
        try:
            v = float(str(var.get()).strip().rstrip("sS").strip())
        except (ValueError, tk.TclError):
            if fix:
                var.set("%gs" % self.s["macro"]["intervals"][i])
            return
        if v >= 0.05:
            self.s["macro"]["intervals"][i] = v
            self.save_soon()
        if fix:
            var.set("%gs" % self.s["macro"]["intervals"][i])

    def _reset_coconut(self):
        self.s["macro"]["coconut"] = json.loads(json.dumps(DEFAULTS["macro"]["coconut"]))
        self.save_soon()
        self._rebuild()

    def _build_settings_page(self, page):
        inner = self._scroll_area(page)
        self._head(inner, "Theme", top=0)
        self._build_theme_row(inner)
        self._head(inner, "Hotkeys", reset=self._reset_hotkeys)
        box = self._card_box(inner)
        self._hk_ui = {}
        for i, (slot, title, req) in enumerate(self.HOTKEYS):
            self._hk_row(box, slot, title, req, last=i == len(self.HOTKEYS) - 1)

        self._head(inner, "Voice")
        self._build_voice_box(inner)


        self._head(inner, "Updates")
        box = self._card_box(inner)
        r = self._row(box)
        _f, _l, self.upd_lbl = self._label(r, "Phlox %s" % VERSION, " ")
        self._upd_seen = None
        Pill(r, "Check now", command=self._check_updates_now, w=96, h=26, parent_bg=C_CARD,
             font=(FONT_BODY, 9, "bold")).pack(side="right")
        r = self._row(box, last=True)
        self._label(r, "Check for updates when Phlox opens", "Asks GitHub (yerpanderp/Phlox) for the newest release")
        Check(r, bool(self.s.get("auto_update", True)), command=lambda v: self._set("auto_update", bool(v)),
              size=22).pack(side="right")
        self._head(inner, "Detection", reset=self._reset_detection)
        box = self._card_box(inner)
        self.det_sliders = {}
        r = self._row(box)
        self._label(r, "Read buffs from", "Monitor: if Phlox can't find Roblox")
        self._seg(r, ["Roblox", "Monitor"], "Monitor" if self.s["capture"] == "monitor" else "Roblox",
                  lambda v: (self._set("capture", "monitor" if v == "Monitor" else "window"),
                             self._paint_res_row())).pack(side="right")
        r = self._row(box)
        _f, self.res_lbl, self.res_sub = self._label(r, "Monitor resolution", "Used when reading from Monitor")
        cur = self.s.get("resolution", "Auto")
        Dropdown(r, "", RESOLUTIONS, cur if cur in RESOLUTIONS else "Auto", self._set_res).pack(side="right")
        self._paint_res_row()
        n_mon = 1
        try:
            with mss.mss() as sct:
                mons = sct.monitors[1:]
            n_mon = len(mons)
            opts = ["%d: %dx%d" % (i + 1, m["width"], m["height"]) for i, m in enumerate(mons)]
        except Exception:
            opts = ["1"]
        self.mon_opts = opts
        r = self._row(box)
        self._label(r, "Monitor", "Where your indicators show")
        cur = opts[max(0, min(n_mon - 1, int(self.s["monitor"]) - 1))]
        Dropdown(r, "", opts, cur, self._set_monitor).pack(side="right")
        sl = Slider(box, "Scans per second", 4, MAX_FPS, min(MAX_FPS, int(self.s["fps"])),
                    lambda v: self._set("fps", int(v)))
        sl.pack(fill="x", padx=12, pady=(6, 2))
        self.det_sliders["fps"] = sl
        r = self._row(box)
        f, lbl, sl = self._label(r, "Adaptive scanning", "Scans slower when nothing's changing to save CPU, "
                                                         "full speed when it matters. Still being tested")
        lbl.destroy()
        top = tk.Frame(f, bg=C_CARD)
        top.pack(fill="x", before=sl)
        tk.Label(top, text="Adaptive scanning", bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 10)).pack(side="left")
        tk.Label(top, text="BETA", bg=_mix(C_CARD, C_YELLOW, 0.2), fg=C_YELLOW, font=(FONT_BODY, 7, "bold"),
                 padx=5).pack(side="left", padx=(8, 0), pady=(2, 0))
        Check(r, bool(self.s.get("adaptive_scan_beta", False)),
              command=lambda v: self._set("adaptive_scan_beta", bool(v)), size=22).pack(side="right")
        sl = Slider(box, "Sensitivity", -0.15, 0.15, -float(self.s["strictness"]),
                    lambda v: self._set("strictness", round(-float(v), 2)), res=0.01, fmt="{:+.2f}")
        sl.pack(fill="x", padx=12, pady=(2, 2))
        self.det_sliders["strictness"] = sl
        tk.Label(box, text="Higher catches faint icons but can make mistakes. 0 is normal.", bg=C_CARD, fg=C_DIM,
                 font=(FONT_BODY, 8), anchor="w").pack(fill="x", padx=12, pady=(0, 8))

        self._head(inner, "Presets")
        tk.Label(inner, text="Each preset keeps everything: which indicators are on, where your tiles sit and their "
                             "sizes, voice, theme and lineup.",
                 bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8), anchor="w", justify="left", wraplength=460
                 ).pack(fill="x", pady=(0, 6))
        self.preset_box = self._card_box(inner, pady=(0, 10))
        self._fill_presets()
        foot = tk.Frame(inner, bg=C_PANEL)
        foot.pack(fill="x", pady=(0, 10))
        tl = tk.Label(foot, text="Show the tour again", bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8, "underline"),
                      cursor="hand2")
        tl.pack(side="right")
        tl.bind("<Button-1>", lambda e: self.start_tour())
        rl = tk.Label(foot, text="Save a report now", bg=C_PANEL, fg=C_DIM, font=(FONT_BODY, 8, "underline"),
                      cursor="hand2")
        rl.pack(side="right", padx=(0, 14))
        rl.bind("<Button-1>", lambda e: self.save_report())

    def _build_voice_box(self, inner):
        box = self._card_box(inner)
        r = self._row(box)
        tk.Label(r, image=ui_icon("volume", 18, C_RED_HI), bg=C_CARD).pack(side="left", padx=(0, 8))
        self._label(r, "Voice alerts", "Turn every spoken alert on or off")
        Pill(r, "Test voice", command=self._test_voice, w=92, h=26, parent_bg=C_CARD,
             font=(FONT_BODY, 9, "bold")).pack(side="right")
        Check(r, self.s["voice_master"], command=lambda v: self._set("voice_master", v), size=22).pack(
            side="right", padx=(0, 10))
        r = self._row(box)
        self._label(r, "Voice", "Robot voice, or a voice pack from your voices folder")
        packs = ["Robot voice"] + voice_packs()
        cur = self.s.get("voice_pack") or "Robot voice"
        if cur not in packs:
            cur = "Robot voice"
        Dropdown(r, "", packs, cur, self._set_pack).pack(side="right")
        sl = Slider(box, "Pitch (robot voice)", -10, 10, int(self.s.get("voice_pitch", 0)),
                    lambda v: self._set_voice_num("voice_pitch", int(v)), fmt="{:+d}")
        sl.pack(fill="x", padx=12, pady=(6, 2))
        sl = Slider(box, "Speed (robot voice)", -10, 10, int(self.s.get("voice_rate", 1)),
                    lambda v: self._set_voice_num("voice_rate", int(v)), fmt="{:+d}")
        sl.pack(fill="x", padx=12, pady=(2, 2))
        sl = Slider(box, "Volume", 0, 100, int(self.s["volume"]), self._set_volume, fmt="{}%")
        sl.pack(fill="x", padx=12, pady=(2, 6))
        r = self._row(box)
        self._label(r, "Talk when I tab out", "Off: voice alerts only while you're in Roblox")
        Check(r, bool(self.s.get("voice_away", False)), command=lambda v: self._set("voice_away", bool(v)),
              size=22).pack(side="right")
        r = self._row(box, last=True)
        self._label(r, "Voice packs", "Make a folder of .wav or .mp3 files named after each line. "
                                      "Missing lines use the robot voice.")
        Pill(r, "Open voices folder", command=self._open_voices, w=140, h=26, parent_bg=C_CARD,
             font=(FONT_BODY, 9, "bold")).pack(side="right")

    XF_BASE = 4.0
    XF_START = 0.45

    def _xf_flames(self, fuel=None):
        cfg = self.s.get("xflame") or {}
        if fuel is None:
            fuel = self._flame_fuel_on()
        return self.XF_BASE * (1.25 if cfg.get("spicy") else 1.0) * (1.5 if fuel else 1.0)

    def _flame_fuel_on(self):
        d = (self.state or {}).get("flame_fuel")
        return isinstance(d, dict) and (d.get("remaining") is None or d.get("remaining") > 0)

    def _build_xflame_box(self, inner):
        cfg = self.s.setdefault("xflame", dict(DEFAULTS["xflame"]))
        box = self._card_box(inner)
        r = self._row(box)
        tk.Label(r, image=self.icon_framed("x_flame"), bg=C_CARD).pack(side="left", padx=(0, 10))
        self._label(r, "Dark flames timer", "Tells you when to turn your X-Flame into dark flames")
        Check(r, bool(cfg.get("enabled", True)), command=lambda v: self._set_xf("enabled", bool(v)), size=22).pack(
            side="right")
        r = self._row(box)
        self._label(r, "Warn time", "Seconds before the flames run out")
        tk.Label(r, text="s left", bg=C_CARD, fg=C_MUTED, font=(FONT_BODY, 9, "bold")).pack(side="right")
        ent, _v = self._numbox(r, self._fmt_num(cfg.get("warn", 2.5)), self._set_xf_warn, width=5)
        ent.pack(side="right", padx=5)
        tk.Label(r, text="Warn at", bg=C_CARD, fg=C_MUTED, font=(FONT_BODY, 9, "bold")).pack(side="right")
        r = self._row(box)
        self._label(r, "Gifted Spicy Bee", "Flames last 25% longer")
        Check(r, bool(cfg.get("spicy", False)), command=lambda v: (self._set_xf("spicy", bool(v)),
                                                                  self._paint_xf_live()), size=22).pack(side="right")
        r = self._row(box)
        tk.Label(r, image=self.icon_framed("flame_fuel"), bg=C_CARD).pack(side="left", padx=(0, 10))
        self._label(r, "Flame Fuel", "Read from your buff bar - flames last 1.5x while it's active")
        self.xf_fuel = tk.Label(r, text="", font=(FONT_BODY, 8, "bold"), padx=9, pady=2)
        self.xf_fuel.pack(side="right")
        lf = tk.Frame(box, bg=_mix(C_CARD, C_PANEL, 0.5))
        lf.pack(fill="x", padx=12, pady=(4, 6))
        self.xf_live = tk.Label(lf, text="", bg=lf.cget("bg"), fg=C_MUTED, font=(FONT_BODY, 9), anchor="w")
        self.xf_live.pack(fill="x", padx=10, pady=6)
        r = self._row(box, last=True)
        self._label(r, 'Say "dark flames"', "Voice line when it's time")
        Check(r, bool(cfg.get("voice", True)), command=lambda v: self._set_xf("voice", bool(v)), size=22).pack(
            side="right")
        self._xf_live_sig = None
        self._paint_xf_live()

    def _paint_xf_live(self):
        lbl = getattr(self, "xf_live", None)
        if lbl is None:
            return
        fuel = self._flame_fuel_on()
        cfg = self.s.get("xflame") or {}
        sig = (fuel, bool(cfg.get("spicy")), float(cfg.get("warn", 2.5)), C_CARD)
        if sig == self._xf_live_sig:
            return
        self._xf_live_sig = sig
        try:
            if not lbl.winfo_exists():
                return
            self.xf_fuel.config(text="Active" if fuel else "Not active", fg=C_GREEN if fuel else C_DIM,
                                bg=_mix(C_CARD, C_GREEN, 0.16) if fuel else _mix(C_CARD, C_WHITE, 0.06))
            dur = self._xf_flames(fuel)
            after = max(0.0, dur - float(cfg.get("warn", 2.5)))
            lbl.config(text="X-Flame lasts %ss  -  warns %ss after the pop" % (self._fmt_num(round(dur, 2)),
                                                                         self._fmt_num(round(after, 2))))
        except tk.TclError:
            pass

    def _set_xf(self, key, v):
        self.s.setdefault("xflame", dict(DEFAULTS["xflame"]))[key] = v
        self.save_soon()

    def _set_xf_warn(self, var, fix=False):
        cfg = self.s.setdefault("xflame", dict(DEFAULTS["xflame"]))
        try:
            v = float(str(var.get()).strip().rstrip("sS").strip())
        except (ValueError, tk.TclError):
            if fix:
                var.set(self._fmt_num(cfg.get("warn", 2.5)))
            return
        v = round(max(0.0, min(7.0, v)), 1)
        cfg["warn"] = v
        if fix:
            var.set(self._fmt_num(v))
        self._paint_xf_live()
        self.save_soon()

    def _apply_voice(self):
        v = self.voice
        v.volume = self.s["volume"]
        v.pitch = int(self.s.get("voice_pitch", 0))
        v.rate = int(self.s.get("voice_rate", 1))
        p = self.s.get("voice_pack") or "Robot voice"
        v.pack = None if p == "Robot voice" else p

    def _set_pack(self, v):
        self.s["voice_pack"] = v
        self._apply_voice()
        self.save_soon()

    def _set_voice_num(self, key, v):
        self.s[key] = v
        self._apply_voice()
        self.save_soon()

    def _test_voice(self):
        self.voice.say("precision")

    def _open_voices(self):
        ensure_voices_dir()
        try:
            os.startfile(VOICES_DIR)
        except Exception:
            traceback.print_exc()

    def _build_theme_row(self, parent):
        box = self._card_box(parent)
        f = tk.Frame(box, bg=C_CARD, padx=12, pady=10)
        f.pack(fill="x")
        cur = self.s.get("theme", "Red")
        self._theme_imgs = []
        for i, name in enumerate(themes.PICKER):
            f.columnconfigure(i, weight=1, uniform="t")
            t = themes.get(name)
            on = name == cur
            cell = tk.Frame(f, bg=C_CARD, cursor="hand2")
            cell.grid(row=0, column=i)
            cv = tk.Canvas(cell, width=34, height=34, bg=C_CARD, highlightthickness=0, cursor="hand2")
            cv.pack()
            if on:
                aa_oval(cv, 1, 1, 33, 33, fill=C_CARD, outline=C_WHITE, width=2)
            dot = {"Black": "#0b0b0b", "White": "#ffffff"}.get(name, t["accent"])
            aa_oval(cv, 7, 7, 27, 27, fill=dot, outline=_mix(C_CARD, C_WHITE, 0.35) if name in ("Black", "White")
                    else dot, width=1)
            lb = tk.Label(cell, text=name, bg=C_CARD, fg=C_WHITE if on else C_DIM, font=(FONT_BODY, 8,
                          "bold" if on else "normal"), cursor="hand2")
            lb.pack(pady=(2, 0))
            for w in (cell, cv, lb):
                w.bind("<Button-1>", lambda e, n=name: self._set_theme(n))

    def _paint_res_row(self):
        try:
            mon = self.s["capture"] == "monitor"
            self.res_lbl.config(fg=C_WHITE if mon else C_DIM)
        except (tk.TclError, AttributeError):
            pass

    def _reset_hotkeys(self):
        self.s["hotkey"] = dict(DEFAULTS["hotkey"])
        self.s["macro"]["hotkey"] = dict(DEFAULTS["macro"]["hotkey"])
        self.s["hide_hotkey"] = None
        self.s["report_hotkey"] = dict(DEFAULTS["report_hotkey"])
        self.s["boost_hotkey"] = None
        self.save_soon()
        self._start_hotkey()
        self._rebuild()

    def _reset_detection(self):
        for k in ("fps", "strictness", "capture", "resolution", "monitor", "adaptive_scan_beta"):
            if k in DEFAULTS:
                self.s[k] = DEFAULTS[k]
        self.save_soon()
        self._rebuild()

    PRESET_SKIP = ("presets", "win", "tour_done", "enabled")

    def _presets(self):
        p = self.s.setdefault("presets", {})
        p.setdefault("names", [])
        p.setdefault("data", {})
        if not p["names"]:
            p["names"] = ["Preset 1"]
        if p.get("current") not in p["names"]:
            p["current"] = p["names"][0]
        for n in p["names"]:
            if n not in p["data"]:
                p["data"][n] = self._snapshot()
        return p

    def _snapshot(self):
        snap = {k: json.loads(json.dumps(v)) for k, v in self.s.items() if k not in self.PRESET_SKIP}
        snap["_enabled"] = dict(self.enabled)
        return snap

    def _fill_presets(self):
        for ch in self.preset_box.winfo_children():
            ch.destroy()
        p = self._presets()
        for name in p["names"]:
            cur = name == p["current"]
            r = self._row(self.preset_box)
            dot = tk.Canvas(r, width=16, height=16, bg=C_CARD, highlightthickness=0)
            aa_oval(dot, 2, 2, 14, 14, fill=C_GREEN if cur else C_CARD, outline=C_GREEN if cur else C_DIM, width=1.5)
            dot.pack(side="left", padx=(0, 9))
            nm = tk.Label(r, text=name, bg=C_CARD, fg=C_WHITE, font=(FONT_BODY, 10), anchor="w")
            nm.pack(side="left")
            if cur:
                tk.Label(r, text="  · in use", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8)).pack(side="left")
            tk.Frame(r, bg=C_CARD).pack(side="left", fill="x", expand=True)
            Pill(r, "Save" if cur else "Load", command=(lambda n=name: self._preset_save(n)) if cur else
                 (lambda n=name: self._preset_load(n)), w=62, h=26, parent_bg=C_CARD,
                 font=(FONT_BODY, 9, "bold")).pack(side="right")
            pen = tk.Label(r, text="Rename", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8, "underline"), cursor="hand2")
            pen.pack(side="right", padx=10)
            pen.bind("<Button-1>", lambda e, n=name, lbl=nm, row=r, d=dot: self._preset_rename(n, lbl, row, d))
        r = self._row(self.preset_box, last=True)
        add = tk.Label(r, text="+  New preset", bg=C_CARD, fg=C_MUTED, font=(FONT_BODY, 9, "bold"), cursor="hand2")
        add.pack(side="left")
        add.bind("<Button-1>", lambda e: self._preset_new())

    def _preset_save(self, name):
        p = self._presets()
        p["data"][name] = self._snapshot()
        save_settings(self.s)
        self.hint.config(text="saved to " + name)

    def _preset_load(self, name):
        p = self._presets()
        snap = json.loads(json.dumps(p["data"].get(name) or {}))
        old_cur = p["current"]
        p["data"][old_cur] = self._snapshot()
        en = snap.pop("_enabled", None)
        for k, v in snap.items():
            if k in self.s and k not in self.PRESET_SKIP:
                self.s[k] = v
        if en:
            self.enabled.update(en)
            self.s["enabled"] = dict(self.enabled)
        p["current"] = name
        save_settings(self.s)
        self._apply_voice()
        self.macro.always_on = bool(self.s.get("keep_pressing", False))
        Renderer.STYLE = self.s.get("tile_style", "classic")
        Renderer.SHOW_TIMER = bool(self.s.get("show_timer", True))
        Renderer.WARN_TINT = bool(self.s.get("warn_tint", True))
        self.root.attributes("-topmost", bool(self.s.get("menu_on_top")))
        self._start_hotkey()
        self.renderer._last = None
        self._ov_sig = None
        self._rebuild(self.s.get("theme", "Classic Red"))
        self.hint.config(text="loaded " + name)

    def _preset_new(self):
        p = self._presets()
        p["data"][p["current"]] = self._snapshot()
        i = len(p["names"]) + 1
        while "Preset %d" % i in p["names"]:
            i += 1
        name = "Preset %d" % i
        p["names"].append(name)
        p["data"][name] = self._snapshot()
        p["current"] = name
        save_settings(self.s)
        self._fill_presets()

    def _preset_rename(self, name, lbl, row, dot):
        var = tk.StringVar(value=name)
        ent = tk.Entry(row, textvariable=var, width=18, bg=C_INPUT, fg=C_WHITE, insertbackground=C_WHITE,
                       relief="flat", font=(FONT_BODY, 10), highlightthickness=1, highlightcolor=C_RED,
                       highlightbackground=C_INPUT_LINE)
        lbl.pack_forget()
        ent.pack(side="left", after=dot)
        ent.focus_set()
        ent.select_range(0, "end")

        def done(_e=None):
            new = var.get().strip()[:24]
            p = self._presets()
            if new and new != name and new not in p["names"]:
                p["names"][p["names"].index(name)] = new
                p["data"][new] = p["data"].pop(name)
                if p["current"] == name:
                    p["current"] = new
                save_settings(self.s)
            self._fill_presets()
        ent.bind("<Return>", done)
        ent.bind("<FocusOut>", done)
        ent.bind("<Escape>", lambda e: self._fill_presets())

    def _set(self, key, v):
        self.s[key] = v
        self.save_soon()
        if key in ("capture", "monitor", "resolution", "icon_px"):
            self.scanner.region = None

    def _set_duration(self, key, var):
        try:
            v = float(var.get())
        except (ValueError, tk.TclError):
            return
        if 0.5 <= v <= 7200:
            self.s["durations"][key] = v
            self.save_soon()

    def _set_monitor(self, v):
        try:
            self._set("monitor", int(str(v).split(":")[0]))
        except ValueError:
            pass

    def _set_res(self, v):
        self._set("resolution", v)

    def _set_volume(self, v):
        self.s["volume"] = v
        self.voice.volume = v
        self.save_soon()

    def _set_menu_top(self, v):
        self._set("menu_on_top", v)
        self.root.attributes("-topmost", bool(v))

    def _reset_pos(self):
        for k in ("tile", "cols", "off_x", "off_y", "opacity", "morph_tiles"):
            self.s[k] = DEFAULTS[k]
        self.s["layout"] = json.loads(json.dumps(DEFAULTS["layout"]))
        self.renderer._last = None
        for k, sl in getattr(self, "ov_sliders", {}).items():
            try:
                sl.set_value(self.s[k])
            except tk.TclError:
                pass
        self.save_soon()
        if hasattr(self, "place_seg"):
            self.place_seg.set_value("Auto")
            self._paint_auto_box()
        self.hint.config(text="indicators reset to the default size and position")

    HOTKEYS = [("hotkey", "Start / stop tracking", True),
               ("macro", "Start / stop hotbar macro", True),
               ("boost_hotkey", "Start / end boost", False),
               ("hide_hotkey", "Show / hide indicators", False),
               ("report_hotkey", "Save a report", False)]
    HK_NAME = {"hotkey": "toggle", "macro": "macro", "boost_hotkey": "boost", "hide_hotkey": "hide",
               "report_hotkey": "report"}

    def _hk_get(self, slot):
        if slot == "macro":
            return self.s["macro"]["hotkey"]
        return self.s.get(slot)

    def _hk_set(self, slot, hk):
        if slot == "macro":
            self.s["macro"]["hotkey"] = hk
        else:
            self.s[slot] = hk

    def _hk_row(self, box, slot, title, req, last=False):
        r = self._row(box, last=last)
        _f, _l, err = self._label(r, title, " ")
        err.config(fg=C_RED_HI)
        err.pack_forget()
        pill = Pill(r, "Change", command=lambda s_=slot: self._rebind_slot(s_), w=80, h=26, parent_bg=C_CARD,
                    font=(FONT_BODY, 9, "bold"))
        pill.pack(side="right")
        hk = self._hk_get(slot)
        lbl = tk.Label(r, text=hk["label"] if hk else "None", bg=C_CARD, fg=C_RED_HI if hk else C_DIM,
                       font=(FONT_HEAVY, 11))
        lbl.pack(side="right", padx=10)
        clear = None
        if not req:
            clear = tk.Label(r, text="clear", bg=C_CARD, fg=C_DIM, font=(FONT_BODY, 8, "underline"), cursor="hand2")
            clear.bind("<Button-1>", lambda e, s_=slot: self._clear_slot(s_))
            if hk:
                clear.pack(side="right")
        self._hk_ui[slot] = (err, pill, lbl, clear)

    def _start_hotkey(self):
        if self.hotkey:
            self.hotkey.stop()
            self.hotkey.join(timeout=0.5)
        keys = {self.HK_NAME[slot]: self._hk_get(slot) for slot, _t, _r in self.HOTKEYS}
        self.hotkey = HotkeyThread(keys, self.q)
        self.hotkey.start()
        self.root.after(300, self._check_hotkey)

    def _check_hotkey(self):
        for slot, title, _req in self.HOTKEYS:
            hk = self._hk_get(slot)
            if hk and self.hotkey.status.get(self.HK_NAME[slot]) is False:
                self.hint.config(text="%s (%s) is used by another app - pick a different one"
                                      % (hk["label"], title.lower()))
                return
        self.hint.config(text="")

    def _capture_key(self, pill, done):
        pill.set(text="Press a key...", bg=C_ACT_BG, fg=C_ACT_FG)
        self.root.focus_force()

        def on_key(e):
            if e.keysym in ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R"):
                return
            self.root.unbind("<KeyPress>")
            if e.keysym == "Escape":
                pill.set(text="Change", bg=C_RED, fg=C_ON)
                return
            vk = keysym_to_vk(e.keysym)
            if vk is None:
                pill.set(text="Key not supported", bg=C_RED, fg=C_ON)
                self.root.after(1500, lambda: pill.set(text="Change"))
                return
            mods, parts = 0, []
            if e.state & 0x4:
                mods |= MOD_CONTROL; parts.append("Ctrl")
            if e.state & 0x20000:
                mods |= MOD_ALT; parts.append("Alt")
            if e.state & 0x1:
                mods |= MOD_SHIFT; parts.append("Shift")
            name = e.keysym.upper() if len(e.keysym) == 1 else e.keysym
            pill.set(text="Change", bg=C_RED, fg=C_ON)
            done(dict(vk=vk, mods=mods, label="+".join(parts + [name])))
        self.root.bind("<KeyPress>", on_key)

    def _hotkey_problem(self, hk, slot):
        same = lambda a, b: bool(a and b) and int(a["vk"]) == int(b["vk"]) and int(a["mods"]) == int(b["mods"])
        mine = self._hk_get(slot)
        if same(hk, mine):
            return None
        for other, title, _req in self.HOTKEYS:
            if other != slot and same(hk, self._hk_get(other)):
                return "Already used for " + title
        if not hk["mods"] and 0x31 <= int(hk["vk"]) <= 0x37:
            return "This is a hotbar key"
        if not hk["mods"] and int(hk["vk"]) == VK_F6:
            return "Phlox uses F6 for recording"
        try:
            if user32.RegisterHotKey(None, 0x7F00, int(hk["mods"]) | MOD_NOREPEAT, int(hk["vk"])):
                user32.UnregisterHotKey(None, 0x7F00)
            else:
                return "Another app is using this key"
        except Exception:
            pass
        return None

    def _hotkey_error(self, lbl, text):
        try:
            if getattr(lbl, "_after", None):
                self.root.after_cancel(lbl._after)
            lbl.config(text="⚠  " + text)
            lbl.pack(fill="x")
            lbl._after = self.root.after(4000, lambda: lbl.pack_forget() if lbl.winfo_exists() else None)
        except tk.TclError:
            pass

    def _rebind_slot(self, slot):
        err, pill, lbl, clear = self._hk_ui[slot]

        def done(hk):
            bad = self._hotkey_problem(hk, slot)
            if bad:
                self._hotkey_error(err, bad)
                return
            err.pack_forget()
            self._hk_set(slot, hk)
            self.save_soon()
            lbl.config(text=hk["label"], fg=C_RED_HI)
            if clear is not None and not clear.winfo_ismapped():
                clear.pack(side="right", before=lbl)
            self._after_hotkey_change(slot)
        self._capture_key(pill, done)

    def _clear_slot(self, slot):
        self._hk_set(slot, None)
        self.save_soon()
        err, pill, lbl, clear = self._hk_ui[slot]
        lbl.config(text="None", fg=C_DIM)
        if clear is not None:
            clear.pack_forget()
        self._after_hotkey_change(slot)

    def _after_hotkey_change(self, slot):
        self._start_hotkey()
        if slot == "hotkey":
            self._paint_status()
        elif slot == "macro":
            self._macro_seen = None
            self._paint_macro()
        self._paint_boost_key()

    def _update_lineup(self):
        L = self.s["lineup"]
        res = evaluate_lineup(self.state, L) if (self.tracking and L["enabled"]) else None
        if res and L.get("scorch_only") and self.state.get("_scorch", 0) <= 0:
            res = dict(res, ready=False, scorch_wait=True)
        self.lineup = res
        ready = bool(res and res["ready"])
        now = time.time()
        if ready and not self._lu_was_ready and L.get("voice", True) and self.s["voice_master"] \
                and now - self._lu_voice_t > 4.0 and self._voice_here():
            self.voice.say("go for smiley")
            self._lu_voice_t = now
        self._lu_was_ready = ready
        if not hasattr(self, "lu_status"):
            return
        key = None if res is None else (res["ready"], res["met"], res["total"],
                                        None if res["valid_for"] is None else round(res["valid_for"], 1),
                                        tuple((p[0], p[1], p[2]) for p in res["parts"]))
        key = (L["enabled"], key, bool(res and res.get("scorch_wait")), bool(self.tracking and self.roblox_found))
        if key == self._lu_seen:
            return
        self._lu_seen = key
        try:
            if res is None:
                self.lu_status.config(text="Off" if not L["enabled"] else "Paused", fg=C_DIM)
                self.lu_count.config(text="")
                self.lu_sub.config(text="Turn on \"Watch my lineup\" to check it" if not L["enabled"]
                                   else "Tracking is paused")
                for m in self.lu_marks.values():
                    m.config(text="", bg=m.master.cget("bg"))
                self._lu_prog_val = (0, 0, False)
                self._draw_lu_prog()
                return
            self.lu_count.config(text="%d of %d" % (res["met"], res["total"]))
            if res["ready"]:
                self.lu_status.config(text="Ready", fg=C_GREEN)
                vf = res["valid_for"]
                self.lu_sub.config(text="Lineup good for %.1fs" % vf if vf is not None else "Lineup ready")
            elif res.get("scorch_wait") and res["met"] == res["total"]:
                self.lu_status.config(text="Waiting for scorch", fg=C_YELLOW)
                self.lu_sub.config(text="Lineup is good - goes off when Scorching Star pops")
            else:
                self.lu_status.config(text="Not ready", fg=C_YELLOW if res["met"] else C_DIM)
                missing = [p[0] for p in res["parts"] if not p[1]]
                self.lu_sub.config(text="Missing: " + ", ".join(missing))
            self._lu_prog_val = (res["met"], res["total"], res["ready"])
            self._draw_lu_prog()
            shown = {p[0]: p for p in res["parts"]}
            live = self.tracking and self.roblox_found
            for name, lab in self.lu_marks.items():
                p = shown.get(name)
                if p is None:
                    lab.config(text="off", fg=C_DIM, bg=_mix(C_CARD, C_WHITE, 0.06))
                elif not live:
                    lab.config(text="--", fg=C_DIM, bg=_mix(C_CARD, C_WHITE, 0.06))
                else:
                    good = p[1]
                    lab.config(text=(p[2] + " " if p[2] else "") + ("\u2713" if good else "missing" if not p[2] else "\u2717"),
                               fg=C_GREEN if good else C_YELLOW,
                               bg=_mix(C_CARD, C_GREEN if good else C_YELLOW, 0.14))
        except tk.TclError:
            pass

    def _build_banner(self):
        bw = tk.Toplevel(self.root)
        bw.overrideredirect(True)
        bw.configure(bg="#010101")
        bw.attributes("-topmost", True)
        self.bn_lbl = tk.Label(bw, bg="#010101", bd=0, highlightthickness=0)
        self.bn_lbl.pack()
        self.bn = bw
        bw.update_idletasks()
        self.bn_hwnd = make_click_through(bw)
        self.bn_visible = None
        self._bn_img = None
        self._banner_preview_until = 0.0
        self.bn_smooth = self.smooth
        if not self.bn_smooth:
            bw.attributes("-transparentcolor", "#010101")
        force_topmost(self.bn_hwnd)

    def _draw_banner(self):
        L = self.s["lineup"]
        preview = time.time() < self._banner_preview_until
        show = preview or bool(self.lineup and self.lineup["ready"] and L.get("banner", True))
        mx, my, mw, mh = self._mon_cache
        if not show:
            if self.bn_visible is not False:
                self._paint_banner(Image.new("RGBA", (2, 2), (0, 0, 0, 0)), mx, my)
                self.bn_visible = False
            return
        self.bn_visible = True
        vf = 4.2 if preview else self.lineup["valid_for"]
        pulse = 0.5 + 0.5 * math.sin(time.time() * 4.0)
        img = smiley_banner(self.renderer, vf, self.s.get("theme", "Classic Red"), pulse=pulse)
        x = mx + (mw - img.width) // 2
        y = my + int(mh * 0.70) - img.height // 2
        self._paint_banner(img, x, y)

    def _paint_banner(self, img, x, y):
        if self.bn_smooth:
            try:
                if self.painter.paint(self.bn_hwnd, img, x, y, 255):
                    return
            except Exception:
                traceback.print_exc()
            self.bn_smooth = False
            self.bn.attributes("-transparentcolor", "#010101")
        self._bn_img = ImageTk.PhotoImage(flatten_on_key(img))
        self.bn_lbl.configure(image=self._bn_img)
        self.bn.geometry("%dx%d+%d+%d" % (img.width, img.height, x, y))

    def _macro_gate(self):
        if not self.s["macro"].get("scorch_only"):
            return True
        return self.tracking and self.state.get("_scorch", 0) > 0

    def _macro_settings(self):
        m = self.s["macro"]
        return list(m["slots"]), list(m["intervals"])

    def _coconut_cfg(self):
        c = self.s["macro"].setdefault("coconut", {})
        for k, v in DEFAULTS["macro"]["coconut"].items():
            c.setdefault(k, v)
        return c

    def _coconut_need(self):
        c = self._coconut_cfg()
        if not c.get("enabled"):
            return None
        slot = int(c.get("slot", 7))
        if not 1 <= slot <= 7:
            return None
        info = dict(slot=slot, every=float(c.get("every", 1.0)), need=False)
        if not self.tracking or not self.enabled.get("haste") or self.preview:
            return info
        h = self.state.get("haste")
        if h is None:
            info["need"] = True
            return info
        rem = h.get("remaining")
        stack = h.get("stack") or 1
        if rem is not None and rem <= float(c.get("at", 6.0)):
            info["need"] = True
        elif c.get("until10", True) and stack < 10:
            info["need"] = True
        return info

    def _set_coconut(self, key, value):
        self._coconut_cfg()[key] = value
        self.save_soon()
        if key in ("slot", "enabled") and hasattr(self, "slot_box"):
            try:
                self._fill_slots()
            except tk.TclError:
                pass

    def _set_coconut_num(self, key, var, lo, hi, cast=float, fix=False):
        try:
            v = cast(float(str(var.get()).strip().rstrip("sS").strip()))
        except (ValueError, tk.TclError):
            if fix:
                var.set("%gs" % self._coconut_cfg()[key])
            return
        v = max(lo, min(hi, v))
        if fix:
            var.set("%gs" % v)
        self._set_coconut(key, v)

    def toggle_macro(self):
        if self.macro.running:
            self.macro.stop_macro()
        else:
            self.macro.start_macro()
        self._paint_macro()

    def _paint_macro(self):
        self._home_seen = None
        try:
            self._paint_dots()
        except Exception:
            pass
        if not hasattr(self, "macro_pill"):
            return
        try:
            if self.macro.running:
                self.macro_pill.set(text="Stop", bg=C_ACT_BG, fg=C_ACT_FG, hover=C_ACT_HOV)
                w = self.macro.waiting
                g = getattr(self.macro, "gated", False)
                self.macro_status.config(text="Waiting for Roblox" if w else "Waiting for scorch" if g else "Running",
                                         fg=C_YELLOW if (w or g) else C_GREEN)
            else:
                self.macro_pill.set(text="Start", bg=C_RED, fg=C_ON, hover=C_RED_HI)
                self.macro_status.config(text="Off · " + self.s["macro"]["hotkey"]["label"], fg=C_MUTED)
        except tk.TclError:
            pass

    def _set_indicator(self, v):
        self.s["macro"]["indicator"] = bool(v)
        self.save_soon()

    def toggle(self):
        self.tracking = not self.tracking
        if not self.tracking:
            self.state = {}
        self._paint_status()

    def _paint_status(self):
        self._home_seen = None
        try:
            self._paint_dots()
        except Exception:
            pass

    def _build_overlay(self):
        ov = tk.Toplevel(self.root)
        ov.overrideredirect(True)
        ov.configure(bg="#010101")
        ov.attributes("-topmost", True)
        self.ov_lbl = tk.Label(ov, bg="#010101", bd=0, highlightthickness=0)
        self.ov_lbl.pack()
        self.ov = ov
        ov.update_idletasks()
        self.ov_hwnd = make_click_through(ov)
        try:
            self.painter = LayeredPainter()
        except Exception:
            self.painter = None
        self.smooth = self.painter is not None
        self._ov_img = None
        self._ov_size = None
        self._ov_hidden = False
        self._last_top = 0
        self._mon_t = 0.0
        self._mon_cache = (0, 0, 1920, 1080)

    def _away_hidden(self):
        if not self.s.get("hide_away", True) or not self.roblox_found or self.s["capture"] != "window":
            return False
        now = time.time()
        if now - getattr(self, "_away_t", 0) > 0.15:
            self._away_t = now
            self._away_v = not (roblox_active() or phlox_active())
        return self._away_v

    def _monitor_rect(self):
        try:
            with mss.mss() as sct:
                mons = sct.monitors[1:]
            m = mons[max(0, min(len(mons) - 1, int(self.s["monitor"]) - 1))]
            return m["left"], m["top"], m["width"], m["height"]
        except Exception:
            return 0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight()

    def tile_keys(self):
        n = max(1, min(MAX_MORPH_TILES, int(self.s.get("morph_tiles", 3))))
        any_morph = any(self.enabled.get(m["id"]) for m in MORPHS)
        out = []
        for key in self.tile_order():
            if key.startswith("_morph"):
                if any_morph and int(key[-1]) < n:
                    out.append(key)
            elif self.enabled.get(key):
                out.append(key)
        return out

    PREVIEW_STATE = {"precision": dict(remaining=17.0, stack=None), "precise_marks": dict(remaining=None, stack=3),
                     "inspire": dict(remaining=3.2, stack=4), "baby_love": dict(remaining=24.0, stack=None),
                     "haste": dict(remaining=12.4, stack=7), "melody": dict(remaining=21.0, stack=None),
                     "focus": dict(remaining=14.0, stack=10), "red_boost": dict(remaining=9.5, stack=10),
                     "red_petal": dict(remaining=7.5, stack=36),
                     "field_boost": dict(remaining=640, stack=4), "super_smoothie": dict(remaining=1100, stack=None),
                     "flame_fuel": dict(remaining=11.0, stack=None),
                     "_morph_slots": ["mother_bear", "science_bear", None],
                     "mother_bear": dict(remaining=22, stack=None), "science_bear": dict(remaining=9, stack=None),
                     "x_flame": dict(stack=20, cooldown=None), "scorching_star": dict(stack=None, cooldown=45.0),
                     "dark_heat": dict(stack=23), "field_corruption": dict(stack=63)}

    def _specs(self, preview=None):
        preview = self.preview if preview is None else preview
        st = self.state if (self.tracking and not preview) else {}
        if preview:
            st = self.PREVIEW_STATE
        n = max(1, min(MAX_MORPH_TILES, int(self.s.get("morph_tiles", 3))))
        slots = list(st.get("_morph_slots", [])) + [None] * MAX_MORPH_TILES
        if n < MAX_MORPH_TILES:
            act = [m for m in slots if m and self.enabled.get(m)]
            slots = act + [None] * MAX_MORPH_TILES
        specs = []
        for key in self.tile_keys():
            if key.startswith("_morph"):
                mid = slots[int(key[-1])] if slots else None
                if mid and self.enabled.get(mid):
                    d = st.get(mid, {})
                    name = next(m["name"] for m in MORPHS if m["id"] == mid)
                    specs.append(dict(tk=key, key=mid, name=name, active=True, remaining=d.get("remaining"),
                                      dur=self.s["durations"].get("bear_morph", MORPH_DUR), stack=None, kind="timer",
                                      warn_on=False))
                else:
                    specs.append(dict(tk=key, key="black_bear", name="Bear Morph", active=False, remaining=None,
                                      dur=MORPH_DUR, stack=None, kind="timer"))
                continue
            b = BUF_BY_ID[key]
            d = st.get(key)
            if key == "scorching_star" and d is not None and (st.get("_scorch") or 0) > 0:
                specs.append(dict(tk=key, key=key, name=b["name"], active=True, kind="timer", lit=True,
                                  remaining=float(st["_scorch"]), dur=SCORCH_DUR, stack=None, warn_on=False,
                                  show_stack=False))
                continue
            if b["kind"] == "ability":
                specs.append(dict(tk=key, key=key, name=b["name"], active=d is not None, kind="ability",
                                  stack=d.get("stack") if d else None, cap=b["cap"], cd_total=b["cd"],
                                  cooldown=d.get("cooldown") if d else None, remaining=None, dur=None,
                                  show_stack=False))
                continue
            if b["kind"] in ("count", "pct"):
                specs.append(dict(tk=key, key=key, name=b.get("short", b["name"]), active=d is not None, kind=b["kind"],
                                  stack=d.get("stack") if d else None, remaining=None, dur=None,
                                  show_stack=False))
                continue
            rem = d.get("remaining") if d else None
            wa = self.s.get("warn_at", {}).get(key, b["warn"])
            warn_on = bool(d and wa and rem is not None and rem <= wa)
            specs.append(dict(tk=key, key=key, name=b["name"].replace(" (Pepper x4)", ""), active=d is not None,
                              remaining=rem, dur=self.s["durations"].get(key, b["dur"]) if b["dur"] else None,
                              stack=d.get("stack") if d else None,
                              kind=b["kind"], warn_on=warn_on, show_stack=key not in ("field_boost", "precision"),
                              flash=(key == "precise_marks" and bool(self.s.get("flash_marks", True))
                                     and self.tracking and not preview
                                     and (d is None or (d.get("stack") or 0) < self._marks_n()))))
        return specs

    def layout_positions(self, keys=None, default=False):
        keys = self.tile_keys() if keys is None else keys
        S = int(self.s["tile"])
        rel, (W, H) = self.renderer.auto_positions(keys, S=S, cols=int(self.s["cols"]),
                                                   show_name=bool(self.s["show_names"]),
                                                   watermark=bool(self.s.get("show_credit", True)))
        _, _, mw, mh = self._mon_cache
        ox = mw - W - int(self.s["off_x"])
        oy = mh // 2 - H // 2 + int(self.s["off_y"])
        out = {k: (ox + x, oy + y) for k, (x, y) in rel.items()}
        if not default:
            saved = self.s["layout"].get("pos", {})
            sizes = self.tile_sizes()
            for k in keys:
                if k in saved and len(saved[k]) == 2:
                    tw, th = Renderer.tile_size(sizes.get(k, S), bool(self.s["show_names"]))
                    x, y = int(saved[k][0]), int(saved[k][1])
                    out[k] = (max(0, min(mw - tw, x)), max(0, min(mh - th, y)))
        return out

    SIZE_MIN, SIZE_MAX = 20, 150

    def tile_sizes(self):
        out = {}
        for k, v in (self.s["layout"].get("size") or {}).items():
            try:
                out[k] = max(self.SIZE_MIN, min(self.SIZE_MAX, int(v)))
            except (TypeError, ValueError):
                pass
        return out

    def _draw_overlay(self):
        if time.time() - self._mon_t > 2.0:
            self._mon_cache, self._mon_t = self._monitor_rect(), time.time()
        hidden = (not self.s.get("show_tiles", True)) or self.editor is not None or self._away_hidden()
        if hidden:
            if not self._ov_hidden:
                self.ov.withdraw()
                self._ov_hidden = True
            return
        if self._ov_hidden:
            self.ov.deiconify()
            self._ov_hidden = False
            self._ov_sig = None
            self._ov_size = None
            self._last_top = 0
            try:
                self.ov_hwnd = make_click_through(self.ov)
            except Exception:
                pass
        S = int(self.s["tile"])
        specs = self._specs()
        if not self.s.get("grey_inactive", True) and not self.preview:
            specs = [sp for sp in specs if sp.get("active")]
        wm = bool(self.s.get("show_credit", True))
        badge = "MACRO ON" if (self.macro.running and self.s["macro"].get("indicator", True)) else None
        mx, my, mw, mh = self._mon_cache
        if self.s["layout"].get("mode") == "custom":
            img, ox, oy = self.renderer.render_custom(specs, self.layout_positions([sp["tk"] for sp in specs]),
                                                      S=S, show_name=bool(self.s["show_names"]),
                                                      paused=not self.tracking, blink=self.blink, badge=badge,
                                                      watermark=wm, sizes=self.tile_sizes())
            x, y = mx + ox, my + oy
        else:
            img = self.renderer.render(specs, S=S, cols=int(self.s["cols"]),
                                       show_name=bool(self.s["show_names"]),
                                       paused=not self.tracking, blink=self.blink, badge=badge, watermark=wm)
            x = mx + mw - img.width - int(self.s["off_x"])
            y = my + mh // 2 - img.height // 2 + int(self.s["off_y"])
        img, x = self._with_xflame(img, x, S)
        sig = (x, y, self.s["opacity"], self.smooth)
        if img is getattr(self, "_ov_last", None) and sig == getattr(self, "_ov_sig", None) \
                and time.time() - self._last_top <= 2:
            return
        self._ov_last, self._ov_sig = img, sig
        if self.smooth:
            try:
                ok = self.painter.paint(self.ov_hwnd, img, x, y, 255 * max(0.3, self.s["opacity"] / 100.0))
            except Exception:
                traceback.print_exc()
                ok = False
            if not ok:
                self.smooth = False
                self.ov.attributes("-transparentcolor", "#010101")
                self._ov_size = None
        if not self.smooth:
            self._ov_img = ImageTk.PhotoImage(flatten_on_key(img))
            self.ov_lbl.configure(image=self._ov_img)
            geo = "%dx%d+%d+%d" % (img.width, img.height, x, y)
            if geo != self._ov_size:
                self.ov.geometry(geo)
                self._ov_size = geo
            self.ov.attributes("-alpha", max(0.3, self.s["opacity"] / 100.0))
        if time.time() - self._last_top > 2:
            force_topmost(self.ov_hwnd)
            self._last_top = time.time()

    def _xflame_left(self):
        cfg = self.s.get("xflame") or {}
        t0 = getattr(self, "_xf_pop", None)
        if not cfg.get("enabled", True) or t0 is None or not self.tracking or self.preview:
            return None
        dur = getattr(self, "_xf_dur", None) or self._xf_flames()
        return self.XF_START + dur - float(cfg.get("warn", 2.5)) - (time.monotonic() - t0)

    def _xflame_tick(self):
        left = self._xflame_left()
        if left is None:
            return
        if left <= 0 and not self._xf_said:
            self._xf_said = True
            cfg = self.s.get("xflame") or {}
            if cfg.get("voice", True) and self.s["voice_master"] and self.enabled.get("x_flame") and \
                    left > -1.0 and self._voice_here():
                self.voice.say("dark flames")
        if left < -2.0:
            self._xf_pop = None

    def _with_xflame(self, img, x, S):
        left = self._xflame_left()
        rect = self.renderer.rects.get("x_flame")
        if left is None or left < -2.0 or rect is None:
            return img, x
        if left > 0:
            pill = self.renderer.pill("Dark flames in: %.1fs" % max(0.1, left), S, "soon" if left <= 1.0 else "count")
        else:
            pill = self.renderer.pill("Dark flames now!", S, "go")
        out, shift = Renderer.attach_below(img, rect, pill, gap=max(2, S // 24))
        return out, x - shift

    def toggle_tiles(self):
        self.s["show_tiles"] = not self.s.get("show_tiles", True)
        self.save_soon()
        self._paint_tiles_btn()

    def _paint_tiles_btn(self):
        self._home_seen = None
        on = self.s.get("show_tiles", True)
        if hasattr(self, "tiles_pill"):
            if on:
                self.tiles_pill.set(text="Hide indicators", bg=C_RED, fg=C_ON, hover=C_RED_HI)
            else:
                self.tiles_pill.set(text="Show indicators", bg=C_ACT_BG, fg=C_ACT_FG, hover=C_ACT_HOV)
        if hasattr(self, "tiles_state_lbl"):
            self.tiles_state_lbl.config(text="Indicators are on screen" if on else "Indicators are hidden",
                                        fg=C_GREEN if on else C_YELLOW)

    def open_layout_editor(self):
        if self.editor is not None:
            return
        try:
            self._mon_cache, self._mon_t = self._monitor_rect(), time.time()
            self.editor = LayoutEditor(self, self._editor_closed)
        except Exception:
            traceback.print_exc()
            self.editor = None
            self.hint.config(text="couldn't open the layout editor")

    def _editor_closed(self, saved):
        self.editor = None
        self.renderer._last = None
        if hasattr(self, "place_seg"):
            try:
                self.place_seg.set_value("Custom" if self.s["layout"].get("mode") == "custom" else "Auto")
                self._paint_auto_box()
            except tk.TclError:
                pass
        self.hint.config(text="layout saved" if saved else "layout unchanged")

    def set_auto_layout(self):
        self.s["layout"]["mode"] = "auto"
        self.save_soon()
        self.renderer._last = None
        self._paint_layout_lbl()

    def _paint_layout_lbl(self):
        if hasattr(self, "layout_lbl"):
            custom = self.s["layout"].get("mode") == "custom"
            self.layout_lbl.config(text="Custom - tiles stay where you dragged them" if custom
                                   else "Automatic - a grid on the right side of the screen")

    def _blink(self):
        self.blink = not self.blink
        self.root.after(350, self._blink)

    def _marks_n(self):
        return max(1, min(3, int(self.s["warn_at"].get("precise_marks", 3) or 3)))

    def _set_marks_warn(self, v):
        self.s["warn_at"]["precise_marks"] = int(str(v).lstrip("x"))
        self.save_soon()

    def _voice_here(self):
        if self.s.get("voice_away", False):
            return True
        try:
            return roblox_active() or phlox_active()
        except Exception:
            return True

    def _speak_event(self, ev):
        kind, bid = ev
        if bid in HIDDEN_IDS or not self.s["voice_master"] or not self.s["voice"].get(bid, True) or \
                not self.enabled.get(bid):
            return
        if not self._voice_here():
            return
        if kind == "morph":
            m = next((m for m in MORPHS if m["id"] == bid), None)
            if m:
                self.voice.say(m["voice"])
        elif kind == "pop":
            b = BUF_BY_ID.get(bid)
            if b and b["voice"]:
                self.voice.say(b["voice"])
        elif kind in ("warn", "appear", "got"):
            if bid == "pink_petal" and kind != "appear":
                mode = self.s.get("pink_voice", "low")
                if kind == "got" and mode in ("got", "both"):
                    self.voice.say("pink petal")
                elif kind == "warn" and mode in ("low", "both"):
                    self.voice.say("pink petal low")
                return
            elif kind == "got":
                return
            b = BUF_BY_ID.get(bid)
            if b and b["voice"]:
                self.voice.say(b["voice"])

    def _update_tick(self):
        u = self.updater
        if time.time() >= self._update_next:
            self._update_next = time.time() + 6 * 3600
            u.check_async()
        if u.state == "ready" and self._update_go:
            self._update_go = False
            try:
                save_settings(self.s)
            except Exception:
                pass
            if u.launch_helper():
                self.quit()
        try:
            self._paint_update_row()
        except Exception:
            pass

    def _install_update(self):
        u = self.updater
        if u.state == "error":
            u.state = "available" if u.latest and u.latest.get("url") else "idle"
            if u.state == "idle":
                u.check_async()
                return
        if not u.can_install():
            import webbrowser
            webbrowser.open((u.latest or {}).get("page") or "https://github.com/yerpanderp/Phlox/releases/latest")
            return
        self._update_go = True
        u.install_async()

    def _check_updates_now(self):
        self.updater.state = "idle" if self.updater.state in ("latest", "error") else self.updater.state
        self._update_next = 0
        self.upd_lbl.config(text="Checking...") if hasattr(self, "upd_lbl") else None

    def _paint_update_row(self):
        if not hasattr(self, "upd_lbl"):
            return
        u = self.updater
        txt = {"idle": "Not checked yet", "checking": "Checking...",
               "latest": "You're on the newest version (%s)" % VERSION,
               "available": "%s is out" % ((u.latest or {}).get("name") or "A new version"),
               "downloading": "Downloading... %d%%" % int(u.progress * 100),
               "ready": "Installing - Phlox will restart",
               "error": "Couldn't check (offline, or no release yet)" if not self._update_go else (u.error or "Update failed")}
        t = txt.get(u.state, "")
        if getattr(self, "_upd_seen", None) != t:
            self._upd_seen = t
            self.upd_lbl.config(text=t, fg=C_GREEN if u.state == "available" else C_DIM)

    def _trim_memory(self):
        now = time.time()
        if now - getattr(self, "_trim_t", 0) < 120:
            return
        self._trim_t = now
        try:
            import gc
            gc.collect()
            k32 = ctypes.windll.kernel32
            ctypes.windll.psapi.EmptyWorkingSet(k32.GetCurrentProcess())
        except Exception:
            pass

    def _keep_ability_pos(self):
        sc = getattr(self, "scanner", None)
        if sc is None:
            return
        ab = sc.engine.abilities
        key, ex = ab.band_key, ab.export()
        if not key or not ex:
            return
        saved = self.s.get("ability_pos")
        saved = dict(saved) if isinstance(saved, dict) else {}
        if saved.get(key) == ex:
            return
        saved.pop(key, None)
        saved[key] = ex
        while len(saved) > 4:
            saved.pop(next(iter(saved)))
        self.s["ability_pos"] = saved
        self.save_soon()

    def _tick(self):
        self._reveal_check()
        self._trim_memory()
        if time.time() - getattr(self, "_abpos_t", 0) > 10:
            self._abpos_t = time.time()
            try:
                self._keep_ability_pos()
            except Exception:
                traceback.print_exc()
        try:
            self._update_tick()
        except Exception:
            traceback.print_exc()
        try:
            self._paint_home()
            self._paint_dots()
            self._paint_xf_live()
        except Exception:
            traceback.print_exc()
        ms = (self.macro.running, self.macro.waiting, getattr(self.macro, "gated", False))
        if ms != getattr(self, "_macro_seen", None):
            self._macro_seen = ms
            self._paint_macro()
        try:
            while True:
                item = self.q.get_nowait()
                if item[0] == "toggle":
                    self.toggle()
                elif item[0] == "hide":
                    self.toggle_tiles()
                elif item[0] == "record":
                    self.toggle_recording()
                elif item[0] == "report":
                    self.save_report()
                elif item[0] == "boost":
                    self.boost_hotkey()
                elif item[0] == "macro":
                    self.toggle_macro()
                elif item[0] == "honey":
                    self.boost.feed_honey(item[1], item[2], item[3])
                elif item[0] == "state" and self.tracking:
                    _, st, ev, dbg, found = item
                    self.state = st
                    self.debug = dbg
                    self.roblox_found = found
                    for e in ev:
                        if tuple(e) == ("pop", "x_flame"):
                            ab = self.scanner.engine.abilities
                            p, m = ab.pop_at.get("x_flame"), ab.missing_since.get("x_flame")
                            if p is not None and m is not None and abs(m - p) < 1.5:
                                p = m
                            self._xf_pop = p if p is not None else time.monotonic()
                            self._xf_dur = self._xf_flames()
                            self._xf_said = False
                        self.boost.event(e, time.monotonic())
                        self._speak_event(e)
        except queue.Empty:
            pass
        try:
            self._update_lineup()
            self._draw_banner()
        except Exception:
            traceback.print_exc()
        try:
            self._xflame_tick()
            self._boost_tick()
        except Exception:
            traceback.print_exc()
        try:
            self._draw_overlay()
        except Exception:
            traceback.print_exc()
        if self.s["capture"] == "window":
            if self.roblox_found and self.scanner.minimized:
                card = ("Roblox minimised", C_YELLOW)
            else:
                card = ("Roblox found", C_GREEN) if self.roblox_found else ("Roblox not found", C_YELLOW)
        else:
            card = ("Reading the whole monitor", C_MUTED)
        if card != getattr(self, "_card_seen", None):
            self._card_seen = card
            self._status_col = card[1]
            try:
                self.card_roblox.config(text=card[0], fg=card[1])
            except tk.TclError:
                pass
        self.root.after(80, self._tick)

    def toggle_recording(self):
        e = self.scanner.engine
        try:
            if e.rec is None:
                base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else BASE_DIR
                stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
                self._rec_dir = os.path.join(base, "recordings", stamp)
                e.start_rec(self._rec_dir)
                self.hint.config(text="RECORDING - press F6 again to stop")
            else:
                e.stop_rec()
                self.hint.config(text="recording saved: recordings/" + os.path.basename(self._rec_dir))
        except Exception:
            self.hint.config(text="couldn't start the recording")

    def save_report(self):
        try:
            import cv2
            base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else BASE_DIR
            rdir = os.path.join(base, "reports")
            os.makedirs(rdir, exist_ok=True)
            stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
            e = self.scanner.engine
            if e.last_band is not None:
                cv2.imwrite(os.path.join(rdir, stamp + "_bar.png"), e.last_band)
            if e.last_bottom is not None:
                cv2.imwrite(os.path.join(rdir, stamp + "_bottom.png"), e.last_bottom)
            info = e.report()
            info["version"] = VERSION
            info["tiles"] = {k: v for k, v in self.state.items() if not k.startswith("_")}
            info["abilities"] = dict(pos=e.abilities.pos, scores=e.abilities.debug,
                                     reads={k: list(v) for k, v in e.abilities.hist.items()})
            info["morph_slots"] = self.state.get("_morph_slots")
            info["settings"] = {k: self.s.get(k) for k in ("durations", "strictness", "icon_px", "fps", "capture")}
            info["tracking"] = self.tracking
            hb = self.boost.honey
            info["boost"] = dict(active=self.boost.active, secs=round(self.boost.secs, 1), honey_first=hb.first,
                                 honey_last=hb.last, honey_pos=hb.pos, spent=hb.spent)
            info["away"] = bool(getattr(self.scanner, "away", False))
            info["region"] = self.scanner.region
            info["grid"] = [float(v) for v in e.grid] if e.grid is not None else None
            info["grid_hits"] = e.grid_hits
            try:
                with mss.mss() as sct:
                    info["monitors"] = sct.monitors[1:]
                info["dpi"] = ctypes.windll.user32.GetDpiForWindow(self.root.winfo_id())
            except Exception:
                pass
            with open(os.path.join(rdir, stamp + "_info.json"), "w", encoding="utf-8") as f:
                json.dump(info, f, indent=1, default=str)
            self.hint.config(text="Report saved in the reports folder")
            if self.s.get("voice_master", True):
                self.voice.say("report saved")
        except Exception:
            traceback.print_exc()
            try:
                self.hint.config(text="couldn't save report")
            except Exception:
                pass

    def quit(self):
        if getattr(self, "_closing", False):
            return
        self._closing = True
        try:
            self._remember_window()
            self.root.after(800, self._quit_now)
            self._animate(1.0, 0.0, 0, self.ANIM_SLIDE // 2, 140, self._quit_now)
        except Exception:
            self._quit_now()

    def _quit_now(self):
        if getattr(self, "_quit_done", False):
            return
        self._quit_done = True
        try:
            if self.boost.active and self.boost.secs >= 5:
                self.history.add(self.boost.finish())
        except Exception:
            traceback.print_exc()
        try:
            self.macro.stop_macro()
            self.macro.stop_evt.set()
        except Exception:
            pass
        try:
            save_settings(self.s)
        except Exception:
            traceback.print_exc()
        for stop in (lambda: self.hotkey.stop(), lambda: self.scanner.stop_evt.set(),
                     lambda: self.edge.destroy() if getattr(self, "edge", None) else None,
                     lambda: self.ov.destroy(), lambda: self.root.destroy()):
            try:
                stop()
            except Exception:
                pass
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except Exception:
            pass
        os._exit(0)

    def run(self):
        self._paint_status()
        self.root.mainloop()


if __name__ == "__main__":
    try:
        App().run()
    except Exception:
        os.makedirs(CFG_DIR, exist_ok=True)
        with open(os.path.join(CFG_DIR, "crash.log"), "w") as f:
            traceback.print_exc(file=f)
        raise
