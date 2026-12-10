"""같은 길이·같은 화면의 새 원본(소리만 다시 믹스한 것)에 기존 컷을 그대로 입힌다: 원본 시간 구간 목록대로 새 원본의 소리만 잘라 붙여, 이미 만든 컷 영상에 얹는다.
사용: python recut_audio.py 새원본.mp4 구간.json(원본 시간 [[시작,끝],...]) 컷영상.mp4 출력.mp4 [새원본 소리 지연초=0]"""
import sys, json, subprocess, numpy as np
raw, sj, cutv, out = sys.argv[1:5]; lag = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
SR = 48000
a = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",raw,"-vn","-ac","2","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout, np.float32).reshape(-1, 2)
F = int(0.005 * SR); parts = []
for s, e in json.load(open(sj)):
    x = a[int(round((s + lag) * SR)):int(round((e + lag) * SR))].copy()
    if len(x) > 2 * F: x[:F] *= np.linspace(0, 1, F)[:, None]; x[-F:] *= np.linspace(1, 0, F)[:, None]      # 이음새 딱 소리 방지
    parts.append(x)
y = np.concatenate(parts)
dur = float(subprocess.run(["ffprobe","-v","0","-select_streams","v:0","-show_entries","stream=duration","-of","csv=p=0",cutv],capture_output=True,text=True).stdout)
n = int(round(dur * SR)); y = np.vstack([y, np.zeros((max(0, n - len(y)), 2), np.float32)])[:n]            # 끝 여유(무음)까지 영상 길이에 맞춤
p = subprocess.Popen(["ffmpeg","-v","error","-y","-i",cutv,"-f","f32le","-ar",str(SR),"-ac","2","-i","-","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k",out], stdin=subprocess.PIPE)
p.communicate(y.astype(np.float32).tobytes()); print(len(parts), "구간,", round(len(y) / SR, 2), "초 →", out)
