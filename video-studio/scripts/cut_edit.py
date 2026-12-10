"""반복 테이크 제거 + 긴 정적 제거 컷편집.
사용: python cut_edit.py 입력.mp4 words.json plan.json 출력.mp4
plan.json: {"keep": [[첫단어idx, 끝단어idx], ...], "gap_max": 0.45, "gap_keep": 0.12}
"""
import sys, json, re, subprocess
import numpy as np

src, wjson, planf, out = sys.argv[1:5]
words = json.load(open(wjson, encoding="utf-8"))
plan = json.load(open(planf, encoding="utf-8"))
GAP_MAX, HEAD_KEEP = plan.get("gap_max", 0.45), plan.get("head_keep", 0.03)
NOISE_DB = plan.get("noise_db", -24)
MIN_SIL = plan.get("min_sil", 0.2)     # 이 길이 이상 쉬면 쉬는 구간으로 인식   # 이보다 작으면 '쉬는 구간'

# 1) 소리 크기(RMS)로 쉬는 구간 계산
log = "/tmp/_rms.txt"
subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-af",
    f"astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file={log}",
    "-f", "null", "-"], check=True)
pts = re.findall(r"pts_time:([\d.]+)\s+lavfi.astats.Overall.RMS_level=(-?[\d.]+|-inf)", open(log).read())
t = np.array([float(p) for p, _ in pts]); v = np.array([float(x) if x != "-inf" else -99 for _, x in pts])
quiet = v < NOISE_DB
sil, i = [], 0
while i < len(t):
    if quiet[i]:
        j = i
        while j + 1 < len(t) and quiet[j + 1]: j += 1
        if t[j] - t[i] >= MIN_SIL: sil.append((t[i], t[j]))
        i = j + 1
    else: i += 1

def start_of(ws):  # 단어 시작 직전 쉬는 구간의 끝에 맞춤
    c = [e for s, e in sil if ws - 0.8 <= e <= ws + 0.35]
    return (max(c) - 0.07) if c else ws - 0.06
def tail_for(s):  # 쉬는 구간 시작 직전 단어의 끝소리가 작아도 잘리지 않게 여유(0.1~0.35초) 확보
    prev = [w for w in words if w[0] <= s + 0.05]
    return min(max((prev[-1][1] - s) if prev else 0.1, 0.10), 0.35)
def end_of(ws, we):  # 단어 시작~끝+0.25초 안에서 처음 시작하는 쉬는 구간에 맞춤(끝시간이 늘어나는 경우 대응)
    c = [(s, e) for s, e in sil if ws - 0.05 <= s <= we + 0.25]
    if not c: return we + 0.04
    s, e = min(c)
    return min(s + tail_for(s), e - 0.05)

keep = []
for a, b in sorted(plan["keep"]):   # 이어지는 단어 범위는 하나로 합침
    if keep and a <= keep[-1][1] + 1: keep[-1][1] = max(keep[-1][1], b)
    else: keep.append([a, b])
segs = []
for a, b in keep:
    s0, e0 = start_of(words[a][0]), end_of(words[b][0], words[b][1])
    e0 = plan.get("end_override", {}).get(str(b), e0)   # 특정 단어에서 끝나는 구간의 끝 시각을 직접 지정
    s0 = plan.get("start_override", {}).get(str(a), s0)   # 특정 단어에서 시작하는 구간의 시작 시각을 직접 지정
    cur = s0
    for s, e in sil:                      # 구간 안 긴 정적은 짧게
        if s > cur + 0.05 and e < e0 and (e - s) > GAP_MAX:
            segs.append((cur, min(s + tail_for(s), e - 0.05))); cur = e - HEAD_KEEP
    segs.append((cur, e0))

import os, tempfile
if os.environ.get("DUMP_SEGS"):          # 컷 구간(원본 시간)만 저장하고 끝냄 — 같은 컷을 다른 소리 버전 원본에 다시 입힐 때 사용
    import json as _j; _j.dump([(round(s * 30) / 30, round(e * 30) / 30) for s, e in segs], open(os.environ["DUMP_SEGS"], "w")); sys.exit()
if os.environ.get("CUT_LOWMEM"):   # 긴 영상: 한 번에 훑으며 필요한 구간만 고른다(메모리 절약, 소리·영상 어긋남 없음)
    # 구간 경계를 프레임(1/30초)에 맞추고, 소리는 32샘플 단위로 골라 영상과 정확히 같은 길이가 되게 한다
    segs = [(round(s * 30) / 30, round(e * 30) / 30) for s, e in segs]
    ex = "+".join(f"gte(t,{s-0.001:.4f})*lt(t,{e-0.001:.4f})" for s, e in segs)
    fcl = (f"[0:v]fps=30,select='{ex}',setpts=N/30/TB[v];"
           f"[0:a]aresample=48000,asetnsamples=n=32:p=0,aselect='{ex}',asetpts=N/SR/TB[a]")
    ff = os.path.join(tempfile.mkdtemp(), "fc.txt"); open(ff, "w").write(fcl)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex_script", ff, "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out], check=True)
else:
    fc = ""
    for k, (s, e) in enumerate(segs):
        fc += (f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{k}];"
               f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={max(e-s-0.01,0):.3f}:d=0.01[a{k}];")
    fc += "".join(f"[v{k}][a{k}]" for k in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[v][a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out], check=True)
tot = sum(e - s for s, e in segs)
print(f"{len(segs)} clips, {tot:.1f}s (원본 {words[-1][1]:.1f}s+)")
for s, e in segs: print(f"  {s:6.2f}-{e:6.2f}")
