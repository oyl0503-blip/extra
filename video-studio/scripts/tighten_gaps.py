"""자막이 없는 빈 구간(앞 자막 끝~다음 자막 시작)과 자막 안(문장 중간 단어 사이)의 쉼(0.4초 이상, 0.2초만 남김)을 영상에서 잘라 내고, 자막 시간을 다시 맞춘다.
사용: python tighten_gaps.py 컷영상.mp4 자막.txt 출력영상.mp4 출력자막.txt   (자막: 편집기 형식 'm:ss.s ~ m:ss.s')
- 조용한 구간(-19.5dB 미만)만 잘라서 말소리는 안 잘린다. 양쪽에 0.07초 여유를 남긴다.
- 잘라 낸 뒤에도 남는 틈은 앞 자막 끝을 다음 자막 시작까지 늘려서 자막이 항상 떠 있게 한다."""
import sys, re, os, subprocess, numpy as np
vid, src, ovid, odst = sys.argv[1:5]
TH, MARG, MIN_GAP = -19.5, 0.07, 0.12
MIN_IN = float(os.environ.get("MIN_IN", 0.4))      # 자막 안 쉼: 이 길이 이상이면 자름 (게임 시리즈는 0.2)
KEEP_IN = float(os.environ.get("KEEP_IN", 0.1))    # 자른 뒤 양쪽에 남기는 여유 (게임 시리즈는 0.05)
x = np.frombuffer(subprocess.run(["ffmpeg","-loglevel","error","-i",vid,"-vn","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout, dtype=np.float32)
DUR = len(x)/16000
def db(t):
    s = x[int(t*16000):int((t+0.05)*16000)]
    return 20*np.log10(np.sqrt((s**2).mean())+1e-9) if len(s) else -99
def tm(m, s): return int(m)*60+float(s)
def fmt(t): return f"{int(t//60)}:{t%60:04.1f}"
B = []
for b in open(src, encoding="utf-8").read().strip().split("\n\n"):
    l = b.split("\n"); m = re.match(r"(\d+):([\d.]+)\s*~\s*(\d+):([\d.]+)", l[1])
    B.append([l[0], tm(m[1], m[2]), min(tm(m[3], m[4]), DUR), "\n".join(l[2:])])
def quiet_runs(a, b):                       # [a,b] 안의 조용한 연속 구간들
    runs, t, st = [], a, None
    while t < b - 0.05:
        q = db(t) < TH
        if q and st is None: st = t
        if not q and st is not None: runs.append((st, t)); st = None
        t += 0.05
    if st is not None: runs.append((st, b))
    return runs
cuts = []
for i in range(len(B) - 1):                 # 자막 사이 빈 구간
    e, s = B[i][2], B[i+1][1]
    if s - e > 0.02:
        for a, b in quiet_runs(e, s):
            a2, b2 = a + MARG, b - MARG
            if b2 - a2 > MIN_GAP: cuts.append((round(a2, 2), round(b2, 2), f"{B[i][0]}→{B[i+1][0]}번 사이"))
for c in B[:-1]:                              # 자막 안의 긴 쉼 (마지막 자막은 말끝 보호를 위해 제외)
    for a, b in quiet_runs(c[1] + 0.15, c[2] - 0.1):
        if b - a >= MIN_IN: cuts.append((round(a + KEEP_IN, 2), round(b - KEEP_IN, 2), f"{c[0]}번 자막 안"))
cuts = [(round(a*30)/30, round(b*30)/30, w) for a, b, w in cuts]   # 프레임(1/30초) 경계에 맞춰 영상·소리 길이가 어긋나지 않게
cuts = sorted(c for c in cuts if c[1] - c[0] > 0.03)
for a, b, w in cuts: print(f"자름 {a:.2f}~{b:.2f} ({b-a:.2f}초) {w}")
def remap(t):
    return t - sum(min(max(t - a, 0), b - a) for a, b, _ in cuts)
for c in B: c[1], c[2] = round(remap(c[1]), 2), round(remap(c[2]), 2)
for i in range(len(B) - 1): B[i][2] = B[i+1][1]          # 틈 없이 이어 붙이기
B[-1][2] = round(remap(DUR), 2)
keep, p = [], 0.0
for a, b, _ in cuts: keep.append((p, a)); p = b
keep.append((p, DUR))
fc = "".join(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={max(b-a-0.01,0):.3f}:d=0.01[a{i}];" for i, (a, b) in enumerate(keep))
fc += "".join(f"[v{i}][a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=1[v][a]"
subprocess.run(["ffmpeg","-loglevel","error","-y","-i",vid,"-filter_complex",fc,"-map","[v]","-map","[a]","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",ovid], check=True)
open(odst, "w", encoding="utf-8").write("\n\n".join(f"{c[0]}\n{fmt(c[1])} ~ {fmt(c[2])}\n{c[3]}" for c in B) + "\n")
print("총", round(sum(b-a for a,b,_ in cuts),2), "초 줄임")
