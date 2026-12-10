"""효과음 합성 + 영상 소리에 섞기. 사용: python add_sfx.py 입력.mp4 출력.mp4 이벤트.json
이벤트: [[시각(초), "종류", 음량(0~1, 생략시 1)], ...]  종류: key(자연스러운 타자) tick pop(톡) thud(쿵) whoosh(휙) ding(띠링)
소리는 numpy로 직접 합성(저작권 없음). 기본 최대 음량은 -20dBFS 안팎으로 작게(목소리가 묻히지 않게)."""
import sys, json, subprocess, numpy as np
vid, out, ev = sys.argv[1:4]
SR = 44100
rng = np.random.default_rng(1)
def env(n, a=0.003, tau=0.08):
    t = np.arange(n) / SR; e = np.exp(-t / tau); e[:int(a * SR)] *= np.linspace(0, 1, int(a * SR)); return e
def lp(x, k): return np.convolve(x, np.ones(k) / k, mode="same")
def tick():
    n = int(0.03 * SR); x = lp(rng.standard_normal(n), 3) - lp(rng.standard_normal(n), 12); return x * env(n, 0.001, 0.008) * 0.9
def pop():
    n = int(0.12 * SR); t = np.arange(n) / SR; f = 500 + 500 * np.exp(-t / 0.03); return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.04)
def thud():
    n = int(0.22 * SR); t = np.arange(n) / SR; f = 55 + 90 * np.exp(-t / 0.03)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.07); x[:int(0.01 * SR)] += lp(rng.standard_normal(int(0.01 * SR)), 4) * 0.5; return x
def whoosh():
    n = int(0.45 * SR); x = rng.standard_normal(n); x = lp(x, 14) * 1.0; t = np.linspace(0, 1, n)
    return x * np.sin(np.pi * t) ** 2 * 1.4
def ding():
    n = int(0.7 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1318 * t) + 0.45 * np.sin(2 * np.pi * 1976 * t) + 0.2 * np.sin(2 * np.pi * 2637 * t)) * env(n, 0.002, 0.18)
def key():
    """자연스러운 키보드 타자음: 눌림(딸깍) + 살짝 뒤 떼짐, 매번 음높이·세기가 조금씩 다름"""
    n = int(0.12 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    f0 = rng.uniform(1700, 2600); amp = rng.uniform(0.7, 1.0)
    click = lp(rng.standard_normal(n), 2) * np.exp(-t / 0.0018)                       # 눌림 순간의 짧은 마찰음
    body = np.sin(2 * np.pi * f0 * t) * np.exp(-t / 0.012) + 0.5 * np.sin(2 * np.pi * f0 * 0.55 * t) * np.exp(-t / 0.02)   # 키보드 몸통 울림
    x += (0.9 * click + 0.6 * body) * amp
    j = int(0.055 * SR); m = n - j; tt = t[:m]                                          # 손가락이 떼질 때 작은 소리
    x[j:] += (0.25 * lp(rng.standard_normal(m), 3) * np.exp(-tt / 0.002) + 0.12 * np.sin(2 * np.pi * f0 * 0.8 * tt) * np.exp(-tt / 0.006)) * amp
    return x
import glob, random
KEYS = sorted(glob.glob("효과음/keys/*.wav"))
_kr = random.Random(5)
def sample(path, rate=1.0):
    af = f"asetrate={int(SR * rate)},aresample={SR}" if rate != 1.0 else "anull"       # rate<1: 음높이를 낮춰 묵직하게
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-af", af, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)
def realkey(): return sample(_kr.choice(KEYS), 0.86)       # 실제 키보드 녹음(CC0, Cherry KC 1000) 32개 중 무작위
def blip():
    """형광펜 강조음: 부드럽게 올라가는 짧은 '띡' + 아주 작은 반짝임"""
    n = int(0.16 * SR); t = np.arange(n) / SR; f = 620 + 520 * (1 - np.exp(-t / 0.035))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.004, 0.05)
    x += 0.25 * np.sin(2 * np.pi * np.cumsum(f * 2) / SR) * env(n, 0.004, 0.03)
    return x
def boing():
    """통통 튀는 단어용: 말랑한 '뽕' (낮게 시작해 살짝 올라감)"""
    n = int(0.14 * SR); t = np.arange(n) / SR; f = 260 + 220 * np.exp(-t / 0.04)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.05)
S = dict(blip=blip, boing=boing, realkey=realkey, key=key, tick=tick, pop=pop, thud=thud, whoosh=whoosh, ding=ding)
P = dict(blip=0.55, boing=0.45, realkey=0.55, key=0.7, tick=0.55, pop=0.5, thud=0.9, whoosh=0.45, ding=0.4)            # 종류별 기본 음량(최대 1 기준)
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", vid, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
a = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
fx = np.zeros(len(a), dtype=np.float32)
for e in json.load(open(ev)):
    t0, kind = e[0], e[1]
    if kind.startswith("bub:"):                       # 실제 거품 터지는 녹음(CC0): 소리가 시작되는 지점을 이벤트 시각에 맞춤
        x = sample("효과음/bubbles/" + kind[4:]); on = int(np.argmax(np.abs(x) > 0.15 * np.abs(x).max())); x = x[max(0, on - int(0.004 * SR)):]; g = (e[2] if len(e) > 2 else 1.0) * 0.6
    else:
        g = (e[2] if len(e) > 2 else 1.0) * P[kind]; x = S[kind]()
    x = x.astype(np.float32); x = x / (np.abs(x).max() + 1e-9) * 0.12 * g * 3.2       # 최대 약 -14dBFS
    i = int(t0 * SR); j = min(len(fx), i + len(x))
    if i < len(fx): fx[i:j] += x[:j - i]
import os
SFX_GAIN = float(os.environ.get("SFX_GAIN", 1.155))                              # 효과음 전체 음량(사용자 요청: 5% 키움)
a += (fx * SFX_GAIN)[:, None]
a = np.clip(a, -1, 1)
p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-i", vid, "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-map", "0:v", "-map", "1:a",
                      "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
p.communicate(a.astype(np.float32).tobytes())
print("효과음", len(json.load(open(ev))), "개 →", out)
