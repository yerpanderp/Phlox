import os
import math
from collections import OrderedDict
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps

import themes

KEY = (1, 1, 1)
WM = "Made by: YerpandDerp and Wynox"
SS = 2


LIT = (255, 196, 40)


WARN = (255, 92, 40)
WARN_HI = (255, 160, 110)


def _warn_fill(fill, blink):
    t = 0.55 if blink else 0.38
    return tuple(int(a + (b - a) * t) for a, b in zip(fill, WARN))


class Renderer:
    STYLE = "classic"
    SHOW_TIMER = True
    WARN_TINT = True

    def __init__(self, asset_dir):
        self.asset_dir = asset_dir
        self.icons = {}
        for f in os.listdir(os.path.join(asset_dir, "icons")):
            im = Image.open(os.path.join(asset_dir, "icons", f)).convert("RGBA")
            self.icons[os.path.splitext(f)[0]] = im
        fdir = os.path.join(asset_dir, "fonts")
        self.font_heavy = os.path.join(fdir, "ArchivoBlack-Regular.ttf")
        self.font_bold = os.path.join(fdir, "Poppins-Bold.ttf")
        self._cache = {}
        self._tiles = OrderedDict()
        self._last = None
        self.rects = {}
        self.set_theme("Classic Red")

    def set_theme(self, name):
        self.theme_name = name
        self.c = themes.tile_colors(themes.get(name))
        self._cache = {k: v for k, v in self._cache.items() if k[0] == "font"}
        self._tiles = OrderedDict()
        self._last = None

    def _trim(self, kind, keep):
        ks = [k for k in self._cache if k[0] == kind]
        for k in ks[:max(0, len(ks) - keep)]:
            del self._cache[k]

    def font(self, path, size):
        k = ("font", path, size)
        if k not in self._cache:
            self._trim("font", 40)
            try:
                self._cache[k] = ImageFont.truetype(path, size)
            except Exception:
                self._cache[k] = ImageFont.load_default()
        return self._cache[k]

    def icon(self, key, size, active):
        ck = ("icon", key, size, active)
        if ck in self._cache:
            return self._cache[ck]
        self._trim("icon", 60)
        src = self.icons.get(key) or self.icons.get("mother_bear")
        base = Image.new("RGBA", src.size, self.c["t_bg"] + (255,))
        base.alpha_composite(src)
        im = base.convert("RGB").resize((size, size), Image.LANCZOS)
        if not active:
            im = ImageOps.grayscale(im).convert("RGB")
            im = ImageEnhance.Brightness(im).enhance(0.42 if sum(self.c["t_bg"]) < 384 else 0.95)
            im = ImageEnhance.Contrast(im).enhance(0.6 if sum(self.c["t_bg"]) >= 384 else 1.0)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=max(6, size // 7), fill=255)
        out = (im, mask)
        self._cache[ck] = out
        return out

    @staticmethod
    def fmt_time(sec):
        if sec is None:
            return ""
        if sec >= 60:
            m, s = divmod(int(sec + 0.5), 60)
            return "%d:%02d" % (m, s)
        if sec < 10:
            return "%.1fs" % sec
        return "%ds" % int(sec + 0.5)

    def _text(self, d, xy, txt, font, fill, anchor="mm", stroke=2):
        d.text(xy, txt, font=font, fill=fill, anchor=anchor, stroke_width=stroke * SS,
               stroke_fill=self.c["t_stroke"])

    def _tile_key(self, spec, S, show_name, blink):
        q = dict(spec)
        span = S * SS
        rem, dur = q.pop("remaining", None), q.get("dur")
        q["_rem"] = self.fmt_time(rem) if rem is not None else None
        q["_bar"] = int(span * max(0.0, min(1.0, rem / dur))) if (rem is not None and dur) else None
        cdv = q.pop("cooldown", None)
        if cdv:
            q["_cd"] = (int(cdv + 0.99), int(span * max(0.0, min(1.0, 1 - cdv / (q.get("cd_total") or 1)))))
        warn = q.get("active") and q.get("warn_on")
        return (S, bool(show_name), bool(blink) if (warn or q.get("flash")) else None, Renderer.STYLE,
                Renderer.SHOW_TIMER, Renderer.WARN_TINT, tuple(sorted((k, v) for k, v in q.items())))

    def tile_cached(self, spec, S, show_name, blink):
        k = ("tile",) + self._tile_key(spec, S, show_name, blink)
        t = self._tiles.get(k)
        if t is None:
            if len(self._tiles) >= 64:
                self._tiles.popitem(last=False)
            big = self.tile(spec, S, show_name, blink)
            t = self._tiles[k] = big.resize((big.width // SS, big.height // SS), Image.LANCZOS)
        else:
            self._tiles.move_to_end(k)
        return t, k

    def _base(self, key, W, H, draw):
        hit = self._cache.get(("base",) + key)
        if hit is None:
            for kk in [kk for kk in self._cache if kk[0] == "base"]:
                del self._cache[kk]
            img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw(img, ImageDraw.Draw(img))
            hit = self._cache[("base",) + key] = img.resize((W // SS, H // SS), Image.LANCZOS)
        return hit

    def tile(self, spec, S, show_name, blink):
        if Renderer.STYLE in ("ring", "square"):
            return self.tile_ring(spec, S, show_name, blink, Renderer.STYLE == "square")
        c = self.c
        pad = max(3, S // 9)
        name_h = int(S * 0.24) if show_name else 0
        time_h = int(S * 0.36)
        bar_h = max(2, S // 14)
        W = S + 2 * pad
        H = pad + S + bar_h + 4 + time_h + name_h + pad // 2
        k = SS
        img = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        active = spec["active"]
        warn = active and spec.get("warn_on")
        flash = spec.get("flash") and blink
        border = (c["t_warn"] if blink else c["t_border"]) if warn else (c["t_border"] if active else c["t_border_off"])
        if spec.get("flash"):
            border = c["t_warn"] if blink else (c["t_border"] if active else c["t_border_off"])
        bw = max(3, S // 22) * k
        fill = c["t_bg"] if active else c["t_bg_off"]
        if warn and Renderer.WARN_TINT:
            fill, border = _warn_fill(fill, blink), (WARN_HI if blink else WARN)
        if spec.get("lit"):
            border, bw = LIT, int(bw * 1.6)
            fill = tuple(int(a * 0.8 + b * 0.2) for a, b in zip(fill, LIT))
        d.rounded_rectangle([0, 0, W * k - 1, H * k - 1], radius=max(4, S // 5) * k,
                            fill=fill + (255,), outline=border + (255,), width=bw)
        ic, mask = self.icon(spec["key"], S * k, active)
        img.paste(ic, (pad * k, pad * k), mask)

        stack = spec.get("stack")
        if active and stack and spec.get("show_stack", True):
            t = "x%d" % stack
            f = self.font(self.font_heavy, max(6, int(S * 0.24)) * k)
            tw = d.textlength(t, font=f)
            bwid, bh = int(tw + S * 0.16 * k), int(S * 0.32 * k)
            bx, by = W * k - bwid - 2 * k, 2 * k
            ok = spec["kind"] != "marks" or stack >= 3
            d.rounded_rectangle([bx, by, bx + bwid, by + bh], radius=bh // 2,
                                fill=(c["t_badge"] if ok else (240, 150, 0)) + (255,),
                                outline=(255, 255, 255, 255), width=2 * k)
            d.text((bx + bwid / 2, by + bh / 2 + k), t, font=f, fill=c["t_badge_fg"], anchor="mm",
                   stroke_width=k if c["t_badge_fg"] == (255, 255, 255) else 0, stroke_fill=c["t_stroke"])

        by = (pad + S + 3) * k
        bh2 = bar_h * k
        x0, x1 = pad * k, (pad + S) * k

        def bar(frac, col):
            if frac > 0.01:
                d.rounded_rectangle([x0, by, x0 + max(bh2, int((x1 - x0) * frac)), by + bh2], radius=bh2 // 2,
                                    fill=col + (255,))

        d.rounded_rectangle([x0, by, x1, by + bh2], radius=bh2 // 2, fill=c["t_bar_bg"] + (255,))
        dur, rem = spec.get("dur"), spec.get("remaining")
        if active and dur and rem is not None:
            bar(max(0.0, min(1.0, rem / dur)), (WARN if Renderer.WARN_TINT else c["t_warn"]) if warn else c["t_bar"])
        elif active and spec["kind"] == "ability":
            cdv, cap = spec.get("cooldown"), spec.get("cap") or 1
            frac = (1 - cdv / spec.get("cd_total", 1)) if cdv else (spec.get("stack") or 0) / cap
            bar(max(0.0, min(1.0, frac)), c["t_bar"])
        elif active and spec["kind"] == "pct":
            bar(max(0.0, min(1.0, (spec.get("stack") or 0) / 100.0)), c["t_bar"])
        elif active and spec["kind"] == "marks":
            st = stack or 0
            seg = (x1 - x0 + 4 * k) / 3
            for i in range(3):
                d.rounded_rectangle([x0 + i * seg, by, x0 + (i + 1) * seg - 4 * k, by + bh2], radius=bh2 // 2,
                                    fill=(c["t_bar"] if i < st else c["t_bar_bg"]) + (255,))

        ty = by + bh2 + 4 * k + time_h * k // 2
        f = self.font(self.font_heavy, max(7, int(S * 0.27)) * k)
        if not active:
            txt, col = "--", (c["t_warn"] if flash else c["t_grey"])
        elif spec["kind"] == "ability":
            cdv = spec.get("cooldown")
            txt = ("%ds" % int(cdv + 0.99)) if cdv else \
                "%s/%d" % ("?" if spec.get("stack") is None else spec["stack"], spec.get("cap", 0))
            col = c["t_text"]
        elif spec["kind"] == "count":
            txt, col = ("x%d" % stack if stack else "x?"), c["t_text"]
        elif spec["kind"] == "pct":
            txt, col = ("%d%%" % stack if stack else "?%"), c["t_text"]
        elif spec["kind"] == "marks":
            st = stack or 0
            txt = "x%d" % st if st else "?"
            col = c["t_warn"] if (flash or st < 3) else c["t_text"]
        else:
            txt = self.fmt_time(rem) if Renderer.SHOW_TIMER else ""
            col = ((255, 255, 255) if Renderer.WARN_TINT else c["t_warn"]) if warn else c["t_text"]
        if txt:
            self._text(d, (W * k / 2, ty), txt, f, col)
        if show_name:
            fn = self.font(self.font_bold, max(6, int(S * 0.15)) * k)
            nm = spec["name"]
            while d.textlength(nm, font=fn) > (W - 6) * k and len(nm) > 3:
                nm = nm[:-2] + "…" if not nm.endswith("…") else nm[:-2] + "…"
            self._text(d, (W * k / 2, by + bh2 + 4 * k + time_h * k + name_h * k // 2), nm, fn,
                       c["t_name"] if active else c["t_name_off"], stroke=1)
        return img

    @staticmethod
    def _rr_path(x0, y0, x1, y1, rad):
        pts = [((x0 + x1) / 2, y0), (x1 - rad, y0)]

        def arc(cx, cy, a0, a1):
            for i in range(1, 13):
                a = math.radians(a0 + (a1 - a0) * i / 12)
                pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        arc(x1 - rad, y0 + rad, -90, 0)
        pts.append((x1, y1 - rad))
        arc(x1 - rad, y1 - rad, 0, 90)
        pts.append((x0 + rad, y1))
        arc(x0 + rad, y1 - rad, 90, 180)
        pts.append((x0, y0 + rad))
        arc(x0 + rad, y0 + rad, 180, 270)
        pts.append(((x0 + x1) / 2, y0))
        return pts

    @staticmethod
    def _part(pts, a, b):
        L = [0.0]
        for p, q in zip(pts, pts[1:]):
            L.append(L[-1] + math.dist(p, q))
        tot = L[-1] or 1.0

        def at(f):
            t = f * tot
            for i in range(1, len(pts)):
                if L[i] >= t:
                    p, q = pts[i - 1], pts[i]
                    u = (t - L[i - 1]) / max(1e-6, L[i] - L[i - 1])
                    return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u), i
            return pts[-1], len(pts) - 1
        pa, ia = at(a)
        pb, ib = at(b)
        return [pa] + pts[ia:ib] + [pb]

    def tile_ring(self, spec, S, show_name, blink, square):
        c = self.c
        k = SS
        pad = max(3, S // 9)
        name_h = int(S * 0.24) if show_name else 0
        time_h = int(S * 0.36)
        W = S + 2 * pad
        H = pad + S + 4 + time_h + name_h + pad // 2
        img = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        active = spec["active"]
        warn = active and spec.get("warn_on")
        flash = spec.get("flash") and blink
        border = (c["t_warn"] if blink else c["t_border"]) if warn else (c["t_border"] if active else c["t_border_off"])
        if spec.get("flash"):
            border = c["t_warn"] if blink else (c["t_border"] if active else c["t_border_off"])
        fill = c["t_bg"] if active else c["t_bg_off"]
        bw = max(3, S // 22) * k
        if warn and Renderer.WARN_TINT:
            fill, border = _warn_fill(fill, blink), (WARN_HI if blink else WARN)
        if spec.get("lit"):
            border, bw = LIT, int(bw * 1.6)
            fill = tuple(int(a * 0.8 + b * 0.2) for a, b in zip(fill, LIT))
        d.rounded_rectangle([0, 0, W * k - 1, H * k - 1], radius=max(4, S // 5) * k,
                            fill=fill + (255,), outline=border + (255,), width=bw)
        rw = max(2, S // 12) * k
        x0, y0 = pad * k + rw // 2, pad * k + rw // 2
        x1, y1 = (pad + S) * k - rw // 2, (pad + S) * k - rw // 2
        rad = max(3, S // 6) * k

        stack = spec.get("stack")
        dur, rem = spec.get("dur"), spec.get("remaining")
        frac, segs = None, None
        col = (WARN if Renderer.WARN_TINT else c["t_warn"]) if warn else c["t_bar"]
        if active and dur and rem is not None:
            frac = max(0.0, min(1.0, rem / dur))
        elif active and spec["kind"] == "ability":
            cdv, cap = spec.get("cooldown"), spec.get("cap") or 1
            frac = max(0.0, min(1.0, (1 - cdv / spec.get("cd_total", 1)) if cdv else (stack or 0) / cap))
            col = c["t_bar"]
        elif active and spec["kind"] == "pct":
            frac = max(0.0, min(1.0, (stack or 0) / 100.0))
            col = c["t_bar"]
        elif active and spec["kind"] == "marks":
            segs = stack or 0

        if square:
            path = self._rr_path(x0, y0, x1, y1, rad)
            d.line(path, fill=c["t_bar_bg"] + (255,), width=rw, joint="curve")
        else:
            d.ellipse([x0, y0, x1, y1], outline=c["t_bar_bg"] + (255,), width=rw)

        def stroke(a, b, colour):
            if b - a < 0.004:
                return
            if square:
                pts = self._part(path, a, b)
                if len(pts) > 1:
                    d.line(pts, fill=colour + (255,), width=rw, joint="curve")
                    for q in (pts[0], pts[-1]):
                        d.ellipse([q[0] - rw / 2, q[1] - rw / 2, q[0] + rw / 2, q[1] + rw / 2], fill=colour + (255,))
            else:
                d.arc([x0, y0, x1, y1], -90 + 360 * a, -90 + 360 * b, fill=colour + (255,), width=rw)
        if frac is not None:
            stroke(0.0, frac, col)
        elif segs is not None:
            for i in range(3):
                stroke(i / 3 + 0.02, (i + 1) / 3 - 0.02, c["t_bar"] if i < segs else c["t_bar_bg"])

        if square:
            isz = S * k - 2 * rw - 4 * k
            ic, mask = self.icon(spec["key"], isz, active)
            img.paste(ic, (pad * k + rw + 2 * k, pad * k + rw + 2 * k), mask)
        else:
            isz = int(S * 0.64) * k
            ic, _ = self.icon(spec["key"], isz, active)
            m = Image.new("L", (isz, isz), 0)
            ImageDraw.Draw(m).ellipse([0, 0, isz - 1, isz - 1], fill=255)
            off = pad * k + (S * k - isz) // 2
            img.paste(ic, (off, off), m)

        if active and stack and spec.get("show_stack", True):
            t = "x%d" % stack
            f = self.font(self.font_heavy, max(6, int(S * 0.24)) * k)
            tw = d.textlength(t, font=f)
            bwid, bh = int(tw + S * 0.16 * k), int(S * 0.32 * k)
            bx, by = W * k - bwid - 2 * k, 2 * k
            ok = spec["kind"] != "marks" or stack >= 3
            d.rounded_rectangle([bx, by, bx + bwid, by + bh], radius=bh // 2,
                                fill=(c["t_badge"] if ok else (240, 150, 0)) + (255,),
                                outline=(255, 255, 255, 255), width=2 * k)
            d.text((bx + bwid / 2, by + bh / 2 + k), t, font=f, fill=c["t_badge_fg"], anchor="mm",
                   stroke_width=k if c["t_badge_fg"] == (255, 255, 255) else 0, stroke_fill=c["t_stroke"])

        ty = (pad + S + 4) * k + time_h * k // 2
        f = self.font(self.font_heavy, max(7, int(S * 0.27)) * k)
        if not active:
            txt, tcol = "--", (c["t_warn"] if flash else c["t_grey"])
        elif spec["kind"] == "ability":
            cdv = spec.get("cooldown")
            txt = ("%ds" % int(cdv + 0.99)) if cdv else \
                "%s/%d" % ("?" if stack is None else stack, spec.get("cap", 0))
            tcol = c["t_text"]
        elif spec["kind"] == "count":
            txt, tcol = ("x%d" % stack if stack else "x?"), c["t_text"]
        elif spec["kind"] == "pct":
            txt, tcol = ("%d%%" % stack if stack else "?%"), c["t_text"]
        elif spec["kind"] == "marks":
            st = stack or 0
            txt = "x%d" % st if st else "?"
            tcol = c["t_warn"] if (flash or st < 3) else c["t_text"]
        else:
            txt = self.fmt_time(rem) if Renderer.SHOW_TIMER else ""
            tcol = ((255, 255, 255) if Renderer.WARN_TINT else c["t_warn"]) if warn else c["t_text"]
        if txt:
            self._text(d, (W * k / 2, ty), txt, f, tcol)
        if show_name:
            fn = self.font(self.font_bold, max(6, int(S * 0.15)) * k)
            nm = spec["name"]
            while d.textlength(nm, font=fn) > (W - 6) * k and len(nm) > 3:
                nm = nm[:-2] + "…"
            self._text(d, (W * k / 2, (pad + S + 4 + time_h) * k + name_h * k // 2), nm, fn,
                       c["t_name"] if active else c["t_name_off"], stroke=1)
        return img

    @staticmethod
    def tile_size(S, show_name):
        pad = max(3, S // 9)
        name_h = int(S * 0.24) if show_name else 0
        time_h = int(S * 0.36)
        if Renderer.STYLE in ("ring", "square"):
            return S + 2 * pad, pad + S + 4 + time_h + name_h + pad // 2
        bar_h = max(2, S // 14)
        return S + 2 * pad, pad + S + bar_h + 4 + time_h + name_h + pad // 2

    def _auto_layout(self, n, S, cols, show_name, paused, watermark, badge):
        k = SS
        tw, th = (v * k for v in self.tile_size(S, show_name))
        gap = max(3, S // 10) * k
        cols = max(1, min(cols, n or 1))
        rows = (n + cols - 1) // cols
        head = int(S * 0.42) * k if paused else 0
        bhead = int(S * 0.30) * k if badge else 0
        foot = int(S * 0.2) * k if watermark else 0
        W = cols * tw + (cols - 1) * gap
        H = head + bhead + rows * th + max(0, rows - 1) * gap + foot + (gap if foot else 0)
        W = max(W, int(S * 2.2) * k)
        if watermark:
            fw = self.font(self.font_bold, max(6, int(S * 0.13)) * k)
            W = max(W, int(ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(WM, font=fw)) + 10 * k)
        W += W % (2 * k)
        H = max(H, 10 * k)
        H += H % (2 * k)
        x0 = (W - (cols * tw + (cols - 1) * gap)) // 2
        pos = []
        for i in range(n):
            r, cc = divmod(i, cols)
            pos.append((x0 + cc * (tw + gap), head + bhead + r * (th + gap)))
        return W, H, head, pos

    def auto_positions(self, keys, S=72, cols=2, show_name=True, watermark=True):
        W, H, _, pos = self._auto_layout(len(keys), S, cols, show_name, False, watermark, None)
        return {key: (x // SS, y // SS) for key, (x, y) in zip(keys, pos)}, (W // SS, H // SS)

    def _decorations(self, img, d, W, H, head, bhead, foot, S, paused, watermark, badge, top=0):
        k = SS
        c = self.c
        if paused:
            f = self.font(self.font_heavy, max(12, int(S * 0.3)) * k)
            d.rounded_rectangle([0, top, W - 1, top + head - 4 * k], radius=head // 3, fill=c["t_head"] + (255,),
                                outline=(255, 255, 255, 255), width=2 * k)
            d.text((W / 2, top + (head - 4 * k) / 2 + k), "PAUSED", font=f, fill=c["t_head_fg"], anchor="mm")
        if badge:
            f = self.font(self.font_heavy, max(8, int(S * 0.15)) * k)
            twid = d.textlength(badge, font=f)
            pw, ph = int(twid + S * 0.34 * k), bhead - 5 * k
            px, py = (W - pw) // 2, top + head
            d.rounded_rectangle([px, py, px + pw, py + ph], radius=ph // 2, fill=c["t_bg"] + (235,),
                                outline=c["t_border"] + (255,), width=max(1, S // 40) * k)
            dot = ph * 0.22
            d.ellipse([px + ph * 0.35, py + ph / 2 - dot, px + ph * 0.35 + 2 * dot, py + ph / 2 + dot],
                      fill=(91, 227, 125, 255))
            d.text((px + pw / 2 + ph * 0.18, py + ph / 2 + k), badge, font=f, fill=c["t_text"], anchor="mm")
        if watermark:
            fw = self.font(self.font_bold, max(6, int(S * 0.13)) * k)
            self._text(d, (W / 2, H - foot / 2), WM, fw, c["t_name"], stroke=1)

    def render(self, specs, S=72, cols=2, show_name=True, paused=False, blink=False, watermark=True, badge=None):
        k = SS
        made = [self.tile_cached(s, S, show_name, blink) for s in specs]
        whole = ("auto", tuple(m[1] for m in made), S, cols, show_name, paused, watermark, badge, self.theme_name)
        if self._last is not None and self._last[0] == whole:
            self.rects = self._last[2]
            return self._last[1]
        W, H, head, pos = self._auto_layout(len(made), S, cols, show_name, paused, watermark, badge)
        bhead = int(S * 0.30) * k if badge else 0
        foot = int(S * 0.2) * k if watermark else 0
        base = self._base(("auto", W, H, head, bhead, foot, S, paused, watermark, badge, self.theme_name), W, H,
                          lambda img, d: self._decorations(img, d, W, H, head, bhead, foot, S, paused, watermark,
                                                           badge))
        out = base.copy()
        rects = {}
        for sp, (t, _), (x, y) in zip(specs, made, pos):
            out.alpha_composite(t, (x // k, y // k))
            rects[sp.get("tk", sp["key"])] = (x // k, y // k, t.width, t.height)
        self.rects = rects
        self._last = (whole, out, rects)
        return out

    def render_custom(self, specs, positions, S=72, show_name=True, paused=False, blink=False, watermark=True,
                      badge=None, sizes=None):
        k = SS
        sizes = sizes or {}
        szs = [int(sizes.get(s.get("tk", s["key"]), S)) for s in specs]
        made = [self.tile_cached(s, z, show_name, blink) for s, z in zip(specs, szs)]
        pts = [tuple(int(v) for v in positions.get(s.get("tk", s["key"]), (0, 0))) for s in specs]
        whole = ("custom", tuple(m[1] for m in made), tuple(pts), tuple(szs), S, show_name, paused, watermark, badge,
                 self.theme_name)
        if self._last is not None and self._last[0] == whole:
            self.rects = self._last[2]
            return self._last[1]
        dims = [self.tile_size(z, show_name) for z in szs]
        if pts:
            bx0 = min(p[0] for p in pts)
            by0 = min(p[1] for p in pts)
            bx1 = max(p[0] + d[0] for p, d in zip(pts, dims))
            by1 = max(p[1] + d[1] for p, d in zip(pts, dims))
        else:
            bx0, by0, bx1, by1 = 0, 0, S, S
        head = int(S * 0.42) if paused else 0
        bhead = int(S * 0.30) if badge else 0
        foot = (int(S * 0.2) + max(3, S // 10)) if watermark else 0
        W = bx1 - bx0
        if watermark:
            fw = self.font(self.font_bold, max(6, int(S * 0.13)) * k)
            W = max(W, int(ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(WM, font=fw) / k) + 10)
        if paused or badge:
            W = max(W, int(S * 2.2))
        W += W % 2
        H = head + bhead + (by1 - by0) + foot
        H += H % 2
        ox = bx0 - (W - (bx1 - bx0)) // 2
        oy = by0 - head - bhead
        base = self._base(("custom", W, H, head, bhead, S, paused, watermark, badge, self.theme_name), W * k, H * k,
                          lambda img, d: self._decorations(img, d, W * k, H * k, head * k, bhead * k,
                                                           int(S * 0.2) * k if watermark else 0,
                                                           S, paused, watermark, badge))
        img = base.copy()
        rects = {}
        for sp, (t, _), (x, y) in zip(specs, made, pts):
            img.alpha_composite(t, (x - ox, y - oy))
            rects[sp.get("tk", sp["key"])] = (x - ox, y - oy, t.width, t.height)
        self.rects = rects
        out = (img, ox, oy)
        self._last = (whole, out, rects)
        return out

    def pill(self, text, S, mode):
        key = ("pill", text, S, mode, self.theme_name)
        if key in self._cache:
            return self._cache[key]
        self._trim("pill", 12)
        c = self.c
        k = SS
        f = self.font(self.font_heavy, max(8, int(S * 0.17)) * k)
        tw = ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(text, font=f)
        ph = int(S * 0.34) * k
        pw = int(tw + ph * 0.9)
        im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if mode == "go":
            fill, line, fg = c["t_bar"], c["t_border"], c["t_badge_fg"]
        elif mode == "soon":
            fill, line, fg = c["t_bg"], (255, 214, 64), (255, 214, 64)
        else:
            fill, line, fg = c["t_bg"], c["t_border"], c["t_text"]
        d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=ph // 2, fill=fill + (245,), outline=line + (255,),
                            width=max(1, S // 36) * k)
        self._text(d, (pw / 2, ph / 2 + k), text, f, fg, stroke=1)
        out = im.resize((max(1, pw // k), max(1, ph // k)), Image.LANCZOS)
        self._cache[key] = out
        return out

    @staticmethod
    def attach_below(img, rect, pill, gap=3):
        x, y, w, h = rect
        px = int(x + w / 2 - pill.width / 2)
        py = y + h + gap
        left = max(0, -px)
        right = max(0, px + pill.width - img.width)
        bottom = max(0, py + pill.height - img.height)
        if left or right or bottom:
            big = Image.new("RGBA", (img.width + left + right, img.height + bottom), (0, 0, 0, 0))
            big.alpha_composite(img, (left, 0))
        else:
            big = img.copy()
        big.alpha_composite(pill, (px + left, py))
        return big, left


def flatten_on_key(rgba):
    bg = Image.new("RGB", rgba.size, KEY)
    a = rgba.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    bg.paste(rgba.convert("RGB"), (0, 0), a)
    return bg


def _pil_motif(d, kind, x, y, r, col):
    import math
    if kind == "snow":
        for a in range(3):
            ang = a * math.pi / 3
            dx, dy = math.cos(ang) * r, math.sin(ang) * r
            d.line([x - dx, y - dy, x + dx, y + dy], fill=col, width=max(2, int(r / 4)))
        d.ellipse([x - r / 4, y - r / 4, x + r / 4, y + r / 4], fill=col)
    elif kind == "heart":
        q = r * 0.55
        d.ellipse([x - 2 * q, y - q * 1.3, x, y + q * 0.6], fill=col)
        d.ellipse([x, y - q * 1.3, x + 2 * q, y + q * 0.6], fill=col)
        d.polygon([(x - 2 * q + 1, y), (x + 2 * q - 1, y), (x, y + 2 * q)], fill=col)
    elif kind == "leaf":
        d.ellipse([x - r, y - r * 0.55, x + r, y + r * 0.55], fill=col)
    elif kind == "hex":
        pts = [(x + math.cos(math.pi / 6 + k * math.pi / 3) * r, y + math.sin(math.pi / 6 + k * math.pi / 3) * r)
               for k in range(6)]
        d.polygon(pts, outline=col, width=max(2, int(r / 4)))
    elif kind == "bubble":
        d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=max(2, int(r / 4)))
    elif kind == "star":
        pts = []
        for k in range(10):
            rr = r if k % 2 == 0 else r * 0.45
            ang = -math.pi / 2 + k * math.pi / 5
            pts.append((x + math.cos(ang) * rr, y + math.sin(ang) * rr))
        d.polygon(pts, fill=col)
    else:
        d.polygon([(x, y - r), (x + r * .25, y - r * .25), (x + r, y), (x + r * .25, y + r * .25), (x, y + r),
                   (x - r * .25, y + r * .25), (x - r, y), (x - r * .25, y - r * .25)], fill=col)


def smiley_banner(renderer, seconds, theme_name, pulse=0.0, scale=1.0):
    th = themes.get(theme_name)
    t = themes.tile_colors(th)

    def rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    k = 2
    f = renderer.font(renderer.font_heavy, int(30 * scale) * k)
    f2 = renderer.font(renderer.font_heavy, int(18 * scale) * k)
    text = "GO FOR SMILEY"
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = tmp.textlength(text, font=f)
    secs = "" if seconds is None else "%.1fs" % max(0.0, seconds)
    sw = tmp.textlength(secs, font=f2) if secs else 0
    H = int(56 * scale) * k
    mot = int(13 * scale) * k
    pad = int(18 * scale) * k
    W = int(pad * 2 + mot * 2 * 2 + 16 * k * 2 + tw + (sw + 28 * k if secs else 0))
    img = Image.new("RGBA", (W, H + 8 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y0 = 4 * k
    border = t["t_border"]
    bw = int((3 + pulse) * k)
    d.rounded_rectangle([bw, y0, W - bw, y0 + H], radius=H // 2, fill=t["t_bg"] + (165,),
                        outline=border + (230,), width=bw)
    cy = y0 + H / 2
    import decor
    x = pad + mot
    sz = int(mot * 2.4)
    img.alpha_composite(decor.sprite(theme_name, 0, sz), (int(x - sz / 2), int(cy - sz / 2)))
    img.alpha_composite(decor.sprite(theme_name, 1, sz), (int(W - pad - mot - sz / 2), int(cy - sz / 2)))
    tx = x + mot + 16 * k
    d.text((tx, cy + k), text, font=f, fill=t["t_text"] + (245,), anchor="lm",
           stroke_width=2 * k, stroke_fill=t["t_stroke"] + (200,))
    if secs:
        px = tx + tw + 14 * k
        ph = int(H * 0.56)
        d.rounded_rectangle([px, cy - ph / 2, px + sw + 18 * k, cy + ph / 2], radius=ph // 2,
                            fill=t["t_badge"] + (220,))
        d.text((px + (sw + 18 * k) / 2, cy + k), secs, font=f2, fill=t["t_badge_fg"], anchor="mm")
    return img.resize((W // k, (H + 8 * k) // k), Image.LANCZOS)
