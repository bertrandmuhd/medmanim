"""Tipografia legível no celular (bíblia §4 + defeitos 6/7): Inter peso MEDIUM, contorno escuro suave, sem caixas.
Tamanhos definidos pela ALTURA DE X em px de 1080p (mín. 28 px p/ labels) -> convertidos para font_size Manim.
Em 390 px de largura (celular), 28 px de x em 1080p ≈ 5.7 px de x (≈ 8 px de maiúscula), o piso pedido pelo Crítico."""
import numpy as np
from manim import Text, MEDIUM, SEMIBOLD
from .core import PX1080, COL
from .geom import sstep, clamp

XH_MIN = 28                     # px (1080p) — piso global de fs(px) explícito (bíblia §4; compat. com cenas existentes)
LABEL_XH = 40                   # px (1080p) — piso dos RÓTULOS (Labels, role "label"): 40 px ≈ 8,1 px de altura-x a 390 px de largura
SIZES = dict(label=40, body=40, title=52, formula=60, caption=36)   # altura de x alvo (px 1080p)
Z_TITLE = 90                    # títulos/fórmulas ficam SEMPRE acima das estruturas (estruturas ≤ ~40, labels 60)
_XH48 = None


def xh48():
    """Altura de x do Inter em font_size 48 (unidades de tela), medida uma vez."""
    global _XH48
    if _XH48 is None:
        _XH48 = Text("x", font="Inter", weight=MEDIUM, font_size=48).height
    return _XH48


def xh_px(font_size):
    """Inverso de fs(): altura de x (px 1080p) de um font_size Manim."""
    return font_size / 48.0 * xh48() * PX1080


def fs(role_or_px):
    """font_size Manim para uma altura de x em px 1080p (ou um papel de SIZES). Nunca abaixo de XH_MIN."""
    px = SIZES[role_or_px] if isinstance(role_or_px, str) else float(role_or_px)
    px = max(px, XH_MIN); return 48.0 * (px / PX1080) / xh48()


def rise(t, t0, dur=0.9, stagger=0.035, dy=0.12):
    """Glyph animator: cada letra sobe e acende em sequência (para Canvas.text(glyph=...))."""
    def g(i, n):
        u = sstep((t - t0 - i * stagger) / dur); return u, -dy * (1 - u)
    return g


import re, warnings


def lint_units(s):
    """Unidades sempre completas: avisa PA sem mmHg ('120/80'), FC sem bpm etc. Retorna lista de problemas."""
    bad = []
    if re.search(r"\b\d{2,3}\s*/\s*\d{2,3}\b(?!\s*(mmHg|%|pts|min))", s) and "mmHg" not in s: bad.append("PA sem 'mmHg'")
    if re.search(r"\b\d+\s*(?:/min|rpm|irpm)\b", s) is None and re.search(r"\bFC\s*\d+\b(?!\s*bpm)", s): bad.append("FC sem 'bpm'")
    if re.search(r"\b(?:SpO₂|SpO2|SaO₂)\s*\d+(?!\s*%)", s): bad.append("saturação sem '%'")
    for b in bad: warnings.warn(f"medflix_lib.typo: '{s}': {b}")
    return bad


def label_text(cv, key, s, anchor, op, z=60, color=None, role="label", align="c"):
    lint_units(s); cv.text(key, s, anchor, fs(role), op, z, color=color, align=align)


def title(cv, key, s, anchor, t, t0, op=1.0, z=70, color=None):
    """Título solto. z é elevado a ≥ Z_TITLE: sempre acima das estruturas (vasos, células). Halo automático sobre fundo claro."""
    lint_units(s); cv.text(key, s, anchor, fs("title"), op, max(z, Z_TITLE), color=color, weight=SEMIBOLD, glyph=rise(t, t0))


def formula(cv, key, tokens, center, t, t0, op=1.0, z=70, role="formula", gap=0.18):
    z = max(z, Z_TITLE)
    """tokens: [(texto, cor), ...] — termos destacados por cor (ex.: DC dourado, CaO₂ ciano). Centralizada em `center` (tela).
    Cada token entra com atraso (leitura guiada) e respira levemente (movimento ambiente)."""
    f = fs(role); ws = [cv.text_bbox(s, f)[0] for s, _ in tokens]; total = sum(ws) + gap * (len(ws) - 1)
    x = center[0] - total / 2
    for i, ((s, c), w) in enumerate(zip(tokens, ws)):
        u = sstep((t - t0 - 0.22 * i) / 0.7); breathe = 0.02 * np.sin(1.3 * t + i)
        cv.text(f"{key}:{i}", s, (x + w / 2, center[1] + breathe - 0.15 * (1 - u)), f, op * u, z,
                color=c or COL["txt"], align="c")
        x += w + gap
