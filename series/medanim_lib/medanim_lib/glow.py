"""Glow ("luz como material") + pós-processamento ffmpeg.
- glow(): núcleo + 2 halos (largura x3 / x7.5, opacidade baixa) — linha luminosa.
- rim_fill(): silhueta preenchida com gradiente + rim light + halo externo (substitui formas chapadas).
- feather_fill(): máscara orgânica de alpha em gradiente (camadas encolhidas) — corrige o defeito 5 (retângulo semitransparente vazando).
- postfx(): bloom (split+gblur+screen), vinheta e grão leves, em ffmpeg sobre o mp4 renderizado."""
import subprocess
import numpy as np
from .core import COL, BG, mixc
from .geom import shrink, normals


def glow(cv, key, pts, color, px, op, z, closed=False, halo=1.0, core=None):
    if op <= 0.004 or pts is None or len(pts) < 2: return
    if halo > 0:
        cv.stroke(key + ":h2", pts, color, px * 7.5, op * 0.055 * halo, z - 0.02, closed)
        cv.stroke(key + ":h1", pts, color, px * 3.0, op * 0.17 * halo, z - 0.01, closed)
    cv.stroke(key, pts, core or color, px, op, z, closed)


def glowdots(cv, key, centers, rpx, color, op, z, core=None):
    """Motes de luz: halo suave + núcleo (raio em px 1080p). core nunca branco puro (defeito 9: piscar no celular)."""
    if op <= 0.004 or centers is None or len(centers) == 0: return
    cv.dots(key + ":h", centers, cv.wpx(rpx * 2.6), color, op * 0.16, z - 0.01)
    cv.dots(key, centers, cv.wpx(rpx), core or color, op, z)


def rim_fill(cv, key, poly, base, rim, op, z, rim_px=2.2, halo=0.8, inner=None, gdir=None):
    """Corpo com gradiente (base->inner), contorno luminoso (rim light) e halo externo."""
    if op <= 0.004: return
    inner = inner or mixc(base, BG, 0.55)
    from manim import UP, RIGHT
    cv.fill(key + ":f", poly, base, op * 0.92, z, grad=[inner, base], gdir=gdir if gdir is not None else UP)
    glow(cv, key + ":r", poly, rim, rim_px, op * 0.9, z + 0.01, closed=True, halo=halo)


def feather_fill(cv, key, poly, color, op, z, layers=6, spread_px=40):
    """Mancha com borda em gradiente de alpha: camadas encolhidas progressivamente, cada uma de opacidade baixa.
    Resultado = alpha cresce suavemente da borda ao centro; zero arestas retas."""
    if op <= 0.004: return
    d = cv.wpx(spread_px) / layers
    for i in range(layers):
        cv.fill(f"{key}:l{i}", shrink(poly, d * i), color, op / layers * 1.15, z + i * 0.001)


def postfx(src, dst, bloom=0.35, sigma=None, vignette=True, grain=3, audio=None, crf="18"):
    """Bloom aditivo (screen) + vinheta + grão sutil. sigma ~ 1% da altura. audio: wav/m4a para mux (AAC 48k)."""
    import json
    h = int(json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height",
                                       "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]["height"])
    sg = sigma or max(2.0, h * 0.012)
    vf = ("[0:v]format=gbrp,split[a][b];"  # blend em RGB: em YUV o screen desloca a croma (tom roxo)
          f"[b]gblur=sigma={sg:.1f},curves=all='0/0 0.35/0.12 1/1'[g];"
          f"[a][g]blend=all_mode=screen:all_opacity={bloom}" + (",vignette=PI/5" if vignette else "")
          + (f",noise=alls={grain}:allf=t" if grain else "") + ",format=yuv420p[v]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", src]
    if audio: cmd += ["-i", audio]
    cmd += ["-filter_complex", vf, "-map", "[v]"]
    if audio: cmd += ["-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-profile:v", "high", "-crf", crf, "-movflags", "+faststart", dst]
    subprocess.run(cmd, check=True); return dst
