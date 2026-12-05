#!/usr/bin/env python3
"""Render script/roteiro.md (pedagogical script) from narration.json + measured timeline. Re-run after any narration change."""
import json, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
nar = json.loads((R / "script/narration.json").read_text()); tl = json.loads((R / "config/timeline.json").read_text())
seg_t = {s["id"]: s for s in tl["segments"]}
GOALS = {
 1: ("Propagação do potencial de ação", "Situar: um neurônio inteiro; o PA salta entre nódulos; aproximação contínua até o terminal.", "conceito essencial"),
 2: ("Despolarização do terminal", "Repouso negativo (cargas + V_m = −70 mV) → onda de despolarização inverte as cargas; surgem os canais Ca_v na zona ativa.", "primeiro mecanismo"),
 3: ("Entrada de cálcio", "Causa→efeito: despolarização desloca sensores, poro abre, Ca²⁺ entra a favor do gradiente e forma microdomínios junto às vesículas.", "causa e efeito"),
 4: ("Exocitose", "Vesículas com glutamato; SNARE ancoradas; Ca²⁺ liga sinaptotagmina → zíper SNARE → poro de fusão → liberação.", "novo elemento"),
 5: ("Difusão do glutamato", "Escala da fenda (dezenas de nm); passeio aleatório com rastro; chegada aos receptores.", "mecanismo físico"),
 6: ("Receptores AMPA", "Ligação → mudança conformacional → poro abre → Na⁺ entra, K⁺ sai pouco → corrente resultante para dentro.", "consequência fisiológica"),
 7: ("PPSE", "Gráfico V_m construído progressivamente, acoplado ao brilho da espinha; graduação; limiar e somação.", "quantitativo"),
 8: ("Encerramento do sinal", "Difusão + captação por EAAT (astrócito, acesso alternado); receptores fecham; retorno ao basal.", "complexidade"),
 9: ("Integração final", "Câmera afasta; replay encadeado; cadeia de rótulos agrupada em elétrico → químico → elétrico.", "integração"),
}
L = ["# Roteiro científico — Transmissão sináptica química excitatória glutamatérgica", "",
     f"*Gerado de `script/narration.json` + `config/timeline.json` por `script/build_roteiro.py`. Voz: `{nar['voice']}` · modelo `{nar['model']}` · estilo base: “{nar['base_style']}”.*", "",
     f"**Duração planejada (medida dos áudios + pausas):** {tl['total']:.2f} s ({int(tl['total']//60)}:{tl['total']%60:04.1f}) · {sum(len(s['text'].split()) for s in nar['segments'])} palavras · fala total {sum(s['dur'] for s in tl['segments']):.1f} s.", "",
     "Arco pedagógico: conceito essencial → primeiro mecanismo → novos elementos → causa/efeito → quantitativo → encerramento → integração. ",
     "Fontes e simplificações declaradas: `research/references/references.md`, `research/scientific_notes.md`.", ""]
for sc in tl["scenes"]:
    k = sc["scene"]; g = GOALS[k]
    L += [f"## Cena {k} — {g[0]}  ({sc['start']:.2f}–{sc['end']:.2f} s, {sc['dur']:.1f} s)", "", f"*Objetivo ({g[2]}):* {g[1]}", "",
          "| seg | início | fala | pausa antes / respiro depois | interpretação | texto |", "|---|---|---|---|---|---|"]
    for s in nar["segments"]:
        if s["scene"] != k: continue
        t = seg_t[s["id"]]
        L.append(f"| {s['id']} | {t['start']:.2f} s | {t['dur']:.2f} s | {s['pause_before']} / {s['hold_after']} s | {s.get('delivery') or '(estilo base)'} | {s['text']} |")
    L.append("")
(R / "script/roteiro.md").write_text("\n".join(L)); print("script/roteiro.md")
