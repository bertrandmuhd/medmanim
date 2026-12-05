#!/usr/bin/env python3
"""Run objective stats + Gemini-assisted listening on every narration segment -> reports/narration_review.json"""
import json, sys, pathlib, concurrent.futures as cf
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from audio_review import stats, listen
ROOT = pathlib.Path(__file__).resolve().parents[1]
TERMS = ["Ranvier","pré-sináptico","milivolts","sinaptotagmina","SNARE","glutamato","nanômetros","microssegundos",
         "AMPA","potássio","PPSE","pós-sináptico","astrócitos","milissegundo"]
dur = json.loads((ROOT/"audio/narration/durations.json").read_text())
only = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else None
def job(s):
    terms = [t for t in TERMS if t.lower() in s["text"].lower()]
    st = stats(ROOT/s["file"], s["text"])
    try:
        lj = json.loads(listen(ROOT/s["file"], ", ".join(terms) or "none", s["text"]))
    except Exception as e:
        lj = {"error": str(e)[:200]}
    return s["id"], {"stats": st, "listen": lj}
out_p = ROOT/"reports/narration_review.json"
res = json.loads(out_p.read_text()) if out_p.exists() else {}
segs = [s for s in dur["segments"] if not only or s["id"] in only]
with cf.ThreadPoolExecutor(6) as ex:
    for sid, r in ex.map(job, segs):
        res[sid] = r
out_p.write_text(json.dumps(res, ensure_ascii=False, indent=1))
for sid in sorted(res):
    r = res[sid]; L = r["listen"]; sc = L.get("scores", {}) if isinstance(L, dict) else {}
    issues = L.get("issues", []) if isinstance(L, dict) else []
    bad_terms = {k: v for k, v in (L.get("terms", {}) or {}).items() if "incorr" in json.dumps(v, ensure_ascii=False).lower() or '"correct": false' in json.dumps(v).lower() or "false" == str(v).lower()} if isinstance(L, dict) and isinstance(L.get("terms"), dict) else {}
    print(sid, r["stats"]["dur"], "s", r["stats"].get("wpm"), "wpm", "| scores", json.dumps(sc, ensure_ascii=False), "| bad terms:", json.dumps(bad_terms, ensure_ascii=False)[:300], "| issues:", len(issues))
