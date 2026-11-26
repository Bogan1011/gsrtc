#!/usr/bin/env python3
"""
make_livery.py (v3) - realistic GSRTC livery atlas for the bus body (4096x4096).

Outputs in textures/:
  gsrtc_livery.png                 clean bus (colour)
  gsrtc_livery_weathered.png       in-service bus: sun fade, paint chips, scratches,
                                   rust bleed from rivets, road dust, rain-washed streaks,
                                   mud splatter, poster residue, hand smudges
  gsrtc_livery_spec.png            specular mask (white = glossy paint, black = rubber)
  gsrtc_livery_weathered_spec.png  same for the weathered bus (dust, rust, paper are matte)
  gsrtc_livery_height.png          panel seams, rivets, stripe edges, tape, orange peel
  gsrtc_livery_nmap.png            normal map from the height map (OpenGL / +Y)
  gsrtc_livery_weathered_nmap.png  adds dents, chips, scratches and mud
  livery_template_guides.png       which area of the image maps to which part of the bus

.tga copies go to mod_src/vehicle/truck/ashokleyland_vishwamitri/ (size: --tga-size).
The two colour .tga files are RGBA: alpha = specular mask, which eut2.dif.spec
reads from the base texture's alpha channel.

Atlas layout (pixels, origin top-left) - matches blender/build_bus_body.py UVs:
  LEFT side  (door side) : x 0..4096,    y 0..1024     front of bus at image LEFT
  RIGHT side             : x 0..4096,    y 1024..2048  front of bus at image RIGHT
  FRONT                  : x 0..1365,    y 2048..3584
  REAR                   : x 1365..2730, y 2048..3584
  ROOF                   : x 2730..4096, y 2048..4096
  ROUTE BOARD (in screen): x 0..1024,    y 3584..3840
  UNDERSIDE / arches     : x 1024..2730, y 3584..4096

Needs Pillow (with libraqm for Gujarati conjuncts) and numpy.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "textures"
TGA = HERE.parent / "mod_src/vehicle/truck/ashokleyland_vishwamitri"
FONTS = HERE / "fonts"
S = 4096
FLIP = Image.Transpose.FLIP_LEFT_RIGHT

# ------------------------------------------------------------ text painted on the bus (edit freely)
REG = "GJ 18 Z 4521"                 # registration number (fictional)
DEPOT = "ગાંધીનગર ડેપો"
SEATS = "બેઠક ક્ષમતા : ૫૫"
ROUTE = "કલોલ - હિંમતનગર"

# ------------------------------------------------------------ colours
BLUE = (22, 88, 196)
BLUE_DARK = (12, 50, 124)
NAVY = (18, 32, 86)
WHITE = (240, 243, 247)
ORANGE = (238, 134, 18)
RED = (196, 22, 28)
GLASS = (16, 20, 28)
RUBBER = (26, 27, 30)
ALU = (176, 181, 188)
TAPE_YELLOW = (250, 192, 12)
TAPE_WHITE = (236, 239, 242)
TAPE_RED = (204, 24, 32)
PLATE_YELLOW = (244, 198, 26)
PRIMER = np.array([148, 150, 144], np.float32)
RUST = np.array([124, 66, 30], np.float32)
RUST_DARK = np.array([86, 46, 24], np.float32)
FADE = np.array([180, 194, 212], np.float32)
MUD = np.array([74, 60, 44], np.float32)

# specular mask levels (TGA alpha)
SP_PAINT, SP_VINYL, SP_ROOF = 215, 190, 170
SP_RUBBER, SP_GLASS, SP_RECESS = 25, 60, 40
SP_METAL, SP_REFL, SP_TAPE, SP_BOARD = 235, 240, 250, 150

# geometry shared with build_bus_body.py (metres)
BODY_LEN = 10.90                    # shell length; Viking 5639 wb is 11187 mm overall
Z0, Z1 = 0.35, 3.35
WIN_Z0, WIN_Z1 = 2.05, 3.05
SILL = WIN_Z0 - 0.14
AXLES_FROM_FRONT = (2.125, 2.125 + 5.639)   # front overhang (shell) + wheelbase
WIN_Y0, WIN_Y1, N_PANES, PILLAR = 1.35, BODY_LEN - 0.35, 9, 0.12
PANE = (WIN_Y1 - WIN_Y0 - PILLAR * (N_PANES - 1)) / N_PANES
PILLARS = [WIN_Y0 + i * (PANE + PILLAR) - PILLAR / 2 for i in range(1, N_PANES)]
SIDE_MARKERS = (3.88, 5.95, 9.06, 10.20)   # metres from front; same list in blender/build_bus_body.py
FRONT_H = REAR_H = 1536
FUEL_M = 3.55                       # fuel flap, metres from front (between two pillars)

# ---- v7 layout, matched to the reference photo (same values in blender/build_bus_body.py) ----
HW = 2.55 / 2
DOOR = (2.80, 3.62)                 # passenger door (left side), just behind the front wheel
SCREEN_Z = (1.60, 2.92)             # windscreen opening; destination board above it
POD = [(0.58, 1.02), (0.66, 1.13), (0.80, 1.19), (1.00, 1.21), (1.14, 1.18), (1.20, 1.08), (1.20, 0.90),
       (1.13, 0.82), (0.98, 0.79), (0.80, 0.80), (0.68, 0.86)]
HATCHES = [(3.85, 4.95), (5.05, 6.15), (6.25, 7.02), (8.55, 9.55), (9.65, 10.65)]   # luggage lockers
ORANGE_Z = (1.235, 1.285)           # straight orange line along both sides


def _even(a, b, n, gap=PILLAR):
    w = (b - a - gap * (n - 1)) / n
    return [(a + i * (w + gap), a + i * (w + gap) + w) for i in range(n)]


def window_spans(door_side):
    if door_side:
        return [(0.30, 2.70)] + _even(3.72, BODY_LEN - 0.35, 7)
    return [(0.30, 1.20)] + _even(1.32, BODY_LEN - 0.35, 8)


def window_gaps(door_side):
    sp = window_spans(door_side)
    return [(0.0, sp[0][0])] + [(a[1], b[0]) for a, b in zip(sp[:-1], sp[1:])] + [(sp[-1][1], BODY_LEN)]


def smooth_curve(ctrl, n=24):
    """Catmull-Rom through (m, z) control points -> dense (m, z) list."""
    pts = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    out.append(ctrl[-1])
    return out


def F(name, size):
    for p in (FONTS / name, Path("/usr/share/fonts/truetype/dejavu") / name):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def GUJ(size):
    return F("NotoSansGujarati-Bold.ttf", size)


def gtext(d, xy, text, size, fill, anchor="la"):
    """Gujarati text (needs Pillow with libraqm for correct conjuncts)."""
    d.text(xy, text, font=GUJ(size), fill=fill, anchor=anchor, language="gu")


def vgrad(im, top=1.07, bottom=0.90):
    """Subtle top-light / bottom-dark shading like real paint under sky light."""
    w, h = im.size
    g = np.linspace(top, bottom, h, dtype=np.float32)[:, None, None]
    a = np.asarray(im, dtype=np.float32) * g
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ------------------------------------------------------------ numeric helpers
def fbm(w, h, scale, seed, octaves=4):
    """Smooth value noise 0..1; scale = feature size in pixels."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        sc = max(1.0, scale / (2 ** o))
        small = rng.random((max(2, int(h / sc)), max(2, int(w / sc)))).astype(np.float32)
        out += np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC), np.float32) * amp
        tot += amp
        amp *= 0.5
    return np.clip(out / tot, 0, 1)


def streaks_v(w, h, seed, width=6, length=220):
    """Vertical streak noise 0..1 (rain runs)."""
    rng = np.random.default_rng(seed)
    small = rng.random((max(2, h // length), max(2, w // width))).astype(np.float32)
    return np.clip(np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC), np.float32), 0, 1)


def blurm(a, r):
    """Gaussian blur of a 0..1 mask (8-bit precision is enough for masks)."""
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0


def gblur(a, sigma):
    """Float Gaussian blur (separable), for small radii."""
    r = max(1, int(3 * sigma + 0.5))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2).astype(np.float32)
    k /= k.sum()
    p = np.pad(a, ((r, r), (0, 0)), mode="edge")
    t = np.zeros_like(a)
    for i, kv in enumerate(k):
        t += kv * p[i:i + a.shape[0]]
    p = np.pad(t, ((0, 0), (r, r)), mode="edge")
    out = np.zeros_like(a)
    for i, kv in enumerate(k):
        out += kv * p[:, i:i + a.shape[1]]
    return out


def drip(src, length, decay):
    """Run a mask downwards, fading, like rust or dirt water running down a panel."""
    out = src.copy()
    cur = src.copy()
    for _ in range(length):
        cur[1:] = cur[:-1]
        cur[0] = 0
        cur *= decay
        np.maximum(out, cur, out=out)
    return out


def mix(a, colour, m):
    """Blend colour into RGB float array a with mask m (H, W)."""
    m = m[..., None]
    return a * (1 - m) + np.asarray(colour, np.float32) * m


def prism(c, box, col, step=6):
    """Micro-prismatic dot pattern of retro-reflective tape."""
    x0, y0, x1, y1 = box
    for j, y in enumerate(range(y0 + 2, y1 - 1, step // 2 + 1)):
        for x in range(x0 + 2 + (j % 2) * (step // 2), x1 - 1, step):
            c.point((x, y), fill=col)


# ------------------------------------------------------------ side strips
class Side:
    """One side strip, drawn with the FRONT at the LEFT (metres -> pixels)."""
    W, H = S, 1024

    def __init__(self):
        self.col = Image.new("RGB", (self.W, self.H), BLUE)
        self.hgt = Image.new("L", (self.W, self.H), 128)
        self.spc = Image.new("L", (self.W, self.H), SP_PAINT)
        self.tnt = Image.new("L", (self.W, self.H), 128)     # per-panel paint tone
        self.seams = Image.new("L", (self.W, self.H), 0)     # darkening mask for panel gaps
        self.c, self.h = ImageDraw.Draw(self.col), ImageDraw.Draw(self.hgt)
        self.sp, self.t = ImageDraw.Draw(self.spc), ImageDraw.Draw(self.tnt)
        self.sm = ImageDraw.Draw(self.seams)

    def zy(self, z):
        return int(self.H - (z - Z0) / (Z1 - Z0) * self.H)

    def yx(self, m):
        return int(m / BODY_LEN * self.W)

    def seam_h(self, z, x0=0.0, x1=BODY_LEN, rivets=True):
        y = self.zy(z)
        self.h.line([(self.yx(x0), y), (self.yx(x1), y)], fill=70, width=7)
        self.sm.line([(self.yx(x0), y), (self.yx(x1), y)], fill=255, width=3)
        if rivets:
            for m in np.arange(x0 + 0.04, x1, 0.075):
                for off in (-12, 12):
                    x = self.yx(m)
                    self.h.ellipse([x - 4, y + off - 4, x + 4, y + off + 4], fill=200)

    def seam_v(self, m, z0, z1, rivets=True):
        x = self.yx(m)
        self.h.line([(x, self.zy(z1)), (x, self.zy(z0))], fill=70, width=7)
        self.sm.line([(x, self.zy(z1)), (x, self.zy(z0))], fill=255, width=3)
        if rivets:
            for z in np.arange(z0 + 0.04, z1, 0.06):
                for off in (-11, 11):
                    y = self.zy(z)
                    self.h.ellipse([x + off - 4, y - 4, x + off + 4, y + 4], fill=200)


def wave_pts(s, z_front, z_rear, n=128):
    pts = []
    for i in range(n + 1):
        t = i / n
        e = t * t * (3 - 2 * t)
        pts.append((int(t * s.W), s.zy(z_front + (z_rear - z_front) * e)))
    return pts


def draw_side(door_side: bool, rng) -> Side:
    s = Side()
    c, zy, yx, w = s.c, s.zy, s.yx, s.W
    # roof edge / rain gutter band
    c.rectangle([0, 0, w, zy(3.24)], fill=BLUE_DARK)
    # window band shows through the gaps between the window frames
    c.rectangle([0, zy(WIN_Z1), w, zy(WIN_Z0)], fill=GLASS)
    s.sp.rectangle([0, zy(WIN_Z1), w, zy(WIN_Z0)], fill=SP_GLASS)
    for a_, b_ in window_gaps(door_side):
        box = [yx(a_), zy(WIN_Z1), yx(b_), zy(WIN_Z0)]
        c.rectangle(box, fill=RUBBER)
        s.sp.rectangle(box, fill=SP_RUBBER)
    if not door_side:                                   # deeper driver's window
        a_, b_ = window_spans(False)[0]
        c.rectangle([yx(a_), zy(WIN_Z0), yx(b_), zy(WIN_Z0 - 0.25)], fill=GLASS)
    # slight recess along the window openings -> soft shadow under the glass line
    s.h.line([(0, zy(WIN_Z0) + 3), (w, zy(WIN_Z0) + 3)], fill=105, width=6)
    s.h.line([(0, zy(WIN_Z1) - 3), (w, zy(WIN_Z1) - 3)], fill=105, width=6)

    # GSRTC sweep (from the photo): white rises behind the front wheel to a crest just behind
    # the door and fills the lower rear; a navy swoosh with a thin white edge runs inside it;
    # one straight orange line runs the full length.
    def poly_m(pts):
        return [(yx(m), zy(z)) for m, z in pts]
    white_top = smooth_curve([(2.70, 0.40), (3.15, 0.95), (3.70, 1.45), (4.30, 1.76), (5.00, 1.86),
                              (6.00, 1.82), (7.60, 1.70), (BODY_LEN + 0.05, 1.60)])
    white = poly_m(white_top + [(BODY_LEN + 0.05, 0.40), (2.70, 0.40)])
    c.polygon(white, fill=WHITE)
    s.sp.polygon(white, fill=SP_VINYL)
    navy_top = smooth_curve([(2.25, 0.40), (2.80, 0.85), (3.35, 1.30), (3.90, 1.60), (4.60, 1.68),
                             (5.80, 1.62), (7.50, 1.52), (BODY_LEN + 0.05, 1.46)])
    edge = [(m, z + 0.035) for m, z in navy_top]
    navy_bot = [(m + 0.05, z - 0.11) for m, z in navy_top]
    c.polygon(poly_m(edge + navy_top[::-1]), fill=WHITE)
    c.polygon(poly_m(navy_top + navy_bot[::-1]), fill=NAVY)
    s.sp.polygon(poly_m(edge + navy_bot[::-1]), fill=SP_VINYL)
    for pts in (white_top, navy_top, navy_bot):         # masked paint edge ridge
        s.h.line(poly_m(pts), fill=137, width=3)
    obox = [0, zy(ORANGE_Z[1]), w, zy(ORANGE_Z[0])]
    c.rectangle(obox, fill=ORANGE)
    s.sp.rectangle(obox, fill=SP_VINYL)
    s.h.rectangle(obox, outline=137, width=2)
    # rubber skirt
    c.rectangle([0, zy(0.47), w, s.H], fill=RUBBER)
    s.sp.rectangle([0, zy(0.47), w, s.H], fill=SP_RUBBER)

    # each body panel has a slightly different tone (panels replaced/resprayed at depot)
    xb = [0.0] + [(a_ + b_) / 2 for a_, b_ in window_gaps(door_side)[1:-1]] + [BODY_LEN]
    for z0, z1 in ((0.48, 0.95), (0.95, SILL), (WIN_Z1, 3.24)):
        for a, b in zip(xb[:-1], xb[1:]):
            s.t.rectangle([yx(a), zy(z1), yx(b), zy(z0)], fill=int(128 + rng.integers(-5, 6)))

    # body panel seams & rivet rows (above the orange line; lockers below have their own outlines)
    s.seam_h(SILL)
    s.seam_h(0.48)
    s.seam_h(3.18, rivets=False)
    for a_, b_ in window_gaps(door_side)[1:-1]:
        m = (a_ + b_) / 2
        if door_side and DOOR[0] - 0.2 < m < DOOR[1] + 0.2:
            continue
        s.seam_v(m, ORANGE_Z[1] + 0.03, SILL)
        s.seam_v(m, WIN_Z1, 3.18, rivets=False)
    # luggage lockers under the orange line: panel gap, recessed handle, lock
    for a_, b_ in HATCHES:
        box = [yx(a_), zy(1.17), yx(b_), zy(0.52)]
        s.sm.rectangle(box, outline=255, width=3)
        s.h.rectangle(box, outline=70, width=7)
        hx = (box[0] + box[2]) // 2
        hb = [hx - 60, zy(0.70), hx + 60, zy(0.65)]
        c.rounded_rectangle(hb, radius=8, fill=(150, 154, 160))
        s.h.rounded_rectangle(hb, radius=8, fill=92)
        s.h.ellipse([hx + 90, zy(0.68) - 9, hx + 108, zy(0.68) + 9], fill=175)
        c.ellipse([hx + 90, zy(0.68) - 9, hx + 108, zy(0.68) + 9], fill=(160, 164, 170))

    # side reflectors (amber) along the skirt
    for m in SIDE_MARKERS:                              # same positions as the 3D marker lamps
        box = [yx(m) - 40, zy(0.62), yx(m) + 40, zy(0.56)]
        c.rounded_rectangle(box, radius=6, fill=(255, 150, 20))
        s.h.rounded_rectangle(box, radius=6, fill=190)
        s.sp.rounded_rectangle(box, radius=6, fill=SP_REFL)

    if door_side:
        # passenger door panel (geometry adds the glass and steps)
        x0, x1 = yx(DOOR[0]), yx(DOOR[1])
        c.rectangle([x0, zy(WIN_Z1 - 0.02), x1, zy(0.42)], outline=RUBBER, width=10)
        s.h.rectangle([x0, zy(WIN_Z1 - 0.02), x1, zy(0.42)], outline=40, width=14)
        s.sp.rectangle([x0, zy(WIN_Z1 - 0.02), x1, zy(0.42)], outline=SP_RUBBER, width=10)
        s.t.rectangle([x0, zy(WIN_Z1 - 0.02), x1, zy(0.42)], fill=int(128 + rng.integers(-6, 7)))
    else:
        # fuel filler flap behind the front axle (inside one panel), with hinge and press-latch
        fx = yx(FUEL_M)
        flap = [fx, zy(0.92), fx + 120, zy(0.70)]
        s.sm.rounded_rectangle(flap, radius=10, outline=255, width=4)
        s.h.rounded_rectangle(flap, radius=10, outline=60, width=6)
        s.t.rounded_rectangle(flap, radius=10, fill=134)
        s.h.rectangle([fx + 8, zy(0.90), fx + 14, zy(0.72)], fill=165)              # hinge
        s.h.ellipse([fx + 98, zy(0.82) - 7, fx + 112, zy(0.82) + 7], fill=95)       # latch
    return s


def apply_seams(col: Image.Image, mask: Image.Image, k=0.45) -> Image.Image:
    m = np.asarray(mask.filter(ImageFilter.GaussianBlur(0.8)), np.float32)[..., None] / 255.0
    a = np.asarray(col, np.float32) * (1 - k * m)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def side_text(im, hg, sp, front_at_left: bool, door_side: bool):
    """Lettering and decals, drawn after mirroring so text always reads correctly."""
    d, dh, ds = ImageDraw.Draw(im), ImageDraw.Draw(hg), ImageDraw.Draw(sp)
    w, h = im.size
    zy = lambda z: int(h - (z - Z0) / (Z1 - Z0) * h)
    X = lambda m: int(m / BODY_LEN * w) if front_at_left else int(w - m / BODY_LEN * w)
    near, far = ("ls", "la") if front_at_left else ("rs", "ra")

    def txt(xy, text, font, fill, anchor, guj=False):
        kw = dict(font=font, anchor=anchor)
        if guj:
            kw["language"] = "gu"
        d.text(xy, text, fill=fill, **kw)
        dh.text(xy, text, fill=134, **kw)          # painted letters stand a hair proud

    # "GSRTC" under the first window, just above the orange line (as on the real bus)
    txt((X(0.85), zy(1.45)), "GSRTC", F("DejaVuSans-Bold.ttf", 150), WHITE, near)

    if door_side:
        pass
    else:
        # fuel label above the flap
        mc = FUEL_M + 60 / (w / BODY_LEN)
        txt((X(mc), zy(1.035)), "ડીઝલ", GUJ(30), NAVY, "ms", guj=True)
        txt((X(mc), zy(0.94)), "DIESEL", F("DejaVuSansCondensed-Bold.ttf", 26), NAVY, "ms")
        # emergency-exit window plate under pane 5
        a_, b_ = window_spans(False)[5]
        cx = X((a_ + b_) / 2)
        box = [cx - 170, zy(1.88), cx + 170, zy(1.66)]
        d.rounded_rectangle(box, radius=10, fill=RED)
        dh.rounded_rectangle(box, radius=10, fill=134)
        ds.rounded_rectangle(box, radius=10, fill=SP_VINYL)
        txt((cx, zy(1.83)), "આપાતકાલીન બારી", GUJ(30), WHITE, "mm", guj=True)
        txt((cx, zy(1.715)), "EMERGENCY EXIT", F("DejaVuSansCondensed-Bold.ttf", 28), WHITE, "mm")


# ------------------------------------------------------------ front / rear / roof / route
def mesh_fill(col, hgt, box, radius, wire=(46, 48, 54), step=22, inset=10):
    """Diamond wire mesh behind the grille slats."""
    x0, y0, x1, y1 = box
    gw, gh = x1 - x0, y1 - y0
    m = Image.new("L", (gw, gh), 0)
    d = ImageDraw.Draw(m)
    for k in range(-gh, gw, step):
        d.line([(k, 0), (k + gh, gh)], fill=255, width=3)
        d.line([(k + gh, 0), (k, gh)], fill=255, width=3)
    clip = Image.new("L", (gw, gh), 0)
    ImageDraw.Draw(clip).rounded_rectangle([inset, inset, gw - inset, gh - inset], radius=radius, fill=255)
    m = Image.fromarray(np.minimum(np.asarray(m), np.asarray(clip)))
    ImageDraw.Draw(hgt).rounded_rectangle([x0 + inset, y0 + inset, x1 - inset, y1 - inset], radius=radius, fill=72)
    col.paste(wire, (x0, y0, x1, y1), m)
    hgt.paste(100, (x0, y0, x1, y1), m)


def lamp_bezel(c, hd, sp, box, radius):
    """Moulded plastic surround around a lamp recess."""
    x0, y0, x1, y1 = box
    b = [x0 - 14, y0 - 14, x1 + 14, y1 + 14]
    c.rounded_rectangle(b, radius=radius + 12, outline=(56, 58, 62), width=14)
    sp.rounded_rectangle(b, radius=radius + 12, outline=95, width=14)
    hd.rounded_rectangle(b, radius=radius + 12, outline=150, width=14)


def wrap_shade(img, k=0.10):
    """Front and rear mouldings curve away at the corners: darken towards both edges."""
    a = np.asarray(img, np.float32).copy()
    w = a.shape[1]
    prof = 1 - k * (np.abs(np.arange(w) - w / 2) / (w / 2)) ** 4
    return Image.fromarray(np.clip(a * prof[None, :, None], 0, 255).astype(np.uint8))


def front_panel():
    w, h = 1365, FRONT_H
    col = Image.new("RGB", (w, h), BLUE)
    hgt = Image.new("L", (w, h), 128)
    spc = Image.new("L", (w, h), SP_PAINT)
    c, hd, sp = ImageDraw.Draw(col), ImageDraw.Draw(hgt), ImageDraw.Draw(spc)
    zy = lambda z: int(h - (z - Z0) / (Z1 - Z0) * h)

    def area(box, colour, spec, radius=0, height=None):
        if radius:
            c.rounded_rectangle(box, radius=radius, fill=colour)
            sp.rounded_rectangle(box, radius=radius, fill=spec)
        else:
            c.rectangle(box, fill=colour)
            sp.rectangle(box, fill=spec)
        if height is not None:
            hd.rounded_rectangle(box, radius=radius, outline=height, width=8)

    X = lambda x: int((x + HW) / (2 * HW) * w)          # metres (bus +X at image right) -> px
    # one black frame around destination board + windscreen
    area([18, zy(3.24), w - 18, zy(SCREEN_Z[0] - 0.04)], RUBBER, SP_RUBBER, radius=46, height=85)
    # destination board: white, Gujarati text as on the real bus
    area([64, zy(3.20), w - 64, zy(2.955)], (250, 250, 246), SP_BOARD)
    yb = (zy(3.20) + zy(2.955)) // 2
    gtext(c, (175, yb - 26), "એસ.ટી.", 40, RED, "mm")
    gtext(c, (175, yb + 24), "ગુજરાત", 46, RED, "mm")
    gtext(c, (w // 2, yb + 4), "વિશ્વામિત્રી", 112, (40, 36, 150), "mm")
    gtext(c, (w - 185, yb - 24), "ડીલક્સ", 44, RED, "mm")
    gtext(c, (w - 185, yb + 26), "એક્સપ્રેસ", 42, RED, "mm")
    # windscreen recess
    area([40, zy(SCREEN_Z[1]), w - 40, zy(SCREEN_Z[0])], GLASS, SP_GLASS)
    # FRP front mask meets the side panels at both corners
    for x in (24, w - 24):
        hd.line([(x, zy(3.32)), (x, zy(0.77))], fill=80, width=6)
    # maker lettering (silver on blue) and the air slot under it
    yl = zy(1.45)
    f = F("DejaVuSans-Bold.ttf", 44)
    c.text((w // 2 + 2, yl + 2), "ASHOK LEYLAND", font=f, fill=(10, 30, 80), anchor="mm")
    c.text((w // 2, yl), "ASHOK LEYLAND", font=f, fill=(222, 226, 232), anchor="mm")
    hd.text((w // 2, yl), "ASHOK LEYLAND", font=f, fill=175, anchor="mm")
    sp.text((w // 2, yl), "ASHOK LEYLAND", font=f, fill=SP_METAL, anchor="mm")
    area([X(-0.55), zy(1.335), X(0.55), zy(1.285)], (14, 15, 18), SP_RECESS, radius=14, height=60)
    # teardrop headlamp pods (black gloss); the 3D pods + lamps sit on top of these
    for sign in (-1, 1):
        pts = [(X(sign * x), zy(z)) for x, z in POD]
        c.polygon(pts, fill=(12, 12, 14))
        sp.polygon(pts, fill=SP_METAL)
        hd.polygon(pts, fill=150)
    # round centre badge recess
    cx, cz, r = w // 2, zy(0.99), int(0.085 * w / (2 * HW))
    c.ellipse([cx - r, cz - r, cx + r, cz + r], fill=(30, 32, 36))
    # lower black grille band
    area([X(-0.78), zy(0.80), X(0.78), zy(0.71)], (16, 17, 20), SP_RECESS, radius=18, height=55)
    mesh_fill(col, hgt, [X(-0.78), zy(0.80), X(0.78), zy(0.71)], 14, step=18)
    # bumper face (the 3D bumper samples this area): fog-lamp recesses, plate, white lip
    for sign in (-1, 1):
        xa, xb = sorted((X(sign * 0.73), X(sign * 0.99)))
        area([xa, zy(0.585), xb, zy(0.485)], (16, 17, 20), SP_RECESS, radius=24, height=60)
    pl = [X(-0.26), zy(0.575), X(0.26), zy(0.465)]
    c.rectangle(pl, fill=PLATE_YELLOW, outline=(20, 20, 20), width=3)
    sp.rectangle(pl, fill=SP_VINYL)
    c.text(((pl[0] + pl[2]) // 2, (pl[1] + pl[3]) // 2), REG,
           font=F("DejaVuSansCondensed-Bold.ttf", 40), fill=(15, 15, 15), anchor="mm")
    area([0, zy(0.41), w, zy(0.36)], (226, 232, 240), SP_VINYL)   # light lip along the bottom

    a = np.asarray(wrap_shade(vgrad(col, 1.05, 0.92)), np.float32).copy()
    # soft reflection band across the destination-board glass
    y0, y1 = zy(3.30) + 6, zy(3.08) - 6
    yy, xx = np.mgrid[y0:y1, 56:w - 56]
    glare = np.exp(-((xx - 0.28 * w - (yy - y0) * 2.2) / 70.0) ** 2) * 0.16
    a[y0:y1, 56:w - 56] = a[y0:y1, 56:w - 56] * (1 - glare[..., None]) + 255 * glare[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), hgt, spc


def rear_panel():
    w, h = 1365, REAR_H
    col = Image.new("RGB", (w, h), BLUE)
    hgt = Image.new("L", (w, h), 128)
    spc = Image.new("L", (w, h), SP_PAINT)
    c, hd, sp = ImageDraw.Draw(col), ImageDraw.Draw(hgt), ImageDraw.Draw(spc)
    zy = lambda z: int(h - (z - Z0) / (Z1 - Z0) * h)
    # rear window with gasket
    c.rectangle([100, zy(3.04), w - 100, zy(2.16)], fill=RUBBER)
    c.rectangle([118, zy(3.02), w - 118, zy(2.18)], fill=GLASS)
    sp.rectangle([100, zy(3.04), w - 100, zy(2.16)], fill=SP_RUBBER)
    sp.rectangle([118, zy(3.02), w - 118, zy(2.18)], fill=SP_GLASS)
    hd.rectangle([100, zy(3.04), w - 100, zy(2.16)], outline=85, width=8)
    # stripes
    c.rectangle([0, zy(1.62), w, zy(1.52)], fill=WHITE)
    c.rectangle([0, zy(1.52), w, zy(1.46)], fill=ORANGE)
    sp.rectangle([0, zy(1.62), w, zy(1.46)], fill=SP_VINYL)
    for z in (1.62, 1.46):
        hd.line([(0, zy(z)), (w, zy(z))], fill=137, width=3)
    c.text((w // 2, zy(1.98)), "GSRTC", font=F("DejaVuSans-Bold.ttf", 120), fill=WHITE, anchor="mm")
    gtext(c, (w // 2, zy(1.78)), "ગુજરાત એસ.ટી.", 70, WHITE, "mm")
    # emergency exit door: outline, label band, hinges, handle
    ex0, ex1 = int(w * 0.33), int(w * 0.67)
    c.rectangle([ex0, zy(1.42), ex1, zy(0.80)], outline=(14, 56, 130), width=4)
    hd.rectangle([ex0, zy(1.42), ex1, zy(0.80)], outline=60, width=8)
    band = [ex0 + 8, zy(1.41), ex1 - 8, zy(1.33)]
    c.rectangle(band, fill=RED)
    sp.rectangle(band, fill=SP_VINYL)
    gtext(c, ((ex0 + ex1) // 2, (band[1] + band[3]) // 2), "આપાતકાલીન દ્વાર", 30, WHITE, "mm")
    for z in (1.30, 1.08, 0.88):
        hd.rectangle([ex0 - 10, zy(z), ex0 + 6, zy(z - 0.07)], fill=175)
        c.rectangle([ex0 - 10, zy(z), ex0 + 6, zy(z - 0.07)], fill=ALU)
    hx = ex1 - 60
    c.rounded_rectangle([hx, zy(1.14), hx + 34, zy(1.04)], radius=6, fill=RUBBER)
    c.rounded_rectangle([hx + 8, zy(1.12), hx + 26, zy(1.06)], radius=4, fill=ALU)
    hd.rounded_rectangle([hx, zy(1.14), hx + 34, zy(1.04)], radius=6, fill=80)
    hd.rounded_rectangle([hx + 8, zy(1.12), hx + 26, zy(1.06)], radius=4, fill=185)
    # painted rear registration plate (commercial vehicle: black on yellow)
    pl = [int(w * 0.38), zy(0.99), int(w * 0.62), zy(0.865)]
    c.rectangle(pl, fill=PLATE_YELLOW, outline=(20, 20, 20), width=3)
    sp.rectangle(pl, fill=SP_VINYL)
    c.text(((pl[0] + pl[2]) // 2, (pl[1] + pl[3]) // 2), REG,
           font=F("DejaVuSansCondensed-Bold.ttf", 42), fill=(15, 15, 15), anchor="mm")
    # tail-lamp recesses in moulded surrounds
    for x0 in (36, w - 206):
        c.rounded_rectangle([x0, zy(1.40), x0 + 170, zy(0.82)], radius=18, fill=(28, 30, 34))
        sp.rounded_rectangle([x0, zy(1.40), x0 + 170, zy(0.82)], radius=18, fill=SP_RECESS)
        hd.rounded_rectangle([x0, zy(1.40), x0 + 170, zy(0.82)], radius=18, outline=60, width=8)
        lamp_bezel(c, hd, sp, [x0, zy(1.40), x0 + 170, zy(0.82)], 18)
    for z in (3.15, 2.10, 1.40):                     # roof-cap moulding, waist and lamp-line joints
        hd.line([(0, zy(z)), (w, zy(z))], fill=70, width=7)
    for x in (24, w - 24):                           # rear mouldings meet the side panels
        hd.line([(x, zy(3.32)), (x, zy(0.73))], fill=80, width=6)
    # red conspicuity tape above the bumper
    for x in range(30, w - 100, 140):
        box = [x, zy(0.77), x + 100, zy(0.738)]
        c.rectangle(box, fill=TAPE_RED)
        sp.rectangle(box, fill=SP_TAPE)
        hd.rectangle(box, fill=135)
        prism(c, box, (176, 16, 24))
    c.rectangle([0, zy(0.72), w, h], fill=RUBBER)
    sp.rectangle([0, zy(0.72), w, h], fill=SP_RUBBER)
    return wrap_shade(vgrad(col, 1.04, 0.92)), hgt, spc


def roof_panel():
    w, h = 1366, 2048
    col = Image.new("RGB", (w, h), (36, 98, 196))
    hgt = Image.new("L", (w, h), 128)
    spc = Image.new("L", (w, h), SP_ROOF)
    hd, c, sp = ImageDraw.Draw(hgt), ImageDraw.Draw(col), ImageDraw.Draw(spc)
    for i in range(1, 10):                      # roof sheet joints: sealant bead + rivet rows
        y = int(i * h / 10)
        for off in (-18, 18):
            for x in range(10, w, 34):
                hd.ellipse([x - 4, y + off - 4, x + 4, y + off + 4], fill=200)
        c.line([(0, y), (w, y)], fill=(44, 106, 202), width=10)
        hd.line([(0, y), (w, y)], fill=150, width=10)
        sp.line([(0, y), (w, y)], fill=80, width=10)
    for x in (int(w * 0.06), int(w * 0.94)):    # rain gutters
        hd.line([(x, 0), (x, h)], fill=60, width=14)
    return col, hgt, spc


def route_board():
    w, h = 1024, 256
    im = Image.new("RGB", (w, h), (248, 246, 236))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(60, 60, 60), width=8)
    gtext(d, (w // 2, h // 2 + 6), ROUTE, 110, RED, "mm")
    a = np.asarray(im, np.float32)
    n = fbm(w, h, 3, 21, 2) - 0.5                 # card/paper grain
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.clip(1 - np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / 60.0, 0, 1)
    a = a * (1 + 0.05 * n[..., None])
    a = mix(a, (226, 214, 176), edge * 0.35)      # edges yellowed by sun
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def underside():
    w, h = 1706, 512
    n = fbm(w, h, 20, 31, 4)
    a = np.array([24, 25, 28], np.float32) * (0.75 + 0.5 * n)[..., None]
    a = mix(a, MUD * 0.8, np.clip(fbm(w, h, 60, 32, 3) - 0.4, 0, 1) * 0.8)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def rubber_strip():
    w, h = 1024, 256
    n = fbm(w, h, 4, 41, 3)
    a = np.array(RUBBER, np.float32) * (0.85 + 0.3 * n)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ------------------------------------------------------------ clean finishing pass
def finish(atlas, height, spec, tint, seed=7):
    a = np.asarray(atlas, np.float32).copy()
    h = np.asarray(height, np.float32).copy()
    sp = np.asarray(spec, np.float32).copy()
    t = (np.asarray(tint, np.float32) - 128) / 128.0
    H, W = h.shape
    paint = ((sp >= SP_ROOF - 10) & (sp <= SP_PAINT + 5)).astype(np.float32)
    # 1 panel-to-panel tone difference (resprays never match exactly)
    a *= 1 + (t * 0.55 * paint)[..., None] * np.array([0.9, 1.0, 1.1], np.float32)
    # 2 large-scale paint mottling
    a *= 1 + (0.035 * (fbm(W, H, 320, seed, 4) - 0.5) * paint)[..., None]
    # 3 ambient occlusion in gaps, recesses and along openings
    dep = np.clip((128 - h) / 58.0, 0, 1)
    ao = 0.20 * blurm(dep, 3) + 0.10 * blurm(dep, 14)
    a *= (1 - ao)[..., None]
    # 4 rivet heads / raised trim: lit cap with a thin dark ring
    conv = np.clip((h - 128) / 72.0, 0, 1)
    ring = np.clip(blurm(conv, 2.5) - conv, 0, 1)
    a *= (1 + 0.03 * conv - 0.12 * ring)[..., None]
    # 5 orange-peel paint texture (height) and gloss variation (spec)
    h += (fbm(W, H, 3, seed + 1, 2) - 0.5) * 3.0 * paint
    sp += (fbm(W, H, 64, seed + 2, 3) - 0.5) * 18 * paint
    return np.clip(a, 0, 255), h, np.clip(sp, 0, 255)


# ------------------------------------------------------------ weathering
def weather(a_in, h_in, sp_in, seed=3):
    rng = np.random.default_rng(seed)
    a = a_in.copy()
    hw = h_in.copy()
    spw = sp_in.copy()
    H, W = hw.shape
    paint = ((sp_in >= SP_ROOF - 10) & (sp_in <= SP_PAINT + 12)).astype(np.float32)
    zrow = Z1 - (np.arange(1024) + 0.5) / 1024 * (Z1 - Z0)          # metres per side-strip row
    xsL = (np.arange(W) + 0.5) / W * BODY_LEN                       # metres from front (left strip)
    xs_of = lambda top: xsL if top == 0 else BODY_LEN - xsL
    X = lambda top, m: int(m / BODY_LEN * W) if top == 0 else int(W - m / BODY_LEN * W)
    Y = lambda top, z: top + int((Z1 - z) / (Z1 - Z0) * 1024)
    YF = lambda z: 2048 + int((Z1 - z) / (Z1 - Z0) * FRONT_H)

    # 1 sun fade: roof most, upper body a little; chalky and less glossy
    f = np.zeros((H, W), np.float32)
    f[2048:4096, 2730:4096] = 0.30
    for top in (0, 1024):
        f[top:top + 1024] = (np.clip((zrow - 2.9) / 0.45, 0, 1) * 0.16)[:, None]
    f += 0.04
    f *= (0.6 + 0.8 * fbm(W, H, 160, seed, 3)) * paint
    a = mix(a, FADE, f)
    spw *= 1 - 0.5 * f

    # 2 paint chips at edges, seams, door and lower panels (primer / bare metal / rust)
    dep = np.clip((128 - h_in) / 58.0, 0, 1)
    edge = blurm(dep, 5)
    edge /= max(float(edge.max()), 1e-6)
    low = np.zeros((H, W), np.float32)
    for top in (0, 1024):
        low[top:top + 1024] = np.clip((1.05 - zrow) / 0.5, 0, 1)[:, None]
    low[YF(1.0):3584, 0:2730] = 1.0
    score = fbm(W, H, 5, seed + 1, 3) * (0.25 + edge + 0.6 * low)
    pm = paint > 0
    thr = float(np.quantile(score[pm], 0.995))
    chips = (score > thr) & pm
    ch = chips.astype(np.float32)
    rim = np.asarray(Image.fromarray(chips.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5)),
                     np.float32) / 255.0 - ch
    a *= (1 - 0.35 * rim)[..., None]
    metal = ch * (fbm(W, H, 30, seed + 7, 2) > 0.55)
    a = mix(a, PRIMER, ch)
    a = mix(a, np.array(ALU, np.float32), metal * 0.8)
    rustchip = ch * (fbm(W, H, 40, seed + 2, 2) > 0.5) * (low > 0.2)
    a = mix(a, RUST_DARK, rustchip)
    hw -= ch * 6
    spw = spw * (1 - ch) + 70 * ch

    # 3 scratches: scrape clusters where things brush the sides, a few branch marks along the top
    sm = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sm)
    for top in (0, 1024):
        for _ in range(14):                               # scrape clusters
            cm, cz = rng.uniform(0.3, BODY_LEN - 0.3), rng.choice([rng.uniform(0.6, 1.1), rng.uniform(1.5, 1.9)])
            ang0 = rng.normal(0, 0.05)
            for _ in range(int(rng.integers(8, 22))):
                x0 = X(top, cm) + rng.normal(0, 40)
                y0 = Y(top, cz) + rng.normal(0, 10)
                ln = rng.uniform(20, 170)
                ang = ang0 + rng.normal(0, 0.02)
                d.line([(x0, y0), (x0 + ln * np.cos(ang), y0 + ln * np.sin(ang))],
                       fill=int(rng.uniform(60, 180)), width=1)
        for _ in range(40):                               # loose single scratches
            z, x0 = rng.uniform(0.55, 1.95), rng.uniform(0, W)
            ln, ang = rng.uniform(15, 140), rng.normal(0, 0.15)
            y0 = Y(top, z)
            d.line([(x0, y0), (x0 + ln * np.cos(ang), y0 + ln * np.sin(ang))],
                   fill=int(rng.uniform(50, 140)), width=1)
        for _ in range(50):                               # branches along the roof line
            z, x0 = rng.uniform(3.08, 3.32), rng.uniform(0, W)
            ln, ang = rng.uniform(40, 300), rng.normal(0, 0.10)
            y0 = Y(top, z)
            d.line([(x0, y0), (x0 + ln * np.cos(ang), y0 + ln * np.sin(ang))],
                   fill=int(rng.uniform(60, 160)), width=1)
    scr = np.asarray(sm.filter(ImageFilter.GaussianBlur(0.5)), np.float32) / 255.0 * paint
    a = mix(a, (204, 209, 216), 0.5 * scr)
    hw -= 3 * scr
    spw *= 1 - 0.3 * scr

    # 4 rust bleeding from rivets and the lower seam
    rv = np.zeros((H, W), np.float32)
    for top in (0, 1024):
        sl = slice(top, top + 1024)
        riv = (h_in[sl] > 175) & (sp_in[sl] < SP_METAL) & (zrow < SILL + 0.03)[:, None]
        sel = fbm(W, 1024, 60, seed + 3 + top, 3) > 0.56
        src = (riv & sel).astype(np.float32) * 0.9
        ys = Y(top, 0.48) - top
        seam = np.zeros_like(src)
        seam[ys - 3:ys + 3] = 1.0
        seam *= (fbm(W, 1024, 30, seed + 5 + top, 2) > 0.6) * 0.7
        src = np.maximum(src, seam)
        st = drip(src, 70, 0.962)
        st *= 0.55 + 0.45 * fbm(W, 1024, 4, seed + 6 + top, 2)
        rv[sl] = st
    a = mix(a, RUST, 0.40 * rv)
    spw *= 1 - 0.6 * rv

    # 5 road dust and grime, rain-washed into vertical streaks on the sides
    mask = np.zeros((H, W), np.float32)
    for top in (0, 1024):
        sl = slice(top, top + 1024)
        ramp = np.clip((1.45 - zrow) / 1.1, 0, 1) ** 1.6
        mask[sl] = np.maximum(mask[sl], ramp[:, None] * 0.55)
        xs = xs_of(top)
        for ax in AXLES_FROM_FRONT:                       # spray behind / around wheels
            dd = np.sqrt(((xs[None, :] - ax - 0.25) / 1.3) ** 2 + ((zrow[:, None] - 0.5) / 0.9) ** 2)
            mask[sl] = np.maximum(mask[sl], np.clip(1 - dd, 0, 1) * 0.6)
        for m in [(a_ + b_) / 2 for a_, b_ in window_gaps(top == 0)[1:-1]]:   # runoff under window corners
            x = int((m if top == 0 else BODY_LEN - m) / BODY_LEN * W)
            zz = np.clip((SILL - zrow) / 0.7, 0, 1)
            band = np.exp(-((np.arange(W) - x) / 18.0) ** 2)
            mask[sl] = np.maximum(mask[sl], (zz * (1 - zz) * 4)[:, None] * band[None, :] * 0.25)
        wash = np.clip((streaks_v(W, 1024, seed + 9 + top, width=14, length=300) - 0.5) * 2.0, 0, 1)
        mask[sl] *= 1 - 0.28 * wash
    mask[YF(1.30):3584, 0:1365] = np.maximum(mask[YF(1.30):3584, 0:1365], 0.25)   # front lower
    rr = np.clip((np.arange(REAR_H) - 500) / 1036.0, 0, 1)[:, None] * 0.55          # rear: dirtiest
    mask[2048:3584, 1365:2730] = np.maximum(mask[2048:3584, 1365:2730], rr)
    mask[2048:4096, 2730:4096] = np.maximum(mask[2048:4096, 2730:4096], 0.18)       # roof dust
    mask[3584:4096, 1024:2730] = np.maximum(mask[3584:4096, 1024:2730], 0.5)        # underside
    n1, n2 = fbm(W, H, 64, seed + 11, 3), fbm(W, H, 8, seed + 12, 2)
    mask = np.clip(mask * 1.45, 0, 0.85) * (0.55 + 0.45 * n1 * (0.7 + 0.3 * n2))
    gcol = mix(np.broadcast_to(np.array([92, 78, 58], np.float32), (H, W, 3)).copy(),
               (128, 112, 88), fbm(W, H, 90, seed + 13, 3))
    a = a * (1 - mask[..., None]) + gcol * mask[..., None]
    spw *= 1 - 0.85 * mask
    # dirt packed into seams, rivet rows, lamp surrounds and recess edges
    crev = np.clip(blurm(dep, 2.0) * 1.6, 0, 1) * (0.6 + 0.4 * n1)
    a = mix(a, (58, 50, 40), crev * 0.35)
    spw *= 1 - 0.4 * crev

    # 6 mud splatter thrown up by the tyres
    mm = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mm)
    for top in (0, 1024):
        for ax in AXLES_FROM_FRONT:
            for _ in range(1200):
                if rng.random() < 0.85:
                    m, z = ax + 0.35 + rng.exponential(0.45), 0.42 + abs(rng.normal(0.2, 0.25))
                else:
                    m, z = ax + rng.normal(0, 0.5), 1.0 + rng.exponential(0.08)
                if not (0 < m < BODY_LEN and 0.36 < z < 1.5):
                    continue
                x, y, r = X(top, m), Y(top, z), rng.uniform(0.6, 2.8)
                d.ellipse([x - r, y - r * rng.uniform(0.7, 1.3), x + r, y + r], fill=int(rng.uniform(110, 255)))
    mud = np.asarray(mm.filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255.0
    a = mix(a, MUD, mud * 0.85)
    spw *= 1 - mud
    hw += mud * 3

    # 7 poster residue on the door side (very common on intercity buses)
    x0, x1, y0, y1 = X(0, 4.75), X(0, 5.33), Y(0, 1.10), Y(0, 0.70)
    pw, ph = x1 - x0, y1 - y0
    pim = Image.new("RGB", (pw, ph), (226, 218, 196))
    dp = ImageDraw.Draw(pim)
    dp.rectangle([0, 0, pw, int(ph * 0.22)], fill=(198, 96, 84))
    gtext(dp, (pw // 2, int(ph * 0.11)), "સૂચના", 34, (246, 240, 228), "mm")
    dp.rectangle([int(pw * 0.08), int(ph * 0.30), int(pw * 0.52), int(ph * 0.80)], fill=(122, 150, 172))
    for i in range(6):
        yy = int(ph * (0.33 + i * 0.08))
        dp.rectangle([int(pw * 0.58), yy, int(pw * (0.92 - 0.05 * (i % 2))), yy + 5], fill=(96, 90, 84))
    pal = Image.new("L", (pw, ph), 0)
    dpa = ImageDraw.Draw(pal)
    poly = []
    for t in np.linspace(0, 1, 40):
        poly.append((t * pw, rng.uniform(0, 10)))
    for t in np.linspace(0, 0.55, 22):
        poly.append((pw - rng.uniform(0, 10), t * ph))
    for t in np.linspace(0, 1, 30):                       # big torn-off corner
        poly.append((pw - t * pw * 0.65 + rng.uniform(-8, 8), ph * 0.55 + t * ph * 0.45 + rng.uniform(-8, 8)))
    for t in np.linspace(1, 0, 22):
        poly.append((rng.uniform(0, 10), t * ph))
    dpa.polygon(poly, fill=255)
    pa = np.asarray(pal, np.float32) / 255.0
    holes = fbm(pw, ph, 14, seed + 21, 3)
    resid = (pa > 0) & (holes > 0.62)
    pa = np.where(resid, 0.0, pa)
    pc = mix(np.asarray(pim, np.float32), (226, 220, 206), np.full((ph, pw), 0.35, np.float32))
    reg = a[y0:y1, x0:x1]
    reg = reg * (1 - pa[..., None] * 0.92) + pc * pa[..., None] * 0.92
    reg = mix(reg, (234, 228, 212), resid.astype(np.float32) * 0.55)
    a[y0:y1, x0:x1] = reg
    spw[y0:y1, x0:x1] *= 1 - 0.8 * np.maximum(pa, resid * 0.6)
    hw[y0:y1, x0:x1] += 2 * pa
    # an older poster, almost gone: paper fibres and glue stain
    x0, x1, y0, y1 = X(0, 5.88), X(0, 6.30), Y(0, 0.98), Y(0, 0.76)
    gw, gh = x1 - x0, y1 - y0
    glue = np.clip((fbm(gw, gh, 10, seed + 22, 3) - 0.35) * 2.0, 0, 1)
    fib = (fbm(gw, gh, 5, seed + 23, 2) > 0.64).astype(np.float32)
    a[y0:y1, x0:x1] = mix(mix(a[y0:y1, x0:x1], (176, 156, 108), glue * 0.22), (234, 228, 212), fib * 0.5)
    spw[y0:y1, x0:x1] *= 1 - 0.5 * glue

    # 8 hand smudges round the door edge and grab area
    x0, x1, y0, y1 = X(0, 1.02), X(0, 1.48), Y(0, 1.80), Y(0, 0.90)
    sw, sh = x1 - x0, y1 - y0
    yy, xx = np.mgrid[0:sh, 0:sw]
    g = np.exp(-(((xx - sw * 0.42) / (sw * 0.35)) ** 2 + ((yy - sh * 0.5) / (sh * 0.45)) ** 2))
    sm_ = np.clip((fbm(sw, sh, 12, seed + 24, 3) - 0.45) * 3, 0, 1) * g
    a[y0:y1, x0:x1] = mix(a[y0:y1, x0:x1], (36, 32, 30), sm_ * 0.3)

    # 9 front: insect and grit speckle below the windscreen; rust tears under lamp recesses
    fm = Image.new("L", (1365, FRONT_H), 0)
    d = ImageDraw.Draw(fm)
    for _ in range(1100):
        x, z, r = rng.uniform(0, 1365), rng.uniform(0.80, 1.55), rng.uniform(0.6, 2.2)
        y = YF(z) - 2048
        d.ellipse([x - r, y - r, x + r, y + r], fill=int(rng.uniform(80, 220)))
    fs = np.asarray(fm, np.float32) / 255.0 * paint[2048:3584, 0:1365]
    a[2048:3584, 0:1365] = mix(a[2048:3584, 0:1365], (44, 38, 30), fs * 0.7)
    # grime tears (the FRP front does not rust): under the lamp surrounds and from the
    # bottom corners of the windscreen, where rain runs off the glass
    src = np.zeros((FRONT_H, 1365), np.float32)
    for x0 in (50, 1365 - 350):
        for xc in (x0 + 40, x0 + 260):
            yb = YF(0.86) - 2048 + 14
            src[yb:yb + 4, xc - 4:xc + 4] = 0.8
    for xc in (46, 1365 - 46):
        yb = YF(1.56) - 2048
        src[yb:yb + 4, xc - 7:xc + 7] = 1.0
    tears = drip(src, 300, 0.988) * (0.6 + 0.4 * fbm(1365, FRONT_H, 4, seed + 26, 2))
    a[2048:3584, 0:1365] = mix(a[2048:3584, 0:1365], (52, 46, 38), np.clip(tears, 0, 1) * 0.45)
    # rear: run-off from the bottom corners of the rear window
    src = np.zeros((REAR_H, 1365), np.float32)
    for xc in (108, 1365 - 108):
        yb = YF(2.16) - 2048
        src[yb:yb + 4, xc - 7:xc + 7] = 1.0
    tears = drip(src, 260, 0.988) * (0.6 + 0.4 * fbm(1365, REAR_H, 4, seed + 27, 2))
    a[2048:3584, 1365:2730] = mix(a[2048:3584, 1365:2730], (52, 46, 38), np.clip(tears, 0, 1) * 0.4)

    # 10 roof: droppings and dirt along the gutters
    rm = Image.new("L", (1366, 2048), 0)
    d = ImageDraw.Draw(rm)
    for _ in range(25):
        x, y, r = rng.uniform(80, 1286), rng.uniform(20, 2028), rng.uniform(3, 9)
        d.ellipse([x - r, y - r * 0.8, x + r, y + r], fill=230)
        for _ in range(4):
            dx, dy = rng.normal(0, r), rng.normal(0, r)
            d.ellipse([x + dx - r / 3, y + dy - r / 3, x + dx + r / 3, y + dy + r / 3], fill=200)
    rd = np.asarray(rm.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    a[2048:4096, 2730:4096] = mix(a[2048:4096, 2730:4096], (226, 224, 214), rd)
    xg = np.arange(1366)
    gut = (np.exp(-((xg - 1366 * 0.06) / 30.0) ** 2) + np.exp(-((xg - 1366 * 0.94) / 30.0) ** 2))[None, :]
    gut = gut * (0.5 + 0.5 * fbm(1366, 2048, 40, seed + 25, 3))
    a[2048:4096, 2730:4096] = mix(a[2048:4096, 2730:4096], (60, 52, 40), np.clip(gut, 0, 1) * 0.6)

    # 11 dents in the lower panels and corners (normal map only)
    def dent(cx, cy, r, depth):
        y0, y1 = max(0, int(cy - 3 * r)), min(H, int(cy + 3 * r))
        x0, x1 = max(0, int(cx - 3 * r)), min(W, int(cx + 3 * r))
        yy, xx = np.mgrid[y0:y1, x0:x1]
        hw[y0:y1, x0:x1] -= depth * np.exp(-(((xx - cx) / r) ** 2 + ((yy - cy) / (r * 0.7)) ** 2))
    for top in (0, 1024):
        for _ in range(10):
            m = rng.uniform(0.5, BODY_LEN - 0.3)
            if any(abs(m - ax) < 0.8 for ax in AXLES_FROM_FRONT):
                continue
            dent(X(top, m), Y(top, rng.uniform(0.6, 1.4)), rng.uniform(25, 70), rng.uniform(5, 12))
    for x in (60, 1300, 1365 + 60, 1365 + 1300):
        dent(x, YF(rng.uniform(0.85, 1.3)), rng.uniform(30, 60), rng.uniform(6, 11))

    return np.clip(a, 0, 255), hw, np.clip(spw, 0, 255)


# ------------------------------------------------------------ normals & output
def normal_from_height(h, strength=3.0) -> Image.Image:
    h = gblur(np.asarray(h, np.float32), 1.2) / 255.0
    dx = np.zeros_like(h)
    dy = np.zeros_like(h)
    dx[:, 1:-1] = (h[:, 2:] - h[:, :-2]) * 0.5
    dy[1:-1, :] = (h[2:, :] - h[:-2, :]) * 0.5
    nx, ny, nz = -dx * strength * 10, dy * strength * 10, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / ln, ny / ln, nz / ln], -1)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8))


def u8(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def build_atlas():
    rng = np.random.default_rng(5)
    atlas = Image.new("RGB", (S, S), BLUE)
    height = Image.new("L", (S, S), 128)
    spec = Image.new("L", (S, S), SP_PAINT)
    tint = Image.new("L", (S, S), 128)

    left = draw_side(door_side=True, rng=rng)
    lc = vgrad(apply_seams(left.col, left.seams))
    side_text(lc, left.hgt, left.spc, front_at_left=True, door_side=True)
    for img, src in ((atlas, lc), (height, left.hgt), (spec, left.spc), (tint, left.tnt)):
        img.paste(src, (0, 0))

    right = draw_side(door_side=False, rng=rng)
    rc = vgrad(apply_seams(right.col, right.seams).transpose(FLIP))
    rh, rs, rt = right.hgt.transpose(FLIP), right.spc.transpose(FLIP), right.tnt.transpose(FLIP)
    side_text(rc, rh, rs, front_at_left=False, door_side=False)
    for img, src in ((atlas, rc), (height, rh), (spec, rs), (tint, rt)):
        img.paste(src, (0, 1024))

    for (cimg, himg, simg), pos in ((front_panel(), (0, 2048)), (rear_panel(), (1365, 2048)),
                                    (roof_panel(), (2730, 2048))):
        atlas.paste(cimg, pos)
        height.paste(himg, pos)
        spec.paste(simg, pos)
    atlas.paste(route_board(), (0, 3584))
    spec.paste(SP_BOARD, (0, 3584, 1024, 3840))
    atlas.paste(rubber_strip(), (0, 3840))
    spec.paste(SP_RUBBER, (0, 3840, 1024, S))
    atlas.paste(underside(), (1024, 3584))
    spec.paste(30, (1024, 3584, 2730, S))
    return atlas, height, spec, tint


def guides(atlas_img):
    g = atlas_img.copy()
    d = ImageDraw.Draw(g)
    f = F("DejaVuSans-Bold.ttf", 80)
    for box, label in [((0, 0, S, 1024), "LEFT SIDE (front at left)"),
                       ((0, 1024, S, 2048), "RIGHT SIDE (front at right)"),
                       ((0, 2048, 1365, 3584), "FRONT"), ((1365, 2048, 2730, 3584), "REAR"),
                       ((2730, 2048, S, S), "ROOF"), ((0, 3584, 1024, 3840), "ROUTE"),
                       ((1024, 3584, 2730, S), "UNDERSIDE")]:
        d.rectangle(box, outline=(255, 0, 255), width=12)
        d.text((box[0] + 40, box[1] + 30), label, font=f, fill=(255, 0, 255))
    return g.resize((2048, 2048))


def main():
    ap = argparse.ArgumentParser(description="Generate the GSRTC livery textures.")
    ap.add_argument("--tga-size", type=int, default=4096, choices=(1024, 2048, 4096),
                    help="size of the .tga copies written to mod_src (default 4096)")
    ap.add_argument("--no-tga", action="store_true", help="only write the PNG masters")
    ap.add_argument("--allow-broken-gujarati", action="store_true",
                    help="run even without libraqm (Gujarati letters will be joined wrongly)")
    a = ap.parse_args()

    from PIL import features
    if not features.check("raqm") and not a.allow_broken_gujarati:
        raise SystemExit(
            "Pillow on this PC has no libraqm text layout, so Gujarati text would render with broken\n"
            "conjuncts (e.g. the joined letters in વિશ્વામિત્રી). The textures shipped in the kit are already\n"
            "correct - you only need this script to change the text. Options:\n"
            "  * run it in WSL/Linux:  pip install pillow numpy  (Linux wheels include libraqm)\n"
            "  * on Windows: put fribidi-0.dll next to python.exe (Pillow loads it for libraqm),\n"
            "    then check with:  python -c \"from PIL import features; print(features.check('raqm'))\"\n"
            "  * or pass --allow-broken-gujarati if you only changed non-Gujarati parts.")

    OUT.mkdir(parents=True, exist_ok=True)
    atlas, height, spec, tint = build_atlas()
    col, hgt, spc = finish(atlas, height, spec, tint)
    clean = u8(col)
    clean.save(OUT / "gsrtc_livery.png")
    u8(spc).save(OUT / "gsrtc_livery_spec.png")
    u8(hgt).save(OUT / "gsrtc_livery_height.png")
    nmap = normal_from_height(hgt)
    nmap.save(OUT / "gsrtc_livery_nmap.png")

    wcol, whgt, wspc = weather(col, hgt, spc)
    dirty = u8(wcol)
    dirty.save(OUT / "gsrtc_livery_weathered.png")
    u8(wspc).save(OUT / "gsrtc_livery_weathered_spec.png")
    wnmap = normal_from_height(whgt)
    wnmap.save(OUT / "gsrtc_livery_weathered_nmap.png")
    guides(clean).save(OUT / "livery_template_guides.png")
    print("wrote clean, weathered, spec, height and normal maps ->", OUT)

    if a.no_tga:
        return
    TGA.mkdir(parents=True, exist_ok=True)
    n = a.tga_size
    for img, sp, name in ((clean, spc, "gsrtc_livery"), (dirty, wspc, "gsrtc_livery_weathered")):
        rgba = img.convert("RGBA")
        rgba.putalpha(u8(sp))
        rgba.resize((n, n), Image.LANCZOS).save(TGA / (name + ".tga"))
    for img, name in ((nmap, "gsrtc_livery_nmap"), (wnmap, "gsrtc_livery_weathered_nmap")):
        img.resize((n, n), Image.LANCZOS).save(TGA / (name + ".tga"))
    print(f"wrote {n}x{n} .tga (colour = RGBA, alpha = specular) ->", TGA)


if __name__ == "__main__":
    main()
