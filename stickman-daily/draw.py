"""Drawing helpers shared by render.py (taken from the Spotlight Effect animate.py)."""
import math, random
import cairo

W, H, FPS = 1080, 1920, 30
PAPER = (0.961, 0.945, 0.910)
INK = (0.08, 0.08, 0.10)
DARK = (0.075, 0.08, 0.115)
YEL = (1.0, 0.82, 0.25)
RED = (0.90, 0.22, 0.20)
BROWN = (0.47, 0.29, 0.12)
BLUE = (0.30, 0.55, 0.95)
CAP_Y = 1400  # caption baseline region (center third, out of top 20% / bottom 25%)


# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def out_back(t, s=1.9):
    t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1
def prog(t, a, b): return clamp((t - a) / max(1e-6, b - a))

BOIL = [0]
def jit(x, y, k, amt=1.6):
    r = random.Random(hash((round(x), round(y), k, BOIL[0])))
    return x + r.uniform(-amt, amt), y + r.uniform(-amt, amt)

def line(ctx, pts, w=14, col=INK, k=0, boil=True):
    ctx.set_source_rgb(*col); ctx.set_line_width(w)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for i, (x, y) in enumerate(pts):
        if boil: x, y = jit(x, y, k + i)
        (ctx.move_to if i == 0 else ctx.line_to)(x, y)
    ctx.stroke()

def circle(ctx, x, y, r, fill=None, stroke=INK, w=12, alpha=1.0):
    ctx.new_path(); ctx.arc(x, y, r, 0, 2 * math.pi)
    if fill is not None:
        ctx.set_source_rgba(*fill, alpha); ctx.fill_preserve() if stroke else ctx.fill()
    if stroke:
        ctx.set_source_rgba(*stroke, alpha); ctx.set_line_width(w); ctx.stroke()
    ctx.new_path()

def text(ctx, s, x, y, size, col=INK, font="Inter ExtraBold", align="c", outline=0, ocol=INK, alpha=1.0):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size); xb, yb, tw, th, xa, ya = ctx.text_extents(s)
    ox = x - (tw / 2 + xb if align == "c" else (0 if align == "l" else tw + xb))
    ctx.new_path(); ctx.move_to(ox, y); ctx.text_path(s)
    if outline:
        ctx.set_source_rgba(*ocol, alpha); ctx.set_line_width(outline)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgba(*col, alpha); ctx.fill(); ctx.new_path()
    return tw

def rrect(ctx, x, y, w, h, r):
    ctx.new_path(); ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()

def label(ctx, s, x, y, size=54, bg=YEL, fg=INK, pop=1.0, rot=0.0):
    if pop <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(pop, pop)
    ctx.select_font_face("Inter ExtraBold"); ctx.set_font_size(size)
    xb, yb, tw, th, _, _ = ctx.text_extents(s)
    pw, ph = tw + size * 0.9, size * 1.45
    rrect(ctx, -pw / 2 + 6, -ph / 2 + 8, pw, ph, 18); ctx.set_source_rgb(*INK); ctx.fill()
    rrect(ctx, -pw / 2, -ph / 2, pw, ph, 18); ctx.set_source_rgb(*bg); ctx.fill_preserve()
    ctx.set_source_rgb(*INK); ctx.set_line_width(6); ctx.stroke()
    text(ctx, s, 0, size * 0.36, size, fg); ctx.restore()

# ---------------------------------------------------------------- backgrounds
def bg_paper(ctx):
    ctx.set_source_rgb(*PAPER); ctx.paint()
    ctx.set_source_rgba(0, 0, 0, 0.045); ctx.set_line_width(2)
    for gx in range(0, W + 1, 72): ctx.move_to(gx, 0); ctx.line_to(gx, H)
    for gy in range(0, H + 1, 72): ctx.move_to(0, gy); ctx.line_to(W, gy)
    ctx.stroke()

def bg_dark(ctx):
    ctx.set_source_rgb(*DARK); ctx.paint()

def vignette(ctx, a=0.55):
    g = cairo.RadialGradient(W / 2, H * 0.42, 300, W / 2, H * 0.42, 1250)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, a)
    ctx.set_source(g); ctx.paint()

def spotlight(ctx, x, top, floor, wb, alpha=1.0, wt=40):
    if alpha <= 0: return
    g = cairo.LinearGradient(0, top, 0, floor)
    g.add_color_stop_rgba(0, *YEL, 0.55 * alpha); g.add_color_stop_rgba(1, *YEL, 0.16 * alpha)
    ctx.new_path(); ctx.move_to(x - wt, top); ctx.line_to(x + wt, top)
    ctx.line_to(x + wb, floor); ctx.line_to(x - wb, floor); ctx.close_path()
    ctx.set_source(g); ctx.fill()
    ctx.save(); ctx.translate(x, floor); ctx.scale(1, 0.22)
    ctx.arc(0, 0, wb * 1.02, 0, 2 * math.pi); ctx.restore()
    ctx.set_source_rgba(*YEL, 0.45 * alpha); ctx.fill()
    # lamp
    ctx.save(); ctx.translate(x, top - 10)
    rrect(ctx, -wt - 22, -70, 2 * wt + 44, 80, 16); ctx.set_source_rgb(0.25, 0.26, 0.3); ctx.fill_preserve()
    ctx.set_source_rgb(*INK); ctx.set_line_width(6); ctx.stroke(); ctx.restore()

# ---------------------------------------------------------------- stickman
def D(a): return math.sin(a), math.cos(a)  # angle 0 = down, + = screen right

POSES = {
    "stand": dict(la1=-0.25, la2=-0.15, ra1=0.25, ra2=0.15, ll1=-0.18, ll2=-0.1, rl1=0.18, rl2=0.1),
    "shock": dict(la1=-2.3, la2=-2.9, ra1=2.3, ra2=2.9, ll1=-0.3, ll2=-0.2, rl1=0.3, rl2=0.2),
    "clamp": dict(la1=-0.15, la2=-0.05, ra1=0.25, ra2=-1.95, ll1=-0.12, ll2=-0.08, rl1=0.12, rl2=0.08),
    "cheer": dict(la1=-2.6, la2=-2.9, ra1=2.6, ra2=2.9, ll1=-0.22, ll2=-0.12, rl1=0.22, rl2=0.12),
    "present": dict(la1=-0.25, la2=-0.15, ra1=1.2, ra2=1.9, ll1=-0.18, ll2=-0.1, rl1=0.18, rl2=0.1),
    "hold": dict(la1=-0.25, la2=-0.15, ra1=0.9, ra2=2.2, ll1=-0.18, ll2=-0.1, rl1=0.18, rl2=0.1),
    "reach": dict(la1=-0.25, la2=-0.15, ra1=2.75, ra2=3.0, ll1=-0.18, ll2=-0.1, rl1=0.18, rl2=0.1),
    "sit": dict(la1=-0.4, la2=0.6, ra1=0.4, ra2=-0.6, ll1=-1.45, ll2=-0.05, rl1=-1.35, rl2=0.05),
    "magnify": dict(la1=-0.25, la2=-0.15, ra1=0.6, ra2=2.4, ll1=-0.2, ll2=-0.1, rl1=0.2, rl2=0.1),
}

def mix(p, q, t): return {k: lerp(p[k], q[k], t) for k in p}

def walk(phase):
    s = math.sin(phase)
    return dict(la1=0.5 * s, la2=0.5 * s + 0.3, ra1=-0.5 * s, ra2=-0.5 * s + 0.3,
                ll1=-0.45 * s, ll2=-0.45 * s + max(0, -s) * 0.6, rl1=0.45 * s, rl2=0.45 * s + max(0, s) * 0.6)

def stickman(ctx, x, y, sc=1.0, pose=None, face="neutral", look=0.0, stain=0.0, sweat=0.0,
             talk=0.0, t=0.0, col=INK, tilt=0.0, shirt=None, k=0, blink=True, bob=True, headless_fill=PAPER):
    p = dict(POSES["stand"]); p.update(pose or {})
    ctx.save(); ctx.translate(x, y + (math.sin(t * 2.4 + k) * 3 if bob else 0)); ctx.scale(sc, sc); ctx.rotate(tilt)
    hip = (0, 0); neck = (0, -175); hc = (0, -238); hr = 56
    lw = 14
    # legs
    for a1, a2, kk in ((p["ll1"], p["ll2"], 1), (p["rl1"], p["rl2"], 2)):
        kx, ky = hip[0] + 112 * D(a1)[0], hip[1] + 112 * D(a1)[1]
        fx, fy = kx + 108 * D(a2)[0], ky + 108 * D(a2)[1]
        line(ctx, [hip, (kx, ky), (fx, fy)], lw, col, k * 50 + kk * 7)
    # torso / shirt
    if shirt:
        ctx.new_path(); ctx.move_to(-62, -170); ctx.line_to(62, -170); ctx.line_to(52, -10); ctx.line_to(-52, -10); ctx.close_path()
        ctx.set_source_rgb(*shirt); ctx.fill_preserve(); ctx.set_source_rgb(*col); ctx.set_line_width(8); ctx.stroke()
        # cheesy print: grinning face with sparkles
        circle(ctx, 0, -105, 30, fill=(1, 0.9, 0.75), stroke=col, w=5)
        line(ctx, [(-14, -96), (-5, -88), (5, -88), (14, -96)], 4, col, boil=False)
        circle(ctx, -10, -112, 3.5, fill=col, stroke=None); circle(ctx, 10, -112, 3.5, fill=col, stroke=None)
        ctx.new_path(); ctx.arc(0, -122, 32, math.pi * 1.05, math.pi * 1.95); ctx.set_source_rgb(0.45, 0.25, 0.1); ctx.set_line_width(12); ctx.stroke()
        for sx, sy in ((-42, -150), (40, -60), (44, -148)):
            line(ctx, [(sx - 8, sy), (sx + 8, sy)], 4, YEL, boil=False); line(ctx, [(sx, sy - 8), (sx, sy + 8)], 4, YEL, boil=False)
    else:
        line(ctx, [hip, neck], lw, col, k * 50 + 20)
    # stain (on chest)
    if stain > 0:
        r = 36 * stain
        ctx.new_path()
        for i in range(14):
            ang = i / 14 * 2 * math.pi; rr = r * (1 + 0.28 * math.sin(i * 2.7 + 1.3))
            px, py = 6 + rr * math.cos(ang), -105 + rr * math.sin(ang)
            (ctx.move_to if i == 0 else ctx.line_to)(px, py)
        ctx.close_path(); ctx.set_source_rgba(*BROWN, 0.92); ctx.fill()
        for dx, dl in ((-10, 26), (14, 38)):
            line(ctx, [(dx + 6, -105 + r * 0.6), (dx + 6, -105 + r * 0.6 + dl * stain)], 9 * stain, BROWN, boil=False)
    # arms
    for a1, a2, kk in ((p["la1"], p["la2"], 3), (p["ra1"], p["ra2"], 4)):
        ex, ey = neck[0] + 98 * D(a1)[0], neck[1] + 20 + 98 * D(a1)[1]
        hx, hy = ex + 92 * D(a2)[0], ey + 92 * D(a2)[1]
        line(ctx, [(0, neck[1] + 20), (ex, ey), (hx, hy)], lw, col, k * 50 + kk * 7)
    # head
    circle(ctx, *jit(*hc, k + 99, 1.2), hr, fill=headless_fill, stroke=col, w=lw)
    ex0 = hc[0] + look * 18
    bl = blink and (int((t + k * 0.37) * 10) % 37 == 0)
    for side in (-1, 1):
        exx, eyy = ex0 + side * 19, hc[1] - 8
        if face in ("shock",):
            circle(ctx, exx, eyy, 11, fill=(1, 1, 1), stroke=col, w=5); circle(ctx, exx + look * 3, eyy, 4.5, fill=col, stroke=None)
        elif face == "happy" or face == "grin":
            ctx.new_path(); ctx.arc(exx, eyy + 4, 9, math.pi * 1.1, math.pi * 1.9); ctx.set_source_rgb(*col); ctx.set_line_width(6); ctx.stroke()
        elif bl:
            line(ctx, [(exx - 7, eyy), (exx + 7, eyy)], 6, col, boil=False)
        else:
            circle(ctx, exx, eyy, 6.5, fill=col, stroke=None)
        if face == "worried":
            line(ctx, [(exx - 12, eyy - 22 + side * 5), (exx + 12, eyy - 22 - side * 5)], 5, col, boil=False)
    mx, my = ex0, hc[1] + 24
    if talk > 0 and face not in ("shock",):
        o = abs(math.sin(t * 17 + k)) * 12 * talk + 3
        ctx.new_path(); ctx.save(); ctx.translate(mx, my); ctx.scale(1, o / 10); ctx.arc(0, 0, 10, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(*col); ctx.fill()
    elif face == "shock":
        ctx.new_path(); ctx.save(); ctx.translate(mx, my + 4); ctx.scale(1, 1.4); ctx.arc(0, 0, 11, 0, 2 * math.pi); ctx.restore(); ctx.set_source_rgb(*col); ctx.fill()
    elif face in ("happy", "grin"):
        ctx.new_path(); ctx.arc(mx, my - 8, 20, math.pi * 0.15, math.pi * 0.85); ctx.set_source_rgb(*col); ctx.set_line_width(6); ctx.stroke()
    elif face == "worried":
        line(ctx, [(mx - 16, my + 4), (mx - 6, my - 2), (mx + 4, my + 4), (mx + 14, my - 2)], 5, col, boil=False)
    else:
        line(ctx, [(mx - 12, my), (mx + 12, my)], 6, col, boil=False)
    # sweat drops
    if sweat > 0:
        for i, (sx, sy) in enumerate(((70, -280), (-74, -265), (82, -225))):
            if sweat * 3 < i + 0.3: continue
            yy = sy + ((t * 60 + i * 23) % 40)
            ctx.new_path(); ctx.move_to(sx, yy - 22); ctx.curve_to(sx + 14, yy - 2, sx + 12, yy + 10, sx, yy + 10)
            ctx.curve_to(sx - 12, yy + 10, sx - 14, yy - 2, sx, yy - 22); ctx.close_path()
            ctx.set_source_rgb(0.55, 0.80, 1.0); ctx.fill_preserve(); ctx.set_source_rgb(*col); ctx.set_line_width(4); ctx.stroke()
    ctx.restore()
    # world-space hand positions (approx) not needed

def eye(ctx, x, y, r, open_=1.0, lx=0.0, ly=0.0, red=False):
    if open_ <= 0.02:
        line(ctx, [(x - r, y), (x + r, y)], 7, INK if not red else RED); return
    ctx.save(); ctx.translate(x, y); ctx.scale(1, open_ * 0.62)
    ctx.new_path(); ctx.arc(0, 0, r, 0, 2 * math.pi); ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
    ctx.set_source_rgb(*INK); ctx.set_line_width(7 / max(open_ * 0.62, 0.2)); ctx.stroke()
    ctx.restore()
    pr = r * 0.42
    circle(ctx, x + lx * r * 0.45, y + ly * r * 0.2, pr, fill=RED if red else INK, stroke=None)
    circle(ctx, x + lx * r * 0.45 - pr * 0.35, y + ly * r * 0.2 - pr * 0.35, pr * 0.28, fill=(1, 1, 1), stroke=None)

def bubble(ctx, x, y, r, icon, k=0, pop=1.0, tx=None, ty=None):
    if pop <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.scale(pop, pop)
    circle(ctx, 0, 0, r, fill=(1, 1, 1), stroke=INK, w=6)
    ctx.restore()
    if tx is not None:
        for i, f in enumerate((0.35, 0.62)):
            circle(ctx, lerp(tx, x, f), lerp(ty, y + r * 0.8, f), (8 + 6 * i) * pop, fill=(1, 1, 1), stroke=INK, w=4)
    ctx.save(); ctx.translate(x, y); ctx.scale(pop * r / 60, pop * r / 60)
    if icon == "phone":
        rrect(ctx, -22, -38, 44, 76, 10); ctx.set_source_rgb(*INK); ctx.fill()
        rrect(ctx, -16, -30, 32, 54, 4); ctx.set_source_rgb(*BLUE); ctx.fill()
    elif icon == "hair":
        circle(ctx, 0, 8, 26, fill=PAPER, stroke=INK, w=6)
        for dx in (-14, -4, 6, 16): line(ctx, [(dx, -16), (dx + 6 * (1 if dx % 2 else -1), -40)], 5, INK, boil=False)
    elif icon == "lock":
        ctx.new_path(); ctx.arc(0, -10, 16, math.pi, 0); ctx.set_source_rgb(*INK); ctx.set_line_width(8); ctx.stroke()
        rrect(ctx, -24, -10, 48, 40, 8); ctx.set_source_rgb(*YEL); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
        text(ctx, "?", 0, 24, 34, INK, "Inter Black")
    elif icon == "stain":
        circle(ctx, 0, 0, 26, fill=BROWN, stroke=None)
    elif icon == "clock":
        circle(ctx, 0, 0, 28, fill=PAPER, stroke=INK, w=6)
        line(ctx, [(0, 0), (0, -18)], 5, INK, boil=False); line(ctx, [(0, 0), (12, 6)], 5, INK, boil=False)
    elif icon == "speech":
        rrect(ctx, -32, -24, 64, 42, 10); ctx.set_source_rgb(*YEL); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
        for dx in (-14, 0, 14): circle(ctx, dx, -3, 4, fill=INK, stroke=None)
    ctx.restore()

def cup(ctx, x, y, rot=0.0, sc=1.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(sc, sc)
    ctx.new_path(); ctx.move_to(-24, -34); ctx.line_to(24, -34); ctx.line_to(18, 30); ctx.line_to(-18, 30); ctx.close_path()
    ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(6); ctx.stroke()
    ctx.new_path(); ctx.rectangle(-22, -8, 44, 16); ctx.set_source_rgb(*BROWN); ctx.fill()
    rrect(ctx, -28, -44, 56, 12, 5); ctx.set_source_rgb(*INK); ctx.fill()
    ctx.restore()

def podium(ctx, x, y):
    ctx.new_path(); ctx.move_to(x - 95, y); ctx.line_to(x + 95, y); ctx.line_to(x + 75, y + 190); ctx.line_to(x - 75, y + 190); ctx.close_path()
    ctx.set_source_rgb(0.62, 0.42, 0.25); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(8); ctx.stroke()
    rrect(ctx, x - 110, y - 18, 220, 24, 8); ctx.set_source_rgb(0.5, 0.33, 0.2); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(6); ctx.stroke()

def audience_head(ctx, x, y, r=62, look=(0, -1), face_up=True, k=0):
    # shoulders
    ctx.new_path(); ctx.arc(x, y + r * 2.1, r * 1.35, math.pi, 2 * math.pi); ctx.set_source_rgb(*INK); ctx.set_line_width(12); ctx.stroke()
    circle(ctx, *jit(x, y, k), r, fill=PAPER, stroke=INK, w=12)
    if face_up:
        for s in (-1, 1): circle(ctx, x + s * 20 + look[0] * 14, y - 4 + look[1] * 10, 7, fill=INK, stroke=None)

def screen(ctx, x, y, w, h):
    rrect(ctx, x - w / 2, y - h / 2, w, h, 14); ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
    ctx.set_source_rgb(*INK); ctx.set_line_width(8); ctx.stroke()
    pts = [(x - w * 0.38, y + h * 0.3), (x - w * 0.15, y + h * 0.05), (x + w * 0.05, y + h * 0.15), (x + w * 0.35, y - h * 0.3)]
    line(ctx, pts, 9, BLUE, 77)

# ---------------------------------------------------------------- camera
def camera(ctx, cx=540, cy=820, z=1.0, shake=0.0, t=0.0):
    sx = math.sin(t * 93) * shake * 14; sy = math.cos(t * 77) * shake * 14
    ctx.translate(W / 2 + sx, H * 0.43 + sy); ctx.scale(z, z); ctx.translate(-cx, -cy)

def punch(t, t0, amt=0.08, dur=0.28):
    """zoom punch at a cut: starts zoomed in, settles."""
    p = prog(t, t0, t0 + dur); return 1 + amt * (1 - smooth(p))

