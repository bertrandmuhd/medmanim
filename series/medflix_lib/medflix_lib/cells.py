"""Células orgânicas variadas (bíblia §7; defeitos 4 e 10): cada instância tem forma, tamanho, rotação, fase e cor próprias.
- rbc_outline(): hemácia como disco BICÔNCAVO real (perfil de Evans–Fung) com tumbling contínuo face↔perfil e
  deformação em paraquedas no capilar; cor oxy->desoxy por parâmetro (SaO₂ ao longo do capilar).
- Cell: célula genérica (membrana orgânica viva, núcleo, nucléolo, organelas, RE).
- mito_shape(): mitocôndria com membrana externa + cristas variadas (comprimento, curvatura, nº de cristas).
- scatter(): população Poisson-disk com escala/rotação/semente variadas (nunca clones)."""
import numpy as np
from .core import COL, mixc, BG
from .geom import blob, rot, TAU, spline, shrink
from .glow import glow, rim_fill, glowdots


def rbc_outline(R=0.3, tilt=0.0, para=0.0, n=96):
    """Contorno projetado de um disco bicôncavo. tilt: 0 = perfil (haltere), pi/2 = de frente (disco).
    para: deformação em paraquedas (0..1) no sentido -x (fluxo para +x)."""
    th = np.linspace(0, TAU, n, endpoint=False); x = np.cos(th); sgn = np.sign(np.sin(th)); sgn[sgn == 0] = 1
    x2 = x * x; h = np.sqrt(np.clip(1 - x2, 0, 1)) * (0.207 + 2.003 * x2 - 1.123 * x2 * x2) * 0.5   # Evans–Fung
    c, s = abs(np.cos(tilt)), abs(np.sin(tilt)); y = sgn * np.sqrt((h * c) ** 2 + (np.sqrt(1 - x2) * s) ** 2)
    P = np.c_[y, x] * R                                                # eixo maior vertical (atravessa o capilar)
    P[:, 0] -= para * R * 0.6 * (P[:, 1] / R) ** 2                     # paraquedas: bordas ficam para trás
    return P


def draw_rbc(cv, key, center, ang, R, t, tilt, para, sat, op, z=30):
    """sat 0..1: 1 = oxigenada (vermelho vivo), 0 = desoxigenada (vinho-violeta)."""
    P = rot(rbc_outline(R, tilt, para), ang) + center
    body = mixc(COL["deoxy"], COL["oxy"], sat); rim = mixc(mixc(COL["deoxy"], COL["rose_hi"], sat), "#FFFFFF", 0.1)
    rim_fill(cv, key, P, body, rim, op, z, rim_px=1.8, halo=0.6, inner=mixc(body, BG, 0.55))
    face = abs(np.sin(tilt))
    if face > 0.15:                                                    # palidez central bicôncava (de frente)
        Q = rot(rbc_outline(R * 0.42, np.pi / 2, para * 0.5) * [0.9, 1.0], ang) + center
        cv.fill(key + ":pal", Q, mixc(body, BG, 0.28), op * 0.55 * face, z + 0.02)
    else:                                                              # de perfil: brilho nas duas bordas espessas
        tip = rot(np.array([[0, R * 0.78], [0, -R * 0.78]]), ang) + center
        glowdots(cv, key + ":hl", tip, 2.0, rim, op * 0.5 * (1 - face / 0.15), z + 0.03)


class Cell:
    """Célula genérica orgânica. Toda variação vem do seed (forma, núcleo, organelas)."""
    def __init__(self, center, size=1.0, seed=0, color=None, elong=None, ang=None):
        r = np.random.default_rng(seed); self.c = np.asarray(center, float); self.seed = seed
        self.rx = size * r.uniform(0.85, 1.15); self.ry = self.rx * (elong or r.uniform(0.6, 0.95))
        self.ang = r.uniform(0, TAU) if ang is None else ang; self.wob = r.uniform(0.07, 0.14)
        self.nuc = r.uniform(-0.2, 0.2, 2) * [self.rx, self.ry]; self.nr = r.uniform(0.28, 0.38)
        self.color = color or COL["teal"]; self.ph = r.uniform(0, TAU)
        self.org = r.uniform(-0.65, 0.65, (r.integers(5, 10), 2)) * [self.rx, self.ry]
        self.er = [spline(r.uniform(-0.6, 0.6, (4, 2)) * [self.rx, self.ry], 30) for _ in range(r.integers(2, 4))]

    def outline(self, t):
        b = blob((0, 0), self.rx, self.ry, 0, self.wob, self.seed, 140)
        th = np.arctan2(b[:, 1], b[:, 0]); b *= (1 + 0.025 * np.sin(3 * th + 0.9 * t + self.ph))[:, None]   # membrana viva
        return rot(b, self.ang + 0.03 * np.sin(0.4 * t + self.ph)) + self.c

    def draw(self, cv, t, op, key, z=25):
        o = self.outline(t); rim_fill(cv, key, o, mixc(self.color, BG, 0.62), self.color, op * 0.95, z, rim_px=2.0, halo=0.7)
        rr = rot(np.array([self.nuc]), self.ang)[0] + self.c
        nb = blob(rr, self.rx * self.nr, self.ry * self.nr * 1.1, self.ang, 0.12, self.seed + 1, 80)
        rim_fill(cv, key + ":n", nb, mixc(COL["violet"], BG, 0.6), COL["violet"], op, z + 0.1, rim_px=1.6, halo=0.5)
        glowdots(cv, key + ":nl", [rr + rot(np.array([[0.08, 0.05]]), self.ang)[0] * self.rx], 3.0, COL["violet"], op * 0.8, z + 0.2)
        er = [rot(e * (0.97 + 0.03 * np.sin(t + i)), self.ang) + self.c for i, e in enumerate(self.er)]
        cv.multistroke(key + ":er", er, mixc(self.color, BG, 0.3), 1.2, op * 0.5, z + 0.05)
        P = rot(self.org + 0.03 * np.c_[np.sin(t * 0.7 + np.arange(len(self.org))), np.cos(t * 0.6 + np.arange(len(self.org)))], self.ang) + self.c
        glowdots(cv, key + ":og", P, 2.2, COL["gold"], op * 0.7, z + 0.06)


def mito_shape(L=1.0, W=0.36, bend=0.0, nf=None, seed=0, n=120):
    """Mitocôndria: (contorno externo, membrana interna, lista de cristas). Variação por L, W, bend, seed."""
    r = np.random.default_rng(seed); th = np.linspace(0, TAU, n, endpoint=False)
    sq = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** 0.6, np.sign(np.sin(th)) * np.abs(np.sin(th)) ** 0.8   # cápsula orgânica
    P = np.c_[sq[0] * L / 2, sq[1] * W / 2]; P[:, 1] += bend * (P[:, 0] / (L / 2)) ** 2 * W
    P = P * (1 + 0.04 * np.cos(3 * th + r.uniform(0, TAU)))[:, None]
    inner = shrink(P, W * 0.08); nf = nf or int(r.integers(5, 9)); cr = []
    for i, x in enumerate(np.linspace(-L * 0.36, L * 0.36, nf) + r.uniform(-0.03, 0.03, nf)):
        top = (i % 2 == 0); y0 = (W * 0.42 if top else -W * 0.42) + bend * (x / (L / 2)) ** 2 * W
        ln = W * r.uniform(0.45, 0.7) * (1 - 0.5 * (abs(x) / (L / 2)) ** 2)
        yy = np.linspace(y0, y0 - np.sign(y0 - bend * (x / (L / 2)) ** 2 * W) * ln, 12)
        xx = x + 0.025 * np.sin(np.linspace(0, np.pi, 12)) * r.choice([-1, 1])
        cr.append(np.c_[xx, yy])
    return P, inner, cr


def draw_mito(cv, key, shape, center, ang, op, t, z=26, s=1.0):
    P, inner, cr = shape; f = lambda q: rot(q * s * (1 + 0.015 * np.sin(1.1 * t)), ang + 0.02 * np.sin(0.5 * t)) + center
    rim_fill(cv, key, f(P), mixc(COL["gold"], BG, 0.7), COL["gold"], op, z, rim_px=1.8, halo=0.6)
    cv.stroke(key + ":in", f(inner), mixc(COL["gold"], BG, 0.35), 1.0, op * 0.6, z + 0.02, closed=True)
    cv.multistroke(key + ":cr", [f(c) for c in cr], COL["gold_hi"], 1.4, op * 0.75, z + 0.03)


def scatter(box, n, rmin, seed=0, tries=4000):
    """Poisson-disk em box=(x0,x1,y0,y1): retorna (pts, escala, rotação, seed) variados por instância."""
    r = np.random.default_rng(seed); pts = []
    for _ in range(tries):
        p = np.array([r.uniform(box[0], box[1]), r.uniform(box[2], box[3])])
        if all(np.hypot(*(p - q)) > rmin for q in pts): pts.append(p)
        if len(pts) >= n: break
    k = len(pts); return np.array(pts), r.uniform(0.75, 1.25, k), r.uniform(0, TAU, k), r.integers(0, 10 ** 6, k)
