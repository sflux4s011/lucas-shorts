"""Build one finished short from a JSON spec.
Usage: python3 make_short.py spec.json out.mp4 [voice]
spec = {"title": "...", "shots": [{"line": "spoken text", "cap": ["LINE ONE", "LINE *TWO*"], "style": "chart",
         "word": "", "icon": "star", "pal": "midnight_gold", "v": 0, "num": ["365","DAYS"], "seed": 1, "t0": 0.3, "hook": false}, ...]}
Styles: particles icon_draw liquid_fill kinetic_type progress_rings chart wire_3d iso_city horizon orbit dot_wave tunnel
        split_compare timeline checklist phone_ui.  Palettes: see gen.PAL. Icons: see gen.ICONS.
Captions: wrap a whole word in *stars* to color it, e.g. "*WORD*" or "*WORD?*" (never "*WORD*?").
"""
import sys, os, json, subprocess, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen import render_clean, PAL
from tts import say

spec = json.load(open(sys.argv[1])); out = sys.argv[2]; voice = sys.argv[3] if len(sys.argv) > 3 else "af_heart"
fem = voice.startswith(("af_", "bf_"))
items, clips = [], []
for i, s in enumerate(spec["shots"]):
    sp = dict(id=9000 + i, style=s["style"], icon=s.get("icon", "star"), word=s.get("word", ""), pal_name=s.get("pal", "midnight_gold"),
              pal=PAL[s.get("pal", "midnight_gold")], v=s.get("v", 0), num=tuple(s.get("num", ["365", "DAYS"])), seed=s.get("seed", i))
    a, sr = say(s["line"], voice, 1.05)
    nz = np.nonzero(np.abs(a) > 0.01)[0]; a = a[max(0, nz[0] - 200): nz[-1] + 1200]; clips.append(a)
    items.append(dict(spec=sp, cap=s["cap"], dur=max(1.6, len(a) / sr + 0.35), t0=s.get("t0", 0.3), cap_t0=1.5 if s.get("hook") else 0))
items[-1]["dur"] += 0.6
total = sum(it["dur"] for it in items)
vo = np.zeros(int(total * sr) + sr); t = 0
for it, a in zip(items, clips):
    k = int((t + 0.08) * sr); vo[k:k + len(a)] += a; t += it["dur"]
base = out[:-4]
sf.write(base + ".vo.wav", vo, sr)
render_clean(items, base + ".tmp.mp4", music=base + ".music.wav")
chain = ("aresample=48000,highpass=f=90,equalizer=f=220:t=q:w=1:g=2,equalizer=f=5000:t=q:w=1:g=3" if fem else
         "asetrate=24000*0.94,aresample=48000,atempo=1.0638,highpass=f=70,equalizer=f=120:t=q:w=1:g=4")
chain += ",acompressor=threshold=0.08:ratio=4:attack=5:release=120:makeup=2,aecho=0.8:0.5:45:0.10"
flt = (f"[1:a]aresample=48000[m];[2:a]{chain},volume=1.6,asplit[v][v2];[m][v]sidechaincompress=threshold=0.03:ratio=8:attack=10:release=250[md];"
       "[md]volume=0.55[mm];[mm][v2]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", base + ".tmp.mp4", "-i", base + ".music.wav", "-i", base + ".vo.wav", "-filter_complex", flt,
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
for f in (".tmp.mp4", ".music.wav", ".vo.wav"): os.remove(base + f)
print("OK", out, round(total, 1), "s")
