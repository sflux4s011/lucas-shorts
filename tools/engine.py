"""Glowing stick-figure short-form animation engine (1080x1920)."""
import cairocffi as cairo, subprocess, math, os, numpy as np, wave, cv2

W, H, FPS = 1080, 1920, 30
BPM = 90; B = 60 / BPM
FY = 1385
U = 5.0
RED = (1.0, 0.27, 0.36); GOLD = (1.0, 0.76, 0.2); GREEN = (0.25, 0.95, 0.55)
BLUE = (0.35, 0.75, 1.0); WHITE = (1, 1, 1); GREY = (0.45, 0.45, 0.47); DIM = (0.25, 0.25, 0.27)
NEUTRAL = (0.6, 0.6, 0.65)

def eo(x):
    x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def eio(x):
    x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u
def clamp(x, a=0, b=1): return min(max(x, a), b)

# ---------- figure (units; origin = floor point under figure; y down) ----------
LT, LTH, LSH, LUA, LFA, HR = 30, 21, 21, 16, 15, 8.5

def ik(a, b, L1, L2, bend):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(min(math.hypot(dx, dy), L1 + L2 - 1e-3), 1e-3)
    x = (L1 * L1 - L2 * L2 + d * d) / (2 * d); y = math.sqrt(max(L1 * L1 - x * x, 0)) * bend
    ux, uy = dx / d, dy / d
    return (a[0] + ux * x - uy * y, a[1] + uy * x + ux * y)

def reach(a, b, L):  # clamp target b to within L of a
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy)
    if d <= L: return b
    return (a[0] + dx / d * L, a[1] + dy / d * L)

def pose(hip, torso, lh, rh, lf, rf, face=1):
    """torso: degrees from vertical (+ leans toward +x). hands/feet: targets."""
    t = math.radians(torso)
    up = (math.sin(t), -math.cos(t))
    neck = (hip[0] + up[0] * LT, hip[1] + up[1] * LT)
    head = (neck[0] + up[0] * (HR + 1.5), neck[1] + up[1] * (HR + 1.5))
    J = {"hip": hip, "neck": neck, "head": head}
    for s, h in (("l", lh), ("r", rh)):
        h = reach(neck, h, LUA + LFA - 0.01)
        J[s + "e"] = ik(neck, h, LUA, LFA, face); J[s + "h"] = h
    for s, f in (("l", lf), ("r", rf)):
        f = reach(hip, f, LTH + LSH - 0.01)
        J[s + "k"] = ik(hip, f, LTH, LSH, -face); J[s + "f"] = f
    return J

def stand(arms=0.0, face=1):
    return pose((0, -41.5), 0, (-5 - arms, -30 - arms * 2), (5 + arms, -30 - arms * 2), (-5, 0), (5, 0), face)
def arms_up(u=1.0):
    return pose((0, -41.5), 0, (lerp(-5, -12, u), lerp(-30, -95, u)), (lerp(5, 12, u), lerp(-30, -95, u)), (-6, 0), (6, 0))
def walk(ph, face=1, stride=13, lift=6):
    s = math.sin(ph); c = math.cos(ph)
    lf = (face * stride * s, -lift * max(0, c)); rf = (-face * stride * s, -lift * max(0, -c))
    hy = -40.5 + 1.2 * abs(c)
    lh = (-face * 9 * s + face * 3, hy - 4); rh = (face * 9 * s + face * 3, hy - 4)
    return pose((0, hy), 4 * face, lh, rh, lf, rf, face)
def run(ph, face=1):
    s = math.sin(ph); c = math.cos(ph)
    lf = (face * 19 * s, -13 * max(0, c)); rf = (-face * 19 * s, -13 * max(0, -c))
    hy = -38 + 3 * abs(c)
    lh = (face * (-12 * s + 6), hy - 22 - 4 * s); rh = (face * (12 * s + 6), hy - 22 + 4 * s)
    return pose((0, hy), 14 * face, lh, rh, lf, rf, face)
def sit_chair(face=1, lh=None, rh=None, lean=-4):
    hip = (0, -LSH - 1)
    return pose(hip, lean * face, lh or (face * 14, -50), rh or (face * 16, -48), (face * 21, 0), (face * 23, 0), face)
def mixJ(A, Bj, u): return {k: (lerp(A[k][0], Bj[k][0], u), lerp(A[k][1], Bj[k][1], u)) for k in A}
def place(J, ox, oy, s=U): return {k: (ox + p[0] * s, oy + p[1] * s) for k, p in J.items()}

def draw_fig(ctx, J, col=WHITE, alpha=1.0, s=U, lw=2.6):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(lw * s); ctx.set_source_rgba(*col, alpha)
    for chain in (("lh", "le", "neck", "re", "rh"), ("lf", "lk", "hip", "rk", "rf"), ("hip", "neck")):
        ctx.move_to(*J[chain[0]])
        for c in chain[1:]: ctx.line_to(*J[c])
        ctx.stroke()
    ctx.arc(*J["head"], HR * s, 0, 2 * math.pi); ctx.fill()

def fig(ctx, J, x, y=FY, s=U, col=WHITE, alpha=1.0):
    P = place(J, x, y, s); draw_fig(ctx, P, col, alpha, s); return P

# ---------- drawing helpers ----------
def text(ctx, s, x, y, size, col=WHITE, alpha=1, anchor="c", bold=True, font="Montserrat"):
    ctx.select_font_face(font, 0, 1 if bold else 0)
    ctx.set_font_size(size); e = ctx.text_extents(s)
    ox = {"c": -e[4] / 2, "l": 0, "r": -e[4]}[anchor]
    ctx.move_to(x + ox, y); ctx.set_source_rgba(*col, alpha); ctx.show_text(s)
    return e[4]
def line(ctx, pts, col=WHITE, a=1, lw=6, close=False, dash=None):
    ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if dash: ctx.set_dash(dash)
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    if close: ctx.close_path()
    ctx.set_source_rgba(*col, a); ctx.stroke()
    if dash: ctx.set_dash([])
def fill_poly(ctx, pts, col=WHITE, a=1):
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.close_path(); ctx.set_source_rgba(*col, a); ctx.fill()
def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()
def box(ctx, x, y, w, h, r=10, col=WHITE, a=1, lw=6, fill=None):
    rrect(ctx, x, y, w, h, r)
    if fill: ctx.set_source_rgba(*fill); ctx.fill_preserve()
    ctx.set_line_width(lw); ctx.set_source_rgba(*col, a); ctx.stroke()
def circle(ctx, x, y, r, col=WHITE, a=1, lw=6, fill=False):
    ctx.new_sub_path(); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.set_source_rgba(*col, a)
    if fill: ctx.fill()
    else: ctx.set_line_width(lw); ctx.stroke()
def bubble(ctx, s, x, y, a=1, size=30, col=WHITE):
    ctx.select_font_face("Montserrat", 0, 1); ctx.set_font_size(size)
    w = ctx.text_extents(s)[4] + 36
    box(ctx, x - w / 2, y - size - 16, w, size + 34, 14, col, a, 5)
    text(ctx, s, x, y, size, col, a)
def pill(ctx, s, x, y, col, a=1, size=30):
    ctx.select_font_face("Montserrat", 0, 1); ctx.set_font_size(size)
    w = ctx.text_extents(s)[4] + 40
    box(ctx, x - w / 2, y - size - 14, w, size + 30, (size + 30) / 2, col, a, 5)
    text(ctx, s, x, y, size, col, a)

# ---------- caption ----------
def caption(ctx, lines, lt, acc, y=370, maxw=900, maxsize=112):
    wi = 0; sizes = []
    for ln in lines:
        ctx.select_font_face("Montserrat", 0, 1); ctx.set_font_size(100)
        w100 = ctx.text_extents(ln.replace("*", ""))[4]
        sizes.append(min(maxsize, 100 * maxw / max(w100, 1)))
    for ln, size in zip(lines, sizes):
        words = ln.split(" ")
        ctx.set_font_size(size)
        sp = ctx.text_extents(" ")[4]
        ws = [ctx.text_extents(w.strip("*"))[4] for w in words]
        x = W / 2 - (sum(ws) + sp * (len(ws) - 1)) / 2
        for w, wd in zip(words, ws):
            p = eo((lt - wi * 0.12) / 0.2)
            if p > 0:
                a = w.startswith("*") and len(w) > 1; col = acc if a else WHITE
                ctx.save()
                ctx.translate(x + wd / 2, y - size * 0.35); s = 1.18 - 0.18 * p; ctx.scale(s, s)
                ctx.move_to(-wd / 2, size * 0.35); ctx.set_source_rgba(*col, p); ctx.show_text(w.strip("*"))
                if a:
                    u = eo((lt - wi * 0.12 - 0.15) / 0.3)
                    ctx.rectangle(-wd / 2, size * 0.35 + 16, wd * u, 8); ctx.fill()
                ctx.restore()
            x += wd + sp; wi += 1
        y += size * 1.08

# ---------- render pipeline ----------
def render(shots, out_path, stills=(), test=False, music=None, seed=3):
    """shots: list of dict(dur, cap, tint, fn, acc=None, kw={})"""
    starts = []; t = 0
    for s in shots: starts.append(t); t += s["dur"]
    total = t; nf = int(round(total * FPS))
    rng = np.random.default_rng(seed)
    NP = 110; px = rng.uniform(0, W, NP); py = rng.uniform(0, H, NP); pr = rng.uniform(1, 3.5, NP); pa = rng.uniform(0.08, 0.4, NP); pz = rng.uniform(0.4, 1.6, NP)
    mk = lambda: np.zeros((H, W, 4), np.uint8)
    def surf(a): return cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4)
    layer = mk(); ls = surf(layer); lc = cairo.Context(ls)
    out = mk(); osf = surf(out); oc = cairo.Context(osf)
    capl = mk(); cs = surf(capl); cc = cairo.Context(cs)
    prev = mk()
    ys = np.arange(H, dtype=np.float32)
    col = (np.clip(1 - (ys - FY) / 330, 0, 1) * (ys > FY) * 0.24 * 255).astype(np.uint8)
    fade = np.ascontiguousarray(np.broadcast_to(col[:, None, None], (H, W, 4)))
    grain = [np.ascontiguousarray(np.repeat(rng.integers(0, 9, (H, W, 1), dtype=np.uint8), 4, axis=2)) for _ in range(4)]
    ff = None
    if not test:
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out_path], stdin=subprocess.PIPE)
    bgc = {}; last_si = -1
    for f in range(nf):
        if test and f not in stills: continue
        tm = f / FPS
        si = max(i for i, s in enumerate(starts) if s <= tm + 1e-9)
        sh = shots[si]; lt = tm - starts[si]; dur = sh["dur"]; tint = sh["tint"]; kw = sh.get("kw", {})
        floor = sh.get("floor", True)
        key = (tint, floor)
        if key not in bgc:
            b = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(b)
            c.set_source_rgb(0.03, 0.03, 0.035); c.paint()
            r = cairo.RadialGradient(W / 2, FY - 380, 50, W / 2, FY - 380, 1050)
            r.add_color_stop_rgba(0, *tint, 0.16); r.add_color_stop_rgba(1, 0, 0, 0, 0); c.set_source(r); c.paint()
            # spotlight cone
            g = cairo.LinearGradient(0, 0, 0, FY)
            g.add_color_stop_rgba(0, *tint, 0.07); g.add_color_stop_rgba(1, *tint, 0.03)
            c.move_to(W / 2 - 70, -10); c.line_to(W / 2 + 70, -10); c.line_to(W / 2 + 460, FY); c.line_to(W / 2 - 460, FY); c.close_path()
            c.set_source(g); c.fill()
            if floor:
                fg = cairo.RadialGradient(W / 2, FY, 10, W / 2, FY, 520)
                fg.add_color_stop_rgba(0, *tint, 0.22); fg.add_color_stop_rgba(1, 0, 0, 0, 0)
                c.save(); c.translate(0, FY); c.scale(1, 0.18); c.translate(0, -FY); c.set_source(fg); c.paint(); c.restore()
                line(c, [(0, FY), (W, FY)], col=(0.6, 0.6, 0.65), a=0.4, lw=2)
            v = cairo.RadialGradient(W / 2, H * 0.45, 500, W / 2, H * 0.45, 1250)
            v.add_color_stop_rgba(0, 0, 0, 0, 0); v.add_color_stop_rgba(1, 0, 0, 0, 0.75); c.set_source(v); c.paint()
            b.flush(); bgc[key] = np.ndarray((H, W, 4), np.uint8, b.get_data()).copy()
        out[:] = bgc[key]
        # ---- scene layer ----
        lc.set_operator(cairo.OPERATOR_CLEAR); lc.paint(); lc.set_operator(cairo.OPERATOR_OVER)
        sh["fn"](lc, lt, dur, False, **kw)
        # spark burst on cut
        if lt < 0.6:
            u = lt / 0.6
            for i in range(18):
                a = i / 18 * 2 * math.pi + si
                r1 = 80 + 620 * eo(u); r2 = r1 + 60 * (1 - u)
                cx, cy = W / 2, FY - 420
                lc.move_to(cx + r1 * math.cos(a), cy + r1 * math.sin(a)); lc.line_to(cx + r2 * math.cos(a), cy + r2 * math.sin(a))
                lc.set_line_width(4); lc.set_source_rgba(*tint, 0.7 * (1 - u)); lc.stroke()
        for j in range(NP):
            yy = (py[j] - 18 * pz[j] * tm) % H; xx = px[j] + 10 * math.sin(tm * 0.6 + j)
            lc.arc(xx, yy, pr[j] * pz[j], 0, 2 * math.pi); lc.set_source_rgba(1, 1, 1, pa[j] * (0.7 + 0.3 * math.sin(tm * 3 + j))); lc.fill()
        ls.flush()
        # motion trails
        if si == last_si and not test:
            cv2.max(layer, cv2.convertScaleAbs(prev, alpha=0.3), dst=layer)
        prev[:] = layer; last_si = si
        bp = (tm % B) / B; pulse = math.exp(-bp * 5)
        small = cv2.resize(layer, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        g1 = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (W, H))
        g2 = cv2.resize(cv2.GaussianBlur(small, (0, 0), 12), (W, H))
        cv2.addWeighted(out, 1, g2, 1.1 + 0.6 * pulse, 0, dst=out); cv2.addWeighted(out, 1, g1, 0.9, 0, dst=out)
        cv2.add(out, layer, dst=out)
        if floor:
            lc.set_operator(cairo.OPERATOR_CLEAR); lc.paint(); lc.set_operator(cairo.OPERATOR_OVER)
            lc.save(); lc.translate(0, 2 * FY); lc.scale(1, -1); sh["fn"](lc, lt, dur, True, **kw); lc.restore()
            ls.flush()
            rl = cv2.multiply(layer, fade, scale=1 / 255)
            cv2.add(out, cv2.GaussianBlur(rl, (0, 0), 2), dst=out)
        # ---- camera: punch-in on cut + slow push + drift ----
        sc = 1.0 + 0.05 * (lt / dur) + 0.07 * math.exp(-lt * 9)
        ang = 0.6 * math.sin(tm * 0.5)
        M = cv2.getRotationMatrix2D((W / 2, FY - 380), ang, sc)
        M[0, 2] += 6 * math.sin(tm * 0.7); M[1, 2] += 5 * math.cos(tm * 0.6)
        cv2.warpAffine(out, M, (W, H), dst=out, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        # flash on cut
        fl = 0.55 * math.exp(-lt * 16)
        if fl > 0.01: cv2.addWeighted(out, 1, out, 0, 255 * fl * 0.6, dst=out)
        # ---- captions with glow ----
        if sh.get("cap"):
            cc.set_operator(cairo.OPERATOR_CLEAR); cc.paint(); cc.set_operator(cairo.OPERATOR_OVER)
            caption(cc, sh["cap"], lt, sh.get("acc") or (GOLD if tint == NEUTRAL else tint))
            cs.flush()
            sm = cv2.resize(capl, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
            cv2.addWeighted(out, 1, cv2.resize(cv2.GaussianBlur(sm, (0, 0), 4), (W, H)), 0.55, 0, dst=out)
            out[..., 3] = 255; osf.mark_dirty()
            oc.set_source_surface(cs); oc.paint()
            osf.flush()
        if sh.get("tag"):
            out[..., 3] = 255; osf.mark_dirty(); text(oc, sh["tag"], W / 2, 1760, 30, GREY); osf.flush()
        pass  # grain removed: kills compression
        out[..., 3] = 255
        if f in stills:
            osf.mark_dirty(); osf.write_to_png(f"st_{f}.png")
        if ff: ff.stdin.write(out.tobytes())
    if ff: ff.stdin.close(); ff.wait()
    if music and not test: make_music(total, starts, music, rng)
    return total, starts

def make_music(total, starts, path, rng, root=110.0):
    SR = 48000; end = int(total * SR); n = end + SR
    a = np.zeros(n); tt = np.arange(n) / SR
    def add(sig, at):
        i = int(at * SR); a[i:i + len(sig)] += sig[:max(0, n - i)]
    k = np.arange(int(0.45 * SR)) / SR
    kick = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-k * 30)) / SR) * np.exp(-k * 7)
    hat = rng.standard_normal(int(0.05 * SR)); hat = np.diff(hat, prepend=0) * np.exp(-np.arange(len(hat)) / SR * 90) * 0.06
    bk = np.arange(int(1.6 * SR)) / SR
    boom = np.sin(2 * np.pi * 40 * bk) * np.exp(-bk * 2.5)
    wl = int(0.5 * SR); wn = cv2.GaussianBlur(rng.standard_normal(wl).reshape(1, -1), (0, 0), 6).ravel()
    whoosh = wn * np.sin(np.linspace(0, np.pi, wl)) ** 2 * 0.5
    for i in range(int(total / B)):
        if i >= 4: add(kick * 0.65, i * B)
        if i >= 12: add(hat, i * B + B / 2)
    for s in starts:
        add(boom * 0.6, s); add(whoosh, max(0, s - 0.35))
    pad = np.zeros(n)
    for m in (1, 1.189, 1.498, 1.782):
        for h in range(1, 6): pad += np.sin(2 * np.pi * root * m * h * tt + h) / (h * h)
    pad *= 0.05 * (0.6 + 0.4 * np.sin(2 * np.pi * tt / (8 * B)) ** 2)
    a += pad
    env = np.ones(n); fo = int(1.5 * SR); env[end - fo:end] = np.linspace(1, 0, fo); env[end:] = 0
    a = (a * env)[:end]; a = np.tanh(a * 1.3) / np.tanh(1.3) * 0.85
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((a * 32767).astype(np.int16).tobytes())
