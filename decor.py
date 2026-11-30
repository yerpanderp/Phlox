"""Little cartoon decorations for each theme, drawn with PIL (no image files needed).
Made by: YerpandDerp and Wynox"""
import math
from PIL import Image, ImageDraw

K = 4                       # draw at 4x, then shrink for smooth edges
OUT = (40, 20, 10)          # default outline colour


def _c(d, x, y, r, fill, ol=OUT, w=3):
    d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=ol, width=w * K)


def _poly(d, pts, fill, ol=OUT, w=3):
    d.polygon(pts, fill=fill, outline=ol)
    d.line(pts + [pts[0]], fill=ol, width=w * K, joint="curve")


def _star(cx, cy, r, inner=0.45, n=5, rot=-math.pi / 2):
    pts = []
    for k in range(n * 2):
        rr = r if k % 2 == 0 else r * inner
        a = rot + k * math.pi / n
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def _heart(d, cx, cy, s, fill, ol=OUT):
    pts = []
    for i in range(60):
        t = i / 60 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 17, cy - y * s / 17))
    _poly(d, pts, fill, ol)


# ------------------------------------------------------------------ sprites (64x64 logical)
def gingerbread(d, S):
    b = (196, 120, 60)
    _c(d, S * .5, S * .22, S * .14, b)
    _poly(d, [(S * .3, S * .38), (S * .7, S * .38), (S * .92, S * .5), (S * .86, S * .58), (S * .68, S * .52),
              (S * .72, S * .9), (S * .58, S * .94), (S * .5, S * .72), (S * .42, S * .94), (S * .28, S * .9),
              (S * .32, S * .52), (S * .14, S * .58), (S * .08, S * .5)], b)
    for y in (.5, .62):
        _c(d, S * .5, S * y, S * .035, (230, 40, 50), ol=(255, 255, 255), w=1)
    for x in (.45, .55):
        d.ellipse([S * x - K * 3, S * .19 - K * 3, S * x + K * 3, S * .19 + K * 3], fill=(30, 15, 5))
    d.arc([S * .43, S * .2, S * .57, S * .3], 20, 160, fill=(255, 255, 255), width=K * 2)


def candy_cane(d, S):
    w = S * .14
    d.arc([S * .3, S * .08, S * .74, S * .5], 180, 360, fill=OUT, width=int(w + K * 6))
    d.line([S * .3, S * .29, S * .3, S * .92], fill=OUT, width=int(w + K * 6))
    d.arc([S * .3, S * .08, S * .74, S * .5], 180, 360, fill=(255, 255, 255), width=int(w))
    d.line([S * .3, S * .29, S * .3, S * .92], fill=(255, 255, 255), width=int(w))
    for i in range(5):
        y = S * (.36 + i * .12)
        d.line([S * .3 - w / 2, y + w * .3, S * .3 + w / 2, y - w * .3], fill=(220, 30, 40), width=int(w * .35))
    for a in (200, 245, 290, 335):
        r = S * .22
        cx, cy = S * .52, S * .29
        x, y = cx + math.cos(math.radians(a)) * r, cy + math.sin(math.radians(a)) * r
        d.ellipse([x - w * .22, y - w * .22, x + w * .22, y + w * .22], fill=(220, 30, 40))


def xmas_tree(d, S):
    g = (40, 150, 70)
    for (y0, y1, wd) in ((.12, .42, .26), (.3, .62, .34), (.48, .82, .42)):
        _poly(d, [(S * .5, S * y0), (S * (.5 + wd), S * y1), (S * (.5 - wd), S * y1)], g)
    d.rectangle([S * .44, S * .82, S * .56, S * .95], fill=(120, 70, 30), outline=OUT, width=K * 2)
    _poly(d, _star(S * .5, S * .11, S * .1), (255, 210, 60))
    for x, y, c in ((.42, .38, (230, 40, 50)), (.6, .52, (70, 140, 255)), (.38, .68, (255, 210, 60)),
                    (.62, .74, (230, 40, 50))):
        _c(d, S * x, S * y, S * .04, c, w=1)


def ornament(d, S):
    _c(d, S * .5, S * .58, S * .32, (220, 35, 45))
    d.rectangle([S * .42, S * .18, S * .58, S * .28], fill=(240, 200, 80), outline=OUT, width=K * 2)
    d.arc([S * .44, S * .06, S * .56, S * .2], 180, 360, fill=OUT, width=K * 2)
    d.arc([S * .26, S * .45, S * .74, S * .7], 0, 180, fill=(255, 230, 230), width=K * 3)
    _c(d, S * .38, S * .45, S * .05, (255, 200, 200), ol=(255, 200, 200), w=1)


def pumpkin(d, S):
    o = (240, 130, 30)
    for dx in (-.18, .18, 0):
        d.ellipse([S * (.5 + dx - .22), S * .3, S * (.5 + dx + .22), S * .9], fill=o, outline=OUT, width=K * 3)
    d.rectangle([S * .46, S * .14, S * .54, S * .32], fill=(90, 130, 40), outline=OUT, width=K * 2)
    d.arc([S * .52, S * .1, S * .76, S * .3], 180, 300, fill=(90, 130, 40), width=K * 3)


def maple_leaf(d, S, col=(220, 90, 30)):
    pts = [(.5, .05), (.58, .25), (.75, .18), (.7, .38), (.92, .38), (.78, .52), (.86, .62), (.62, .62),
           (.54, .78), (.5, .66), (.46, .78), (.38, .62), (.14, .62), (.22, .52), (.08, .38), (.3, .38),
           (.25, .18), (.42, .25)]
    _poly(d, [(S * x, S * y) for x, y in pts], col)
    d.line([S * .5, S * .62, S * .5, S * .95], fill=OUT, width=K * 3)


def acorn(d, S):
    d.ellipse([S * .26, S * .34, S * .74, S * .92], fill=(200, 140, 70), outline=OUT, width=K * 3)
    d.chord([S * .18, S * .16, S * .82, S * .6], 180, 360, fill=(120, 75, 35), outline=OUT, width=K * 3)
    d.line([S * .5, S * .2, S * .56, S * .06], fill=OUT, width=K * 4)


def corn(d, S):
    d.ellipse([S * .32, S * .08, S * .68, S * .8], fill=(250, 200, 60), outline=OUT, width=K * 3)
    for y in range(5):
        for x in range(3):
            cx, cy = S * (.41 + x * .09), S * (.2 + y * .11)
            d.ellipse([cx - K * 4, cy - K * 4, cx + K * 4, cy + K * 4], fill=(240, 170, 40))
    _poly(d, [(S * .32, S * .5), (S * .5, S * .95), (S * .2, S * .85)], (120, 160, 60))
    _poly(d, [(S * .68, S * .5), (S * .5, S * .95), (S * .8, S * .85)], (100, 140, 50))


def flower(d, S, petal=(90, 160, 255), mid=(255, 230, 90)):
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        _c(d, S * .5 + math.cos(a) * S * .2, S * .5 + math.sin(a) * S * .2, S * .17, petal)
    _c(d, S * .5, S * .5, S * .13, mid)


def bubble(d, S):
    _c(d, S * .5, S * .5, S * .36, (150, 210, 255), ol=(60, 120, 200))
    d.arc([S * .24, S * .24, S * .6, S * .6], 190, 260, fill=(255, 255, 255), width=K * 4)


def fish(d, S):
    _poly(d, [(S * .1, S * .3), (S * .28, S * .5), (S * .1, S * .7)], (60, 140, 240))
    d.ellipse([S * .22, S * .28, S * .88, S * .72], fill=(90, 170, 255), outline=OUT, width=K * 3)
    _c(d, S * .72, S * .45, S * .05, (255, 255, 255), w=1)
    d.ellipse([S * .72 - K * 2, S * .45 - K * 2, S * .72 + K * 2, S * .45 + K * 2], fill=(20, 20, 40))


def wave(d, S):
    _c(d, S * .5, S * .55, S * .34, (70, 150, 240))
    d.arc([S * .22, S * .3, S * .62, S * .7], 180, 330, fill=(255, 255, 255), width=K * 5)


def snowflake(d, S, col=(170, 200, 255)):
    for k in range(3):
        a = k * math.pi / 3
        dx, dy = math.cos(a) * S * .4, math.sin(a) * S * .4
        d.line([S * .5 - dx, S * .5 - dy, S * .5 + dx, S * .5 + dy], fill=col, width=K * 5)
        for sgn in (1, -1):
            bx, by = S * .5 + sgn * dx * .6, S * .5 + sgn * dy * .6
            for b in (a + 0.6, a - 0.6):
                d.line([bx, by, bx - sgn * math.cos(b) * S * .12, by - sgn * math.sin(b) * S * .12],
                       fill=col, width=K * 3)
    _c(d, S * .5, S * .5, S * .07, col, ol=col, w=1)


def cloud(d, S):
    c = (255, 255, 255)
    for x, y, r in ((.32, .6, .18), (.5, .45, .24), (.7, .58, .18)):
        _c(d, S * x, S * y, S * r, c, ol=(150, 160, 190))
    d.rectangle([S * .32, S * .6, S * .7, S * .76], fill=c)
    for x, y, r in ((.32, .6, .16), (.5, .47, .22), (.7, .58, .16)):
        d.ellipse([S * (x - r), S * (y - r), S * (x + r), S * (y + r)], fill=c)


def sparkle(d, S, col=(255, 220, 90)):
    p = [(.5, .05), (.6, .4), (.95, .5), (.6, .6), (.5, .95), (.4, .6), (.05, .5), (.4, .4)]
    _poly(d, [(S * x, S * y) for x, y in p], col)


def star(d, S, col=(255, 210, 60)):
    _poly(d, _star(S * .5, S * .54, S * .42), col)


def bee(d, S):
    _c(d, S * .36, S * .3, S * .16, (220, 240, 255), ol=(90, 110, 140))
    _c(d, S * .62, S * .28, S * .15, (220, 240, 255), ol=(90, 110, 140))
    d.ellipse([S * .18, S * .38, S * .82, S * .86], fill=(255, 200, 30), outline=OUT, width=K * 3)
    for x in (.4, .56):
        d.line([S * x, S * .4, S * x, S * .84], fill=(40, 25, 10), width=K * 6)
    _c(d, S * .74, S * .55, S * .04, (40, 25, 10), ol=(40, 25, 10), w=1)


def honeycomb(d, S):
    for cx, cy in ((.32, .36), (.68, .36), (.5, .66)):
        pts = [(S * cx + math.cos(math.pi / 6 + k * math.pi / 3) * S * .2,
                S * cy + math.sin(math.pi / 6 + k * math.pi / 3) * S * .2) for k in range(6)]
        _poly(d, pts, (250, 190, 40))


def honey_drop(d, S):
    pts = []
    for i in range(40):
        t = i / 40 * 2 * math.pi
        r = S * .3
        x = S * .5 + math.sin(t) * r * (1 - .5 * (1 + math.cos(t)) * .5)
        y = S * .62 - math.cos(t) * r * 1.3
        pts.append((x, y))
    _poly(d, pts, (245, 170, 20))
    _c(d, S * .42, S * .58, S * .05, (255, 240, 170), ol=(255, 240, 170), w=1)


def bow(d, S, col=(255, 110, 180)):
    _poly(d, [(S * .5, S * .5), (S * .1, S * .22), (S * .1, S * .78)], col)
    _poly(d, [(S * .5, S * .5), (S * .9, S * .22), (S * .9, S * .78)], col)
    _c(d, S * .5, S * .5, S * .1, col)


def heart(d, S, col=(255, 90, 140)):
    _heart(d, S * .5, S * .52, S * .44, col)
    d.arc([S * .2, S * .25, S * .48, S * .55], 200, 260, fill=(255, 220, 230), width=K * 3)


def rose(d, S):
    d.line([S * .5, S * .5, S * .5, S * .95], fill=(60, 140, 60), width=K * 5)
    _poly(d, [(S * .5, S * .75), (S * .78, S * .62), (S * .62, S * .82)], (70, 160, 70))
    _c(d, S * .5, S * .35, S * .28, (220, 30, 70))
    d.arc([S * .34, S * .2, S * .66, S * .5], 30, 300, fill=(150, 10, 40), width=K * 3)
    d.arc([S * .42, S * .28, S * .58, S * .42], 90, 360, fill=(150, 10, 40), width=K * 3)


def arrow_heart(d, S):
    d.line([S * .08, S * .82, S * .92, S * .18], fill=(240, 200, 100), width=K * 4)
    _poly(d, [(S * .92, S * .18), (S * .78, S * .2), (S * .9, S * .32)], (240, 200, 100))
    _heart(d, S * .5, S * .52, S * .3, (255, 60, 100))


def envelope(d, S):
    d.rectangle([S * .1, S * .25, S * .9, S * .78], fill=(255, 235, 240), outline=OUT, width=K * 3)
    d.line([S * .1, S * .25, S * .5, S * .55, S * .9, S * .25], fill=OUT, width=K * 3)
    _heart(d, S * .5, S * .56, S * .14, (230, 40, 80))


def flame(d, S, col=(255, 90, 40), inner=(255, 210, 80)):
    pts = [(.5, .05), (.66, .3), (.8, .25), (.85, .55), (.7, .9), (.3, .9), (.15, .6), (.25, .35), (.38, .45)]
    _poly(d, [(S * x, S * y) for x, y in pts], col)
    pts2 = [(.5, .45), (.62, .65), (.58, .85), (.42, .85), (.38, .66)]
    d.polygon([(S * x, S * y) for x, y in pts2], fill=inner)


def petal(d, S, col=(225, 35, 45)):
    pts = []
    for i in range(50):
        t = i / 50 * 2 * math.pi
        x, y = math.cos(t) * .42, math.sin(t) * .22 * (1 + .35 * math.cos(t))
        a = -0.8
        pts.append((S * (.5 + x * math.cos(a) - y * math.sin(a)), S * (.52 + x * math.sin(a) + y * math.cos(a))))
    _poly(d, pts, col)
    d.line([S * .25, S * .78, S * .72, S * .3], fill=(140, 10, 20), width=K * 2)


def bat(d, S):
    b = (70, 40, 90)
    _poly(d, [(S * .5, S * .38), (S * .62, S * .3), (S * .9, S * .26), (S * .82, S * .4), (S * .94, S * .5),
              (S * .76, S * .52), (S * .66, S * .62), (S * .5, S * .56), (S * .34, S * .62), (S * .24, S * .52),
              (S * .06, S * .5), (S * .18, S * .4), (S * .1, S * .26), (S * .38, S * .3)], b)
    _c(d, S * .5, S * .44, S * .1, b)
    for x in (.46, .54):
        d.ellipse([S * x - K * 3, S * .42 - K * 3, S * x + K * 3, S * .42 + K * 3], fill=(255, 200, 60))


def ghost(d, S):
    w = (245, 245, 255)
    pts = [(S * .28, S * .86)]
    for i in range(41):
        a = math.pi + i / 40 * math.pi
        pts.append((S * .5 + math.cos(a) * S * .22, S * .42 + math.sin(a) * S * .26))
    pts += [(S * .72, S * .86), (S * .64, S * .78), (S * .57, S * .88), (S * .5, S * .78), (S * .43, S * .88),
            (S * .36, S * .78)]
    _poly(d, pts, w)
    for x in (.43, .57):
        d.ellipse([S * x - K * 4, S * .4 - K * 6, S * x + K * 4, S * .4 + K * 6], fill=(30, 20, 40))


def sun(d, S):
    for i in range(12):
        a = i / 12 * 2 * math.pi
        d.line([S * .5 + math.cos(a) * S * .3, S * .5 + math.sin(a) * S * .3,
                S * .5 + math.cos(a) * S * .44, S * .5 + math.sin(a) * S * .44], fill=OUT, width=K * 7)
        d.line([S * .5 + math.cos(a) * S * .3, S * .5 + math.sin(a) * S * .3,
                S * .5 + math.cos(a) * S * .43, S * .5 + math.sin(a) * S * .43], fill=(255, 200, 40), width=K * 4)
    _c(d, S * .5, S * .5, S * .25, (255, 214, 60))


def moon(d, S, col=(240, 236, 210)):
    _c(d, S * .5, S * .5, S * .34, col)
    d.ellipse([S * .38, S * .1, S * .98, S * .7], fill=(0, 0, 0, 0))
    for x, y, r in ((.4, .55, .05), (.32, .38, .035)):
        d.ellipse([S * (x - r), S * (y - r), S * (x + r), S * (y + r)], fill=(205, 200, 175))


def pepper(d, S):
    _poly(d, [(S * .3, S * .34), (S * .62, S * .3), (S * .76, S * .5), (S * .68, S * .74), (S * .46, S * .92),
              (S * .5, S * .72), (S * .36, S * .56)], (235, 40, 30))
    d.line([S * .46, S * .3, S * .54, S * .12], fill=(60, 150, 50), width=K * 6)
    d.ellipse([S * .4, S * .22, S * .6, S * .34], fill=(70, 170, 60), outline=OUT, width=K * 2)


def sunflower(d, S):
    for i in range(12):
        a = i / 12 * 2 * math.pi
        cx, cy = S * .5 + math.cos(a) * S * .25, S * .5 + math.sin(a) * S * .25
        _c(d, cx, cy, S * .11, (255, 210, 40), w=2)
    _c(d, S * .5, S * .5, S * .2, (120, 70, 25))
    for i in range(6):
        a = i / 6 * 2 * math.pi
        d.ellipse([S * .5 + math.cos(a) * S * .09 - K * 3, S * .5 + math.sin(a) * S * .09 - K * 3,
                   S * .5 + math.cos(a) * S * .09 + K * 3, S * .5 + math.sin(a) * S * .09 + K * 3], fill=(70, 40, 10))


def mountain(d, S):
    _poly(d, [(S * .04, S * .86), (S * .38, S * .26), (S * .56, S * .52), (S * .68, S * .38), (S * .96, S * .86)],
          (110, 130, 150))
    _poly(d, [(S * .29, S * .42), (S * .38, S * .26), (S * .47, S * .42), (S * .42, S * .46), (S * .37, S * .4),
              (S * .33, S * .46)], (245, 250, 255), w=2)


def jelly(d, S):
    honey_drop(d, S)
    im = d._image
    px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r, g, b, a = px[x, y]
            if a and r > 150 and g > 90:                     # recolour the honey to royal-jelly purple
                px[x, y] = (min(255, int(b * .6 + 150)), int(g * .45), 255, a)


def planet(d, S):
    _c(d, S * .5, S * .5, S * .24, (124, 140, 255))
    d.arc([S * .08, S * .36, S * .92, S * .64], 160, 380, fill=OUT, width=K * 8)
    d.arc([S * .08, S * .36, S * .92, S * .64], 160, 380, fill=(255, 210, 120), width=K * 4)


def ember_hex(d, S):
    pts = [(S * .5 + math.cos(math.pi / 6 + k * math.pi / 3) * S * .36,
            S * .5 + math.sin(math.pi / 6 + k * math.pi / 3) * S * .36) for k in range(6)]
    _poly(d, pts, (60, 40, 30))
    pts2 = [(S * .5 + math.cos(math.pi / 6 + k * math.pi / 3) * S * .2,
             S * .5 + math.sin(math.pi / 6 + k * math.pi / 3) * S * .2) for k in range(6)]
    _poly(d, pts2, (255, 170, 60), w=2)


SPRITES = {
    "Classic Red": [flame, sparkle, petal, star],
    "Christmas": [gingerbread, candy_cane, xmas_tree, ornament],
    "Thanksgiving": [pumpkin, maple_leaf, acorn, corn],
    "Blue": [flower, bubble, fish, wave],
    "White": [snowflake, cloud, sparkle, star],
    "Bee Swarm": [bee, honeycomb, honey_drop, lambda d, S: flower(d, S, (255, 255, 255), (250, 190, 40))],
    "Pink": [heart, bow, lambda d, S: star(d, S, (255, 160, 210)), lambda d, S: sparkle(d, S, (255, 200, 230))],
    "Valentine's": [heart, rose, arrow_heart, envelope],
    "Halloween": [pumpkin, bat, ghost, lambda d, S: moon(d, S, (255, 220, 150))],
    "Spring Bloom": [lambda d, S: flower(d, S, (255, 150, 200), (255, 230, 90)), bee,
                     lambda d, S: flower(d, S, (190, 150, 255), (255, 240, 140)), lambda d, S: sparkle(d, S, (255, 200, 225))],
    "Summer Beach": [sun, wave, fish, lambda d, S: star(d, S, (255, 150, 110))],
    "Winter Frost": [snowflake, lambda d, S: snowflake(d, S, (225, 240, 255)), cloud, lambda d, S: sparkle(d, S, (210, 235, 255))],
    "Pepper Patch": [pepper, flame, lambda d, S: petal(d, S, (235, 50, 40)), pepper],
    "Sunflower Field": [sunflower, bee, sun, honey_drop],
    "Mountain Top": [mountain, snowflake, cloud, lambda d, S: star(d, S, (230, 240, 250))],
    "Royal Jelly": [jelly, honeycomb, lambda d, S: star(d, S, (210, 150, 255)), bee],
    "Midnight Galaxy": [planet, moon, lambda d, S: star(d, S, (190, 200, 255)), lambda d, S: sparkle(d, S, (220, 225, 255))],
    "Forged Ember": [ember_hex, flame, lambda d, S: sparkle(d, S, (255, 170, 70)), lambda d, S: flame(d, S, (255, 120, 40), (255, 220, 120))],
}

_cache = {}


def sprite(theme, i, size):
    """RGBA picture of decoration i (wraps around) for a theme, size x size pixels."""
    fns = SPRITES.get(theme) or SPRITES["Classic Red"]
    k = (theme, i % len(fns), size)
    if k not in _cache:
        S = 64 * K
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        fns[i % len(fns)](ImageDraw.Draw(im), S)
        _cache[k] = im.resize((size, size), Image.LANCZOS)
    return _cache[k]


def strip(theme, width, height, bg, line_col):
    """A garland strip: a wavy string with the theme's decorations hanging along it."""
    k = 2
    im = Image.new("RGBA", (width * k, height * k), bg)
    d = ImageDraw.Draw(im)
    pts = [(x, height * k * .28 + math.sin(x / (width * k) * math.pi * 6) * height * k * .12)
           for x in range(0, width * k + 1, 4)]
    d.line(pts, fill=line_col, width=2 * k)
    s = int(height * .78) * k
    n = max(1, int(width / (height * 1.25)))
    gap = width * k / n
    for j in range(n):
        x = int(gap * j + gap / 2 - s / 2)
        y = int(height * k - s - 1)
        spr = sprite(theme, j, s)
        if j % 2:
            spr = spr.rotate(8, resample=Image.BICUBIC)
        else:
            spr = spr.rotate(-8, resample=Image.BICUBIC)
        im.alpha_composite(spr, (x, y))
    return im.resize((width, height), Image.LANCZOS)
