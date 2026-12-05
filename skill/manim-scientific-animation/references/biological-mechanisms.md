# Animating biological mechanisms

Principle: show **configuration → permission → flow → consequence**.

| Mechanism | Representation | Motion that explains |
|---|---|---|
| voltage-gated channel | two pore halves + sensor paddles | sensors move first (leading phase of one tracker), then the gap opens; ions only cross through the gap |
| ligand-gated receptor (AMPA, nAChR, GABA-A) | clamshell ligand-binding domain + pore | ligand docks in the cleft → clamshell closes → pore opens (two stages); flux by ion species with counts reflecting the net current |
| membrane potential | charge pairs (+ out, − in) + small Vm trace | a front sweeps along the membrane; each pair rotates 180° when the front passes; trace and an interior tint follow the same variable |
| exocytosis | vesicle (membrane copy), SNARE helices, Ca²⁺ sensor | Ca²⁺ binds sensor → helices zip → omega shape → fusion pore → full collapse; cargo diffuses out |
| diffusion | seeded random walks with reflective bounds; trails | Brownian bridge to targets so arrival is narratively timed but motion is still random |
| transport (EAAT, pumps) | U-shaped carrier with alternating access | outward-open → substrate binds → rotate to inward-open → release → reset |
| gradients | particle density difference + label of direction | flux appears only when a pathway opens; magnitude ∝ gradient |
| signaling cascades | nodes and edges in a layout that mirrors space | activation propagates along edges with delays; amplification = branching counts |
| organ-level physiology (heart, lung) | simplified elastic outlines | geometry deformation coupled to a pressure/volume/flow graph |

Correctness checks
- Direction and relative magnitude of every flux (e.g. AMPA: Na⁺ in ≫ K⁺ out → net inward current).
- Order of events and approximate time scales (state slowdown factor on screen if relevant).
- Don't depict optional/minor pathways as the main one; mention omitted ones in notes (e.g. NMDA, Ca²⁺-permeable AMPA).
- Mark schematic choices (scale, number of molecules, slowed motion) in `research/scientific_notes.md`.
