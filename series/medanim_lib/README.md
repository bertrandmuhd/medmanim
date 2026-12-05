# medanim_lib — biblioteca Manim CE para animações médicas educativas (bíblia visual v0.7)

Uso: `sys.path.insert(0, "series/medanim_lib")` e depois `from medanim_lib import ...`.
Venv: `.venv` (Manim CE 0.22.1, Cairo). Base: `showcase_zs/paint.py` (renderizador por frame:
cada elemento é função pura de t, desenhado num pool de VMobjects persistentes). **API estável**: assinaturas abaixo
só ganham kwargs novos com padrão; módulos novos (ex.: do E01) entram como arquivos separados, sem editar estes.

## Modelo de cena
```python
from medanim_lib import Shot, render, COL
class Cena(Shot):
    duration = 12.0
    def camera(self, t): return self.cam(t)          # (centro (2,), largura do quadro em mundo)
    def draw(self, cv, t): ...                        # chamadas cv.* / módulos abaixo
render(Cena(), "out.mp4", fps=15, res=480)            # -ql; final: fps=30, res=1080. tail_black=0.5 s (padrão)
render(Cena(), "dir/", stills=[1.0, 4.5])             # PNGs de checagem
```
Unidades: "tela" = quadro padrão 14.22×8 (1 unidade = 135 px em 1080p); larguras de traço em **px de 1080p** (constantes em qualquer zoom).

## Módulos (API)
| módulo | API | uma linha |
|---|---|---|
| `core` | `COL`, `BG`, `mixc(a,b,t)`, `Canvas` (`stroke, fill, multistroke, streaks, dots, text, text_bbox, to_world, to_screen, wpx, onscreen`), `Shot`, `render(shot, out, t0, t1, fps, res, crf, tail_black, stills)` | canvas immediate-mode + render → libx264 High, yuv420p, +faststart |
| `geom` | `sstep, sstep5, win, band, spline, arclen, resample, normals, ribbon, sub_frac, at_frac, tangent_at, rot, blob, shrink, seg_dist` | curvas orgânicas (nada de primitiva Manim) |
| `glow` | `glow(cv,key,pts,color,px,op,z,closed,halo,core)`, `glowdots(cv,key,centers,rpx,color,op,z)`, `rim_fill(cv,key,poly,base,rim,op,z,rim_px,halo,inner)`, `feather_fill(cv,key,poly,color,op,z,layers,spread_px)`, `postfx(src,dst,bloom,sigma,vignette,grain,audio,crf)` | luz como material: núcleo + halos, rim light, máscara alpha orgânica, bloom/vinheta/grão em RGB |
| `camera` | `CameraPath([(t,cx,cy,w),...], drift=0.0025)` → `cam(t)`; `.speed_report(fps)`; `wvis(w,a,b,c,d)` | spline C2 em (x, y, log w) + micro-deriva handheld (nunca parada); visibilidade por zoom |
| `labels` | `L = Labels(max_px=40, pad_px=10, role="label", safe_px=40)`; `L.add(key,text,anchor_fn,t_in,t_out,color,prio,fade,prefer)`; `rects = L.draw(cv,t,obstacles=pts_mundo,z,op)`; `L.qa` (max_dist_px, overlaps, clipped, hidden); `overlaps(rects)` | label preso ao alvo (guia fina + pino de luz): pino→glifos ≤ 38 px garantido, **safe area 40 px** (nunca cortado: sem posição válida ele some), anti-colisão (24 direções), piso de altura-x 40 px, halo automático |
| `typo` | `fs(role_or_px)`, `xh_px(font_size)`, `SIZES` (label 40, body 40, caption 36, title 52, formula 60), `XH_MIN=28` (piso de `fs(px)` explícito), `LABEL_XH=40` (piso dos rótulos), `Z_TITLE=90`, `lint_units(s)`, `rise(t,t0)`, `label_text(...)`, `title(cv,key,s,anchor,t,t0,op,z,color)`, `formula(cv,key,[(txt,cor),...],center,t,t0,op,z)` | tamanhos por altura-x (px 1080p), Inter MEDIUM/SEMIBOLD, contorno escuro suave, sem caixas |
| `particles` | `Dust(n,seed,span).draw(cv,t,op)`, `PathFlow(path,hw,n,speed).draw(cv,t,op,key,color,z,rpx)`, `orbit(cv,key,center,t,n,r,...)` | poeira em paralaxe, fluxo dentro do vaso, órbitas de O₂ (sem branco puro) |
| `waves` | `ecg(t,hr)`, `abp(t,hr,sys,dia)`, `pleth(t,hr)`, `Trace(f,x0,y0,width,height,norm,span,color,hi,px)` → `.draw(cv,t,op,key,z)`, `.head(t)`, `.points(t)` | ECG DII / PA com incisura / pleth; traçado com cauda de fósforo e cabeça brilhante |
| `cells` | `rbc_outline(R,tilt,para)`, `draw_rbc(cv,key,center,ang,R,t,tilt,para,sat,op,z)`, `Cell(center,size,seed,color,elong,ang).draw(cv,t,op,key,z)`, `mito_shape(L,W,bend,nf,seed)`, `draw_mito(cv,key,shape,center,ang,op,t,z,s)`, `scatter(box,n,rmin,seed)` | hemácia bicôncava (Evans–Fung) com tumbling/paraquedas e oxy→desoxy; células/mitocôndrias únicas por seed |
| `vessels` | `Vessel(ctrl,r0,r1,color,rim,tip_start,tip_end,grad).draw(cv,op,key,z,grow,rim_px)`, `branch_tree(root,ang,r0,depth,seed,L0,gap)`, `draw_tree(cv,segs,op,key,color,rim,z,grow)`, `tree_crossings(segs)`, `tube_poly(c,hw)`, `murray(r,asym)` | vasos que afunilam, pontas redondas/em fade, árvore Murray sem cruzamentos |
| `narration` | `synth`, `assemble`, `srt`, `loudnorm(src,dst,I,TP,refine=True)`, `measure(p)`, `mux(video,audio,out,srt_path,channels=2)`; **novo:** `ambience(total,level_db,seed)`, `sfx(kind,dur,pan,gain_db,width,f)` (`whoosh`/`thump`/`chime`), `mix_stereo(narr_wav,events,total,out,amb_db,duck_db)`, `audio_info(p)`, `stereo_stats(p)` | TTS pt-BR via o helper externo `tts_run.sh` (chave só dentro do script) + SRT alinhado às pausas + **mix estéreo** (ambiência, efeitos com pan/largura, ducking sob a fala) + -16 LUFS / TP ≤ -1,5 |
| `vessels` (novo kwarg) | `Vessel(..., flare_start=0, flare_end=0, flare_len=0.16)` | raiz em funil (alarga ao entrar na câmara); vasos curvos (arco aórtico) agora desenham em segmentos com degradê correto |
| `wall` | `CapillaryWall(path,hw,thickness,seed,n_nuclei,color,lumen,fade_ends).draw(cv,t,op,key,z)`; `.z_lumen` (hemácias em z > z_lumen) | **endotélio = parede do tubo**: banda com células fusiformes, núcleos que abaulam só o contorno EXTERNO, lúmen opaco por cima; pontas dissolvem |
| `chambers` | `four_chamber(center,scale)` → `H.draw(cv,t,op,key,z,beat,fade)`, `H.pt(nome)`, `H.outline_pts()`; `Chamber(...)`, `ChamberSystem(...)` | coração anterior de 4 câmaras (silhueta do showcase + lobos AD/VD/AE/VE) com VCS, VCI, AP, Ao (arco), VPs em funil sob as câmaras: sem bola, sem tampa |
| `qa` | `probe(p)`, `contact_sheet(video,out,every,cols)`, `freezes(video,n,d=2.5)` | checagens rápidas |

Regras de uso: **unidades completas** (`typo.lint_units` avisa "120/80" sem mmHg, FC sem bpm, SpO₂ sem %); títulos/fórmulas
sobem para z ≥ 90 automaticamente (sempre acima das estruturas, que ficam ≤ ~40); contraste do texto é automático (o `render()`
amostra o fundo sob cada texto e cresce o halo escuro sobre fundo claro/vermelho; em `stills` roda 2 passadas). rim por baixo + corpo opaco (vessels) já impede linhas internas; para sumir algo use o `op` dos
módulos (eles escurecem de forma opaca, sem transparência vazando). Ponha contornos de vasos/células em
`obstacles` dos `Labels`.

## Defeitos da calibração (showcase_zs) corrigidos na lib
1. **Veia cava = tubo** → `Vessel` (+ `chambers.four_chamber`): largura variável (r0→r1, com alargamento na entrada), curva spline, gradiente ao longo (`grad=[venoso, violeta]`), rim light + especular, `tip_start="fade"` (dissolve fora do quadro) e `tip_end="none"` sob a câmara desenhada no mesmo esquema rim-por-baixo → entra sem tampa nem borda.
2. **Coronária com tampas brancas / pincel nas bifurcações / linha atravessando** → `draw_tree`: rim é um traço largo SOB os corpos opacos, então só a borda da união aparece; pontas terminais com calota redonda no perfil; lúmen com pontas redondas (junção sem emenda); alargamento na bifurcação; z-order por camadas globais.
3. **Arteríolas se cruzando, pontas retas, label solto** → `branch_tree` testa cada ramo contra todos (distância ≥ soma das meias-larguras + gap; senão gira/encurta/poda); `tree_crossings()` = 0 no teste; afunilamento de Murray; `Labels` ancora no ramo com guia e acompanha a câmera.
4. **Hemácias-feijão clonadas** → perfil bicôncavo real (Evans–Fung), tumbling contínuo face↔perfil, palidez central, paraquedas variável, `sat` oxy→desoxy ao longo do capilar, raio/fase por célula.
5. **Retângulo semitransparente vazando** → `feather_fill` (máscara orgânica com alpha em gradiente) e fades por escurecimento opaco em `Vessel`/`draw_tree`.
6. **Texto ilegível a 390 px** → `typo.fs()` por altura-x; v2: rótulos ≥ 40 px (≈ 8,1 px a 390 px de largura), título 52, fórmula 60, peso MEDIUM, halo escuro automático sobre vermelho/claro.
7. **Fórmula DO₂ pequena** → `typo.formula` com tokens coloridos (DC dourado, CaO₂ ciano), 60 px de altura-x (1,5× o label), entrada guiada e respiração; no teste fica ~5 s.
9. **Partículas estourando/piscando** → `glowdots`/`Dust` com contagem moderada, núcleos sem #FFFFFF, cintilação lenta.
10. **Mitocôndrias clonadas** → `mito_shape(L,W,bend,nf,seed)` + `scatter` Poisson-disk (escala/rotação/seed por instância).
11. **Fade final colado no último frame** → `render(tail_black=0.5)`.
12. **Sem narração/SRT** → módulo `narration` (TTS + SRT alinhado + loudnorm -16 LUFS / TP -1,5).
8 (abertura longa) é decisão de roteiro/edição: a lib dá `CameraPath` + morphs, mas não impõe isso.

## Teste
`test/make.sh` → `test/out/medanim_lib_smoke_ql.mp4`, `medanim_lib_smoke_contact.png`, `smoke.srt`, `smoke_narr.wav`.

## v2 — decisões de direção sobre o parecer do Crítico (medanim_lib_smoke)
1. **Legibilidade**: rótulos com altura-x ≥ 40 px @1080p (≈ 8,1 px a 390 px). *Nota:* a diretiva dizia "8 px a 390 px ≈ 22 px em 1080p", mas 8 px a 390 px
   equivalem a ≈ 39 px em 1080p (390/1920); adotei o número em px de tela (8 px), por isso 40 px. `fs(px)` explícito mantém o piso global 28 px (compat. com
   cenas existentes, ex.: relógios `fs(30)` do E01); só `Labels`/`SIZES` subiram. Halo escuro automático sobre vermelho/claro (`Canvas.text`, `probe_bg`).
2. **Labels**: pino→glifos ≤ 38 px (medido, `L.qa["max_dist_px"]`), safe area de 40 px, nunca cortado (sem posição válida ou com colisão o rótulo some — pode "piscar" ao sair).
3. **Parede vascular**: `wall.CapillaryWall` (endotélio = banda do tubo; lúmen opaco por cima; núcleos só no contorno externo).
4. **Câmaras**: `chambers.four_chamber` (sem bola; vasos em funil sob as câmaras; arco aórtico sem corte). `Vessel` ganhou `flare_*` e desenho segmentado para curvas.
5. **Áudio**: estéreo; `narration.mix_stereo` (ambiência, whoosh/thump/chime com pan e largura, ducking); loudness -16 LUFS e TP ≤ -1,5 dBTP com passo de refino. "mmHg" no label de PA + `lint_units`.
6. **Camadas**: `typo.title`/`formula` z ≥ 90; no teste o título agora fica acima do capilar (antes passava sob ele em ~00:10,4, não aos 13 s).
Correção do README: true peak medido no smoke v1 = -1,4 dBTP (não -1,5). Medidas do v2 abaixo em `test/out/qa_v2.json`.
