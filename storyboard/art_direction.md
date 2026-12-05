# Direção de arte — sinapse glutamatérgica

- **Fundo** `#0A0F1E` (azul-noite) — contraste alto para elementos luminosos sem parecer “neon”.
- **Membranas**: bicamada desenhada como dois traços sobrepostos no mesmo caminho (borda 15 + banda 9) — lê-se como bicamada lipídica sem desenhar fosfolipídios.
- **Citoplasmas**: pré-sináptico azul-ardósia, pós-sináptico verde-petróleo escuro, astrócito violeta-escuro — diferenciação por matiz, não por saturação.
- **Paleta semântica** (`scenes/synapse_glutamate/style.py`): ELEC `#56C8F5`, Ca²⁺ `#FFC145`, glutamato `#7DE38C`, Na⁺ `#FF6FA3`, K⁺ `#B79CFF`; limiar em vermelho suave. Cada cor = um significado durante o vídeo inteiro.
- **Tipografia**: IBM Plex Sans (Pango/Text), pesos regular/medium; rótulos curtos, ancorados por linhas‑guia finas; unicode para íons (Ca²⁺) — `<sup>` empurrava o texto. Tamanho mínimo efetivo ~18 pt a 1080p (`frame_label` compensa a escala da câmera).
- **Brilho**: classe `Glow` (camadas concêntricas de baixa opacidade) usado só para estados (despolarização, microdomínio de Ca²⁺) — nunca decorativo.
- **Geometria**: contornos por splines suaves fechadas (`smooth_closed`), uniões booleanas com orientação normalizada (`ccw`), tubos com junções que penetram no corpo (sem emendas visíveis).
- **Movimento**: `smooth` para câmera e mudanças de estado; `linear` para frentes de onda e relógios; partículas com trilhas determinísticas (Brownian bridge) — mesmo resultado a cada render.
- **Escala**: um único mundo; overview = 5× a largura do quadro. Atenção: no MovingCameraScene os traços são em coordenadas de mundo — o zoom engrossa traços (decisão consciente: overview com traços finos, detalhe com bicamada visível).
- **Evitar**: caixas de texto, setas genéricas para “abriu”, partículas que não obedecem à física, zooms sem propósito.
