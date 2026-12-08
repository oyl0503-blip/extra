"""편집기에서 지운 말을 찾아 영상 컷 구간을 뽑는다.
사용: python edit_to_cuts.py 영상.mp4 words.json 수정본.txt
  - words.json = 그 영상(편집기에 쓴 영상)의 단어 시간 [[시작,끝,"단어"],...]
  - 수정본 전체 글자와 원본 받아쓰기 글자를 비교해, 통째로 사라진 단어만 컷 대상으로 삼는다.
    (글자를 다음 자막으로 옮긴 건 양쪽에 다 있으니 컷 아님 / 오타 고침은 컷 아님)
  - 가장자리는 조용한 지점(RMS)으로 보정. 마지막 줄에 cut_spans.py 인자를 출력한다."""
import sys, re, json, difflib, subprocess, numpy as np
vid, wj, src = sys.argv[1:4]
W = json.load(open(wj, encoding="utf-8"))
ref, owner = "", []
for i, (a, b, t) in enumerate(W):
    t = re.sub(r"[\s.,?!]", "", t); ref += t; owner += [i] * len(t)
txt = []
for b in open(src, encoding="utf-8").read().strip().split("\n\n"):
    l = b.split("\n")
    if len(l) >= 3: txt.append(" ".join(l[2:]))
e = "".join(txt)
e = re.sub(r"@[\d.]+(?=>>)", "", e); e = re.sub(r"<<|>>|\{\{|\}\}", "", e); e = re.sub(r"[\s.,?!]", "", e)
dead = set()
for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ref, e, autojunk=False).get_opcodes():
    if op == "delete" or (op == "replace" and (i2 - i1) - (j2 - j1) >= 4):
        for w in set(owner[i1:i2]):
            n = sum(1 for k in range(i1, i2) if owner[k] == w)
            if n == sum(1 for o in owner if o == w): dead.add(w)   # 단어가 통째로 사라진 것만
x = np.frombuffer(subprocess.run(["ffmpeg","-loglevel","error","-i",vid,"-vn","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout, dtype=np.float32)
def db(t):
    s = x[max(int(t*16000),0):int((t+0.02)*16000)]
    return 20*np.log10(np.sqrt((s**2).mean())+1e-9) if len(s) else -99
def quiet(t, lo, hi):
    ts = np.arange(max(lo,0), hi, 0.02)
    return float(ts[np.argmin([db(u) for u in ts])]) if len(ts) else t
spans, run = [], []
for i in sorted(dead):
    if run and i != run[-1] + 1: spans.append(run); run = []
    run.append(i)
if run: spans.append(run)
out = []
for r in spans:
    a, b = W[r[0]][0], W[r[-1]][1]
    pe = W[r[0]-1][1] if r[0] else 0.0
    ns = W[r[-1]+1][0] if r[-1]+1 < len(W) else b + 1
    a = quiet(a, max(pe, a-0.12), a+0.1); b = min(b, ns - 0.02); b = quiet(b, b-0.1, min(b+0.1, ns))
    if b - a >= 0.15:
        out.append((round(a,2), round(b,2)))
        print(f"컷 {a:.2f}~{b:.2f} ({b-a:.2f}초): {''.join(W[k][2] for k in r).strip()}")
print("없음" if not out else "ARGS " + " ".join(f'"{a}-{b}"' for a, b in out))
