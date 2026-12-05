"""Parede vascular: o ENDOTÉLIO forma o próprio tubo (bíblia §6; parecer Crítico importante 2).
Estrutura em camadas (z crescente): [banda endotelial] -> [lúmen interno] -> (hemácias/partículas do usuário acima de `z_lumen`).
- A banda é o espaço entre o lúmen (raio hw) e o contorno externo (hw + espessura); células endoteliais são fusiformes e
  planas DENTRO da banda; os núcleos abaulam o contorno EXTERNO (bossas) — nunca avançam sobre o lúmen.
- O lúmen é desenhado depois da banda, opaco, então nada da parede cobre o sangue; hemácias ficam em z > lúmen.
API: w = CapillaryWall(path, hw, thickness=None, seed=0, n_nuclei=7, color=COL["teal"], lumen=COL["rose"])
     w.draw(cv, t, op, key, z=24)  ->  desenha; w.z_lumen = z + 1.0 (use z>z_lumen p/ hemácias)
     w.hw / w.path podem ser reatribuídos por frame (cenas com transformação de mundo)."""
import numpy as np
from .core import COL, BG, mixc
from .geom import arclen, normals, ribbon, TAU, sstep
from .glow import glow


class CapillaryWall:
    def __init__(self, path, hw, thickness=None, seed=0, n_nuclei=7, color=None, lumen=None, rim=None, junction_every=0.9, fade_ends=0.14):
        self.path = np.asarray(path, float); self.hw = np.broadcast_to(np.asarray(hw, float), (len(self.path),)).copy()
        self.th = thickness if thickness is not None else 0.30; self.seed = seed; self.n = n_nuclei
        self.color = color or COL["teal"]; self.lumen = lumen or COL["rose"]; self.rim = rim or mixc(self.color, "#FFFFFF", 0.35)
        self.je = junction_every; self.z_lumen = None; self.fe = fade_ends
        r = np.random.default_rng(seed); self.side = r.choice([-1, 1], n_nuclei); self.u = np.sort(r.uniform(fade_ends + 0.04, 0.96 - fade_ends, n_nuclei))
        self.nw = r.uniform(0.035, 0.05, n_nuclei); self.nh = r.uniform(0.7, 1.0, n_nuclei); self.jit = r.uniform(0, TAU, 64)

    def _bump(self, u):
        """Perfil radial das bossas dos núcleos para cada lado: (up, down), em múltiplos da espessura."""
        up = np.zeros_like(u); dn = np.zeros_like(u)
        for ui, sd, w, hh in zip(self.u, self.side, self.nw, self.nh):
            g = hh * np.exp(-0.5 * ((u - ui) / w) ** 2)
            if sd > 0: up += g
            else: dn += g
        return up, dn

    def draw(self, cv, t, op, key, z=24):
        if op <= 0.004: return
        c = self.path; s = arclen(c); u = s / s[-1]; _, N = normals(c); hw = self.hw; th = self.th * hw
        up, dn = self._bump(u); breathe = 1 + 0.015 * np.sin(1.1 * t + 6 * u)
        top = c + N * (hw + th * (1 + 1.1 * up) * breathe)[:, None]; bot = c - N * (hw + th * (1 + 1.1 * dn) * breathe)[:, None]
        # pontas: a parede se fecha em calota redonda (sem corte reto)
        outer = np.vstack([top, bot[::-1]]); inner = ribbon(c, hw * 0.999)
        self.z_lumen = z + 1.0
        body = mixc(self.color, BG, 0.62); rim = self.rim
        d = c[-1] - c[0]; d = d / (np.linalg.norm(d) + 1e-9); gd = np.array([d[0], d[1], 0.0]); q = np.linspace(0, 1, 11)
        wf = sstep(np.minimum(q, 1 - q) / max(self.fe, 1e-3))                    # pontas dissolvem no fundo (sem corte reto)
        G = lambda col: [mixc(BG, col, x) for x in wf]
        cv.stroke(key + ":hal", outer, None, 14, op * 0.07, z - 0.03, closed=True, grad=G(self.color), gdir=gd)
        cv.stroke(key + ":rim", outer, None, 3.6, op * 0.9, z - 0.02, closed=True, grad=G(rim), gdir=gd)               # rim por baixo da banda
        cv.fill(key + ":band", outer, None, op, z, grad=G(body), gdir=gd)
        # células endoteliais fusiformes dentro da banda: junções = traços curtos transversais na banda
        nj = max(3, int(s[-1] / self.je)); js = (np.arange(nj) + 0.5 + 0.18 * np.sin(self.jit[:nj] + t * 0.3)) / nj
        lines = []
        for f in js[(js > self.fe + 0.02) & (js < 0.98 - self.fe)]:
            i = int(np.clip(f * (len(c) - 1), 1, len(c) - 2))
            for sg, ext in ((1, up), (-1, dn)):
                a = c[i] + sg * N[i] * hw[i] * 1.04; b = c[i] + sg * N[i] * (hw[i] + th[i] * (1 + 1.1 * ext[i]) * 0.92)
                lines.append(np.array([a, b]))
        cv.multistroke(key + ":jn", lines, mixc(self.color, BG, 0.25), 1.2, op * 0.55, z + 0.1)
        # núcleos: dentro da bossa externa (violeta), nunca no lúmen
        for k, (ui, sd) in enumerate(zip(self.u, self.side)):
            i = int(np.clip(ui * (len(c) - 1), 2, len(c) - 3)); ext = (up if sd > 0 else dn)[i]
            r_in = hw[i] + th[i] * 0.55; r_out = hw[i] + th[i] * (1 + 1.1 * ext) * 0.9
            ctr = c[i] + sd * N[i] * (r_in + r_out) / 2; L = max(s[-1] * self.nw[k] * 2.2, 0.1)
            T = np.array([N[i][1], -N[i][0]]); th_ = np.linspace(0, TAU, 40, endpoint=False)
            P = ctr + np.outer(np.cos(th_) * L * 0.5, T) + np.outer(np.sin(th_) * (r_out - r_in) * 0.46 * (1 + 0.08 * np.sin(3 * th_ + k)), N[i] * sd)
            cv.fill(f"{key}:n{k}", P, mixc(COL["violet"], BG, 0.55), op, z + 0.2)
            cv.stroke(f"{key}:nr{k}", P, COL["violet"], 1.4, op * 0.8, z + 0.21, closed=True)
        # lúmen: opaco, POR CIMA da parede (nada da parede cobre o sangue)
        cv.fill(key + ":lum", inner, None, op, z + 1.0, grad=G(mixc(self.lumen, BG, 0.78)), gdir=gd)
        cv.stroke(key + ":lr", inner, None, 1.4, op * 0.5, z + 1.01, closed=True, grad=G(mixc(self.lumen, "#FFFFFF", 0.2)), gdir=gd)
