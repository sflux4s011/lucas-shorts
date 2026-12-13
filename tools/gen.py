"""Clean, diverse procedural animation generator: 16 styles x icons x words x palettes x variants -> 1000 unique specs."""
import cairocffi as cairo, math, numpy as np, subprocess, cv2, random
from engine import W, H, FPS, B, eo, eio, lerp, clamp, caption, make_music

CX, CY = 540, 1060

# ---------------- palettes ----------------
PAL = {
    "midnight_gold": dict(bg=((0.035, 0.035, 0.045), (0.09, 0.075, 0.05)), a1=(1.0, 0.78, 0.28), a2=(1, 1, 1)),
    "emerald":       dict(bg=((0.02, 0.05, 0.04), (0.03, 0.12, 0.08)), a1=(0.25, 0.95, 0.6), a2=(0.8, 1, 0.9)),
    "crimson":       dict(bg=((0.05, 0.02, 0.025), (0.14, 0.03, 0.05)), a1=(1.0, 0.3, 0.38), a2=(1.0, 0.65, 0.4)),
    "electric":      dict(bg=((0.02, 0.03, 0.07), (0.05, 0.05, 0.16)), a1=(0.3, 0.8, 1.0), a2=(0.65, 0.5, 1.0)),
    "mono":          dict(bg=((0.03, 0.03, 0.03), (0.1, 0.1, 0.11)), a1=(1, 1, 1), a2=(0.6, 0.6, 0.62)),
    "royal":         dict(bg=((0.04, 0.02, 0.07), (0.11, 0.05, 0.17)), a1=(0.72, 0.5, 1.0), a2=(1.0, 0.8, 0.35)),
    "sunset":        dict(bg=((0.06, 0.025, 0.03), (0.16, 0.06, 0.06)), a1=(1.0, 0.56, 0.22), a2=(1.0, 0.35, 0.6)),
    "ice":           dict(bg=((0.02, 0.04, 0.06), (0.05, 0.1, 0.14)), a1=(0.7, 0.92, 1.0), a2=(1, 1, 1)),
    "teal_gold":     dict(bg=((0.01, 0.05, 0.06), (0.02, 0.12, 0.13)), a1=(0.2, 0.9, 0.85), a2=(1.0, 0.8, 0.35)),
    "navy_white":    dict(bg=((0.02, 0.03, 0.08), (0.04, 0.07, 0.18)), a1=(1, 1, 1), a2=(0.45, 0.7, 1.0)),
}

# ---------------- icons (unit box -50..50, y down) ----------------
def circ(cx, cy, r, n=48, a0=0, a1=2 * math.pi):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
def star(r1=45, r2=19, n=5):
    return [((r1 if i % 2 == 0 else r2) * math.sin(i * math.pi / n), -(r1 if i % 2 == 0 else r2) * math.cos(i * math.pi / n)) for i in range(2 * n + 1)]
def heart():
    pts = []
    for i in range(61):
        t = i / 60 * 2 * math.pi
        pts.append((2.6 * 16 * math.sin(t) ** 3, -2.6 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) - 5))
    return pts
def flame():
    pts = []
    for i in range(61):
        t = i / 60 * 2 * math.pi
        r = 30 * (1 - 0.0 * math.sin(t))
        x = r * math.sin(t) * (0.55 + 0.45 * (1 + math.cos(t)) / 2); y = -r * math.cos(t) * 1.45 + 10
        if math.cos(t) > 0: x *= 0.6 + 0.4 * (1 - math.cos(t)) ; y -= 8 * math.cos(t) ** 3
        pts.append((x, y))
    return pts
ICONS = {
    "crown": [[(-40, 20), (-45, -25), (-20, 0), (0, -35), (20, 0), (45, -25), (40, 20), (-40, 20)], [(-40, 33), (40, 33)]],
    "trophy": [[(-30, -40), (30, -40), (25, 0), (10, 12), (-10, 12), (-25, 0), (-30, -40)], [(-30, -30), (-45, -30), (-42, -10), (-26, -5)],
               [(30, -30), (45, -30), (42, -10), (26, -5)], [(0, 12), (0, 28)], [(-20, 28), (20, 28), (20, 40), (-20, 40), (-20, 28)]],
    "rocket": [[(0, -48), (14, -25), (14, 20), (-14, 20), (-14, -25), (0, -48)], [(-14, 5), (-28, 26), (-14, 20)], [(14, 5), (28, 26), (14, 20)],
               circ(0, -15, 7, 24), [(-8, 24), (0, 44), (8, 24)]],
    "key": [circ(-25, 0, 16, 36), [(-9, 0), (42, 0)], [(26, 0), (26, 13)], [(36, 0), (36, 10)]],
    "lock": [[(-26, -4), (26, -4), (26, 38), (-26, 38), (-26, -4)], circ(0, -4, 18, 30, math.pi, 2 * math.pi), circ(0, 16, 5, 16), [(0, 21), (0, 29)]],
    "bolt": [[(10, -48), (-20, 5), (2, 5), (-10, 48), (22, -8), (0, -8), (10, -48)]],
    "mountain": [[(-48, 36), (-16, -22), (0, 0), (16, -36), (48, 36), (-48, 36)], [(16, -36), (16, -52)], [(16, -52), (30, -46), (16, -41)]],
    "target": [circ(0, 0, 42), circ(0, 0, 27), circ(0, 0, 12), [(44, -44), (2, -2)], [(44, -44), (44, -32)], [(44, -44), (32, -44)]],
    "flame": [flame(), [(-6, 30), (-10, 18), (0, 4), (8, 18), (6, 30)]],
    "dumbbell": [[(-30, 0), (30, 0)], [(-30, -18), (-22, -18), (-22, 18), (-30, 18), (-30, -18)], [(-40, -12), (-32, -12), (-32, 12), (-40, 12), (-40, -12)],
                 [(30, -18), (22, -18), (22, 18), (30, 18), (30, -18)], [(40, -12), (32, -12), (32, 12), (40, 12), (40, -12)]],
    "clock": [circ(0, 0, 42), [(0, 0), (0, -28)], [(0, 0), (20, 10)]] + [[(38 * math.cos(a), 38 * math.sin(a)), (32 * math.cos(a), 32 * math.sin(a))] for a in [i * math.pi / 6 for i in range(12)]],
    "hourglass": [[(-25, -42), (25, -42), (3, 0), (25, 42), (-25, 42), (-3, 0), (-25, -42)], [(-32, -42), (32, -42)], [(-32, 42), (32, 42)]],
    "king": [[(-24, 40), (24, 40), (18, 26), (-18, 26), (-24, 40)], [(-14, 26), (-10, -10), (10, -10), (14, 26)], [(-16, -10), (16, -10), (12, -18), (-12, -18), (-16, -10)],
             [(0, -18), (0, -44)], [(-9, -34), (9, -34)]],
    "compass": [circ(0, 0, 42), [(0, -32), (8, 0), (0, 32), (-8, 0), (0, -32)], [(-8, 0), (8, 0)]],
    "eye": [[(-46, 0)] + [(x, -26 * math.cos(x / 46 * math.pi / 2)) for x in range(-40, 41, 8)] + [(46, 0)] + [(x, 26 * math.cos(x / 46 * math.pi / 2)) for x in range(40, -41, -8)] + [(-46, 0)], circ(0, 0, 15), circ(0, 0, 5, 12)],
    "diamond": [[(-38, -12), (-20, -34), (20, -34), (38, -12), (0, 40), (-38, -12)], [(-38, -12), (38, -12)], [(-20, -34), (-8, -12), (0, 40)], [(20, -34), (8, -12), (0, 40)]],
    "trend": [[(-46, 32), (-16, 2), (4, 16), (42, -26)], [(20, -26), (42, -26), (42, -4)], [(-48, 42), (48, 42)]],
    "heart": [heart()],
    "book": [[(-42, -30), (0, -22), (42, -30), (42, 30), (0, 38), (-42, 30), (-42, -30)], [(0, -22), (0, 38)], [(-34, -16), (-8, -11)], [(-34, -4), (-8, 1)], [(8, -11), (34, -16)]],
    "sun": [circ(0, 0, 20)] + [[(28 * math.cos(a), 28 * math.sin(a)), (42 * math.cos(a), 42 * math.sin(a))] for a in [i * math.pi / 6 for i in range(12)]],
    "shield": [[(-34, -34), (0, -46), (34, -34), (30, 10), (0, 44), (-30, 10), (-34, -34)], [(-14, 0), (-4, 12), (16, -14)]],
    "star": [star()],
    "phone": [[(-22, -44), (22, -44), (22, 44), (-22, 44), (-22, -44)], [(-8, -36), (8, -36)], circ(0, 34, 4, 12)],
    "calendar": [[(-40, -30), (40, -30), (40, 40), (-40, 40), (-40, -30)], [(-40, -14), (40, -14)], [(-22, -40), (-22, -24)], [(22, -40), (22, -24)],
                 [(-26, 2), (-14, 14)], [(-14, 2), (-26, 14)], [(-6, 2), (6, 14)], [(6, 2), (-6, 14)], [(14, 2), (26, 14)], [(26, 2), (14, 14)]],
    "brain": [circ(-14, -6, 22, 30, 0.5 * math.pi, 1.9 * math.pi), circ(14, -6, 22, 30, -0.9 * math.pi, 0.5 * math.pi), [(-14, 16), (14, 16)], [(0, -26), (0, 16)], [(-22, -6), (-8, -2)], [(22, -6), (8, -2)]],
}
ICON_WORD = {"crown": "KING", "trophy": "WIN", "rocket": "LAUNCH", "key": "UNLOCK", "lock": "LOCKED IN", "bolt": "ENERGY", "mountain": "CLIMB",
             "target": "FOCUS", "flame": "HUNGER", "dumbbell": "STRENGTH", "clock": "TIME", "hourglass": "PATIENCE", "king": "STRATEGY",
             "compass": "DIRECTION", "eye": "VISION", "diamond": "PRESSURE", "trend": "GROWTH", "heart": "PASSION", "book": "KNOWLEDGE",
             "sun": "5 AM", "shield": "DISCIPLINE", "star": "STANDARD", "phone": "DISTRACTION", "calendar": "CONSISTENCY", "brain": "MINDSET"}
WORDS = ["DISCIPLINE", "FOCUS", "GRIND", "WEALTH", "FREEDOM", "CONSISTENCY", "NO EXCUSES", "BUILD", "OUTWORK", "LEGACY", "PATIENCE", "SACRIFICE",
         "EXECUTE", "SILENCE", "HUNGER", "1% BETTER", "DAY ONE", "KEEP GOING", "RICH MINDSET", "LOCKED IN", "NO DAYS OFF", "BECOME HIM",
         "STAY HARD", "EARN IT", "PROVE THEM", "MOVE QUIET", "LEVEL UP", "BET ON YOU", "DELAYED GRATIFICATION", "COMPOUND"]
NUMS = [("365", "DAYS"), ("100%", "COMMITTED"), ("$10K", "MONTH"), ("5 AM", "EVERY DAY"), ("1%", "DAILY"), ("10,000", "HOURS"), ("0", "EXCUSES"),
        ("$1M", "GOAL"), ("4", "HOURS DEEP WORK"), ("37.8×", "IN A YEAR"), ("90", "DAY STREAK"), ("24", "HOURS")]

# ---------------- drawing helpers ----------------
def rgba(c, a=1): return (*c, a)
def stroke(ctx, pts, col, a=1, lw=6, close=False):
    if len(pts) < 2: return
    ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    if close: ctx.close_path()
    ctx.set_source_rgba(*col, a); ctx.stroke()
def T(pts, s, ox=CX, oy=CY): return [(ox + x * s, oy + y * s) for x, y in pts]
def plen(p): return sum(math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]) for i in range(len(p) - 1))
def partial(p, L):
    out = [p[0]]; acc = 0
    for i in range(len(p) - 1):
        d = math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1])
        if acc + d >= L:
            u = (L - acc) / d if d else 0
            out.append((lerp(p[i][0], p[i + 1][0], u), lerp(p[i][1], p[i + 1][1], u))); return out
        out.append(p[i + 1]); acc += d
    return out
def draw_icon(ctx, icon, s, u, col, lw=7, ox=CX, oy=CY):
    polys = [T(p, s, ox, oy) for p in ICONS[icon]]
    tot = sum(plen(p) for p in polys); budget = tot * clamp(u)
    for p in polys:
        L = plen(p)
        if budget <= 0: break
        stroke(ctx, partial(p, min(L, budget)), col, 1, lw); budget -= L
def txt(ctx, s, x, y, size, col, a=1, anchor="c", weight=1, spacing=0):
    ctx.select_font_face("Montserrat", 0, weight); ctx.set_font_size(size)
    if spacing:
        ws = [ctx.text_extents(ch)[4] + spacing for ch in s]; tw = sum(ws) - spacing
        xx = x - tw / 2 if anchor == "c" else x
        for ch, w in zip(s, ws):
            ctx.move_to(xx, y); ctx.set_source_rgba(*col, a); ctx.show_text(ch); xx += w
        return tw
    e = ctx.text_extents(s); ox = {"c": -e[4] / 2, "l": 0, "r": -e[4]}[anchor]
    ctx.move_to(x + ox, y); ctx.set_source_rgba(*col, a); ctx.show_text(s); return e[4]
def fit(ctx, s, maxw, maxsize):
    ctx.select_font_face("Montserrat", 0, 1); ctx.set_font_size(100)
    return min(maxsize, 100 * maxw / max(ctx.text_extents(s)[4], 1))
def rr(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2); ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()

_cache = {}
def sample_icon(icon, n, seed):
    pts = []
    for p in ICONS[icon]:
        for i in range(len(p) - 1):
            d = math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]); k = max(1, int(d * 2.2))
            for j in range(k): pts.append((lerp(p[i][0], p[i + 1][0], j / k), lerp(p[i][1], p[i + 1][1], j / k)))
    r = np.random.default_rng(seed); idx = r.choice(len(pts), n, replace=len(pts) < n)
    a = np.array(pts)[idx]; a += r.normal(0, 0.8, a.shape); return a
def sample_word(word, n, seed):
    w, h = 900, 300
    s = cairo.ImageSurface(cairo.FORMAT_A8, w, h); c = cairo.Context(s)
    size = fit(c, word, 860, 230); c.select_font_face("Montserrat", 0, 1); c.set_font_size(size)
    e = c.text_extents(word); c.move_to(w / 2 - e[4] / 2, h / 2 + size * 0.36); c.show_text(word); s.flush()
    m = np.ndarray((h, s.get_stride()), np.uint8, s.get_data())[:, :w]
    ys, xs = np.nonzero(m > 128); r = np.random.default_rng(seed); idx = r.choice(len(xs), n, replace=len(xs) < n)
    return np.stack([xs[idx] - w / 2, ys[idx] - h / 2], 1).astype(float)

# ================= STYLES =================
def st_particles(ctx, lt, dur, sp):
    P = sp["pal"]; key = ("p", sp["id"])
    if key not in _cache:
        n = 1100
        tgt = sample_icon(sp["icon"], n, sp["seed"]) * 6.2 if sp["v"] % 2 == 0 else sample_word(sp["word"], n, sp["seed"])
        r = np.random.default_rng(sp["seed"])
        start = np.stack([r.uniform(-700, 700, n), r.uniform(-1100, 1100, n)], 1) if sp["v"] < 2 else np.stack([np.cos(a := r.uniform(0, 6.3, n)) * 900, np.sin(a) * 900], 1)
        _cache[key] = (tgt, start, r.uniform(0, 0.6, n), r.uniform(1.6, 4.2, n))
    tgt, start, delay, rad = _cache[key]
    u = np.clip((lt - 0.2 - delay) / 1.3, 0, 1); u = 1 - (1 - u) ** 3
    pos = start * (1 - u[:, None]) + tgt * u[:, None]
    sh = np.sin(lt * 3 + np.arange(len(pos))) * 1.5
    for (x, y), r_, s_ in zip(pos, rad, sh):
        ctx.new_sub_path(); ctx.arc(CX + x + s_, CY + y, r_, 0, 2 * math.pi)
    ctx.set_source_rgba(*P["a1"], 0.95); ctx.fill()
    a = eo((lt - 1.8) / 0.5)
    if a > 0 and sp["v"] % 2 == 0: txt(ctx, sp["word"], CX, CY + 400, fit(ctx, sp["word"], 800, 70), P["a2"], a, spacing=0)

def st_icon_draw(ctx, lt, dur, sp):
    P = sp["pal"]; u = eio(lt / 1.6)
    draw_icon(ctx, sp["icon"], 6.0, u, P["a1"], 9)
    if sp["v"] == 0:
        for k in range(3):
            r = 330 + k * 50 + 15 * math.sin(lt * 2 + k)
            ctx.set_dash([4, 22]); stroke(ctx, [(CX + r * math.cos(t / 40 * 6.283 + lt * (0.3 + k * 0.15)), CY + r * math.sin(t / 40 * 6.283 + lt * (0.3 + k * 0.15))) for t in range(41)], P["a2"], 0.35, 3); ctx.set_dash([])
    elif sp["v"] == 1 and lt > 1.5:
        q = eo((lt - 1.5) / 0.8)
        for i in range(24):
            a = i / 24 * 6.283; r1 = 330; r2 = 330 + 90 * q
            stroke(ctx, [(CX + r1 * math.cos(a), CY + r1 * math.sin(a)), (CX + r2 * math.cos(a), CY + r2 * math.sin(a))], P["a1"], 0.6 * (1 - q * 0.5), 4)
    elif sp["v"] == 2:
        ctx.new_sub_path(); ctx.arc(CX, CY, 360, -math.pi / 2, -math.pi / 2 + 2 * math.pi * eio(lt / dur)); ctx.set_line_width(5); ctx.set_source_rgba(*P["a2"], 0.6); ctx.stroke()
    else:
        for i in range(8):
            y = CY - 380 + i * 110; x = CX + 420 * math.sin(lt * 0.8 + i)
            ctx.arc(x, y, 3, 0, 6.283); ctx.set_source_rgba(*P["a2"], 0.5); ctx.fill()
    a = eo((lt - 1.4) / 0.5)
    if a > 0: txt(ctx, sp["word"], CX, CY + 470, fit(ctx, sp["word"], 820, 84), P["a2"], a, spacing=6)

def st_liquid(ctx, lt, dur, sp):
    P = sp["pal"]; s = 6.4
    outline = T(ICONS[sp["icon"]][0], s)
    lvl = eio(lt / (dur * 0.85))
    ys = [p[1] for p in outline]; top, bot = min(ys), max(ys)
    yl = lerp(bot, top, lvl)
    ctx.save(); ctx.move_to(*outline[0])
    for p in outline[1:]: ctx.line_to(*p)
    ctx.close_path(); ctx.clip()
    ctx.move_to(CX - 400, H)
    for x in range(-400, 401, 10):
        ctx.line_to(CX + x, yl + 12 * math.sin(x / 50 + lt * 5) + 6 * math.sin(x / 23 - lt * 3))
    ctx.line_to(CX + 400, H); ctx.close_path()
    g = cairo.LinearGradient(0, top, 0, bot); g.add_color_stop_rgba(0, *P["a1"], 0.95); g.add_color_stop_rgba(1, *P["a2"], 0.55)
    ctx.set_source(g); ctx.fill()
    for i in range(10):
        by = bot - ((lt * 120 + i * 67) % max(bot - yl, 1)); bx = CX + ((i * 53) % 160) - 80
        if by > yl: ctx.arc(bx, by, 5, 0, 6.283); ctx.set_source_rgba(1, 1, 1, 0.5); ctx.fill()
    ctx.restore()
    for p in ICONS[sp["icon"]]: stroke(ctx, T(p, s), P["a2"], 1, 7)
    txt(ctx, f"{int(lvl * 100)}%", CX, CY + 440, 110, P["a1"])
    txt(ctx, sp["word"], CX, CY + 510, 34, P["a2"], 0.8, spacing=4)

def st_kinetic(ctx, lt, dur, sp):
    P = sp["pal"]; w = sp["word"]; v = sp["v"]
    size = fit(ctx, w, 920, 210); ctx.select_font_face("Montserrat", 0, 1); ctx.set_font_size(size)
    widths = [ctx.text_extents(ch)[4] for ch in w]; tw = sum(widths); x = CX - tw / 2; y = CY + size * 0.35
    for i, (ch, cw) in enumerate(zip(w, widths)):
        d = i * 0.06
        if v == 0: p = eo((lt - d) / 0.4); dy = (1 - p) * -160; a = p; sc = 1
        elif v == 1: p = eo((lt - d) / 0.35); dy = 0; a = p; sc = 1 + (1 - p) * 1.5
        elif v == 2: p = 1 if lt > i * 0.07 else 0; dy = 0; a = p; sc = 1
        else: p = eo((lt - 0.1) / 0.5); dy = (1 - p) * 120 * (1 if i % 2 else -1); a = p; sc = 1
        if a > 0:
            ctx.save(); ctx.translate(x + cw / 2, y - size * 0.35 + dy); ctx.scale(sc, sc)
            ctx.move_to(-cw / 2, size * 0.35); ctx.set_source_rgba(*(P["a1"] if i % 7 == 3 and v == 3 else P["a2"]), a); ctx.show_text(ch); ctx.restore()
        x += cw
    if v == 2 and int(lt * 2) % 2 == 0 and lt < len(w) * 0.07 + 1.5:
        cx = CX - tw / 2 + sum(widths[:min(len(w), int(lt / 0.07) + 1)]) + 10
        ctx.rectangle(cx, y - size * 0.75, 10, size * 0.85); ctx.set_source_rgba(*P["a1"], 1); ctx.fill()
    q = eo((lt - 0.8) / 0.6)
    ctx.rectangle(CX - tw / 2, y + 40, tw * q, 12); ctx.set_source_rgba(*P["a1"], 1); ctx.fill()
    n, lab = sp["num"]
    txt(ctx, f"{n} {lab}", CX, y + 130, 40, P["a1"], eo((lt - 1.2) / 0.4), spacing=5)

def st_rings(ctx, lt, dur, sp):
    P = sp["pal"]; k = 1 + sp["v"] % 3
    for i in range(k):
        r = 330 - i * 70; u = eio((lt - i * 0.25) / (dur * 0.75)) * (1 - 0.18 * i)
        ctx.new_sub_path(); ctx.arc(CX, CY, r, 0, 6.283); ctx.set_line_width(26); ctx.set_source_rgba(*P["a2"], 0.08); ctx.stroke()
        ctx.new_sub_path(); ctx.arc(CX, CY, r, -math.pi / 2, -math.pi / 2 + 6.283 * u); ctx.set_line_width(26)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_source_rgba(*(P["a1"] if i % 2 == 0 else P["a2"]), 1); ctx.stroke()
    n, lab = sp["num"]
    u0 = eio(lt / (dur * 0.75))
    digits = "".join(ch for ch in n if ch.isdigit())
    if digits and n.replace(",", "").lstrip("$").isdigit():
        val = int(int(n.replace(",", "").lstrip("$")) * u0); shown = ("$" if n.startswith("$") else "") + f"{val:,}"
    else: shown = n
    txt(ctx, shown, CX, CY + 40, fit(ctx, shown, 360, 120), P["a2"])
    txt(ctx, lab, CX, CY + 100, 30, P["a1"], spacing=4)

def st_chart(ctx, lt, dur, sp):
    P = sp["pal"]; v = sp["v"] % 2; r = np.random.default_rng(sp["seed"])
    x0, x1, y0, y1 = 150, 930, 1450, 720
    stroke(ctx, [(x0, y1), (x0, y0), (x1, y0)], P["a2"], 0.3, 3)
    u = eio(lt / (dur * 0.8))
    if v == 0:
        n = 60; vals = np.cumsum(r.normal(1, 1.6, n)); vals = (vals - vals.min()) / (np.ptp(vals) + 1e-6)
        m = max(2, int(n * u)); pts = [(x0 + (x1 - x0) * i / (n - 1), y0 - 40 - (y0 - y1 - 60) * vals[i]) for i in range(m)]
        ctx.move_to(pts[0][0], y0)
        for p in pts: ctx.line_to(*p)
        ctx.line_to(pts[-1][0], y0); ctx.close_path()
        g = cairo.LinearGradient(0, y1, 0, y0); g.add_color_stop_rgba(0, *P["a1"], 0.35); g.add_color_stop_rgba(1, *P["a1"], 0); ctx.set_source(g); ctx.fill()
        stroke(ctx, pts, P["a1"], 1, 7); ctx.arc(*pts[-1], 14, 0, 6.283); ctx.set_source_rgba(*P["a2"], 1); ctx.fill()
        txt(ctx, f"+{int(vals[m - 1] * 400)}%", pts[-1][0] - 40, pts[-1][1] - 40, 46, P["a2"], anchor="r")
    else:
        labels = ["YOU", "AVG", "TOP 1%"] if sp["seed"] % 2 else ["MON", "TUE", "WED", "THU", "FRI"]
        n = len(labels); bw = (x1 - x0) / n * 0.55
        hs = r.uniform(0.25, 1, n); hs[-1] = 1.0 if n == 3 else hs[-1]
        for i, lab in enumerate(labels):
            h = (y0 - y1 - 60) * hs[i] * eio((lt - i * 0.2) / 1.2)
            x = x0 + (x1 - x0) * (i + 0.5) / n - bw / 2
            rr(ctx, x, y0 - h, bw, h + 1, 14); ctx.set_source_rgba(*(P["a1"] if i == n - 1 else P["a2"]), 0.9 if i == n - 1 else 0.35); ctx.fill()
            txt(ctx, lab, x + bw / 2, y0 + 50, 30, P["a2"], 0.8)
    txt(ctx, sp["word"], CX, 680, fit(ctx, sp["word"], 800, 60), P["a2"], spacing=4)

def solid(kind):
    if kind == "cube":
        V = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        E = [(a, b) for a in range(8) for b in range(a + 1, 8) if sum(1 for i in range(3) if V[a][i] != V[b][i]) == 1]; return V, E
    if kind == "octa":
        V = [(1.4, 0, 0), (-1.4, 0, 0), (0, 1.4, 0), (0, -1.4, 0), (0, 0, 1.4), (0, 0, -1.4)]
        E = [(a, b) for a in range(6) for b in range(a + 1, 6) if a // 2 != b // 2]; return V, E
    if kind == "pyramid":
        V = [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1), (0, -1.3, 0)]
        E = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 4), (1, 4), (2, 4), (3, 4)]; return V, E
    if kind == "sphere":
        V = []; E = []
        for i in range(1, 8):
            th = i / 8 * math.pi
            for j in range(16):
                ph = j / 16 * 2 * math.pi; V.append((1.3 * math.sin(th) * math.cos(ph), 1.3 * math.cos(th), 1.3 * math.sin(th) * math.sin(ph)))
        for i in range(7):
            for j in range(16):
                a = i * 16 + j; E.append((a, i * 16 + (j + 1) % 16))
                if i < 6: E.append((a, a + 16))
        return V, E
    V = []; E = []  # torus
    for i in range(18):
        a = i / 18 * 6.283
        for j in range(10):
            b = j / 10 * 6.283; R, r = 1.1, 0.42
            V.append(((R + r * math.cos(b)) * math.cos(a), r * math.sin(b), (R + r * math.cos(b)) * math.sin(a)))
    for i in range(18):
        for j in range(10):
            a = i * 10 + j; E.append((a, i * 10 + (j + 1) % 10)); E.append((a, ((i + 1) % 18) * 10 + j))
    return V, E
SOLIDS = ["cube", "octa", "pyramid", "sphere", "torus"]
def st_wire3d(ctx, lt, dur, sp):
    P = sp["pal"]; V, E = solid(SOLIDS[sp["v"] % 5])
    ay = lt * 0.9 + sp["seed"] % 7; ax = 0.5 + 0.3 * math.sin(lt * 0.6)
    sc = 230 * eo(lt / 0.8)
    pr = []
    for x, y, z in V:
        x, z = x * math.cos(ay) - z * math.sin(ay), x * math.sin(ay) + z * math.cos(ay)
        y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
        f = 4 / (4 + z); pr.append((CX + x * sc * f, CY - 60 + y * sc * f, z))
    for a, b in E:
        d = (pr[a][2] + pr[b][2]) / 2; al = clamp(0.25 + 0.75 * (1.6 - d) / 3.2)
        stroke(ctx, [pr[a][:2], pr[b][:2]], P["a1"], al, 4)
    for x, y, z in pr:
        ctx.arc(x, y, 5, 0, 6.283); ctx.set_source_rgba(*P["a2"], clamp(0.3 + 0.7 * (1.6 - z) / 3.2)); ctx.fill()
    ctx.save(); ctx.translate(CX, CY + 330); ctx.scale(1, 0.2); ctx.arc(0, 0, 260, 0, 6.283); ctx.restore()
    ctx.set_source_rgba(*P["a1"], 0.12); ctx.fill()
    txt(ctx, sp["word"], CX, CY + 470, fit(ctx, sp["word"], 800, 80), P["a2"], eo((lt - 0.6) / 0.5), spacing=6)

def st_iso(ctx, lt, dur, sp):
    P = sp["pal"]; r = np.random.default_rng(sp["seed"]); n = 5; s = 62
    hs = r.integers(1, 7, (n, n)) if sp["v"] % 2 == 0 else np.array([[max(1, 8 - (i + j)) for j in range(n)] for i in range(n)])
    def iso(i, j, k): return (CX + (i - j) * s, CY + 120 + (i + j) * s * 0.55 - k * s * 0.9 - n * s * 0.4)
    order = sorted([(i, j) for i in range(n) for j in range(n)], key=lambda q: q[0] + q[1])
    for idx, (i, j) in enumerate(order):
        h = hs[i, j] * eio((lt - idx * 0.06) / 0.6)
        if h <= 0.01: continue
        top = [iso(i, j, h), iso(i + 1, j, h), iso(i + 1, j + 1, h), iso(i, j + 1, h)]
        left = [iso(i, j + 1, 0), iso(i + 1, j + 1, 0), iso(i + 1, j + 1, h), iso(i, j + 1, h)]
        right = [iso(i + 1, j, 0), iso(i + 1, j + 1, 0), iso(i + 1, j + 1, h), iso(i + 1, j, h)]
        for face, shade in ((left, 0.35), (right, 0.55), (top, 1.0)):
            ctx.move_to(*face[0])
            for p in face[1:]: ctx.line_to(*p)
            ctx.close_path(); ctx.set_source_rgba(*[c * shade * 0.5 + 0.02 for c in P["a1"]], 1); ctx.fill_preserve()
            ctx.set_line_width(2); ctx.set_source_rgba(*P["a1"], 0.9); ctx.stroke()
        if lt > 1.5 and (i * 3 + j) % 4 == 0:
            for k in range(int(h)):
                c = iso(i + 1, j + 0.5, k + 0.5); ctx.rectangle(c[0] - 4, c[1] - 6, 8, 12); ctx.set_source_rgba(*P["a2"], 0.9); ctx.fill()
    txt(ctx, sp["word"], CX, CY + 470, fit(ctx, sp["word"], 800, 80), P["a2"], eo((lt - 1.0) / 0.5), spacing=6)

def st_horizon(ctx, lt, dur, sp):
    P = sp["pal"]; r = np.random.default_rng(sp["seed"])
    sy = lerp(1300, 900, eio(lt / dur)) if sp["v"] % 2 == 0 else 980
    g = cairo.RadialGradient(CX, sy, 10, CX, sy, 500); g.add_color_stop_rgba(0, *P["a1"], 0.5); g.add_color_stop_rgba(1, *P["a1"], 0)
    ctx.set_source(g); ctx.paint()
    ctx.arc(CX, sy, 120, 0, 6.283); ctx.set_source_rgba(*P["a1"], 1); ctx.fill()
    for li in range(4):
        ph = r.uniform(0, 6, 3); base = 1150 + li * 110; off = lt * (10 + li * 25)
        ctx.move_to(0, H)
        for x in range(0, W + 21, 20):
            xx = x + off
            y = base - 90 * (0.5 + 0.5 * math.sin(xx / 210 + ph[0])) - 50 * math.sin(xx / 97 + ph[1]) - 25 * math.sin(xx / 43 + ph[2])
            ctx.line_to(x, y)
        ctx.line_to(W, H); ctx.close_path()
        k = 0.12 + li * 0.05; ctx.set_source_rgba(*[c * k for c in P["a1"]], 1); ctx.fill()
    if sp["v"] >= 2:
        for i in range(12):
            x = CX + (i - 6) * 70 + ((lt * 40) % 70); y = 760 + 30 * math.sin(i)
            stroke(ctx, [(x - 12, y), (x, y + 8), (x + 12, y)], P["a2"], 0.6, 3)
    txt(ctx, sp["word"], CX, 1700, fit(ctx, sp["word"], 800, 70), P["a2"], eo((lt - 0.8) / 0.5), spacing=8)

def st_orbit(ctx, lt, dur, sp):
    P = sp["pal"]; labs = ["SLEEP", "GYM", "READ", "WORK", "DIET", "FOCUS"]
    ctx.arc(CX, CY, 70 + 6 * math.sin(lt * 4), 0, 6.283); ctx.set_source_rgba(*P["a1"], 1); ctx.fill()
    wd = sp["word"].split()[0]; txt(ctx, wd, CX, CY + 10, min(30, fit(ctx, wd, 115, 30)), (0.05, 0.05, 0.05))
    for i in range(3 + sp["v"]):
        R = 170 + i * 85; ctx.save(); ctx.translate(CX, CY); ctx.scale(1, 0.55 if sp["v"] % 2 else 1)
        ctx.arc(0, 0, R, 0, 6.283); ctx.restore(); ctx.set_line_width(2); ctx.set_source_rgba(*P["a2"], 0.25); ctx.stroke()
        a = lt * (0.9 - i * 0.15) + i * 2.1; yk = 0.55 if sp["v"] % 2 else 1
        x, y = CX + R * math.cos(a), CY + R * math.sin(a) * yk
        ctx.arc(x, y, 22, 0, 6.283); ctx.set_source_rgba(*P["a2"], 1); ctx.fill()
        txt(ctx, labs[i % 6], x, y - 36, 24, P["a2"], 0.9)

def st_dotwave(ctx, lt, dur, sp):
    P = sp["pal"]; n = 15; gap = 60; v = sp["v"]
    for i in range(n):
        for j in range(n + 6):
            x = CX + (i - n / 2 + 0.5) * gap; y = CY + (j - (n + 6) / 2 + 0.5) * gap
            d = math.hypot(x - CX, y - CY)
            if v == 0: h = math.sin(d / 60 - lt * 4)
            elif v == 1: h = math.sin(x / 80 + lt * 3) * math.cos(y / 90 - lt * 2)
            elif v == 2: h = 1 if (abs(x - CX) < (y - CY + 300) * 0.6 and y - CY > -300 + 600 * (1 - eio(lt / 1.5))) and y < CY + 300 else -0.6
            else: h = math.sin(lt * 5 - (y - CY) / 70)
            r = 6 + 9 * (h + 1) / 2
            ctx.arc(x, y, r, 0, 6.283); ctx.set_source_rgba(*(P["a1"] if h > 0.3 else P["a2"]), 0.35 + 0.6 * (h + 1) / 2); ctx.fill()

def st_tunnel(ctx, lt, dur, sp):
    P = sp["pal"]; sq = sp["v"] % 2 == 0
    for k in range(14):
        z = ((k / 14) + lt * 0.35) % 1; s = 40 + 1200 * z ** 2.2; a = clamp(z * 1.2) * (1 - z) * 2
        ctx.save(); ctx.translate(CX, CY); ctx.rotate(lt * 0.2 + k * 0.05)
        if sq: ctx.rectangle(-s / 2, -s / 2, s, s)
        else: ctx.arc(0, 0, s / 2, 0, 6.283)
        ctx.restore(); ctx.set_line_width(3 + 6 * z); ctx.set_source_rgba(*(P["a1"] if k % 3 == 0 else P["a2"]), a); ctx.stroke()
    sz = fit(ctx, sp["word"], 700, 110) * (0.6 + 0.4 * eo(lt / 0.8))
    txt(ctx, sp["word"], CX, CY + sz * 0.35, sz, P["a2"])

def st_split(ctx, lt, dur, sp):
    P = sp["pal"]; r = np.random.default_rng(sp["seed"])
    pairs = [("THEM", "YOU"), ("EXCUSES", "RESULTS"), ("WISHING", "WORKING"), ("SPENDING", "INVESTING"), ("SCROLLING", "BUILDING")]
    L, R = pairs[sp["seed"] % len(pairs)]
    stroke(ctx, [(CX, 700), (CX, 1550)], P["a2"], 0.3, 3)
    txt(ctx, L, 290, 760, 44, P["a2"], 0.5); txt(ctx, R, 790, 760, 44, P["a1"])
    icons = list(ICONS); il = icons[(sp["seed"] * 7) % len(icons)]
    draw_icon(ctx, "phone" if L in ("SCROLLING", "THEM") else il, 3.2, eio(lt / 1.2), (0.5, 0.5, 0.52), 6, 290, 980)
    draw_icon(ctx, sp["icon"], 3.2, eio((lt - 0.3) / 1.2), P["a1"], 7, 790, 980)
    u = eio((lt - 0.6) / 1.6)
    for side, x, val, col in ((0, 290, r.integers(5, 30), (0.5, 0.5, 0.52)), (1, 790, r.integers(80, 100), P["a1"])):
        rr(ctx, x - 160, 1260, 320, 22, 11); ctx.set_source_rgba(*P["a2"], 0.12); ctx.fill()
        rr(ctx, x - 160, 1260, max(22, 320 * val / 100 * u), 22, 11); ctx.set_source_rgba(*col, 1); ctx.fill()
        txt(ctx, f"{int(val * u)}%", x, 1360, 64, col)

def st_timeline(ctx, lt, dur, sp):
    P = sp["pal"]; ms = [("DAY 1", "START"), ("DAY 30", "HABIT"), ("DAY 90", "RESULTS"), ("DAY 365", "NEW YOU")]
    y = CY; x0, x1 = 140, 940
    stroke(ctx, [(x0, y), (x1, y)], P["a2"], 0.2, 6)
    u = eio(lt / (dur * 0.85)); stroke(ctx, [(x0, y), (lerp(x0, x1, u), y)], P["a1"], 1, 6)
    for i, (a, b) in enumerate(ms):
        x = lerp(x0, x1, i / 3); on = u >= i / 3 - 0.001
        ctx.arc(x, y, 22 if on else 14, 0, 6.283); ctx.set_source_rgba(*(P["a1"] if on else P["a2"]), 1 if on else 0.3); ctx.fill()
        up = i % 2 == 0
        txt(ctx, a, x, y + (-60 if up else 90), 36, P["a2"] if on else (0.4, 0.4, 0.4))
        txt(ctx, b, x, y + (-110 if up else 135), 26, P["a1"], 1 if on else 0.2)
    ctx.arc(lerp(x0, x1, u), y, 30 + 6 * math.sin(lt * 6), 0, 6.283); ctx.set_source_rgba(*P["a1"], 0.3); ctx.fill()
    txt(ctx, sp["word"], CX, CY + 400, fit(ctx, sp["word"], 800, 70), P["a2"], spacing=6)

def st_checklist(ctx, lt, dur, sp):
    P = sp["pal"]; lists = [["WAKE UP 5 AM", "COLD SHOWER", "TRAIN", "READ 10 PAGES", "DEEP WORK 4H"], ["NO PHONE 1H", "JOURNAL", "WALK 10K", "EAT CLEAN", "SLEEP 10 PM"],
                            ["SAVE 20%", "INVEST", "LEARN A SKILL", "BUILD", "REPEAT"]]
    items = lists[sp["seed"] % 3]
    x, y, w, h = 160, 680, 760, 760
    rr(ctx, x, y, w, h, 34); ctx.set_source_rgba(*P["a2"], 0.05); ctx.fill_preserve(); ctx.set_line_width(3); ctx.set_source_rgba(*P["a2"], 0.25); ctx.stroke()
    txt(ctx, "TODAY", x + 60, y + 95, 40, P["a1"], anchor="l", spacing=6)
    for i, it in enumerate(items):
        yy = y + 190 + i * 115; done = eo((lt - 0.4 - i * 0.4) / 0.3)
        rr(ctx, x + 60, yy - 36, 48, 48, 12); ctx.set_line_width(4); ctx.set_source_rgba(*P["a2"], 0.6); ctx.stroke()
        if done > 0:
            rr(ctx, x + 60, yy - 36, 48, 48, 12); ctx.set_source_rgba(*P["a1"], done); ctx.fill()
            stroke(ctx, [(x + 72, yy - 12), (x + 82, yy), (x + 98, yy - 24)][:2 + (done > 0.5)], (0.05, 0.05, 0.05), done, 6)
        txt(ctx, it, x + 140, yy, 40, P["a2"], 1 - 0.5 * done, anchor="l")
        if done > 0: stroke(ctx, [(x + 136, yy - 13), (x + 136 + 480 * done, yy - 13)], P["a1"], 0.8, 4)
    n = sum(1 for i in range(5) if lt > 0.7 + i * 0.4)
    txt(ctx, f"{n}/5", x + w - 60, y + 95, 40, P["a2"], anchor="r")

def st_phone(ctx, lt, dur, sp):
    P = sp["pal"]; x, y, w, h = 300, 620, 480, 960
    rr(ctx, x, y, w, h, 60); ctx.set_source_rgba(0.03, 0.03, 0.04, 1); ctx.fill_preserve(); ctx.set_line_width(6); ctx.set_source_rgba(*P["a2"], 0.8); ctx.stroke()
    rr(ctx, x + w / 2 - 60, y + 22, 120, 30, 15); ctx.set_source_rgba(*P["a2"], 0.25); ctx.fill()
    if sp["v"] % 2 == 0:
        bal = int(lerp(2140, 48920, eio(lt / (dur * 0.8))))
        txt(ctx, "BALANCE", x + w / 2, y + 160, 26, P["a2"], 0.6, spacing=4); txt(ctx, f"${bal:,}", x + w / 2, y + 240, 70, P["a1"])
        for i in range(int(lt / 0.45)):
            if i > 6: break
            yy = y + 320 + i * 86; a = eo((lt - i * 0.45) / 0.2)
            rr(ctx, x + 30, yy, w - 60, 70, 18); ctx.set_source_rgba(*P["a2"], 0.08 * a); ctx.fill()
            txt(ctx, ["STRIPE", "SHOPIFY", "DIVIDEND", "CLIENT", "STRIPE", "YOUTUBE", "AFFILIATE"][i], x + 55, yy + 45, 26, P["a2"], a, anchor="l")
            txt(ctx, f"+${[49, 120, 37, 900, 97, 212, 64][i]}", x + w - 55, yy + 45, 28, P["a1"], a, anchor="r")
    else:
        sec = int(lt * 400) % 3600; txt(ctx, "FOCUS MODE", x + w / 2, y + 180, 34, P["a1"], spacing=5)
        ctx.new_sub_path(); ctx.arc(x + w / 2, y + 470, 160, -math.pi / 2, -math.pi / 2 + 6.283 * (lt / dur)); ctx.set_line_width(16); ctx.set_source_rgba(*P["a1"], 1); ctx.stroke()
        txt(ctx, f"{sec // 60:02d}:{sec % 60:02d}", x + w / 2, y + 495, 70, P["a2"])
        txt(ctx, "NOTIFICATIONS SILENCED", x + w / 2, y + 760, 22, P["a2"], 0.6, spacing=2)

STYLES = {"particles": st_particles, "icon_draw": st_icon_draw, "liquid_fill": st_liquid, "kinetic_type": st_kinetic, "progress_rings": st_rings,
          "chart": st_chart, "wire_3d": st_wire3d, "iso_city": st_iso, "horizon": st_horizon, "orbit": st_orbit, "dot_wave": st_dotwave,
          "tunnel": st_tunnel, "split_compare": st_split, "timeline": st_timeline, "checklist": st_checklist, "phone_ui": st_phone}

def make_specs(n=1000, seed=2026):
    r = random.Random(seed); out = []; seen = set(); styles = list(STYLES); icons = list(ICONS); pals = list(PAL)
    i = 0
    while len(out) < n:
        st = styles[i % len(styles)]; i += 1
        for _ in range(50):
            ic = r.choice(icons); w = r.choice(WORDS + [ICON_WORD[ic]] * 3); pl = r.choice(pals); v = r.randrange(4); num = r.choice(NUMS)
            k = (st, ic, w, pl, v, num)
            if k not in seen: seen.add(k); break
        out.append(dict(id=len(out) + 1, style=st, icon=ic, word=w, pal_name=pl, pal=PAL[pl], v=v, num=num, seed=r.randrange(10 ** 6)))
    return out

# ---------------- clean renderer ----------------
def render_clean(items, out_path=None, stills=(), test=False, music=None):
    """items: list of dict(spec, dur, cap=None)"""
    starts = []; t = 0
    for it in items: starts.append(t); t += it["dur"]
    total = t; nf = int(round(total * FPS))
    mk = lambda: np.zeros((H, W, 4), np.uint8)
    def surf(a): return cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4)
    layer = mk(); ls = surf(layer); lc = cairo.Context(ls); out = mk(); osf = surf(out); oc = cairo.Context(osf)
    ff = None
    if not test:
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", out_path], stdin=subprocess.PIPE)
    bgc = {}; res = {}
    frames = [s for s in stills] if test else range(nf)
    for f in frames:
        tm = f / FPS; si = max(i for i, s in enumerate(starts) if s <= tm + 1e-9)
        it = items[si]; sp = it["spec"]; lt = tm - starts[si]; dur = it["dur"]; P = sp["pal"]
        if sp["pal_name"] not in bgc:
            b = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(b)
            g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *P["bg"][0]); g.add_color_stop_rgb(0.6, *P["bg"][1]); g.add_color_stop_rgb(1, *P["bg"][0])
            c.set_source(g); c.paint()
            v = cairo.RadialGradient(W / 2, CY, 300, W / 2, CY, 1200); v.add_color_stop_rgba(0, 0, 0, 0, 0); v.add_color_stop_rgba(1, 0, 0, 0, 0.6); c.set_source(v); c.paint()
            b.flush(); bgc[sp["pal_name"]] = np.ndarray((H, W, 4), np.uint8, b.get_data()).copy()
        out[:] = bgc[sp["pal_name"]]
        lc.set_operator(cairo.OPERATOR_CLEAR); lc.paint(); lc.set_operator(cairo.OPERATOR_OVER)
        t0 = it.get("t0", 0); STYLES[sp["style"]](lc, lt + t0, dur + t0, sp); ls.flush()
        sm = cv2.resize(layer, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        cv2.addWeighted(out, 1, cv2.resize(cv2.GaussianBlur(sm, (0, 0), 6), (W, H)), 0.55, 0, dst=out)
        # alpha-composite crisp layer
        osf.mark_dirty(); oc.set_source_surface(ls); oc.paint(); osf.flush()
        sc = 1.0 + 0.035 * (lt / dur) + 0.04 * math.exp(-lt * 10)
        M = cv2.getRotationMatrix2D((W / 2, CY), 0, sc); cv2.warpAffine(out, M, (W, H), dst=out, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        osf.mark_dirty()
        if it.get("cap"): caption(oc, it["cap"], lt + it.get("cap_t0", 0), P["a1"])
        if it.get("tag"):
            oc.select_font_face("Montserrat", 0, 1); oc.set_font_size(30); e = oc.text_extents(it["tag"])
            oc.move_to(W / 2 - e[4] / 2, 1800); oc.set_source_rgba(1, 1, 1, 0.45); oc.show_text(it["tag"])
        osf.flush(); out[..., 3] = 255
        if test: res[f] = out.copy()
        else: ff.stdin.write(out.tobytes())
    if ff: ff.stdin.close(); ff.wait()
    if music and not test: make_music(total, starts, music, np.random.default_rng(1))
    return res
