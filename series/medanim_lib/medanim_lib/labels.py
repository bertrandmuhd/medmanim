"""Labels presos ao alvo (bíblia §5; defeitos 3 e 6): âncora no mundo -> linha-guia fina -> texto solto (sem caixa).
Garantias automáticas da engine (v2):
- Distância pino -> glifos ≤ max_px (padrão 40 px @1080p), medida e registrada em self.qa["max_dist_px"].
- Safe area (padrão 40 px da borda): o retângulo do texto NUNCA sai dela. Candidatos fora são descartados; se a âncora está
  perto demais da borda para caber, o rótulo some com fade (nunca aparece cortado) — contado em qa["hidden"].
- Prevenção de colisão gulosa por prioridade (24 direções) contra outros labels, obstáculos (pontos no mundo) e histerese.
- Piso de legibilidade: altura-x ≥ typo.LABEL_XH (40 px @1080p ≈ 8 px a 390 px) mesmo que role seja um número menor.
- Contraste automático: o halo escuro cresce quando o fundo sob o texto é claro/vermelho (cv.text amostra o fundo)."""
import numpy as np
from .core import COL, PX1080
from .typo import fs, LABEL_XH, lint_units
from .geom import sstep, band
from .glow import glowdots

ANG = np.deg2rad(np.arange(0, 360, 15.0))
ANG = ANG[np.argsort(np.abs(np.angle(np.exp(1j * (ANG - np.pi / 4)))), kind='stable')]   # prefere diagonal sup-dir


class Labels:
    def __init__(self, max_px=40, pad_px=10, role="label", safe_px=40):
        self.items = []; self.state = {}; self.gap = (max_px - pad_px) / PX1080; self.pad = pad_px / PX1080; self.role = role
        self.max_px = max_px; self.safe = safe_px / PX1080; self.last_rects = []; self.last_pins = []
        self.qa = dict(max_dist_px=0.0, overlaps=0, clipped=0, hidden=0, frames=0)

    def add(self, key, text, anchor, t_in, t_out, color=None, prio=0, fade=0.5, prefer=None):
        """anchor: callable t -> ponto no mundo (segue o alvo animado). prefer: ângulo preferido (rad)."""
        lint_units(text)
        self.items.append(dict(key=key, text=text, anchor=anchor, t_in=t_in, t_out=t_out, color=color, prio=prio,
                               fade=fade, prefer=prefer))

    def _fs(self):
        return max(fs(self.role), fs(LABEL_XH))

    def draw(self, cv, t, obstacles=None, z=60, op=1.0):
        """obstacles: array (n,2) de pontos no MUNDO a evitar (ex.: contornos de vasos). Retorna retângulos (tela)."""
        F = self._fs(); obs = cv.to_screen(obstacles) if obstacles is not None and len(obstacles) else np.zeros((0, 2))
        hx, hy = 14.2222222 / 2 - self.safe, 4.0 - self.safe; placed, pins = [], []
        for it in sorted(self.items, key=lambda i: -i["prio"]):
            a_op = band(t, it["t_in"], it["t_in"] + it["fade"], it["t_out"] - it["fade"], it["t_out"]) * op
            if a_op <= 0.01: self.state.pop(it["key"], None); continue
            a = cv.to_screen(it["anchor"](t)); w0, h0 = cv.text_bbox(it["text"], F); w, h = w0 + 2 * self.pad, h0 + 2 * self.pad
            prev = self.state.get(it["key"]); best = None

            gap_t = 0.95 * self.max_px / PX1080                                   # distância pino -> GLIFOS (≤ max_px, com folga de 5%)

            def geom(ang):
                u = np.array([np.cos(ang), np.sin(ang)]); e = min(w0 / 2 / max(abs(u[0]), 1e-6), h0 / 2 / max(abs(u[1]), 1e-6))
                c = a + u * (gap_t + e); return c, u, (c[0] - w / 2, c[0] + w / 2, c[1] - h / 2, c[1] + h / 2)

            inside = lambda r: r[0] >= -hx and r[1] <= hx and r[2] >= -hy and r[3] <= hy
            for ang in ANG:
                c, u, r = geom(ang); cost = 0.0
                if not inside(r): cost += 1e6 + 200 * (max(0, r[1] - hx) + max(0, -hx - r[0]) + max(0, r[3] - hy) + max(0, -hy - r[2]))
                for q in placed:
                    ox = max(0, min(r[1], q[1]) - max(r[0], q[0])); oy = max(0, min(r[3], q[3]) - max(r[2], q[2]))
                    cost += 1e4 * ox * oy + (50 if ox * oy > 0 else 0)
                if len(obs): cost += 8.0 * np.count_nonzero((obs[:, 0] > r[0]) & (obs[:, 0] < r[1]) & (obs[:, 1] > r[2]) & (obs[:, 1] < r[3]))
                if prev is not None: cost += 4.0 * (1 - np.cos(ang - prev))          # histerese
                if it["prefer"] is not None: cost += 1.0 * (1 - np.cos(ang - it["prefer"]))
                if best is None or cost < best[0]: best = (cost, ang)
            tgt = best[1]; cur = tgt if prev is None else prev + np.angle(np.exp(1j * (tgt - prev))) * 0.25   # gira suave
            c, u, r = geom(cur)
            if (not inside(r)) or any(min(r[1], q[1]) > max(r[0], q[0]) and min(r[3], q[3]) > max(r[2], q[2]) for q in placed):
                cur = tgt; c, u, r = geom(cur)                                  # transição inválida: salta ao alvo livre
            self.state[it["key"]] = cur
            if (not inside(r)) or any(min(r[1], q[1]) > max(r[0], q[0]) and min(r[3], q[3]) > max(r[2], q[2]) for q in placed):
                self.qa["hidden"] += 1; self.qa.setdefault("hidden_keys", {}); self.qa["hidden_keys"][it["key"]] = self.qa["hidden_keys"].get(it["key"], 0) + 1
                continue                                                          # sem posição válida (borda/colisão): some — nunca cortado/sobreposto
            placed.append(r)
            gl = (c[0] - w0 / 2, c[0] + w0 / 2, c[1] - h0 / 2, c[1] + h0 / 2)      # retângulo dos glifos (sem pad)
            dx = max(gl[0] - a[0], 0, a[0] - gl[1]); dy = max(gl[2] - a[1], 0, a[1] - gl[3])
            self.qa["max_dist_px"] = max(self.qa["max_dist_px"], float(np.hypot(dx, dy) * PX1080)); pins.append(a)
            col = it["color"] or COL["txt"]
            p0 = cv.to_world(a + u * 0.05); p1 = cv.to_world(a + u * gap_t)
            gr = sstep((t - it["t_in"]) / (it["fade"] * 1.2))
            cv.stroke(it["key"] + ":ld", np.array([p0, p0 + (p1 - p0) * gr]), col, 1.6, a_op * 0.8, z - 0.1)
            glowdots(cv, it["key"] + ":pin", [cv.to_world(a)], 2.4, col, a_op, z - 0.05)
            cv.text(it["key"], it["text"], c, F, a_op, z, color=col)
        self.last_rects, self.last_pins = placed, pins
        self.qa["overlaps"] += overlaps(placed); self.qa["frames"] += 1
        self.qa["clipped"] += sum(1 for r in placed if not (r[0] >= -hx - 1e-6 and r[1] <= hx + 1e-6 and r[2] >= -hy - 1e-6 and r[3] <= hy + 1e-6))
        return placed


def overlaps(rects):
    """QA: nº de pares de labels sobrepostos no frame (deve ser 0)."""
    n = 0
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            if min(a[1], b[1]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[2], b[2]): n += 1
    return n
