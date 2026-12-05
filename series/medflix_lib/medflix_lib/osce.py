"""Linguagem recorrente da série OSCE (plano_serie_osce §2): Fio da Súmula e Anel da Estação. Novo arquivo (E01).
Tudo função pura de t; nenhuma primitiva padrão: nós = botões orgânicos (blob + pétalas), Anel = brasa com ruído.
FIO: f = Fio(nodes, x, y0, y1); f.draw(cv, t, op, state_fn, z) com state_fn(i, t) -> (bloom 0..1, crack 0..1).
     f.node(i, t) -> posição no mundo (para labels/partículas). nodes = [(id, texto, pts), ...].
ANEL: Anel(center_fn, r_fn).draw(cv, t, op, frac, mode, z) — mode: 'frozen'|'run'|'amber'|'red'; frac = tempo consumido."""
import numpy as np
from .core import COL, BG, mixc
from .geom import spline, blob, sstep, TAU, rot, normals
from .glow import glow, glowdots

# Itens da súmula F2 (roteiro E01 v2, redação da foto F2; ordem cronológica da estação). pts=None -> sem número (ilegível).
# Soma dos legíveis = 90 (sem "/100"). Não criar nó para a linha cortada de 2 pts.
F2_NODES = [("B1", "verificar resposta", 7), ("B2", "acionar equipe e desfibrilador", 7), ("B3", "checar pulso e respiração", 7),
            ("B4", "iniciar RCP", 7),
            ("Q1", "30:2 sem VA definitiva", 2), ("Q2", "1 vent. a cada 6 s, assíncronas", 2), ("Q3", "terço inferior do esterno", 2),
            ("Q4", "100–120/min · retorno total", 2), ("Q5", "alternar compressor a cada 2 min", 2), ("Q6", "evitar ventilação excessiva", 2),
            ("Q7", "minimizar interrupções", 2),
            ("F", "definir atribuições da equipe", 3), ("D1", "ligar desfibrilador e identificar FV", 6),
            ("D2", "choque em carga máxima e retorno imediato da RCP", 6),
            ("R1", "2 min: ritmo e pulso → choque → RCP", 3), ("A1", "adrenalina 1 mg IV + bolus + elevar membro", 3),
            ("R2", "2 min: ritmo e pulso → choque → RCP", 3), ("AM", "amiodarona 300 mg IV + bolus + elevar membro", 3),
            ("R3", "2 min: ritmo e pulso → choque → RCP", 3), ("A2", "adrenalina 1 mg IV + bolus + elevar membro", 3),
            ("H", "Hs", None), ("T", "Ts", None), ("C", "causa principal", 7),
            ("RCE", "retorno de pulso e ritmo sinusal", 3), ("DB", "debriefing", 5)]
assert sum(p for _, _, p in F2_NODES if p) == 90


def bud(c, r, bloom, t, seed):
    """Botão orgânico: fechado (gota levemente torcida) -> florido (5–6 pétalas finas). Retorna lista de polígonos."""
    th = np.linspace(0, TAU, 90, endpoint=False); k = 5 + seed % 2
    rr = r * (1 + 0.10 * np.sin(3 * th + seed) + bloom * (0.55 * np.maximum(np.cos(k * th + 0.4 * t + seed), 0) ** 3 - 0.08))
    P = np.c_[rr * np.cos(th), rr * 0.86 * np.sin(th)]
    return rot(P, 0.3 * seed + 0.15 * np.sin(0.7 * t + seed)) + c


class Fio:
    def __init__(self, nodes=F2_NODES, x=5.95, y0=3.55, y1=-3.55, seed=4):
        self.nodes = nodes; self.n = len(nodes); self.x, self.y0, self.y1 = x, y0, y1
        self.u = np.linspace(0.03, 0.97, self.n); self.seed = seed

    def path(self, t, f0=0.0, f1=1.0, n=160, off=(0.0, 0.0), sway=1.0):
        u = np.linspace(f0, f1, n); y = self.y0 + (self.y1 - self.y0) * u
        x = self.x + sway * (0.09 * np.sin(2.1 * u * TAU / 2 + 0.6 * t) + 0.04 * np.sin(5.3 * u + 1.1 * t))
        return np.c_[x, y] + np.asarray(off)

    def node(self, i, t, off=(0.0, 0.0), sway=1.0):
        return self.path(t, self.u[i], self.u[i], 1, off, sway)[0]

    def draw(self, cv, t, op, state, z=40, grow=1.0, key="fio", off=(0.0, 0.0), sway=1.0, r=0.10, dim=1.0, col=None, screen=True):
        """grow: fração escorrida de cima para baixo. state(i,t) -> (bloom, crack). screen=True: coordenadas de TELA (fixo na borda)."""
        T = cv.to_world if screen else (lambda p: p); k = cv.s if screen else 1.0
        if op <= 0.004 or grow <= 0.005: return
        col = col or COL["teal"]
        P = T(self.path(t, 0, grow, 200, off, sway))
        glow(cv, key + ":t", P, mixc(col, BG, 0.35 * (1 - dim)), 1.6, op * 0.75 * dim, z, halo=0.9)
        # luz escorrendo pelo fio (pulso ambiente)
        g = (0.35 * t) % 1.2 - 0.1
        if 0 < g < grow:
            from .geom import sub_frac
            s = sub_frac(P, max(0, g / grow - 0.06), min(1, g / grow + 0.02))
            if s is not None: glow(cv, key + ":p", s, COL["o2"], 2.2, op * 0.5 * dim, z + 0.01, halo=1.0)
        if grow < 1: glowdots(cv, key + ":drip", P[-1:], 3.0, COL["o2"], op * 0.9, z + 0.02)
        for i in range(self.n):
            if self.u[i] > grow + 0.005: continue
            appear = sstep((grow - self.u[i]) / 0.03)
            b, c = state(i, t); c0 = T(self.node(i, t, off, sway)); rr = k * r * (0.75 + 0.25 * appear) * (1 + 0.3 * b)
            poly = bud(c0, rr, b, t, i + self.seed)
            base = mixc(mixc("#1A2A3A", COL["gold"], b), COL["blood"], c)
            cv.fill(f"{key}:n{i}", poly, base, op * appear, z + 0.1, grad=[mixc(base, BG, 0.5), base])
            rim = mixc(mixc(mixc(col, BG, 0.3), COL["gold_hi"], b), "#FF7A6B", c)
            glow(cv, f"{key}:r{i}", poly, rim, 1.3 + 1.2 * b, op * appear * (0.55 + 0.45 * max(b, c)) * (dim if b + c < 0.05 else 1),
                 z + 0.11, closed=True, halo=0.4 + 1.2 * b)
            if c > 0.02:                                                     # rachaduras de luz coral + fragmentos que caem
                rng = np.random.default_rng(i * 7 + 1); L = []
                for k in range(3):
                    a = rng.uniform(0, TAU); p = [c0]
                    for j in range(3): p.append(p[-1] + rr * 0.55 * c * np.array([np.cos(a), np.sin(a)])); a += rng.uniform(-0.9, 0.9)
                    L.append(np.array(p))
                cv.multistroke(f"{key}:k{i}", L, "#FFB0A0", 1.2, op * min(1, c * 1.5), z + 0.12)
                fall = np.c_[rng.uniform(-1, 1, 6) * rr, -np.linspace(0.2, 1, 6) * 0.6 * c] + c0
                glowdots(cv, f"{key}:fr{i}", fall, 1.6, "#FF7A6B", op * c * (1 - c) * 3, z + 0.12)


class Anel:
    """Anel da Estação v2 (pedido do diretor): pavio de brasa ABERTO e irregular, espessura variável, que se consome a partir
    da cabeça incandescente soltando faíscas; trecho consumido vira cinza pontilhada tênue. Nunca um círculo liso."""
    def __init__(self, seed=2):
        self.seed = seed; r = np.random.default_rng(seed); self.f = r.uniform([1.7, 4.3, 9.1], [2.2, 5.1, 10.3]); self.p = r.uniform(0, TAU, 3)

    def ring(self, c, r, t, a0=0.0, a1=TAU, n=220, rough=1.0):
        th = np.linspace(a0, a1, max(int(n * abs(a1 - a0) / TAU), 3))
        rr = r * (1 + rough * (0.045 * np.sin(self.f[0] * th + self.p[0] + 0.25 * t) + 0.022 * np.sin(self.f[1] * th + self.p[1] - 0.4 * t)
                               + 0.010 * np.sin(self.f[2] * th + self.p[2] + 1.1 * t)))
        return np.c_[c[0] + rr * np.sin(th), c[1] + rr * np.cos(th)]          # 0 rad = topo, sentido horário

    def draw(self, cv, t, op, c, r, frac=0.0, mode="run", z=45, light=1.0, key="anel", ignite=1.0):
        if op <= 0.004: return
        col = {"frozen": COL["o2_dim"], "run": COL["ecg"], "amber": COL["gold"], "red": "#FF5D5D", "ember": "#FF9A4A"}[mode]
        GAP = 0.22                                                             # pavio ABERTO: nunca fecha o círculo
        a_tail = GAP / 2; a_head = a_tail + (TAU - GAP) * (1 - frac) * ignite
        if a_head - a_tail < 0.02: return
        C = self.ring(c, r, t, a_tail, a_head, 240, rough=0.5 if mode == "frozen" else 1.0)
        n = len(C); u = np.linspace(0, 1, n)
        wob = 0.55 + 0.45 * np.abs(np.sin(7.3 * u * (a_head - a_tail) + self.p[0])) * (0.8 + 0.2 * np.sin(2 * t + 5 * u))
        base = cv.wpx(5.5) * wob * (0.35 + 0.65 * sstep(u / 0.12)) * (0.55 + 0.45 * sstep((1 - u) / 0.05))   # ponta da cauda fina
        if mode == "frozen":
            glow(cv, key + ":f", C, col, 1.4, op * 0.35 * (0.85 + 0.15 * np.sin(1.2 * t)), z, halo=0.5)
            return
        from .geom import ribbon
        k = 5
        for i in range(k):                                                     # corpo em gomos: cinza -> brasa -> incandescente
            sl = slice(i * (n - 1) // k, (i + 1) * (n - 1) // k + 1); f = (i + 0.5) / k
            cc = mixc(mixc(col, BG, 0.55), mixc(col, "#FFFFFF", 0.15), f ** 1.4)
            if len(C[sl]) < 3: continue                                     # pavio quase consumido (fim da estação)
            cv.fill(f"{key}:b{i}", ribbon(C[sl], base[sl]), cc, op * light * (0.55 + 0.45 * f), z)
        glow(cv, key + ":c", C, mixc(col, "#FFFFFF", 0.25), 1.2 * light, op * 0.8, z + 0.01, halo=1.0)
        if frac > 0.003:                                                        # cinza do trecho já consumido
            A = self.ring(c, r, t, a_head, TAU - GAP / 2, 120, rough=1.0)[::5]
            glowdots(cv, key + ":ash", A, 1.0, mixc(col, BG, 0.7), op * 0.45, z - 0.01)
        head = C[-1:]; glowdots(cv, key + ":h", head, 4.2 * light, mixc(col, "#FFFFFF", 0.4), op, z + 0.02)
        rng = np.random.default_rng(self.seed); ph = rng.uniform(0, 1, 12); vx = rng.normal(0, 1, (12, 2))
        age = (t * 0.9 + ph) % 1.0; sp = head + vx * (0.12 + 0.5 * age[:, None]) * r * 0.35 + np.c_[np.zeros(12), 0.25 * r * age]
        glowdots(cv, key + ":s", sp, 1.4, mixc(col, "#FFD9A0", 0.4), op * 0.8 * (1 - age).mean() * light, z + 0.02)
