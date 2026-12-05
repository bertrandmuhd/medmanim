"""Vasos orgânicos que afunilam (bíblia §6; defeitos 1, 2, 3, 5).
Técnica-chave "rim por baixo": o contorno luminoso é um traço largo DESENHADO SOB o corpo opaco; o corpo cobre a metade
interna, então só a borda externa da UNIÃO dos ramos aparece -> bifurcações limpas, sem tampas brancas, sem
"pincel" de linhas e sem linha atravessando vaso. Pontas: 'round' (calota semicircular contínua no perfil),
'fade' (some em degradê, p/ sair do quadro ou entrar numa câmara) — nunca corte reto."""
import numpy as np
from manim import RIGHT
from .core import COL, mixc, BG
from .geom import spline, arclen, normals, ribbon, sstep, rot, TAU, sub_frac
from .glow import glow


def taper(s, L, r0, r1, tip="round", fade_len=0.0):
    """Perfil de meia-largura ao longo do arco s (0..L): r0 -> r1 (curva suave), calota redonda na ponta."""
    u = np.clip(s / max(L, 1e-9), 0, 1); hw = r0 + (r1 - r0) * (u ** 0.8)
    if tip == "round":
        rt = hw[-1]; d = np.clip((s - (L - rt)) / max(rt, 1e-9), 0, 1); hw = hw * np.sqrt(np.clip(1 - d * d, 0, 1))
    return hw


def tube_poly(c, hw):
    """Contorno fechado de um tubo de largura variável (zeros nas pontas viram calotas, não tampas)."""
    return ribbon(c, np.maximum(hw, 1e-4))


class Vessel:
    """Vaso único (ex.: veia cava, artéria pulmonar). ctrl: pontos de controle; r0->r1 meia-largura (mundo).
    tip_start/tip_end: 'round' | 'fade' | 'none' (none = escondido sob câmara/outro corpo)."""
    def __init__(self, ctrl, r0, r1, color, rim, tip_start="fade", tip_end="round", n=220, fade=0.18, grad=None,
                 flare_start=0.0, flare_end=0.0, flare_len=0.16):
        self.c = spline(ctrl, n); self.s = arclen(self.c); self.L = self.s[-1]
        self.hw = taper(self.s, self.L, r0, r1, "round" if tip_end == "round" else "none")
        if tip_start == "round":
            d = np.clip((self.hw[0] - self.s) / self.hw[0], 0, 1); self.hw = self.hw * np.sqrt(1 - d * d)
        # flare: alargamento em funil nas extremidades (raiz do vaso se abre ao entrar na câmara -> transição suave, sem corte)
        if flare_start: self.hw = self.hw * (1 + flare_start * np.exp(-self.s / (self.L * flare_len)))
        if flare_end: self.hw = self.hw * (1 + flare_end * np.exp(-(self.L - self.s) / (self.L * flare_len)))
        self.color, self.rim, self.ts, self.te, self.fade, self.grad = color, rim, tip_start, tip_end, fade, grad

    def draw(self, cv, op, key, z=20, grow=1.0, rim_px=3.0):
        """Corpo ÚNICO (sem emendas): o degradê de fade/cor é um gradiente linear ao longo do eixo do vaso,
        aplicado igualmente ao corpo, ao lúmen e ao rim -> pontas 'fade' se dissolvem no fundo sem aresta."""
        if op <= 0.004 or grow <= 0.01: return
        from manim import RIGHT
        m = int(max(4, len(self.c) * grow)); c, hw = self.c[:m], self.hw[:m].copy()
        if grow < 1: hw = hw * np.sqrt(np.clip((self.s[m - 1] - self.s[:m]) / (hw[-1] * 2 + 1e-6), 0, 1))
        fv = np.linspace(0, 1, m)                          # pontas 'fade' também afinam (sem fim chapado/bloco escuro dentro do quadro)
        if self.ts == "fade": hw = hw * (0.55 + 0.45 * sstep(fv / self.fade))
        if self.te == "fade" and grow >= 1: hw = hw * (0.55 + 0.45 * sstep((1 - fv) / self.fade))
        d = c[-1] - c[0]; d = d / (np.linalg.norm(d) + 1e-9); proj = (c - c[0]) @ d
        if not np.all(np.diff(proj) > 0):                 # curvo demais p/ gradiente linear (arco aórtico): corpo em segmentos com degradê por trecho
            return self._draw_segmented(cv, op, key, z, rim_px, c, hw)
        q = np.linspace(proj.min(), proj.max(), 14)                       # amostras do gradiente ao longo de d
        f = np.interp(q, proj if np.all(np.diff(proj) > 0) else np.sort(proj), np.linspace(0, 1, len(proj)))
        o = np.ones_like(f)
        if self.ts == "fade": o *= sstep(f / self.fade)
        if self.te == "fade" and grow >= 1: o *= sstep((1 - f) / self.fade)
        col = [mixc(self.grad[0], self.grad[1], x) if self.grad else self.color for x in f]
        o = o * min(op, 1.0); op = 1.0      # fade global também por escurecimento OPACO: rims internos nunca vazam
        G = lambda mix, base=None: [mixc(mixc(base or cc, BG, mix), BG, 1 - oo) for cc, oo in zip(col, o)]
        gd = np.array([d[0], d[1], 0.0]); poly = tube_poly(c, hw); _, N = normals(c)
        cv.stroke(key + ":hal", poly, None, rim_px * 7, op * 0.08, z - 0.03, closed=True, grad=G(0.0, self.rim), gdir=gd)
        cv.stroke(key + ":rim", poly, None, rim_px * 2, op * 0.9, z - 0.02, closed=True, grad=G(0.0, self.rim), gdir=gd)  # rim por baixo
        cv.fill(key + ":b", poly, None, op, z, grad=G(0.5), gdir=gd)
        cv.fill(key + ":l", tube_poly(c, hw * 0.55), None, op, z + 0.01, grad=G(0.36), gdir=gd)
        cv.stroke(key + ":sp", c[3:-3] + N[3:-3] * hw[3:-3, None] * 0.45, None, 1.6, op * 0.4, z + 0.02,
                  grad=G(0.0, mixc(self.rim, "#FFFFFF", 0.3)), gdir=gd)                                    # especular


def _vseg(self, cv, op, key, z, rim_px, c, hw, K=26):
    from manim import RIGHT
    m = len(c); _, N = normals(c); edges = np.linspace(0, m - 1, K + 1).astype(int); o_all = min(op, 1.0)
    for k in range(K):
        a, b = max(edges[k] - 1, 0), min(edges[k + 1] + 2, m); f = (edges[k] + edges[k + 1]) / 2 / max(m - 1, 1)
        o = o_all
        if self.ts == "fade": o *= sstep(f / self.fade)
        if self.te == "fade": o *= sstep((1 - f) / self.fade)
        if o < 0.01: continue
        col = mixc(self.grad[0], self.grad[1], f) if self.grad else self.color; fd = 1 - o
        cc, hh = c[a:b], hw[a:b]; poly = tube_poly(cc, hh); rim = mixc(self.rim, BG, fd)
        cv.stroke(f"{key}:rim{k}", poly, rim, rim_px * 2, 0.9, z - 0.02, closed=True)
        cv.fill(f"{key}:b{k}", poly, mixc(mixc(col, BG, 0.5), BG, fd), 1.0, z + k * 1e-4)
        cv.fill(f"{key}:l{k}", tube_poly(cc, hh * 0.55), mixc(mixc(col, BG, 0.36), BG, fd), 1.0, z + 0.01 + k * 1e-4)
    # especular contínuo por trecho opaco
    cv.stroke(key + ":sp", (c + N * hw[:, None] * 0.45)[3:-3], mixc(self.rim, "#FFFFFF", 0.3), 1.6, 0.35 * o_all, z + 0.03)


Vessel._draw_segmented = _vseg


def murray(r, asym):
    """Raios filhos pela lei de Murray r^3 = r1^3 + r2^3, asym = r2/r1 (0..1]."""
    r1 = r / (1 + asym ** 3) ** (1 / 3); return r1, r1 * asym


def branch_tree(root, ang, r0, depth=5, seed=11, L0=2.0, gap=0.10, spread=0.55, curl=0.25, tries=10):
    """Árvore arterial SEM cruzamentos: cada ramo candidato é testado contra todos os existentes (distância ≥ soma das
    meias-larguras + gap); se colidir, gira o ângulo e encurta; se não couber, poda. Afunilamento de Murray contínuo.
    Retorna lista de dicts: pts (n,2), hw (n,), depth, parent, t0 (ordem de crescimento), terminal."""
    rng = np.random.default_rng(seed); segs = []; cloud = []         # cloud: (pts, hw, seg_id)

    def collide(P, H, parent, p0, r_start):
        """Ignora a vizinhança da bifurcação (raio 3·r) onde irmãos legitimamente nascem juntos."""
        far = np.hypot(*(P - p0).T) > 3 * r_start + gap; P, H = P[far], H[far]
        if not len(P): return False
        for Q, HQ, sid in cloud:
            if sid == parent: continue
            qf = np.hypot(*(Q - p0).T) > 3 * r_start + gap
            if not qf.any(): continue
            d = np.hypot(P[:, None, 0] - Q[None, qf, 0], P[:, None, 1] - Q[None, qf, 1])
            if np.any(d < H[:, None] + HQ[None, qf] + gap): return True
        return False

    def grow(p0, a0, r_start, d, parent, t0, r_in=None):
        r_in = r_in or r_start
        L = L0 * (r_start / r0) ** 0.75 * rng.uniform(0.85, 1.15)
        r_end = r_start * 0.82
        for k in range(tries):
            a = a0 + (rng.uniform(-0.2, 0.2) if k == 0 else rng.uniform(-0.6, 0.6)); LL = L * (1 - 0.06 * k)
            bend = rng.uniform(-curl, curl)
            ctrl = [p0, p0 + LL * 0.35 * np.array([np.cos(a), np.sin(a)]),
                    p0 + LL * 0.7 * np.array([np.cos(a + bend * 0.6), np.sin(a + bend * 0.6)]),
                    p0 + LL * np.array([np.cos(a + bend), np.sin(a + bend)])]
            P = spline(np.array(ctrl), 40); s = arclen(P)
            H = r_start + (r_end - r_start) * (s / s[-1]) ** 0.8 + (r_in - r_start) * np.clip(1 - s / (3 * r_in), 0, 1) ** 2  # flare na bifurcação
            if parent is not None and collide(P, H, parent, p0, r_start): continue
            sid = len(segs); terminal = d == depth or r_end < r0 * 0.12
            segs.append(dict(pts=P, hw=H, depth=d, parent=parent, t0=t0, L=s[-1], terminal=terminal, r_end=r_end))
            cloud.append((P[::2], H[::2], sid))
            if not terminal:
                e = P[-1] - P[-2]; ae = np.arctan2(e[1], e[0]); asym = rng.uniform(0.55, 0.95)
                r1, r2 = murray(r_end, asym); sg = rng.choice([-1, 1])
                grow(P[-1], ae + sg * spread * rng.uniform(0.6, 1.0) * (1 - asym * 0.5), r1, d + 1, sid, t0 + 1, r_end)
                grow(P[-1], ae - sg * spread * rng.uniform(0.8, 1.2), r2, d + 1, sid, t0 + 1, r_end)
            else:
                rt = r_end; segs[-1]["hw"] = H * np.sqrt(np.clip(1 - np.clip((s - (s[-1] - rt)) / rt, 0, 1) ** 2, 0, 1))
            return sid
        return None                                                     # não coube: poda (sem cruzamento forçado)

    grow(np.asarray(root, float), ang, r0, 0, None, 0)
    return segs


def tree_crossings(segs):
    """QA: conta pares de ramos não-adjacentes cujos tubos se sobrepõem (deve ser 0)."""
    n = 0
    for i, a in enumerate(segs):
        for j in range(i + 1, len(segs)):
            b = segs[j]
            if b["parent"] == i or a["parent"] == j or (a["parent"] == b["parent"] and a["parent"] is not None): continue
            d = np.hypot(a["pts"][:, None, 0] - b["pts"][None, :, 0], a["pts"][:, None, 1] - b["pts"][None, :, 1])
            if np.any(d < a["hw"][:, None] + b["hw"][None, :]): n += 1
    return n


def draw_tree(cv, segs, op, key, color, rim, z=20, grow=1e9, rim_px=2.6, xf=None):
    """Desenha a árvore inteira em 3 camadas globais (rim/halo -> corpos opacos -> lúmen+especular).
    grow: profundidade de crescimento contínua (ex.: 2.4 = níveis 0–1 completos, nível 2 a 40%)."""
    xf = xf or (lambda p: p); polys, lum, spec = [], [], []
    for sg in segs:
        g = np.clip(grow - sg["t0"], 0, 1)
        if g <= 0.02: continue
        m = max(4, int(len(sg["pts"]) * g)); c = xf(sg["pts"][:m]); h = sg["hw"][:m].copy()
        if g < 1:
            s = arclen(c); h = h * np.sqrt(np.clip((s[-1] - s) / (h[-1] * 1.5 + 1e-6), 0, 1))
        sl = arclen(c); e = np.minimum(sl, sl[-1] - sl) / (h * 0.5 + 1e-6)
        polys.append(tube_poly(c, h)); lum.append(tube_poly(c, h * 0.5 * np.sqrt(np.clip(e, 0, 1))))   # lúmen com pontas redondas: junção sem emenda
        _, N = normals(c); sp = c + N * h[:, None] * 0.45
        if len(sp) > 6: spec.append(sp[2:-3])
    if not polys: return
    dim = 1 - min(op, 1.0); op = 1.0                # fade por escurecimento opaco (sem ver as junções por transparência)
    color, rim = mixc(color, BG, dim), mixc(rim, BG, dim)
    body = mixc(color, BG, 0.45)
    cv.multistroke(key + ":hal", polys, rim, rim_px * 7, op * 0.06, z - 0.03, closed=True)
    cv.multistroke(key + ":rim", polys, rim, rim_px * 2, op * 0.9, z - 0.02, closed=True)
    cv.fill(key + ":b", polys, body, op, z)
    cv.fill(key + ":l", lum, mixc(color, BG, 0.30), op, z + 0.01)                 # opaco: sem mancha dupla nas junções
    cv.multistroke(key + ":sp", spec, mixc(rim, "#FFFFFF", 0.3), 1.4, op * 0.35, z + 0.02)


def tree_leaves(segs):
    return [i for i, s in enumerate(segs) if s["terminal"]]
