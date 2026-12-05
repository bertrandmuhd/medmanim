# Semantic transformations

Use a transform when two things are *the same thing in a new state or representation*.

- **State change**: tracker-driven geometry (closed → open channel) instead of swapping images.
- **Representation change**: picture → abstraction. E.g. the labels placed on the anatomy in the integration scene
  *move and become* a linear chain `PA → Ca²⁺ → exocitose → glutamato → AMPA → PPSE`; braces group it as
  elétrico → químico → elétrico. The viewer sees that the summary *is* the mechanism.
- **Equation derivation**: `TransformMatchingTex` keeps shared symbols in place.
- **Scale change**: camera travel within one world rather than cutting to a new diagram.
- **Quantity ↔ object**: a glow/fill that follows the graph value.
Don't: transform unrelated shapes for flair (morphing a neuron into a heart) — continuity must carry meaning.
Use `ReplacementTransform` when the old object should disappear from the scene graph; `Transform` keeps the source
mobject (later references still work). `TransformMatchingShapes` for text reorderings.
