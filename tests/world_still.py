import sys, os; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from manim import *
from scenes.synapse_glutamate.world import *
from scenes.synapse_glutamate import style as S
class WorldStill(MovingCameraScene):
    def construct(self):
        self.camera.background_color = S.BG
        pre = mem(presyn_neuron(), S.CYTO_PRE); post = mem(postsyn_neuron(), S.CYTO_POST); ast = mem(astro_outline(), S.CYTO_ASTRO, S.MEM_EDGE_A)
        self.add(post, pre, ast); self.add(mem(presyn_nucleus(), "#1A2440"))
        segs, nodes = myelin_segments()
        for sg in segs: self.add(sg.set_stroke(S.MYELIN, 230).set_cap_style(CapStyleType.ROUND))
        for x in VGCC_X: self.add(make_vgcc(x, PRE_Y, 0.0 if x < 0 else 1.0))
        for i, x in enumerate(AMPA_X): self.add(make_ampa(x, POST_Y, [0, 0.3, 0.7, 1][i]))
        for x in DOCK_X: self.add(mem(Circle(radius=VES_R).move_to([x, PRE_Y + 0.64, 0]), "#1A2A2A"))
        self.add(mem(omega_path(-3.5, PRE_Y, VES_R, 0.25, 0.0), None))
        self.add(make_eaat([5.05, 0.3, 0], 0), make_eaat([5.0, -0.4, 0], PI))
        if os.environ.get("OV"): self.camera.frame.set(width=OVERVIEW_W).move_to(OVERVIEW_CENTER)
