"""자막 시작 시간 보정: 받아쓰기가 짧은 접속사("근데","그래서")의 시작을 늦게 잡는 문제를 소리 크기로 바로잡는다.
사용: python snap_onsets.py 영상.mp4 수정본.txt 출력.txt   (수정본: 편집기 형식 'm:ss.s ~ m:ss.s')
앞 자막 끝~현재 시작 사이에 큰 소리(-16dB 이상, 직전은 조용)가 0.25초 넘게 앞서 있으면 시작을 그 지점으로 당기고, 앞 자막 끝은 그 직전으로 줄인다."""
import sys, re, subprocess, numpy as np
vid, src, dst = sys.argv[1:4]
x = np.frombuffer(subprocess.run(["ffmpeg","-loglevel","error","-i",vid,"-vn","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout, dtype=np.float32)
def db(t):
    s = x[int(t*16000):int((t+0.05)*16000)]
    return 20*np.log10(np.sqrt((s**2).mean())+1e-9) if len(s) else -99
def tm(m, s): return int(m)*60+float(s)
def fmt(t): return f"{int(t//60)}:{t%60:04.1f}"
blocks = []
for b in open(src, encoding="utf-8").read().strip().split("\n\n"):
    l = b.split("\n"); m = re.match(r"(\d+):([\d.]+)\s*~\s*(\d+):([\d.]+)", l[1])
    blocks.append([l[0], tm(m[1], m[2]), tm(m[3], m[4]), "\n".join(l[2:])])
for i, c in enumerate(blocks):
    lo = max(blocks[i-1][2] if i else 0, c[1] - 1.0); t = lo; new = None
    while t < c[1] - 0.25:
        if db(t) > -16 and db(t-0.05) < -18: new = round(t, 2); break
        t += 0.05
    if new is not None and new < c[1] - 0.25:
        print(f"{c[0]}번 시작 {fmt(c[1])} → {fmt(new)}  ({c[3][:12]})")
        c[1] = new
        if i and blocks[i-1][2] > new - 0.1: blocks[i-1][2] = round(new - 0.1, 2)
open(dst, "w", encoding="utf-8").write("\n\n".join(f"{c[0]}\n{fmt(c[1])} ~ {fmt(c[2])}\n{c[3]}" for c in blocks) + "\n")
