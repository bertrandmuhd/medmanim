"""Source of truth for narration text (pt-BR) -> script/narration.json.
pause_before: silence (s) inserted before the segment; hold_after: visual dwell after speech (s)."""
import json, pathlib
BASE_STYLE = "calm, measured science documentary narration"
S = [
 ("s01",1,1.2,0.8,"gentle, intriguing opening","Cada pensamento, cada movimento, nasce de uma conversa entre neurônios."),
 ("s02",1,0.6,1.0,None,"Quando um neurônio dispara, o potencial de ação percorre o axônio, saltando de um nódulo de Ranvier ao seguinte."),
 ("s03",1,0.5,3.2,None,"Vamos segui-lo até o terminal pré-sináptico."),
 ("s04",2,0.5,0.8,None,"Em repouso, o interior do terminal é negativo: cerca de menos setenta milivolts."),
 ("s05",2,0.4,1.6,"slight emphasis on the reversal","A chegada do potencial de ação inverte essa polaridade por um instante."),
 ("s06",2,0.4,1.4,None,"Quem percebe essa mudança são os canais de cálcio dependentes de voltagem, agrupados na zona ativa."),
 ("s07",3,0.4,0.8,None,"Seus sensores de voltagem se deslocam, e o poro se abre."),
 ("s08",3,0.3,1.0,None,"O cálcio, muito mais concentrado fora da célula, entra a favor do gradiente."),
 ("s09",3,0.3,1.6,None,"Formam-se pequenas nuvens de cálcio, ao lado das vesículas."),
 ("s10",4,0.5,0.8,None,"Cada vesícula guarda milhares de moléculas de glutamato. Algumas já estão ancoradas à membrana pelas proteínas SNARE."),
 ("s11",4,0.4,1.2,None,"O cálcio se liga à sinaptotagmina, o complexo SNARE se fecha como um zíper, e as membranas se fundem."),
 ("s12",4,0.4,1.4,"a quiet sense of wonder at the speed","O glutamato é liberado na fenda. Tudo isso em menos de um milissegundo."),
 ("s13",5,0.5,0.5,None,"A fenda mede apenas algumas dezenas de nanômetros."),
 ("s14",5,0.3,1.6,None,"O glutamato a atravessa por difusão, em movimento aleatório, e em microssegundos alcança o outro lado."),
 ("s15",6,0.5,0.8,None,"Ali estão os receptores AMPA, canais iônicos ativados pelo glutamato."),
 ("s16",6,0.3,1.2,None,"A ligação muda a forma do receptor, e o canal se abre."),
 ("s17",6,0.4,1.6,None,"Entra sódio, sai um pouco de potássio. O saldo é uma corrente para dentro, que despolariza a membrana."),
 ("s18",7,0.6,0.6,None,"Essa despolarização é o potencial pós-sináptico excitatório, o PPSE."),
 ("s19",7,0.3,1.4,None,"Ele sobe rapidamente e decai em poucos milissegundos."),
 ("s20",7,0.4,2.0,None,"É uma resposta graduada: mais glutamato, mais receptores abertos, maior a amplitude."),
 ("s21",7,0.5,2.6,"contrast between the first and second sentence","Sozinho, um PPSE raramente atinge o limiar. Mas vários, somados, podem fazer o neurônio disparar."),
 ("s22",8,0.6,0.5,None,"Para que a próxima mensagem seja nítida, o sinal precisa terminar."),
 ("s23",8,0.4,1.6,None,"O glutamato se dispersa e é capturado por transportadores, sobretudo nos astrócitos."),
 ("s24",8,0.4,1.8,None,"Os receptores se fecham, e a sinapse volta ao repouso."),
 ("s25",9,0.6,0.5,None,"Vejamos tudo em sequência."),
 ("s26",9,0.3,0.8,None,"O potencial de ação despolariza o terminal. O cálcio entra. As vesículas se fundem."),
 ("s27",9,0.4,1.2,None,"O glutamato atravessa a fenda, ativa os receptores AMPA, e surge o PPSE."),
 ("s28",9,0.6,3.5,"concluding, warm, a little slower","Um sinal elétrico, convertido em químico, e de novo em elétrico, em cerca de um milissegundo."),
]
cfg = {"model": "gemini-3.8-flash-tts", "voice": "pt-br-storyteller-1", "language": "pt-BR",
       "base_style": BASE_STYLE, "out_dir": "audio/narration", "timeline_out": "audio/narration/durations.json",
       "segments": [dict(id=i, scene=sc, pause_before=pb, hold_after=ha, delivery=d, text=t) for i,sc,pb,ha,d,t in S]}
old = pathlib.Path(__file__).with_name("narration.json")
if old.exists():  # preserve per-segment take numbers (regeneration history)
    takes = {s["id"]: s.get("take", 0) for s in json.loads(old.read_text())["segments"]}
    for s in cfg["segments"]:
        if takes.get(s["id"]): s["take"] = takes[s["id"]]
old.write_text(json.dumps(cfg, ensure_ascii=False, indent=2))
print(len(S), "segments,", sum(len(t.split()) for *_, t in S), "words")
