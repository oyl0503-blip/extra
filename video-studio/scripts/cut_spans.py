"""지정한 구간(초)을 영상·자막에서 잘라 내고 이후 시간을 앞으로 당긴다(말 더듬 등 수동 컷).
사용: python cut_spans.py 입력.mp4 자막.txt 출력.mp4 출력자막.txt "18.56-19.03" ["a-b" ...]"""
import sys, re, subprocess
vid, src, ovid, odst = sys.argv[1:5]
cuts = sorted(tuple(map(float, a.split("-"))) for a in sys.argv[5:])
dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",vid]))
def remap(t): return t - sum(min(max(t - a, 0), b - a) for a, b in cuts)
def tm(m, s): return int(m)*60+float(s)
def fmt(t): return f"{int(t//60)}:{t%60:04.1f}"
B = []
for b in open(src, encoding="utf-8").read().strip().split("\n\n"):
    l = b.split("\n"); m = re.match(r"(\d+):([\d.]+)\s*~\s*(\d+):([\d.]+)", l[1])
    B.append([l[0], round(remap(tm(m[1], m[2])), 2), round(remap(tm(m[3], m[4])), 2), "\n".join(l[2:])])
keep, p = [], 0.0
for a, b in cuts: keep.append((p, a)); p = b
keep.append((p, dur))
fc = "".join(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={max(b-a-0.01,0):.3f}:d=0.01[a{i}];" for i, (a, b) in enumerate(keep))
fc += "".join(f"[v{i}][a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=1[v][a]"
subprocess.run(["ffmpeg","-loglevel","error","-y","-i",vid,"-filter_complex",fc,"-map","[v]","-map","[a]","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",ovid], check=True)
open(odst, "w", encoding="utf-8").write("\n\n".join(f"{c[0]}\n{fmt(c[1])} ~ {fmt(c[2])}\n{c[3]}" for c in B) + "\n")
print("잘라 낸 시간", round(sum(b-a for a,b in cuts), 2), "초")
