import json, re, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
cfg = json.load(open(sys.argv[1])); out = sys.argv[3]
k = Kokoro(sys.argv[2]+"/kokoro-v1.0.onnx", sys.argv[2]+"/voices-v1.0.bin")
def syl(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    if not w: return 1
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and n > 1 and not w.endswith("le"): n -= 1
    return max(1, n)
SR = 24000; t = 0.35; chunks = [np.zeros(int(SR*0.35), np.float32)]; lines = []
for ln in cfg["lines"]:
    s, sr = k.create(ln["text"], voice=cfg["voice"], speed=cfg["speed"], lang="en-us"); assert sr == SR
    s = s.astype(np.float32)
    # trim leading/trailing silence
    a = np.abs(s); thr = 0.02*a.max(); idx = np.where(a > thr)[0]
    s = s[max(0, idx[0]-int(.03*SR)): idx[-1]+int(.06*SR)]
    dur = len(s)/SR
    # word timing: find speech segments (energy) and weight words by syllables + punctuation pauses
    words = ln["text"].split()
    w8 = [syl(w) + (1.2 if re.search(r"[.?!]$", w) else 0.5 if re.search(r"[,]$", w) else 0) + (1.5 if w.endswith("...") else 0) for w in words]
    tot = sum(w8); c = 0; wt = []
    for w, x in zip(words, w8):
        st = t + dur*c/tot; c += x; en = t + dur*c/tot
        wt.append({"w": w, "start": round(st,3), "end": round(en,3)})
    lines.append({"id": ln["id"], "text": ln["text"], "start": round(t,3), "end": round(t+dur,3), "words": wt})
    chunks += [s, np.zeros(int(SR*ln["gap"]), np.float32)]
    t += dur + ln["gap"]
audio = np.concatenate(chunks); audio = audio/np.abs(audio).max()*0.89
sf.write(out+"/vo.wav", audio, SR)
json.dump({"duration": len(audio)/SR, "lines": lines}, open(out+"/timeline.json","w"), indent=1)
print("total", len(audio)/SR)
for l in lines: print(l["id"], l["start"], l["end"])
