"""Art direction for the glutamatergic synapse film. Colours carry meaning (see storyboard/art_direction.md)."""
BG          = "#0A0F1E"   # extracellular space / background
CYTO_PRE    = "#131B31"   # presynaptic cytoplasm
CYTO_POST   = "#12212B"   # postsynaptic cytoplasm (slightly teal)
CYTO_ASTRO  = "#1B1830"   # astrocyte cytoplasm (violet)
MEM_EDGE    = "#9DB0CF"   # membrane leaflets
MEM_BAND    = "#2A3654"   # membrane hydrophobic core
MEM_EDGE_A  = "#A99BD1"   # astrocyte membrane edge
MYELIN      = "#3A4766"
ELEC        = "#56C8F5"   # electrical events: AP, depolarization, Vm traces
ELEC_SOFT   = "#2B6E8C"
PLUS        = "#FF8A80"
MINUS       = "#7FC4FF"
CA          = "#FFC145"   # Ca2+
GLU         = "#7DE38C"   # glutamate
NA          = "#FF6FA3"   # Na+
K           = "#B79CFF"   # K+
VGCC_BODY   = "#5E6E98"
VGCC_EDGE   = "#B9C6E4"
AMPA_BODY   = "#2C9C92"
AMPA_EDGE   = "#9FE6DA"
LBD         = "#3FB8A9"
SNARE_V     = "#FFB37A"
SNARE_T     = "#C79BFF"
SYT         = "#FFD98A"
EAAT        = "#C3B5F0"
TEXT        = "#D3DCEB"
TEXT_DIM    = "#8C99B3"
THRESH      = "#FF8A80"
FONT        = "IBM Plex Sans"
FRAME_W     = 14.222222222222221

# ---------------------------------------------------------------- roles (v1 values)
AP          = ELEC        # action potential (presynaptic electrical event)
DEPOL       = ELEC        # depolarized-membrane colour
PPSE        = ELEC        # postsynaptic Vm curve
NA_GLOW     = ELEC        # glow of the postsynaptic compartment during Na+ influx
VES_EDGE    = MEM_EDGE    # vesicle membrane
POST_EDGE   = MEM_EDGE    # postsynaptic membrane
VES_FILL    = "#16302A"
AP_CORE     = "#BFF0FF"
VES_FILL_A  = 1.0
CHAN_FILL_A = 1.0
PARTICLE_SMOOTH = 0.0     # gaussian smoothing (frames) of Brownian tracks; >0 = curved drifting paths
V2          = False
MEM_PX      = None        # None = stacked world-scale bilayer (v1); number = single screen-constant line (v2)
GLOW_KINDS  = {"ap", "na", "state"}   # which glows are drawn

# ---------------------------------------------------------------- v2: style reference ref01 (thin hollow linework)
import os as _os
if _os.environ.get("STYLE") == "v2":
    V2 = True
    BG, CYTO_PRE, CYTO_POST, CYTO_ASTRO = "#0B1320", "#111C30", "#16142A", "#1A1530"
    MEM_EDGE, MEM_BAND, MEM_EDGE_A = "#7994B5", "#7994B5", "#9A86D6"
    POST_EDGE   = "#7B68B5"
    MYELIN      = "#22324D"
    AP          = "#2DC653"   # green AP dot / front
    DEPOL       = "#FCA311"   # membrane turns orange when depolarized
    ELEC        = "#2DC653"
    PPSE        = "#FFB5A7"
    NA_GLOW     = "#9D0208"
    PLUS, MINUS = "#F4978E", "#8EC5FF"
    CA          = "#FFB703"
    GLU         = "#00B4D8"
    NA          = "#FF8FA3"
    K           = "#C3A6FF"
    VES_EDGE    = "#3A9BD9"
    VGCC_BODY, VGCC_EDGE = "#C77D0A", "#FCA311"
    AMPA_BODY, AMPA_EDGE, LBD = "#0B5C8C", "#48B5F0", "#1C86C2"
    EAAT        = "#B9A6F2"
    TEXT, TEXT_DIM = "#E9ECEF", "#9AA6B8"
    THRESH      = "#E9C46A"
    FONT        = "Inter"
    MEM_PX      = 3.0
    VES_FILL    = "#0E2440"
    AP_CORE     = "#C9F7D4"
    CHAN_FILL_A = 0.55
    PARTICLE_SMOOTH = 4.0
    GLOW_KINDS  = {"ap", "na"}
