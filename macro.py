"""Boost macro: presses hotbar keys 1-7 on a timer while Roblox is the active window.
Made by: YerpandDerp and Wynox"""
import ctypes
import ctypes.wintypes as wt
import threading
import time

KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
SCAN = {1: 0x02, 2: 0x03, 3: 0x04, 4: 0x05, 5: 0x06, 6: 0x07, 7: 0x08}   # number-row keys
ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                ("dwExtraInfo", ULONG_PTR)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]


class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", _U)]


def _send_scan(sc, up):
    inp = INPUT(type=1)                                    # INPUT_KEYBOARD
    inp.u.ki = KEYBDINPUT(0, sc, KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0), 0, 0)
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def press(slot):
    sc = SCAN[slot]
    _send_scan(sc, False)
    time.sleep(0.02)
    _send_scan(sc, True)


def roblox_active():
    u = ctypes.windll.user32
    h = u.GetForegroundWindow()
    if not h:
        return False
    n = u.GetWindowTextLengthW(h)
    if n <= 0 or n > 64:
        return False
    b = ctypes.create_unicode_buffer(n + 1)
    u.GetWindowTextW(h, b, n + 1)
    return b.value == "Roblox"


class BoostMacro(threading.Thread):
    def __init__(self, get_settings, get_coconut=None):
        super().__init__(daemon=True)
        self.get = get_settings          # returns (slots[7] bools, intervals[7] seconds)
        # returns None (coconut off / can't tell) or dict(slot, every, need): need = Haste wants a coconut now
        self.get_coconut = get_coconut
        self.coconut_next = 0.0
        self.always_on = False           # "When you leave Roblox: Keep running" - press keys in any window
        self.running = False
        self.waiting = False             # running, but Roblox isn't the active window
        self.stop_evt = threading.Event()
        self.next_due = [0.0] * 7

    def start_macro(self):
        now = time.monotonic()
        _, iv = self.get()
        self.next_due = [now + max(0.05, float(iv[i])) for i in range(7)]
        self.coconut_next = now
        self.running = True

    def stop_macro(self):
        self.running = False
        self.waiting = False

    def run(self):
        while not self.stop_evt.is_set():
            if not self.running:
                time.sleep(0.05)
                continue
            try:
                slots, iv = self.get()
                active = self.always_on or roblox_active()
                self.waiting = not active
                now = time.monotonic()
                coco = self.get_coconut() if self.get_coconut else None
                coco_slot = coco["slot"] if coco else None
                if coco and coco["need"] and now >= self.coconut_next:
                    if active:
                        press(coco_slot)
                    self.coconut_next = now + max(0.2, float(coco["every"]))
                for i in range(7):
                    if not slots[i] or (i + 1) == coco_slot:     # that slot belongs to the coconut
                        continue
                    if now >= self.next_due[i]:
                        if active:
                            press(i + 1)
                        self.next_due[i] = now + max(0.05, float(iv[i]))
            except Exception:
                pass
            time.sleep(0.01)
