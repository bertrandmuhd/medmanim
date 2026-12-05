# Etapa 4 — Teste do pipeline Gemini TTS

**Credencial:** lida exclusivamente de variável de ambiente dentro do Python (`GEMINI_API_KEY`, com fallback `_2`/`_3`); nunca impressa, registrada ou versionada. Nenhum log deste projeto contém a chave.

**SDK/API:** `google-genai` 3.6.1 (SDK oficial), Interactions API (`client.interactions.create`, `api_version=v1beta`), saída `audio/l16` 24 kHz embrulhada em WAV.
Modelos TTS listados na documentação oficial (consultada em 2026‑11‑19): `gemini-3.8-flash-tts` (maior fidelidade), `gemini-3.8-flash-lite-tts`, além dos anteriores `gemini-3.1-flash-tts-preview` / `gemini-2.5-pro-preview-tts`. Prioridade = qualidade → **`gemini-3.8-flash-tts`**.
Vozes: `client.voices.list(language_code=["pt-BR"])` retornou 107 vozes da biblioteca estendida pt‑BR.

## Comparação de vozes (mesmo texto de teste ~32 s com termos médicos)
Notas = naturalidade / tom documental / conforto de ritmo / clareza. Avaliação automática por `tools/audio_review.py --listen` (Gemini 3.8 Flash transcreve e pontua — **auxílio, não substitui escuta humana**) + métricas de sinal.

| voz | estilo | resultado |
|---|---|---|
| pt-br-storyteller-10 | calmo documentário | 9 / 9.5 / 9 / 10; 97 wpm |
| pt-br-storyteller-10 | variante _b (mais expressiva) | 9 / 9 / 9 / 10; 101 wpm |
| pt-br-storyteller-8 | calmo documentário | 8.5 / 9.5 / 8.5 / 10; “pausas um pouco marcadas demais” |
| Charon (prebuilt) | calmo documentário | 8 / 9 / 8 / 10; “cadência ligeiramente entrecortada e robótica” |
| pt-br-storyteller-1 | variante _b | 8 / 9 / 9 / 9; **sinaptotagmina com tônica errada**; 120 wpm (rápido) |
| **pt-br-storyteller-1** | “calm, measured science documentary narration” | **10/10/10/10** (naturalidade, tom documental, conforto de ritmo, clareza); termos pré-sináptico, despolariza, sinaptotagmina, SNARE, glutamato, AMPA, pós-sináptico: todos “correct”; 100 wpm, −19 LUFS |

Arquivos: `audio/narration/voice_tests/*.wav` (não versionados), `reports/voice_test_*.json`.

## Pipeline de produção (`tools/tts_gemini.py`)
- Fonte única: `script/narration.json` (28 segmentos; estilo base + `delivery` opcional por segmento; `take` para forçar nova tomada).
- Cache por trecho: `sha256(model|voice|style|text|formato|take)` → `audio/narration/cache/<sid>_<hash>.wav`; só trechos alterados são re-sintetizados (`synth CONFIG --only s06,s18 --new-take`).
- Pós: corte de silêncio (−45 dB, margem 80 ms, fades 5 ms) → `audio/narration/sNN.wav`; durações → `audio/narration/durations.json` → `tools/build_timeline.py` → `config/timeline.json`.
- Revisão: `tools/review_narration.py` → `reports/narration_review.json` (transcrição + notas por segmento). Regenerados após revisão: s01, s03, s06, s18 (s01 e s06 também reescritos). Resultado final: 28/28 transcrições corretas, notas 8–10. “SNARE” pronunciado à inglesa (aceito — é como se fala em aula).

## Limitações honestas
- Apenas 6 dos 28 segmentos receberam instrução de interpretação específica (`delivery`); os demais usam o estilo base. Funcionou bem na avaliação automática, mas o brief pedia instruções específicas para cada segmento — próxima produção deve preencher todos.
- Nenhuma escuta humana foi feita por mim; as notas são de um modelo.
