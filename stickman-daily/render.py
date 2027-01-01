"""Generic MindSketch stickman renderer: any script.json that uses the scene library below.

Usage: python3 render.py script.json build/timeline.json out_noaudio.mp4 [--preview t1,t2,...]

Every line of the script picks one scene type and a few safe parameters, so a model
can write a new topic each day without new drawing code. Scenes:
  hook    dark room, spotlight on the character, staring eyes, icon above head
  story   paper room, the character with a pose, face, icon bubble and a sticker
  two     the character and a second person, the other one has the icon bubble
  crowd   three people, each lost in their own icon (everyone busy with themselves)
  turn    lights go down, every person gets their own little spotlight
  title   dark, spotlight, the bias name in big yellow letters
  stat    two-bar chart with numbers that count up (values must come from the fact)
  think   inside the head: a giant head outline, the icon blown up under a magnifier
  payoff  paper room, the character relaxed and happy, green sticker
  end     dark, the character reaches up and clicks the light off (loops to the hook)
"""
import json, math, subprocess, sys
import cairo
from draw import *  # noqa: F401,F403  (shared helpers, colours, stickman, bubble...)
import draw

GREEN = (0.55, 0.85, 0.65)
SCENE_TYPES = ["hook", "story", "two", "crowd", "turn", "title", "stat", "think", "payoff", "end"]
POSE_NAMES = list(POSES.keys()) + ["walk"]
FACES = ["neutral", "happy", "worried", "shock"]
ICONS = ["phone", "hair", "lock", "stain", "clock", "speech", "heart", "money", "question", "star",
         "check", "cross", "brain", "cart", "bulb", "book", "eye", "fire", "trophy", "gift"]


# ---------------------------------------------------------------- extra icons
def icon(ctx, x, y, r, name, pop=1.0):
    """Draw an icon centred at x,y (no bubble)."""
    if pop <= 0: return
    ctx.save(); ctx.translate(x, y); ctx.scale(pop * r / 60, pop * r / 60)
    if name == "heart":
        ctx.new_path(); ctx.move_to(0, 26); ctx.curve_to(-46, -4, -30, -44, 0, -20); ctx.curve_to(30, -44, 46, -4, 0, 26)
        ctx.close_path(); ctx.set_source_rgb(*RED); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
    elif name == "money":
        circle(ctx, 0, 0, 30, fill=YEL, stroke=INK, w=6); text(ctx, "$", 0, 14, 40, INK, "Inter Black")
    elif name == "question":
        text(ctx, "?", 0, 24, 76, RED, "Inter Black", outline=8, ocol=INK)
    elif name == "star":
        ctx.new_path()
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5; rr = 32 if i % 2 == 0 else 14
            (ctx.move_to if i == 0 else ctx.line_to)(rr * math.cos(a), rr * math.sin(a))
        ctx.close_path(); ctx.set_source_rgb(*YEL); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
    elif name == "check":
        line(ctx, [(-24, 0), (-6, 20), (26, -22)], 12, (0.2, 0.65, 0.35), boil=False)
    elif name == "cross":
        line(ctx, [(-20, -20), (20, 20)], 12, RED, boil=False); line(ctx, [(20, -20), (-20, 20)], 12, RED, boil=False)
    elif name == "brain":
        for dx, dy, rr in ((-14, -8, 18), (12, -10, 18), (-16, 12, 16), (14, 12, 16), (0, 0, 14)):
            circle(ctx, dx, dy, rr, fill=(1, 0.72, 0.78), stroke=INK, w=4)
    elif name == "cart":
        line(ctx, [(-34, -22), (-22, -22), (-12, 14), (24, 14), (30, -10), (-18, -10)], 6, INK, boil=False)
        circle(ctx, -8, 26, 6, fill=INK, stroke=None); circle(ctx, 20, 26, 6, fill=INK, stroke=None)
    elif name == "bulb":
        circle(ctx, 0, -8, 24, fill=YEL, stroke=INK, w=5)
        rrect(ctx, -10, 14, 20, 14, 3); ctx.set_source_rgb(0.6, 0.6, 0.62); ctx.fill()
    elif name == "book":
        rrect(ctx, -32, -24, 30, 46, 4); ctx.set_source_rgb(*BLUE); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
        rrect(ctx, 2, -24, 30, 46, 4); ctx.set_source_rgb(*BLUE); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.stroke()
    elif name == "eye":
        draw.eye(ctx, 0, 0, 30, 1.0)
    elif name == "fire":
        ctx.new_path(); ctx.move_to(0, -34); ctx.curve_to(26, -6, 24, 26, 0, 28); ctx.curve_to(-24, 26, -26, -6, 0, -34); ctx.close_path()
        ctx.set_source_rgb(1.0, 0.55, 0.15); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
    elif name == "trophy":
        ctx.new_path(); ctx.move_to(-22, -26); ctx.line_to(22, -26); ctx.line_to(14, 6); ctx.line_to(-14, 6); ctx.close_path()
        ctx.set_source_rgb(*YEL); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
        rrect(ctx, -16, 14, 32, 12, 3); ctx.set_source_rgb(*INK); ctx.fill()
    elif name == "gift":
        rrect(ctx, -28, -18, 56, 44, 4); ctx.set_source_rgb(*RED); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
        line(ctx, [(0, -18), (0, 26)], 8, YEL, boil=False); line(ctx, [(-28, 2), (28, 2)], 8, YEL, boil=False)
    ctx.restore()
    if name in ("phone", "hair", "lock", "stain", "clock", "speech"):
        # reuse the originals from draw.bubble without its circle: draw the bubble icons directly
        ctx.save(); ctx.translate(x, y); ctx.scale(pop * r / 60, pop * r / 60)
        draw_old_icon(ctx, name); ctx.restore()


def draw_old_icon(ctx, name):
    if name == "phone":
        rrect(ctx, -22, -38, 44, 76, 10); ctx.set_source_rgb(*INK); ctx.fill()
        rrect(ctx, -16, -30, 32, 54, 4); ctx.set_source_rgb(*BLUE); ctx.fill()
    elif name == "hair":
        circle(ctx, 0, 8, 26, fill=PAPER, stroke=INK, w=6)
        for dx in (-14, -4, 6, 16): line(ctx, [(dx, -16), (dx + 6 * (1 if dx % 2 else -1), -40)], 5, INK, boil=False)
    elif name == "lock":
        ctx.new_path(); ctx.arc(0, -10, 16, math.pi, 0); ctx.set_source_rgb(*INK); ctx.set_line_width(8); ctx.stroke()
        rrect(ctx, -24, -10, 48, 40, 8); ctx.set_source_rgb(*YEL); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
    elif name == "stain":
        circle(ctx, 0, 0, 26, fill=BROWN, stroke=None)
    elif name == "clock":
        circle(ctx, 0, 0, 28, fill=PAPER, stroke=INK, w=6)
        line(ctx, [(0, 0), (0, -18)], 5, INK, boil=False); line(ctx, [(0, 0), (12, 6)], 5, INK, boil=False)
    elif name == "speech":
        rrect(ctx, -32, -24, 64, 42, 10); ctx.set_source_rgb(*YEL); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke()
        for dx in (-14, 0, 14): circle(ctx, dx, -3, 4, fill=INK, stroke=None)


def ibubble(ctx, x, y, r, name, pop=1.0, tx=None, ty=None):
    """Thought bubble with any icon from ICONS."""
    if pop <= 0 or not name: return
    ctx.save(); ctx.translate(x, y); ctx.scale(pop, pop)
    circle(ctx, 0, 0, r, fill=(1, 1, 1), stroke=INK, w=6); ctx.restore()
    if tx is not None:
        for i, f in enumerate((0.35, 0.62)):
            circle(ctx, lerp(tx, x, f), lerp(ty, y + r * 0.8, f), (8 + 6 * i) * pop, fill=(1, 1, 1), stroke=INK, w=4)
    icon(ctx, x, y, r, name, pop)


# ---------------------------------------------------------------- scene helpers
def pose_at(name, t, t0):
    if name == "walk": return walk((t - t0) * 9)
    return POSES.get(name, POSES["stand"])


def floor(ctx, y=1040): line(ctx, [(-200, y), (1300, y)], 8, INK, 5)


def sticker(ctx, s, t, t0, y=300, bg=YEL, fg=INK, rot=-0.04, size=None):
    if not s: return
    size = size or (54 if len(s) <= 14 else 46 if len(s) <= 20 else 40)
    label(ctx, s.upper(), 540, y, size, bg=bg, fg=fg, pop=out_back(prog(t, t0 + 0.3, t0 + 0.6)), rot=rot)


def sc_hook(ctx, t, ln, sp):
    t0 = ln["t0"]; bg_dark(ctx)
    z = 1.0 + 0.10 * smooth(prog(t, t0, ln["t1"]))
    ctx.save(); camera(ctx, 540, 760, z * punch(t, t0, 0.1), t=t)
    spotlight(ctx, 540, 140, 1060, 300, smooth(prog(t, t0 + 0.05, t0 + 0.15)))
    opn = out_back(prog(t, t0 + 0.25, t0 + 0.6))
    for (ex, ey, r) in ((140, 330, 70), (930, 300, 78), (110, 700, 60), (970, 690, 66), (180, 1030, 72), (900, 1040, 70)):
        dx, dy = 540 - ex, 700 - ey; n = math.hypot(dx, dy)
        eye(ctx, ex, ey, r, opn, dx / n, dy / n, red=t > t0 + 0.9)
    stickman(ctx, 540, 1000, 1.25, pose_at(sp.get("pose", "shock"), t, t0), face=sp.get("face", "shock"), sweat=0.8, t=t, k=1)
    ibubble(ctx, 700, 520, 80, sp.get("icon"), out_back(prog(t, t0 + 0.4, t0 + 0.7)), tx=600, ty=700)
    ctx.restore(); vignette(ctx, 0.5)
    sticker(ctx, sp.get("label"), t, t0, 260, bg=RED, fg=(1, 1, 1))


def sc_story(ctx, t, ln, sp):
    t0 = ln["t0"]; bg_paper(ctx)
    ctx.save(); camera(ctx, 540, 820, punch(t, t0), t=t)
    floor(ctx)
    pname = sp.get("pose", "stand")
    x = lerp(160, 470, smooth(prog(t, t0, ln["t1"] - 0.3))) if pname == "walk" else 470
    walking = pname == "walk" and t < ln["t1"] - 0.3
    stickman(ctx, x, 830, 1.0, pose_at(pname if walking else ("stand" if pname == "walk" else pname), t, t0),
             face=sp.get("face", "neutral"), sweat=0.8 if sp.get("face") in ("worried", "shock") else 0, t=t, k=2,
             talk=0.6 if sp.get("talk") else 0, bob=not walking)
    ibubble(ctx, x + 250, 520, 90, sp.get("icon"), out_back(prog(t, t0 + 0.2, t0 + 0.5)), tx=x + 80, ty=600)
    if sp.get("name_tag"):
        label(ctx, sp["name_tag"].upper(), x, 470, 60, pop=out_back(prog(t, t0 + 0.05, t0 + 0.35)))
    ctx.restore()
    sticker(ctx, sp.get("label"), t, t0, 290)


def sc_two(ctx, t, ln, sp):
    t0 = ln["t0"]; bg_paper(ctx)
    ctx.save(); camera(ctx, 540, 820, punch(t, t0), t=t)
    floor(ctx)
    stickman(ctx, 300, 830, 0.95, pose_at(sp.get("pose", "stand"), t, t0), face=sp.get("face", "neutral"), look=0.8, t=t, k=2,
             talk=0.6 if sp.get("talk") else 0)
    other = dict(POSES["present"]); other["ra1"], other["ra2"] = -other["ra1"], -other["ra2"]
    other["la1"], other["la2"] = -1.2, -1.9
    stickman(ctx, 780, 830, 0.95, other, face=sp.get("other_face", "happy"), look=-0.8, t=t, k=7, talk=0.5)
    ibubble(ctx, 860, 450, 85, sp.get("icon"), out_back(prog(t, t0 + 0.25, t0 + 0.55)), tx=800, ty=600)
    ctx.restore()
    sticker(ctx, sp.get("label"), t, t0, 290)


def sc_crowd(ctx, t, ln, sp):
    t0 = ln["t0"]; bg_paper(ctx)
    ctx.save(); camera(ctx, 540, 820, punch(t, t0), t=t)
    floor(ctx)
    icons = sp.get("icons") or ["phone", "hair", "speech"]
    for i, x in enumerate((230, 540, 850)):
        stickman(ctx, x, 830, 0.72, POSES["stand"], face=["worried", "neutral", "worried"][i], look=(-1) ** i * 0.7, t=t, k=20 + i)
        ibubble(ctx, x + 30, 440, 80, icons[i % len(icons)], out_back(prog(t, t0 + 0.15 * i, t0 + 0.3 + 0.15 * i)), tx=x + 10, ty=600)
    ctx.restore()
    sticker(ctx, sp.get("label"), t, t0, 270)


def sc_turn(ctx, t, ln, sp):
    t0 = ln["t0"]; dim = smooth(prog(t, t0, t0 + 0.5))
    bg_paper(ctx)
    ctx.save(); camera(ctx, 540, 860, lerp(1.1, 0.9, smooth(prog(t, t0, t0 + 0.9))), t=t)
    floor(ctx, 1040)
    ctx.restore()
    ctx.set_source_rgba(*DARK, 0.88 * dim); ctx.paint()
    ctx.save(); camera(ctx, 540, 860, lerp(1.1, 0.9, smooth(prog(t, t0, t0 + 0.9))), t=t)
    icons = sp.get("icons") or ["phone", "hair", "lock", "speech"]
    aud = [(140, 1110), (380, 1150), (640, 1135), (900, 1110)]
    for i, (ax, ay) in enumerate(aud):
        a = smooth(prog(t, t0 + 0.5 + 0.12 * i, t0 + 0.75 + 0.12 * i))
        spotlight(ctx, ax, ay - 380, ay + 140, 130, a, wt=26)
        audience_head(ctx, ax, ay, look=((-1) ** i * 0.6, 0.6), k=i * 9)
        ibubble(ctx, ax + (40 if i < 2 else -40), ay - 230, 62, icons[i % len(icons)],
                out_back(prog(t, t0 + 0.8 + 0.15 * i, t0 + 1.1 + 0.15 * i)), tx=ax, ty=ay - 70)
    spotlight(ctx, 540, 360, 900, 170, 0.6 * smooth(prog(t, t0 + 0.4, t0 + 0.7)), wt=30)
    stickman(ctx, 540, 760, 0.9, POSES["stand"], face=sp.get("face", "worried"), t=t, k=3)
    ctx.restore()
    sticker(ctx, sp.get("label"), t, t0 - 0.2, 300)


def sc_title(ctx, t, ln, sp):
    t0 = ln["t0"]; bg_dark(ctx)
    ctx.save(); camera(ctx, 540, 820, punch(t, t0, 0.1, 0.35), t=t)
    spotlight(ctx, 540, 120, 1060, 330, 1.0)
    stickman(ctx, 540, 1000, 1.0, pose_at(sp.get("pose", "stand"), t, t0), face=sp.get("face", "shock"), t=t, k=4)
    lines_ = sp.get("title_lines") or ["THE BIAS"]
    for i, s_ in enumerate(lines_[:2]):
        w_ = out_back(prog(t, t0 + 0.6 + 0.35 * i, t0 + 0.9 + 0.35 * i))
        if w_ <= 0: continue
        size = 120 if len(s_) <= 13 else max(70, int(120 * 13 / len(s_)))
        ctx.save(); ctx.translate(540, 330 + 125 * i); ctx.scale(w_, w_)
        text(ctx, s_.upper(), 0, 0, size, YEL, "Inter Black", outline=22, ocol=INK); ctx.restore()
    ctx.restore(); vignette(ctx, 0.45)


def fmt(v, unit):
    s = f"{v:.1f}" if abs(v - round(v)) > 0.05 and v < 10 else f"{v:.0f}"
    return (unit + s) if unit == "$" else (s + unit)


def sc_stat(ctx, t, ln, sp):
    t0 = ln["t0"]; t1 = ln["t1"]; bg_paper(ctx)
    st = sp["stat"]; a, b = float(st["a_value"]), float(st["b_value"]); unit = st.get("unit", "")
    mx = max(a, b, 1e-6)
    tb = t0 + 0.45 * (t1 - t0)
    ctx.save(); camera(ctx, 540, 820, punch(t, t0, 0.06) * (punch(t, tb, 0.05) if t > tb else 1), t=t)
    base = 1030
    line(ctx, [(140, base), (940, base)], 10, INK, 3)
    va = a * smooth(prog(t, t0 + 0.3, t0 + 1.0)); vb = b * smooth(prog(t, tb, tb + 0.7)) if t > tb else None
    for bx, val, col, lab in ((330, va, YEL, st.get("a_label", "")), (750, vb, GREEN, st.get("b_label", ""))):
        if val is None: continue
        h = max(0.0, val / mx * 520)
        if h > 1:
            ctx.new_path(); ctx.rectangle(bx - 110 + 8, base - h + 8, 220, h - 8); ctx.set_source_rgb(*INK); ctx.fill()
            ctx.new_path(); ctx.rectangle(bx - 110, base - h, 220, h); ctx.set_source_rgb(*col); ctx.fill_preserve()
            ctx.set_source_rgb(*INK); ctx.set_line_width(8); ctx.stroke()
        s_ = fmt(val, unit)
        text(ctx, s_, bx, base - h - 34, 96 if len(s_) <= 4 else 74, INK, "Inter Black")
        lab = lab.upper(); size = 46 if len(lab) <= 14 else max(30, int(46 * 14 / len(lab)))
        text(ctx, lab, bx, base + 70, size, INK, "Inter ExtraBold")
    ctx.restore()
    if t > tb + 0.7:
        sticker(ctx, sp.get("label"), t, tb + 0.4, 300, bg=RED, fg=(1, 1, 1))


def sc_think(ctx, t, ln, sp):
    t0 = ln["t0"]; bg_paper(ctx)
    ctx.save(); camera(ctx, 540, 820, punch(t, t0, 0.07), t=t)
    hp = smooth(prog(t, t0, t0 + 0.5))
    circle(ctx, 540, 760, 420 * hp + 1, fill=(1, 1, 1), stroke=INK, w=12)
    stickman(ctx, 430, 980, 0.8, POSES["magnify"], face=sp.get("face", "shock"), t=t, k=5)
    g = smooth(prog(t, t0 + 0.5, t0 + 1.8))
    mx_, my_, mr = 640, 700, 80 + 110 * g
    ctx.save(); ctx.new_path(); ctx.arc(mx_, my_, mr, 0, 2 * math.pi); ctx.clip()
    ctx.set_source_rgb(0.92, 0.96, 1.0); ctx.paint(); ctx.restore()
    icon(ctx, mx_, my_, 50 + 90 * g, sp.get("icon") or "brain", 1.0)
    circle(ctx, mx_, my_, mr, stroke=INK, w=16)
    line(ctx, [(mx_ - mr * 0.7, my_ + mr * 0.7), (mx_ - mr * 0.7 - 120, my_ + mr * 0.7 + 120)], 30, INK, boil=False)
    ctx.restore()
    sticker(ctx, sp.get("label"), t, t0 + 1.3, 250, bg=RED, fg=(1, 1, 1))


def sc_payoff(ctx, t, ln, sp):
    t0 = ln["t0"]; bg_paper(ctx)
    ctx.save(); camera(ctx, 540, 820, 1.02 * punch(t, t0, 0.07), t=t)
    floor(ctx)
    relax = smooth(prog(t, t0 + 0.3, t0 + 0.8))
    stickman(ctx, 540, 830, 1.05, mix(POSES["stand"], POSES.get(sp.get("pose", "cheer"), POSES["cheer"]), relax),
             face="happy" if relax > 0.5 else "worried", t=t, k=6, talk=0.5 if sp.get("talk") else 0)
    ibubble(ctx, 790, 500, 80, sp.get("icon"), out_back(prog(t, t0 + 0.4, t0 + 0.7)), tx=640, ty=620)
    ctx.restore()
    sticker(ctx, sp.get("label"), t, t0 + 0.4, 300, bg=GREEN, rot=0.04)


def sc_end(ctx, t, ln, sp):
    t0 = ln["t0"]; off = ln["end"] - 0.12
    bg_dark(ctx)
    ctx.save(); camera(ctx, 540, 820, lerp(1.0, 1.12, smooth(prog(t, t0, off))), t=t)
    lit = 1.0 if t < off else 0.0
    spotlight(ctx, 540, 130, 1060, 300, lit)
    pull = smooth(prog(t, off - 0.35, off - 0.05)) * (1 - smooth(prog(t, off, off + 0.25)))
    cord = 600 + 40 * pull
    line(ctx, [(560, 125), (560, cord)], 5, (0.7, 0.7, 0.72), boil=False)
    circle(ctx, 560, cord + 10, 12, fill=(0.8, 0.8, 0.82), stroke=INK, w=4)
    reach = smooth(prog(t, t0 + 0.5, off - 0.3))
    stickman(ctx, 540, 1000, 1.15, mix(POSES["stand"], POSES["reach"], reach), face="happy" if lit else "neutral", t=t, k=6,
             col=INK if lit else (0.25, 0.26, 0.32), headless_fill=PAPER if lit else DARK)
    ctx.restore(); vignette(ctx, 0.5)


SCENE_FN = {"hook": sc_hook, "story": sc_story, "two": sc_two, "crowd": sc_crowd, "turn": sc_turn, "title": sc_title,
            "stat": sc_stat, "think": sc_think, "payoff": sc_payoff, "end": sc_end}


# ---------------------------------------------------------------- captions
def build_groups(TL):
    groups = []
    for ln in TL["lines"]:
        cur = []
        for w in ln["words"]:
            cur.append(w)
            if len(cur) >= 3 or w["w"].rstrip('"').endswith((".", ",", "?", "!", "...")) or len(" ".join(x["w"] for x in cur)) > 16:
                groups.append(cur); cur = []
        if cur: groups.append(cur)
    for i, g in enumerate(groups):
        g_end = groups[i + 1][0]["start"] if i + 1 < len(groups) else g[-1]["end"] + 0.4
        groups[i] = {"words": g, "start": g[0]["start"] - 0.08, "end": min(g_end, g[-1]["end"] + 0.35) - 0.04}
    return groups


def captions(ctx, t, groups):
    for g in groups:
        if not (g["start"] <= t < g["end"]): continue
        p = max(0.05, out_back(prog(t, g["start"], g["start"] + 0.14), 2.4))
        words = [w["w"].upper().replace("...", "…") for w in g["words"]]
        size = 104
        ctx.select_font_face("Inter Black"); ctx.set_font_size(size)
        sp = ctx.text_extents(" ")[4]; widths = [ctx.text_extents(w)[4] for w in words]
        total = sum(widths) + (sp + 16) * (len(words) - 1)
        if total > W - 220:
            size = size * (W - 220) / total; ctx.set_font_size(size)
            sp = ctx.text_extents(" ")[4]; widths = [ctx.text_extents(w)[4] for w in words]; total = sum(widths) + (sp + 16) * (len(words) - 1)
        ctx.save(); ctx.translate(W / 2, CAP_Y); ctx.scale(p, p)
        x = -total / 2
        for w, wd, wobj in zip(words, widths, g["words"]):
            col = YEL if wobj["start"] - 0.06 <= t < wobj["end"] else (1, 1, 1)
            text(ctx, w, x, 0, size, col, "Inter Black", align="l", outline=20, ocol=INK)
            x += wd + sp + 16
        ctx.restore()


# ---------------------------------------------------------------- timeline -> scene spans
def scene_spans(script, TL):
    spec = {l["id"]: l for l in script["lines"]}
    tl = TL["lines"]; spans = []
    for i, ln in enumerate(tl):
        t0 = 0.0 if i == 0 else ln["start"] - 0.3
        t1 = (tl[i + 1]["start"] - 0.3) if i + 1 < len(tl) else TL["duration"] + 1
        sp = spec[ln["id"]]
        spans.append({"t0": t0, "t1": t1, "start": ln["start"], "end": ln["end"], "id": ln["id"],
                      "scene": sp.get("scene", "story"), "sp": sp})
    return spans


def main():
    script = json.load(open(sys.argv[1])); TL = json.load(open(sys.argv[2])); out = sys.argv[3]
    spans = scene_spans(script, TL); groups = build_groups(TL); DUR = TL["duration"]

    def frame(ctx, t):
        BOIL[0] = int(t * 8)
        for s in spans:
            if s["t0"] <= t < s["t1"]:
                ctx.save(); SCENE_FN.get(s["scene"], sc_story)(ctx, t, s, s["sp"]); ctx.restore(); break
        captions(ctx, t, groups)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    if len(sys.argv) > 4 and sys.argv[4] == "--preview":
        for ts in sys.argv[5].split(","):
            ctx = cairo.Context(surf); ctx.set_source_rgb(1, 1, 1); ctx.paint(); frame(ctx, float(ts))
            surf.write_to_png(f"{out}_{float(ts):05.2f}.png")
        return
    n = int(math.ceil(DUR * FPS))
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(n):
        ctx = cairo.Context(surf); ctx.set_source_rgb(1, 1, 1); ctx.paint(); frame(ctx, i / FPS)
        surf.flush(); ff.stdin.write(surf.get_data())
        if i % 300 == 0: print("frame", i, "/", n, flush=True)
    ff.stdin.close(); ff.wait(); print("done", n)


if __name__ == "__main__":
    main()
