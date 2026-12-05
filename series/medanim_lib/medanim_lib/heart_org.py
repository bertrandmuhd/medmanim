"""Coração orgânico (novo arquivo, E01): câmaras/vasos de chambers.four_chamber (átrios, VCS/VCI/AP/aorta em arco,
pulmonares em funil) + coronárias e fibras do heart.py na MESMA geometria do showcase. Fibrilação = micro-contrações rápidas
(7 Hz) das câmaras. Nó sinusal no AD junto à desembocadura da VCS.
H = OrganicHeart(center, scale); H.draw(cv,t,op,key,z,beat,tremor,cor_off,cor_grow,cor_op,fib_op,dim); H.pt('sa'|'ra'|'lv'|...)."""
import numpy as np
from .chambers import four_chamber
from .heart import Heart
from .geom import sstep

SA_LOCAL = (-0.80, 1.06)          # junção AD–VCS (VCS entra no AD em (-0.82, 1.05) no four_chamber)


class OrganicHeart:
    def __init__(self, center=(0, 0), scale=1.0):
        self.C = np.asarray(center, float); self.S = scale
        self.cs = four_chamber(center, scale); self.h = Heart(center, scale); self.out = self.h.out

    def W(self, P):
        return self.C + self.S * np.asarray(P, float)

    def pt(self, k):
        if k == "sa": return self.W(SA_LOCAL)
        return self.cs.pt(k)

    def outline(self, t, **kw):
        return self.h.outline(t, **{k: v for k, v in kw.items() if k in ("tremor", "beat")})

    def outline_pts(self):
        return self.cs.outline_pts()

    def draw(self, cv, t, op, key="oh", z=12, beat=0.0, tremor=0.0, cor_off=0.0, cor_grow=1.0, cor_op=1.0, fib_op=0.0, dim=0.0, fade=None):
        if op <= 0.004: return
        o = op * (1 - 0.65 * dim)
        if tremor > 0:                                                           # FV: tremor de alta frequência, sem batimento
            self.cs.draw(cv, 0.3 + (t * 7.3 * 0.833) % 0.833 + 0.0 * t, o, key, z, beat=0.35 * tremor, fade=fade)
        else:
            self.cs.draw(cv, t, o, key, z, beat=beat, fade=fade)
        if cor_op > 0.01 or fib_op > 0.01:
            self.h.draw_overlay(cv, t, o, key + "ov", z + 1.6, tremor=0.6 * tremor, cor_off=cor_off, cor_grow=cor_grow, fib_op=fib_op, cor_op=cor_op)
