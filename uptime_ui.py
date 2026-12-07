import ctypes
import sys
import tkinter as tk
import tkinter.font
import numpy as np

from boost import decode, buff_stats
from engine import BUF_BY_ID

FRAMES = [("All", None), ("30s", 30), ("1m", 60), ("2m", 120), ("5m", 300), ("10m", 600)]
CHART_W, CHART_H = 300, 300
ROW_H = 34
NAME_W = 170
PCT_W = 54


def _t(sec):
    sec = max(0, int(round(sec)))
    if sec >= 3600:
        return "%d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)
    return "%d:%02d" % (sec // 60, sec % 60)


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in rgb)


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def theme_titlebar(win, bg, fg):
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        dwm = ctypes.windll.dwmapi
        one = ctypes.c_int(1)
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(one), 4)
        for attr, col in ((35, bg), (36, fg)):
            r, g, b = _rgb(col)
            v = ctypes.c_int(r | (g << 8) | (b << 16))
            dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), 4)
    except Exception:
        pass


class _Box(tk.Frame):

    def __init__(self, master, fill, outline, bg, r=10, fit=True, pad=4):
        super().__init__(master, bg=bg)
        self.fill, self.outline, self.r = fill, outline, r
        self.cv = tk.Canvas(self, bg=bg, highlightthickness=0, width=1, height=1)
        self.cv.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        self.inner = tk.Frame(self, bg=fill)
        self.inner.pack(fill="both", expand=True, padx=pad, pady=pad)
        self._wh = None
        self.bind("<Configure>", self._draw, add="+")

    def _draw(self, _e=None):
        try:
            w, h = self.winfo_width(), self.winfo_height()
        except tk.TclError:
            return
        if (w, h) == self._wh or w <= 2 * self.r or h <= 2 * self.r:
            return
        self._wh = (w, h)
        self.cv.delete("all")
        sys.modules[_App.mod].round_rect(self.cv, 0, 0, w - 1, h - 1, self.r, fill=self.fill, outline=self.outline,
                                         width=1)


class _Chip(tk.Canvas):

    def __init__(self, master, text, font, bg, cmd, r=8):
        f = tk.font.Font(font=font)
        self.w, self.h = f.measure(text) + 22, f.metrics("linespace") + 8
        super().__init__(master, width=self.w, height=self.h, bg=bg, highlightthickness=0, cursor="hand2")
        self.text, self.font, self.r = text, font, r
        self.bind("<Button-1>", lambda e: cmd())

    def paint(self, fill, line, fg):
        self.delete("all")
        sys.modules[_App.mod].round_rect(self, 0, 0, self.w, self.h, self.r, fill=fill, outline=line, width=1)
        self.create_text(self.w / 2, self.h / 2, text=self.text, fill=fg, font=self.font)


class _App:
    mod = "__main__"


class UptimeWindow:
    def __init__(self, app, rec, pal):
        self.app, self.rec, self.p = app, rec, pal
        _App.mod = type(app).__module__
        self.step, self.data = decode(rec)
        self.order = [k for k in (rec.get("order") or []) if k in self.data]
        self.n = max([len(v[0]) for v in self.data.values()] + [1])
        self.total = self.n * self.step
        self.stats = {k: buff_stats(self.data[k][0], self.step) for k in self.order}
        self.order.sort(key=lambda k: -self.stats[k]["up"])
        self.colors = {k: self._color(k) for k in self.order}
        self.sel = self.order[0] if self.order else None
        self.frame = None
        self.start = 0.0
        self.cursor = 0.0
        self._imgs = []
        self.win = tk.Toplevel(app.root)
        self.win.title("Phlox - Buff uptime")
        try:
            if pal.get("ico"):
                self.win.iconbitmap(pal["ico"])
        except Exception:
            pass
        try:
            if getattr(app, "_ico", None) is not None:
                self.win.iconphoto(False, app._ico)
        except Exception:
            pass
        self.win.configure(bg=pal["panel"])
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        ww, wh = min(1240, sw - 40), min(880, sh - 80)
        self.ch = int(max(170, min(CHART_H, wh * 0.34)))
        self.win.geometry("%dx%d+%d+%d" % (ww, wh, max(0, (sw - ww) // 2), max(0, (sh - wh) // 2 - 20)))
        self.win.minsize(min(1000, ww), min(600, wh))
        self._build()
        self.redraw()
        theme_titlebar(self.win, pal.get("title", pal["panel"]), pal["text"])
        self.win.after(200, lambda: theme_titlebar(self.win, pal.get("title", pal["panel"]), pal["text"]))

    def _icon(self, k, size):
        img = self.app.icon_framed("black_bear" if k == "bear_morph" else k, size)
        self._imgs.append(img)
        return img

    def _name(self, k):
        return "Bear Morph" if k == "bear_morph" else BUF_BY_ID[k]["name"]

    def _color(self, k):
        try:
            im = self.app.renderer.icons.get("black_bear" if k == "bear_morph" else k)
            a = np.asarray(im.convert("RGBA").resize((24, 24))).astype(np.float32)
            rgb, al = a[..., :3], a[..., 3] > 128
            mx, mn = rgb.max(axis=2), rgb.min(axis=2)
            m = al & (mx - mn > 40) & (mx > 90)
            if m.sum() < 10:
                m = al & (mx > 60)
            c = np.median(rgb[m], axis=0)
            if max(c) < 140:
                c = c * (170.0 / max(1.0, max(c)))
            return tuple(float(v) for v in c)
        except Exception:
            return (200.0, 200.0, 200.0)

    def _build(self):
        p = self.p
        bg, card, line = p["panel"], p["card"], p["line"]
        top = tk.Frame(self.win, bg=bg)
        top.pack(fill="x", padx=16, pady=(12, 8))
        tk.Frame(top, bg=p["accent"], width=4, height=24).pack(side="left", padx=(0, 10))
        tk.Label(top, text="Buff Uptime", bg=bg, fg=p["text"], font=(p["heavy"], 15)).pack(side="left")
        info = "%s  ·  %s honey  ·  %s  ·  %d buffs" % (p["when"], p["honey"], _t(self.rec.get("secs") or 0),
                                                         len(self.order))
        tk.Label(top, text=info, bg=bg, fg=p["dim"], font=(p["body"], 9)).pack(side="left", padx=12, pady=(4, 0))
        main = tk.Frame(self.win, bg=bg)
        main.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        left = tk.Frame(main, bg=bg)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(main, bg=bg, width=330)
        right.pack(side="right", fill="y", padx=(12, 0))
        right.pack_propagate(False)

        bx = _Box(left, card, line, bg)
        bx.pack(fill="x")
        box = bx.inner
        self.chips = {}
        tf = tk.Frame(box, bg=card)
        tf.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(tf, text="TIMEFRAME", bg=card, fg=p["dim"], font=(p["body"], 8, "bold")).pack(side="left", padx=(0, 8))
        self.tf_btns = {}
        for label, sec in FRAMES:
            l = _Chip(tf, label, (p["body"], 9, "bold"), card, lambda s=sec: self.set_frame(s))
            l.pack(side="left", padx=3)
            self.tf_btns[sec] = l
        self.chart = tk.Canvas(box, width=CHART_W, height=self.ch, bg=card, highlightthickness=0)
        self.chart.pack(fill="x", padx=10, pady=(6, 0))
        self.chart.bind("<Motion>", self._hover)
        self.chart.bind("<Button-1>", self._hover)
        self.chart.bind("<Configure>", lambda e: self.redraw())
        self.chart.bind("<MouseWheel>", self._pan)
        leg = tk.Frame(box, bg=card)
        leg.pack(fill="x", padx=14)
        tk.Label(leg, text="▲ drop (buff ran out)", bg=card, fg="#ff4d5a", font=(p["body"], 8)).pack(side="left")
        tk.Label(leg, text="|  scorch pop", bg=card, fg="#ffc428", font=(p["body"], 8)).pack(side="left", padx=10)
        tk.Label(leg, text="hover to see a moment  ·  scroll to move through a zoomed timeframe", bg=card, fg=p["dim"],
                 font=(p["body"], 8)).pack(side="right")
        tk.Frame(box, bg=card, height=8).pack(fill="x")

        tk.Label(left, text="TRACKED BUFFS   click a buff to see its graph", bg=bg, fg=p["dim"],
                 font=(p["body"], 8, "bold"), anchor="w").pack(fill="x", pady=(10, 4))
        rbx = _Box(left, card, line, bg, fit=False)
        rbx.pack(fill="both", expand=True)
        rb = rbx.inner
        self.rows = tk.Canvas(rb, bg=card, highlightthickness=0, cursor="hand2")
        self.rows.pack(fill="both", expand=True, padx=6, pady=6)
        self.rows.bind("<Button-1>", self._row_click)
        self.rows.bind("<Configure>", lambda e: self._draw_rows())
        self.rows.bind("<MouseWheel>", lambda e: self.rows.yview_scroll(-1 if e.delta > 0 else 1, "units"))

        sbx = _Box(right, card, line, bg)
        sbx.pack(fill="x")
        sb = sbx.inner
        hd = tk.Frame(sb, bg=card)
        hd.pack(fill="x", padx=12, pady=(10, 6))
        self.sel_icon = tk.Label(hd, bg=card)
        self.sel_icon.pack(side="left")
        self.sel_name = tk.Label(hd, text="", bg=card, fg=p["text"], font=(p["body"], 13, "bold"))
        self.sel_name.pack(side="left", padx=8)
        g = tk.Frame(sb, bg=card)
        g.pack(fill="x", padx=8, pady=(0, 8))
        for i in range(2):
            g.columnconfigure(i, weight=1, uniform="st")
        self.cards = {}
        for i, (key, title) in enumerate((("up", "UPTIME"), ("avg", "AVG TIMER LEFT"), ("margin", "REFRESH MARGIN"),
                                          ("drops", "DROPS"), ("gap", "LONGEST GAP"))):
            cb = _Box(g, card, line, card, r=8, pad=3)
            cb.grid(row=i // 2, column=i % 2, sticky="nsew", padx=4, pady=4)
            c = cb.inner
            tk.Label(c, text=title, bg=card, fg=p["dim"], font=(p["body"], 7, "bold"), anchor="w").pack(
                fill="x", padx=8, pady=(6, 0))
            v = tk.Label(c, text="", bg=card, fg=p["text"], font=(p["heavy"], 15), anchor="w")
            v.pack(fill="x", padx=8)
            s = tk.Label(c, text="", bg=card, fg=p["dim"], font=(p["body"], 8), anchor="w")
            s.pack(fill="x", padx=8, pady=(0, 6))
            self.cards[key] = (v, s)
        tk.Label(sb, text="DROPS IN VIEW", bg=card, fg=p["dim"], font=(p["body"], 8, "bold"), anchor="w").pack(
            fill="x", padx=12)
        self.drops = tk.Canvas(sb, height=120, bg=card, highlightthickness=0)
        self.drops.pack(fill="x", padx=12, pady=(2, 10))
        self.drops.bind("<MouseWheel>", lambda e: self.drops.yview_scroll(-1 if e.delta > 0 else 1, "units"))

        atx = _Box(right, card, line, bg, fit=False)
        atx.pack(fill="both", expand=True, pady=(10, 0))
        at = atx.inner
        self.at_title = tk.Label(at, text="AT 0:00", bg=card, fg=p["dim"], font=(p["body"], 8, "bold"), anchor="w")
        self.at_title.pack(fill="x", padx=12, pady=(8, 2))
        self.at = tk.Canvas(at, bg=card, highlightthickness=0)
        self.at.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        self.at.bind("<MouseWheel>", lambda e: self.at.yview_scroll(-1 if e.delta > 0 else 1, "units"))

    def view(self):
        if self.frame is None or self.frame >= self.total:
            return 0.0, max(self.total, self.step)
        s = max(0.0, min(self.start, self.total - self.frame))
        return s, s + self.frame

    def select(self, k):
        self.sel = k
        self.redraw()

    def set_frame(self, sec):
        self.frame = sec
        if sec is not None:
            self.start = max(0.0, self.cursor - sec / 2.0)
        self.redraw()

    def _pan(self, e):
        if self.frame is None or self.frame >= self.total:
            return
        d = -self.frame * 0.2 if e.delta > 0 else self.frame * 0.2
        self.start = max(0.0, min(self.total - self.frame, self.start + d))
        self.redraw()

    def _plot_x(self, t, x0, x1, a, b):
        return x0 + (t - a) / max(1e-6, b - a) * (x1 - x0)

    def _hover(self, e):
        W = max(200, self.chart.winfo_width())
        x0, x1 = 52, W - 14
        a, b = self.view()
        self.cursor = max(0.0, min(self.total, a + (e.x - x0) / float(max(1, x1 - x0)) * (b - a)))
        self._draw_chart()
        self._rows_cursor()
        self._draw_at()

    def _row_click(self, e):
        y = self.rows.canvasy(e.y)
        i = int(y // ROW_H)
        if 0 <= i < len(self.order):
            self.select(self.order[i])

    def redraw(self):
        for sec, l in self.tf_btns.items():
            on = sec == self.frame
            l.paint(self.p["card"], self.p["accent"] if on else self.p["line"], self.p["text"] if on else self.p["muted"])
        self._draw_chart()
        self._draw_rows()
        self._draw_side()
        self._draw_at()

    def _dur(self, k):
        d = (self.rec.get("durs") or {}).get(k)
        if not d:
            d = 30 if k == "bear_morph" else (BUF_BY_ID[k]["dur"] if k in BUF_BY_ID else None)
        return float(d) if d else None

    def _series(self, k):
        vals, stacks = self.data[k]
        dur = self._dur(k)
        if dur:
            return [None if v is None else v * dur / 100.0 for v in vals], dur, lambda y: "%gs" % round(y, 1)
        if stacks and any(s for s in stacks if s):
            top = float(max(s for s in stacks if s))
            ys = [None if v is None else float(stacks[i] or 0) for i, v in enumerate(vals)]
            return ys, max(1.0, top), lambda y: "x%d" % round(y)
        return [None if v is None else 1.0 for v in vals], 1.0, lambda y: "on" if y >= 1 else ""

    def _plot_img(self, k, w, h, a, b):
        key = (k, w, h, round(a, 2), round(b, 2))
        if getattr(self, "_plot_key", None) == key:
            return self._plot_tk
        from PIL import Image, ImageDraw, ImageTk
        S = 3
        ys, top, _f = self._series(k)
        card = _rgb(self.p["card"])
        col = tuple(int(c) for c in self.colors[k])
        im = Image.new("RGB", (w * S, h * S), card)
        d = ImageDraw.Draw(im, "RGBA")
        grid = _rgb(self.p["grid"])
        for i in range(6):
            y = int((h - 1) * S * i / 5.0)
            d.line([(0, y), (w * S, y)], fill=grid, width=S)
        i0 = max(0, int(a / self.step))
        i1 = min(len(ys), int(np.ceil(b / self.step)) + 1)
        pts = []
        for i in range(i0, i1):
            y = ys[i] or 0.0
            x = (i * self.step - a) / max(1e-6, b - a) * (w - 1) * S
            pts.append((x, (h - 1) * S * (1.0 - min(1.0, y / top))))
        if len(pts) >= 2:
            d.polygon([(pts[0][0], h * S)] + pts + [(pts[-1][0], h * S)], fill=col + (46,))
            d.line(pts, fill=col + (255,), width=2 * S, joint="curve")
        im = im.resize((w, h), Image.LANCZOS)
        self._plot_tk = ImageTk.PhotoImage(im)
        self._plot_key = key
        return self._plot_tk

    def _dot(self):
        if getattr(self, "_dot_img", None) is None:
            from PIL import Image, ImageDraw, ImageTk
            S, R = 8, 5
            im = Image.new("RGBA", (2 * R * S + S, 2 * R * S + S), (0, 0, 0, 0))
            ImageDraw.Draw(im).ellipse([S // 2, S // 2, S // 2 + 2 * R * S, S // 2 + 2 * R * S],
                                       fill=(255, 196, 40, 255), outline=_rgb(self.p["card"]) + (255,),
                                       width=int(1.5 * S))
            im = im.resize((2 * R + 1, 2 * R + 1), Image.LANCZOS)
            self._dot_img = ImageTk.PhotoImage(im)
        return self._dot_img

    def _draw_chart(self):
        cv = self.chart
        cv.delete("all")
        p = self.p
        W = max(200, cv.winfo_width())
        H = self.ch
        x0, x1, y0, y1 = 52, W - 14, 12, H - 26
        a, b = self.view()
        if self.sel is not None:
            ys, top, fmt = self._series(self.sel)
            try:
                cv.create_image(x0, y0, image=self._plot_img(self.sel, int(x1 - x0), int(y1 - y0), a, b), anchor="nw")
            except Exception:
                pass
            for i in range(6):
                y = y1 - (y1 - y0) * i / 5.0
                cv.create_text(x0 - 6, y, text=fmt(top * i / 5.0), anchor="e", fill=p["dim"], font=(p["body"], 8))
        for i in range(9):
            t = a + (b - a) * i / 8.0
            x = x0 + (x1 - x0) * i / 8.0
            cv.create_text(x, y1 + 12, text=_t(t), fill=p["dim"], font=(p["body"], 8))
        for t in self.rec.get("scorch_at") or []:
            if a <= t <= b:
                x = self._plot_x(t, x0, x1, a, b)
                cv.create_line(x, y0, x, y0 + 8, fill="#ffc428", width=2)
        if self.sel is None:
            return
        for t, back in self.stats[self.sel]["drops"]:
            if a <= t <= b:
                x = self._plot_x(t, x0, x1, a, b)
                cv.create_polygon(x - 5, y1 + 2, x + 5, y1 + 2, x, y1 - 6, fill="#ff4d5a", outline="")
        if a <= self.cursor <= b:
            x = self._plot_x(self.cursor, x0, x1, a, b)
            cv.create_line(x, y0, x, y1, fill="#ffc428", dash=(3, 3))
            i = min(len(ys) - 1, int(self.cursor / self.step))
            v = ys[i] if i >= 0 else None
            if v is not None:
                y = y1 - (y1 - y0) * min(1.0, v / top)
                cv.create_image(x, y, image=self._dot())

    def _draw_rows(self):
        cv = self.rows
        cv.delete("all")
        p = self.p
        W = max(300, cv.winfo_width())
        bx0, bx1 = NAME_W, W - PCT_W
        a, b = self.view()
        bgc = _rgb(p["card"])
        for r, k in enumerate(self.order):
            y = r * ROW_H
            if k == self.sel:
                cv.create_rectangle(0, y, W, y + ROW_H, fill=_hex(_mix(bgc, _rgb(p["accent"]), 0.12)), outline="")
            elif r % 2:
                cv.create_rectangle(0, y, W, y + ROW_H, fill=_hex(_mix(bgc, (255, 255, 255), 0.025)), outline="")
            cv.create_image(4, y + ROW_H / 2, image=self._icon(k, 26), anchor="w")
            cv.create_text(38, y + ROW_H / 2, text=self._name(k), anchor="w", fill=p["text"],
                           font=(p["body"], 10, "bold" if k == self.sel else "normal"))
            cv.create_rectangle(bx0, y + 5, bx1, y + ROW_H - 5, fill=p["grid"], outline="")
            vals = self.data[k][0]
            i0 = max(0, int(a / self.step))
            i1 = min(len(vals), int(np.ceil(b / self.step)))
            base = self.colors[k]
            run = None
            for i in range(i0, i1 + 1):
                v = vals[i] if i < i1 else None
                lvl = None if v is None else int(min(100.0, v) // 25)
                if run is not None and lvl == run[1]:
                    continue
                if run is not None and run[1] is not None:
                    xa = bx0 + (run[0] * self.step - a) / max(1e-6, b - a) * (bx1 - bx0)
                    xb = bx0 + (i * self.step - a) / max(1e-6, b - a) * (bx1 - bx0)
                    shade = 0.45 + 0.55 * (run[1] + 1) / 4.0
                    cv.create_rectangle(xa, y + 5, max(xa + 1, xb), y + ROW_H - 5,
                                        fill=_hex(_mix(bgc, base, shade)), outline="")
                run = (i, lvl)
            cv.create_text(W - 6, y + ROW_H / 2, text="%d%%" % round(self.stats[k]["up"]), anchor="e",
                           fill=p["text"] if k == self.sel else p["dim"], font=(p["body"], 10, "bold"))
        self._rows_cursor()
        cv.configure(scrollregion=(0, 0, W, len(self.order) * ROW_H))

    def _rows_cursor(self):
        cv = self.rows
        cv.delete("cur")
        W = max(300, cv.winfo_width())
        bx0, bx1 = NAME_W, W - PCT_W
        a, b = self.view()
        if a <= self.cursor <= b:
            x = bx0 + (self.cursor - a) / max(1e-6, b - a) * (bx1 - bx0)
            cv.create_line(x, 0, x, len(self.order) * ROW_H, fill="#ffc428", dash=(3, 3), tags="cur")

    def _draw_side(self):
        p = self.p
        k = self.sel
        if k is None:
            return
        self.sel_icon.config(image=self._icon(k, 32))
        self.sel_name.config(text=self._name(k), fg=_hex(self.colors[k]))
        st = self.stats[k]
        timer = bool(k == "bear_morph" or (k in BUF_BY_ID and BUF_BY_ID[k]["dur"]))
        self.cards["up"][0].config(text="%.1f%%" % st["up"])
        self.cards["up"][1].config(text="%s active" % _t(st["active"]))
        dur = self._dur(k)
        self.cards["avg"][0].config(text=("%.1fs" % (st["avg"] * dur / 100.0)) if (dur and st["avg"] is not None) else "--")
        self.cards["avg"][1].config(text="while active" if timer else "no timer")
        self.cards["margin"][0].config(text=str(st["margin"]) if timer else "--")
        self.cards["margin"][1].config(text=("times under %gs left" % round(dur * 0.15, 1)) if dur else "times < 15% left")
        self.cards["drops"][0].config(text=str(len(st["drops"])))
        self.cards["drops"][1].config(text="buff ran out")
        self.cards["gap"][0].config(text=("%.0fs" % st["longest"]) if st["longest"] else "--")
        self.cards["gap"][1].config(text="between actives")
        cv = self.drops
        cv.delete("all")
        a, b = self.view()
        y = 0
        rows = [(t, back) for t, back in st["drops"] if a <= t <= b]
        xr = max(200, cv.winfo_width() - 2)
        for t, back in rows:
            cv.create_text(0, y + 9, text=_t(t), anchor="w", fill=p["text"], font=(p["body"], 9))
            cv.create_text(xr, y + 9, text=("back after %.0fs" % back) if back is not None else "didn't come back",
                           anchor="e", fill=p["dim"], font=(p["body"], 9))
            y += 19
        if not rows:
            cv.create_text(0, 9, text="No drops here", anchor="w", fill=p["dim"], font=(p["body"], 9))
        cv.configure(scrollregion=(0, 0, 300, max(y, 20)))

    def _draw_at(self):
        p = self.p
        cv = self.at
        cv.delete("all")
        self.at_title.config(text="AT  " + _t(self.cursor))
        i = int(self.cursor / self.step)
        y = 0
        xr = max(200, cv.winfo_width() - 2)
        for k in self.order:
            vals, stacks = self.data[k]
            v = vals[i] if 0 <= i < len(vals) else None
            s = stacks[i] if stacks and 0 <= i < len(stacks) else None
            cv.create_image(0, y + 11, image=self._icon(k, 20), anchor="w")
            cv.create_text(24, y + 11, text=self._name(k), anchor="w",
                           fill=_hex(self.colors[k]) if v is not None else p["dim"], font=(p["body"], 9))
            if v is None:
                txt = "--"
            elif s:
                txt = "x%d" % s
            else:
                dk = self._dur(k)
                txt = ("%.0fs left" % (v * dk / 100.0)) if dk else "on"
            cv.create_text(xr, y + 11, text=txt, anchor="e", fill=p["text"] if v is not None else p["dim"],
                           font=(p["body"], 9, "bold"))
            y += 24
        cv.configure(scrollregion=(0, 0, 300, y))
