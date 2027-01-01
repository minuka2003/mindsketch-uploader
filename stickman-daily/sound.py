"""Generic SFX + music bed + VO mix, driven by the scene type of each line.
Usage: python3 sound.py script.json build/timeline.json build/vo.wav build/mix.wav"""
import json, sys
import numpy as np, soundfile as sf

SR = 48000
SCRIPT = json.load(open(sys.argv[1])); TL = json.load(open(sys.argv[2]))
SPEC = {l["id"]: l for l in SCRIPT["lines"]}
vo, vsr = sf.read(sys.argv[3], dtype="float32")
if vo.ndim > 1: vo = vo.mean(1)
idx = np.arange(int(len(vo) * SR / vsr)); vo = np.interp(idx * vsr / SR, np.arange(len(vo)), vo).astype(np.float32)
N = len(vo) + int(0.2 * SR)
rng = np.random.default_rng(3)
def noise(n): return rng.standard_normal(n).astype(np.float32)

def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def lp(x, a):  # one-pole lowpass, a in (0,1): smaller = darker
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += a * (x[i] - acc); y[i] = acc
    return y
def noise(n): return rng.standard_normal(n).astype(np.float32)

def whoosh(d=0.35, up=True):
    n = int(d * SR); x = noise(n); t = np.linspace(0, 1, n)
    out = np.zeros(n, np.float32); seg = 400
    for s in range(0, n, seg):
        f = t[s] if up else 1 - t[s]; a = 0.02 + 0.25 * f
        out[s:s + seg] = lp(x[s:s + seg], a)
    out -= lp(out, 0.01)
    return out * np.sin(np.pi * t) ** 2 * 1.6
def pop(f0=500, f1=1100, d=0.09):
    n = int(d * SR); t = np.arange(n) / SR; f = np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, d / 3) * 0.6
def click():
    n = int(0.12 * SR); t = np.arange(n) / SR
    return (noise(n) * env(n, 0.0005, 0.006) * 0.8 + np.sin(2 * np.pi * 90 * t) * env(n, 0.001, 0.04) * 0.9)
def thud(f=60, d=0.35):
    n = int(d * SR); t = np.arange(n) / SR; ff = f * (1 + 1.5 * np.exp(-t * 30))
    return np.sin(2 * np.pi * np.cumsum(ff) / SR) * env(n, 0.002, d / 3)
def splash():
    n = int(0.7 * SR); x = lp(noise(n), 0.35) * env(n, 0.003, 0.18)
    for _ in range(9):
        o = rng.integers(0, int(0.45 * SR)); p = pop(rng.uniform(300, 700), rng.uniform(900, 1600), 0.05) * 0.4
        x[o:o + len(p)] += p[:max(0, n - o)]
    return x * 0.9
def ding(f=1320, d=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t) + 0.2 * np.sin(2 * np.pi * 3.01 * f * t)) * env(n, 0.002, 0.3) * 0.35
def tick():
    n = int(0.03 * SR); return noise(n) * env(n, 0.0005, 0.004) * 0.5 + np.sin(2 * np.pi * 2000 * np.arange(n) / SR) * env(n, .0005, .006) * 0.3
def riser(d=0.9, f0=200, f1=900):
    n = int(d * SR); t = np.linspace(0, 1, n); f = f0 * (f1 / f0) ** t
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    return (tone + whoosh(d, True)[:n] * 0.5) * t ** 1.5
def zap():
    n = int(0.3 * SR); t = np.arange(n) / SR; f = 1800 * np.exp(-t * 12) + 300
    return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * env(n, 0.002, 0.08) * 0.18
def claps(d=1.2):
    n = int(d * SR); x = np.zeros(n, np.float32)
    for _ in range(26):
        o = rng.integers(0, n - 4000); c = lp(noise(2400), 0.6) * env(2400, 0.0005, 0.012) * rng.uniform(0.2, 0.5)
        x[o:o + 2400] += c
    return x * np.linspace(1, 0.3, n)

sfx = np.zeros(N, np.float32)
def put(sig, t, g=1.0):
    o = int(t * SR)
    if o >= N or o + len(sig) <= 0: return
    sig = np.asarray(sig, np.float32)
    if o < 0: sig = sig[-o:]; o = 0
    e = min(N, o + len(sig)); sfx[o:e] += g * sig[:e - o]

lines = TL["lines"]
gate_off = []          # (start, end) windows where the music drops out
end_click = None
for i, ln in enumerate(lines):
    sp = SPEC[ln["id"]]; sc = sp.get("scene", "story"); s = ln["start"]; e = ln["end"]
    t0 = 0.0 if i == 0 else s - 0.3
    if i == 0:
        put(click(), 0.05, 0.9); put(thud(50, 0.6), 0.08, 0.6)
    elif sc != SPEC[lines[i - 1]["id"]].get("scene"):
        put(whoosh(0.3), t0 - 0.05, 0.6)
    else:
        put(whoosh(0.25, False), t0, 0.4)
    if sp.get("label"): put(pop(), t0 + 0.35, 0.5)
    if sp.get("icon"): put(pop(700, 1300), t0 + 0.3, 0.4)
    if sc == "hook":
        for k in range(3): put(pop(260, 420, 0.07), t0 + 0.3 + k * 0.08, 0.35)
    elif sc == "turn":
        gate_off.append((s - 0.2, e + 0.3)); put(riser(max(0.5, e - s), 150, 700), s, 0.7)
        for k in range(4): put(click(), s + 0.5 + 0.12 * k, 0.4)
    elif sc == "title":
        put(click(), s, 0.9); put(thud(45, 0.9), s + 0.02, 0.9)
        put(pop(500, 1000), s + 0.6, 0.5); put(pop(600, 1200), s + 0.95, 0.5)
    elif sc == "stat":
        tb = t0 + 0.45 * ((lines[i + 1]["start"] - 0.3 if i + 1 < len(lines) else e) - t0)
        put(riser(0.7, 300, 900), t0 + 0.3, 0.45); put(riser(0.7, 300, 700), tb, 0.45); put(ding(), tb + 0.7, 0.9)
    elif sc == "think":
        put(riser(1.4, 200, 500), t0 + 0.5, 0.4); put(pop(), t0 + 1.3, 0.5)
    elif sc == "crowd":
        for k in range(3): put(pop(450, 950), t0 + 0.15 * k, 0.45)
    elif sc == "payoff":
        put(ding(990, 0.8), t0 + 0.6, 0.5); put(claps(), t0 + 0.7, 0.5)
    elif sc == "end":
        end_click = e - 0.12
        put(click(), end_click, 1.0); put(thud(50, 0.5), end_click + 0.01, 0.5)

# ------------------------------------------------ music bed (soft plucks, Am F C G @ 92 bpm)
bpm = 92; beat = 60 / bpm
chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
mus = np.zeros(N, np.float32)
def pluck(midi, d, g):
    f = 440 * 2 ** ((midi - 69) / 12); n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * env(n, 0.004, 0.35) * g
tt = 0.0; bar = 0
while tt < N / SR:
    ch = chords[bar % 4]
    o = int(tt * SR); bass = pluck(ch[0] - 12, beat * 4, 0.5); e = min(N, o + len(bass)); mus[o:e] += bass[:e - o]
    for b in range(8):
        p = pluck(ch[[0, 1, 2, 1, 2, 0, 1, 2][b]] + 12, beat, 0.22); o2 = int((tt + b * beat / 2) * SR); e2 = min(N, o2 + len(p))
        if o2 < N: mus[o2:e2] += p[:e2 - o2]
    tt += beat * 4; bar += 1
mus = lp(mus, 0.25)
t_ = np.arange(N) / SR
gate = np.ones(N, np.float32)
for a, b in gate_off: gate[(t_ > a) & (t_ < b)] = 0.0
if end_click is not None: gate[t_ > end_click] = 0.0
gate = lp(gate, 0.002)
venv = lp(np.abs(np.pad(vo, (0, N - len(vo)))), 0.0015)
duck = 1 - 0.55 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
mus = mus / (np.abs(mus).max() + 1e-9) * 0.16 * gate * duck

mix = np.pad(vo, (0, N - len(vo))) + sfx * 0.32 + mus
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
sf.write(sys.argv[4], np.stack([mix, mix], 1), SR)
print("mix", round(N / SR, 2), "peak", round(float(np.abs(mix).max()), 3))
