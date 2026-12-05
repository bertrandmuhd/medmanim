# Prototyping the key structure

The structure that carries the central transformation gets designed **in isolation before the scene is built**.

1. **Identify** the key structure and its fundamental transformation (e.g. a chamber whose cavity fills less;
   a membrane that fuses; a compartment that empties).
2. **Build its geometry separately** (a small prototype file or a function you can render alone): parametric outline
   from splines, thickness/area rules (e.g. incompressible wall: outer area = cavity area + constant), joints.
3. **Render test frames** at the zoom it will be seen, at the extreme states (normal, most changed) and 2–3 in between.
4. **Judge proportions and finish**: silhouette readable at a glance, curvature continuous, strokes consistent,
   no seams, junctions clean, contrast against the planned background.
5. **Test the fundamental transformation** as a short strip of stills or a low-res clip: is the change large enough,
   continuous, and readable without labels?
6. **Refine, then integrate.** Log each round (what was wrong, what changed) in the production's critique file.

Minimum: 2 rounds for every new key structure. Do not spend most of the time on secondary elements while the central
mechanism is still weak. Make every shape a function of one clock `t` so any instant can be rendered as a still
(`STILL_T=<t> manim -s ...`) — that makes prototyping and review cheap.
