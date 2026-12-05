# medmanim

**PT-BR** · [English below](#english)

Animações científicas e médicas feitas com [Manim Community](https://www.manim.community/) (Cairo, CPU) para educação médica — base técnica da **Medflix Originals**, uma série de vídeos curtos de estudo para medicina. Criado por um estudante de medicina, com o **Grok / Grok Bot** escrevendo e revisando o código.

## O que tem aqui

| pasta | conteúdo |
|---|---|
| `scenes/` | cena de exemplo completa: *transmissão sináptica glutamatérgica* (`scenes/synapse_glutamate/`) + utilitários (`scenes/lib/`: timing guiado por narração, geometria, partículas) |
| `series/medflix_lib/` | biblioteca de renderização por frame (`Canvas`, `Shot`, `render`): luz como material (glow/rim), câmera com spline, rótulos anti-colisão, ECG/PA, partículas, coração/vasos orgânicos, tipografia por altura-x. Veja o README interno |
| `skill/manim-scientific-animation/` | guia + scripts + exemplos para produzir animações científicas narradas (storyboard → timeline → render → mix → QA) |
| `tools/` | scripts de render por segmentos, mix de áudio, contact sheets, TTS (Gemini), revisão de narração |
| `config/`, `script/`, `storyboard/`, `reports/` | linha do tempo, roteiro, direção de arte e relatórios de teste do exemplo |
| `README_studio_original.md` | README original do estúdio (referencia vídeos/áudios que **não** estão neste repositório) |

Não estão incluídos: vídeos renderizados, áudio, imagens, ambientes virtuais e material de estudo/provas.

## Instalação

```bash
# requisitos do sistema: Python 3.11–3.13, FFmpeg 6+, Cairo/Pango, LaTeX (opcional)
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.lock.txt      # Manim CE 0.22.x, numpy, scipy, pillow...
```

## Renderizar uma cena

```bash
# prévia rápida (480p15) de algumas seções da cena de exemplo
SCENES=1,2,3 STOP_AFTER=3 manim -ql scenes/synapse_glutamate/synapse.py SynapticTransmission
# versão final 1080p30
manim -qh --fps 30 scenes/synapse_glutamate/synapse.py SynapticTransmission
```

A cena usa as durações de narração de `config/timeline.json`; o áudio não está incluído (a narração original foi gerada por TTS com `GEMINI_API_KEY` lida do ambiente — nenhuma chave fica no repositório). `series/medflix_lib` pode ser usada sozinha: `sys.path.insert(0, "series/medflix_lib")` e `from medflix_lib import Shot, render, COL`. Os módulos `narration.synth/srt` precisam de scripts auxiliares externos (variável `MEDFLIX_TOOLS`).

## Aviso

Conteúdo didático e esquemático; **não** substitui revisão científica por especialista nem deve ser usado para decisão clínica. Sem dados de pacientes.

Licença: MIT.

---

## English

Scientific / medical animations built with [Manim Community](https://www.manim.community/) (Cairo, CPU-only) for medical education — the technical foundation of **Medflix Originals**, a series of short study videos for medical students. Created by a medical student, with **Grok / Grok Bot** writing and reviewing the code.

### Contents

- `scenes/` — full example scene (*glutamatergic synaptic transmission*) + helpers (`scenes/lib/`: narration-driven timing, geometry, particles)
- `series/medflix_lib/` — per-frame rendering library (`Canvas`, `Shot`, `render`): light-as-material glow/rim, spline camera paths, collision-free labels, ECG/ABP traces, particles, organic heart/vessels, x-height typography
- `skill/manim-scientific-animation/` — guide, scripts and examples for narrated scientific animation (storyboard → timeline → render → mix → QA)
- `tools/` — segment renderer, audio mix, contact sheets, Gemini TTS, narration review
- `config/`, `script/`, `storyboard/`, `reports/` — timeline, script, art direction and test reports of the example

Not included: rendered videos, audio, images, virtual environments, exam/study material.

### Install

```bash
# system: Python 3.11–3.13, FFmpeg 6+, Cairo/Pango, LaTeX (optional)
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.lock.txt
```

### Render a scene

```bash
SCENES=1,2,3 STOP_AFTER=3 manim -ql scenes/synapse_glutamate/synapse.py SynapticTransmission   # quick preview
manim -qh --fps 30 scenes/synapse_glutamate/synapse.py SynapticTransmission                       # final 1080p30
```

The scene reads narration timings from `config/timeline.json`; audio is not included (original narration used TTS with `GEMINI_API_KEY` read from the environment — no keys are stored here). `series/medflix_lib` works standalone. `narration.synth/srt` need external helper scripts (`MEDFLIX_TOOLS`).

### Disclaimer

Didactic, schematic content — not a substitute for expert scientific review and not for clinical decisions. No patient data.

License: MIT.
