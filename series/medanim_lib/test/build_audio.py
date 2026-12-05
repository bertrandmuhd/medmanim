"""Narração do smoke test v2: TTS (cache) -> timeline -> mix ESTÉREO (ambiência + efeitos abertos, ducking) -> loudnorm -16 LUFS -> SRT -> medição."""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from medanim_lib import narration as N
HERE = pathlib.Path(__file__).resolve().parent; NJ = HERE / "script/narration.json"; OUT = HERE / "out"; OUT.mkdir(exist_ok=True)
T0, TOTAL = 0.6, 14.1
wavs = N.synth(NJ)
seg = json.loads(NJ.read_text())["segments"][0]
N.assemble([(T0, wavs["T_01"])], TOTAL, OUT / "narr_raw.wav")
EV = [(0.05, "thump", dict(dur=0.8, pan=(-0.25, -0.25), gain_db=-17, width=0.3)), (0.9, "thump", dict(dur=0.8, pan=(-0.25, -0.25), gain_db=-19, width=0.3)),
      (3.0, "whoosh", dict(dur=1.8, pan=(-0.75, 0.75), gain_db=-24, width=0.8, f=(250, 2600))),
      (5.2, "whoosh", dict(dur=1.6, pan=(0.7, -0.6), gain_db=-24, width=0.8, f=(400, 3200))),
      (8.4, "chime", dict(dur=2.4, pan=(0.55, 0.55), gain_db=-22, width=0.6, f=(660, 0))),
      (10.2, "chime", dict(dur=2.4, pan=(-0.5, -0.5), gain_db=-23, width=0.6, f=(880, 0)))]
N.mix_stereo(OUT / "narr_raw.wav", EV, TOTAL, OUT / "mix_raw.wav", amb_db=-33, duck_db=-8)
N.loudnorm(OUT / "mix_raw.wav", OUT / "smoke_narr.wav", I=-16.0, TP=-1.5)
N.srt([(T0, seg["text"], wavs["T_01"])], OUT / "smoke.srt")
print(json.dumps(N.measure(OUT / "smoke_narr.wav")), N.audio_info(OUT / "smoke_narr.wav"), N.stereo_stats(OUT / "smoke_narr.wav"))
