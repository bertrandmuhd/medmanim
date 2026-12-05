"""Núcleo: paleta v0.7, Canvas immediate-mode (pool de VMobjects persistentes) e loop de render -> ffmpeg.
Cada elemento é função pura do tempo t (morphs contínuos, sem estado entre frames)."""
import os, sys, subprocess, time
import numpy as np
from manim import VMobject, Text, RIGHT, MEDIUM, NORMAL, config

FW = 14.222222222222          # largura do quadro em unidades de tela
PX1080 = 1080 / 8.0           # px (1080p) por unidade de tela = 135
BG = "#02050A"
COL = dict(
    ecg="#79F2E1", ecg_hi="#D9FFF8", rose="#FF5D72", rose_hi="#FFB7C0", rose_dk="#8C1E33",
    blood="#F0384F", gold="#FFC667", gold_hi="#FFF0C2", o2="#C9F6FF", o2_dim="#5FB7D6",
    violet="#A898FF", violet_dk="#2A2150", teal="#69D8E6", txt="#EAF0F7", dim="#9AA9BE",
    venous="#6E8CFF", venous_dk="#2B2F7A", deoxy="#8A2C6E", oxy="#FF3D55", mote="#DDEBFF",
)


def hx(h):
    h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def mixc(a, b, t):
    t = float(np.clip(t, 0, 1)); c = hx(a) * (1 - t) + hx(b) * t
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in c)


def bez_poly(P, closed=False):
    P = np.asarray(P, float)
    if closed: P = np.vstack([P, P[:1]])
    a, b = P[:-1], P[1:]; out = np.zeros((len(a), 4, 3))
    out[:, 0, :2] = a; out[:, 1, :2] = a + (b - a) / 3; out[:, 2, :2] = a + 2 * (b - a) / 3; out[:, 3, :2] = b
    return out.reshape(-1, 3)


_K = 0.5523
_UNIT = np.array([[1, 0], [1, _K], [_K, 1], [0, 1], [0, 1], [-_K, 1], [-1, _K], [-1, 0],
                  [-1, 0], [-1, -_K], [-_K, -1], [0, -1], [0, -1], [_K, -1], [1, -_K], [1, 0]], float)
EMPTY = np.zeros((0, 3))


class Canvas:
    """Desenho immediate-mode: begin(cx,cy,w) -> chamadas de desenho por chave -> end() esvazia o que não foi usado."""

    def __init__(self, scene):
        self.scene, self.pool, self.used, self.tpls = scene, {}, set(), {}
        self.probes, self.bg, self.text_log = {}, {}, []     # contraste automático (fundo amostrado) + log de alturas-x
        self.px_h = 1080                                       # altura em px do frame renderizado (para sondar fundo)

    def begin(self, cx, cy, w):
        self.c = np.array([cx, cy], float); self.w = w; self.s = w / FW; self.used = set()

    # coordenadas: "tela" = unidades do quadro padrão (14.22 x 8), "px" = pixels em 1080p
    def sw(self, px):            # largura de traço Manim que dá ~px (1080p) constantes na tela em qualquer zoom
        return px * self.w / 19.2

    def wpx(self, px):           # px (1080p) -> unidades de mundo no zoom atual
        return px * self.w / 1920.0

    def to_world(self, sxy):
        return self.c + np.asarray(sxy, float) * self.s

    def to_screen(self, p):
        return (np.asarray(p, float) - self.c) / self.s

    def onscreen(self, pts, margin=0.15):
        hw, hh = self.w / 2 * (1 + margin), self.w * 9 / 32 * (1 + margin)
        return (np.abs(pts[:, 0] - self.c[0]) < hw) & (np.abs(pts[:, 1] - self.c[1]) < hh)

    def _get(self, key, z):
        m = self.pool.get(key)
        if m is None:
            m = VMobject(); self.pool[key] = m; self.scene.add(m)
        m.z_index = z; self.used.add(key); return m

    def end(self):
        for k, m in self.pool.items():
            if k not in self.used:
                for g in m.family_members_with_points(): g.set_points(EMPTY)

    # ---- primitivas de traço/preenchimento (sempre paths customizados)
    def stroke(self, key, pts, color, px, op, z, closed=False, grad=None, gdir=RIGHT):
        if op <= 0.004 or pts is None or len(pts) < 2: return
        m = self._get(key, z); m.set_points(bez_poly(pts, closed)); m.set_fill(opacity=0)
        m.set_stroke(color=grad if grad else color, width=self.sw(px), opacity=float(min(op, 1)))
        m.set_sheen_direction(gdir)

    def fill(self, key, polys, color, op, z, grad=None, gdir=RIGHT):
        if op <= 0.004: return
        if isinstance(polys, np.ndarray): polys = [polys]
        polys = [p for p in polys if p is not None and len(p) > 2]
        if not polys: return
        m = self._get(key, z); m.set_points(np.vstack([bez_poly(p, True) for p in polys]))
        m.set_fill(color=grad if grad else color, opacity=float(min(op, 1))); m.set_stroke(width=0, opacity=0)
        m.set_sheen_direction(gdir)

    def multistroke(self, key, lines, color, px, op, z, closed=False):
        if op <= 0.004: return
        lines = [l for l in lines if l is not None and len(l) > 1]
        if not lines: return
        m = self._get(key, z); m.set_points(np.vstack([bez_poly(l, closed) for l in lines])); m.set_fill(opacity=0)
        m.set_stroke(color=color, width=self.sw(px), opacity=float(min(op, 1)))

    def streaks(self, key, p0, p1, color, px, op, z):
        if op <= 0.004 or len(p0) == 0: return
        a, b = np.asarray(p0, float), np.asarray(p1, float); out = np.zeros((len(a), 4, 3))
        out[:, 0, :2] = a; out[:, 1, :2] = a + (b - a) / 3; out[:, 2, :2] = a + 2 * (b - a) / 3; out[:, 3, :2] = b
        m = self._get(key, z); m.set_points(out.reshape(-1, 3)); m.set_fill(opacity=0)
        m.set_stroke(color=color, width=self.sw(px), opacity=float(min(op, 1)))

    def dots(self, key, centers, r, color, op, z):
        """Motes de luz minúsculos (permitidos pela bíblia); r em unidades de mundo."""
        if op <= 0.004 or centers is None or len(centers) == 0: return
        centers = np.asarray(centers, float); r = np.broadcast_to(np.asarray(r, float), (len(centers),))
        P = centers[:, None, :] + r[:, None, None] * _UNIT[None]; pts = np.zeros((P.shape[0] * 16, 3))
        pts[:, :2] = P.reshape(-1, 2); m = self._get(key, z); m.set_points(pts)
        m.set_fill(color=color, opacity=float(min(op, 1))); m.set_stroke(width=0, opacity=0)

    # ---- tipografia (Inter, sem caixas). Ver typo.py para escala mínima de celular.
    def _tpl(self, s, font, weight):
        key = (s, font, weight)
        if key not in self.tpls:
            t = Text(s, font=font, weight=weight, font_size=48); t.move_to([0, 0, 0])
            self.tpls[key] = (t, [g.points.copy() for g in t.submobjects],
                              (t.get_left()[0], t.get_right()[0], t.get_bottom()[1], t.get_top()[1]))
        return self.tpls[key]

    def text_bbox(self, s, fs, font="Inter", weight=MEDIUM):
        """(largura, altura) em unidades de tela para font_size fs."""
        _, _, (x0, x1, y0, y1) = self._tpl(s, font, weight); k = fs / 48.0
        return (x1 - x0) * k, (y1 - y0) * k

    def text(self, key, s, anchor, fs, op, z, color=None, font="Inter", weight=MEDIUM, align="c",
             world=False, glyph=None, outline=True, contrast=None):
        """Texto solto; outline = contorno escuro suave (legibilidade sobre glow, sem caixa).
        contrast (0..1): None = automático — usa a luminância/vermelhidão do FUNDO amostrada no frame anterior
        (render() sonda o retângulo do texto); 0 = halo mínimo; 1 = halo máximo (+ texto clareado)."""
        if op <= 0.004: return
        tpl, pts, (x0, x1, y0, y1) = self._tpl(s, font, weight)
        sc = self.s * fs / 48.0; a = np.asarray(anchor, float); aw = a if world else self.to_world(a)
        ox = {"c": -(x0 + x1) / 2, "l": -x0, "r": -x1}[align]; n = len(pts)
        # retângulo em coords de tela (para sondar o fundo) e log de altura-x em px 1080p
        wsc, hsc = (x1 - x0) * fs / 48.0, (y1 - y0) * fs / 48.0; asc = self.to_screen(aw)
        cx = asc[0] + {"c": 0.0, "l": wsc / 2, "r": -wsc / 2}[align]; self.probes[key] = (cx - wsc / 2, cx + wsc / 2, asc[1] - hsc / 2, asc[1] + hsc / 2)
        from .typo import xh_px
        self.text_log.append((key, xh_px(fs)))
        c = float(self.bg.get(key, 0.0)) if contrast is None else float(contrast)
        fcol = mixc(color or COL["txt"], "#FFFFFF", 0.35 * c) if c > 0.05 else (color or COL["txt"])
        layers = [(":o2", 2), (":o", 1), ("", 0)] if outline and c > 0.15 else ([(":o", 1), ("", 0)] if outline else [("", 0)])
        for suf, kind in layers:
            full = key + suf + "|" + s; g = self.pool.get(full)
            if g is None:
                g = tpl.copy(); self.pool[full] = g; self.scene.add(g)
            zz = z - (0.06 if kind == 2 else 0.05 if kind == 1 else 0.0); g.z_index = zz; self.used.add(full)
            for i, (sm, p0) in enumerate(zip(g.submobjects, pts)):
                go, dy = (1.0, 0.0) if glyph is None else glyph(i, n)
                q = p0.copy(); q[:, 0] = (q[:, 0] + ox) * sc + aw[0]; q[:, 1] = (q[:, 1] - (y0 + y1) / 2) * sc + aw[1] + dy * self.s
                sm.set_points(q); sm.z_index = zz
                o = float(np.clip(op * go, 0, 1))
                if kind == 2:      # halo largo e macio (só sobre fundo claro/vermelho)
                    sm.set_fill(color=BG, opacity=o * 0.35 * c); sm.set_stroke(color=BG, width=self.sw(6) * fs / 40 * 3.4, opacity=o * 0.40 * c)
                elif kind == 1:
                    sm.set_fill(color=BG, opacity=o * (0.6 + 0.35 * c)); sm.set_stroke(color=BG, width=self.sw(6) * fs / 40 * (1 + 1.4 * c), opacity=o * (0.55 + 0.4 * c))
                else:
                    sm.set_fill(color=fcol, opacity=o); sm.set_stroke(width=0, opacity=0)

    def probe_bg(self, frame):
        """Amostra o fundo sob cada texto desenhado neste frame (anel externo + interior) -> self.bg[key] = contraste 0..1.
        Suavizado no tempo (EMA) para o halo não piscar."""
        H, W = frame.shape[:2]; used = {k.split("|")[0].split(":o")[0] for k in self.used if "|" in k}
        for key, (xa, xb, ya, yb) in list(self.probes.items()):
            if key not in used: self.probes.pop(key, None); self.bg.pop(key, None); continue
            m = 0.10                                                            # margem do anel (unid. de tela)
            f = lambda x0, x1, y0, y1: frame[max(int((4 - y1) / 8 * H), 0):max(int((4 - y0) / 8 * H), 1),
                                              max(int((x0 + FW / 2) / FW * W), 0):max(int((x1 + FW / 2) / FW * W), 1), :3]
            inner = f(xa, xb, ya, yb); outer = f(xa - m, xb + m, ya - m, yb + m)
            if inner.size == 0 or outer.size == 0: continue
            def stat(a, q):
                a = a.reshape(-1, 3).astype(float) / 255; lum = a @ [0.2126, 0.7152, 0.0722]; i = np.argsort(lum)[int(len(lum) * q)]
                return a[i]
            col = np.maximum(stat(outer, 0.5), stat(inner, 0.4)); L = col @ [0.2126, 0.7152, 0.0722]
            red = np.clip((col[0] - col[1] - 0.10) / 0.25, 0, 1)                 # fundo vermelho/rosado (vaso, hemácia)
            c = float(np.clip(max((L - 0.07) / 0.18, 0.75 * red * (L > 0.04)), 0, 1))
            self.bg[key] = 0.5 * self.bg.get(key, c) + 0.5 * c


class Shot:
    """Base de cena: subclasse define camera(t)->(c,w) e draw(cv,t). Usada por render()."""
    duration = 10.0

    def camera(self, t):
        return np.zeros(2), FW

    def draw(self, cv, t):
        pass


def render(shot, out, t0=0.0, t1=None, fps=15, res=480, crf="18", tail_black=0.5, stills=None):
    """Renderiza Shot via Cairo do Manim CE -> rawvideo -> libx264. tail_black: s de preto limpo no fim (defeito 11).
    Padrão = -ql (854x480 @15). Final: res=1080, fps=30."""
    from manim import MovingCameraScene
    H = res; W = int(round(H * 16 / 9 / 2)) * 2
    config.pixel_height, config.pixel_width = H, W; config.frame_rate = fps
    config.background_color = BG; config.verbosity = "WARNING"

    class _S(MovingCameraScene):
        def construct(self): pass

    sc = _S(); cam = sc.renderer.camera; cv = Canvas(sc); t1 = shot.duration if t1 is None else t1

    def frame_at(t, black=False):
        c, w = shot.camera(t); cv.begin(c[0], c[1], w)
        if not black: shot.draw(cv, t)
        cv.end(); cam.frame.set(width=cv.w); cam.frame.move_to([cv.c[0], cv.c[1], 0])
        sc.renderer.update_frame(sc); fr = sc.renderer.get_frame(); cv.probe_bg(fr); return fr

    stats = dict(min_xh_px=1e9, min_xh_key=None)

    def _log():
        for k, x in cv.text_log:
            if x < stats["min_xh_px"]: stats["min_xh_px"], stats["min_xh_key"] = x, k
        cv.text_log.clear()

    if stills:
        from PIL import Image
        os.makedirs(out, exist_ok=True)
        for t in stills:
            frame_at(t); Image.fromarray(frame_at(t)[..., :3]).save(os.path.join(out, f"t{t:06.2f}.png"))   # 2 passes: 1ª sonda o fundo
        _log(); return stats
    n = int(round((t1 - t0) * fps)); nb = int(round(tail_black * fps))
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-profile:v", "high", "-preset", "medium",
                           "-crf", crf, "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    ts = time.time()
    for i in range(n + nb):
        img = frame_at(t0 + i / fps, black=i >= n); _log()
        ff.stdin.write(np.ascontiguousarray(img).tobytes())
        if i % (fps * 4) == 0: print(f"frame {i}/{n + nb} {time.time() - ts:.0f}s", flush=True)
    ff.stdin.close(); ff.wait(); print("DONE", out, f"{time.time() - ts:.0f}s", flush=True)
    return stats
