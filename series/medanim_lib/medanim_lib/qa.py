"""QA rápido: ffprobe, contact sheet (tile), freezedetect (nada parado > 2,5 s)."""
import json, re, subprocess


def probe(p):
    r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_name,codec_type,width,height,r_frame_rate,sample_rate,profile",
                                   "-of", "json", str(p)], capture_output=True, text=True).stdout)
    return r


def contact_sheet(video, out, every=1.0, cols=4, width=480):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf",
                    f"fps=1/{every},scale={width}:-2,drawtext=text='%{{pts\\:hms}}':x=8:y=8:fontsize=18:fontcolor=white@0.8,tile={cols}x4:padding=4:color=0x02050A",
                    "-frames:v", "1", "-update", "1", str(out)], check=True)
    return out


def freezes(video, n=0.003, d=2.5):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", f"freezedetect=n={n}:d={d}", "-map", "0:v", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return re.findall(r"freeze_start: ([\d.]+)", r)
