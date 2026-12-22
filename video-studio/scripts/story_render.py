"""자기 이야기 릴스(Silent Film): 클립을 줄마다 하나씩 이어 붙이고, 가운데 작은 자막 + 느좋체 B 제목을 얹는다. 소리는 무음(음악은 업로드 때 넣음).
사용: python story_render.py plan.json 출력.mp4
plan: {"dir":"원본/폴더","title":["줄1","줄2","줄3"],"title_clip":["파일",시작초],"thumb":["파일",예쁜 얼굴 시각](생략 시 제목 클립 첫 장면),"title_dur":3.2,
       "items":[{"t":"자막","clip":"파일","ss":시작초,"dur":(생략 시 글자 수로 계산)}, ...]}"""
import sys, json, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
P = json.load(open(sys.argv[1], encoding="utf-8")); OUT = sys.argv[2]
W, H, FPS = 720, 1280, 30
CN = os.environ.get("CN") == "1"          # 중국어판: 제목·자막 전부 站酷快乐体
ZC = os.environ.get("CN_FONT", "폰트/ZCOOLKuaiLe-Regular.ttf")
SUB_FONT, SUB_SIZE, SUB_CY, SUB_MAXW = (ZC if CN else "폰트/ChosunGu.ttf"), int(os.environ.get("SUB_SIZE", 30)), int(os.environ.get("SUB_CY", 640)), 580
TITLE_FONT, TITLE_SIZE, TITLE_CY, TITLE_GAP = (ZC if CN else "폰트/font_B.ttf"), int(os.environ.get("TITLE_SIZE", 104)), 640, 1.12
def halo(mask, rings):
    acc = Image.new("L", mask.size, 0)
    for grow, blur, op in rings:
        acc = ImageChops.lighter(acc, mask.filter(ImageFilter.MaxFilter(grow * 2 + 1)).filter(ImageFilter.GaussianBlur(blur)).point(lambda v, o=op: int(v * o)))
    sh = Image.new("RGBA", mask.size, (0, 0, 0, 0)); sh.putalpha(acc); return sh
def text_layer(lines, font, size, cy, maxw, gap, rings):
    while max(ImageFont.truetype(font, size).getlength(l) for l in lines) > maxw: size -= 2
    f = ImageFont.truetype(font, size); mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
    lh = size * gap; y0 = cy - lh * (len(lines) - 1) / 2
    for i, l in enumerate(lines): d.text((W / 2, y0 + i * lh), l, font=f, fill=255, anchor="mm")
    tx = Image.new("RGBA", (W, H), (255, 255, 255, 0)); tx.putalpha(mask)
    return Image.alpha_composite(halo(mask, rings), tx)
def wrap(t):                                   # 긴 자막은 가운데 근처 띄어쓰기에서 두 줄로
    f = ImageFont.truetype(SUB_FONT, SUB_SIZE)
    if "\n" in t: return t.split("\n")
    if f.getlength(t) <= SUB_MAXW: return [t]
    sp = [i for i, c in enumerate(t) if c == " "]; k = min(sp, key=lambda i: abs(i - len(t) / 2)); return [t[:k], t[k + 1:]]
def frames(clip, ss, dur):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(dur + 0.5), "-i", os.path.join(P["dir"], clip), "-an",
        "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = round(dur * FPS); last = None
    for _ in range(n):
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: b = last                      # 클립이 모자라면 마지막 장면 유지
        if b is None: raise SystemExit("빈 클립: " + clip)
        last = b; yield b
    p.kill()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", OUT], stdin=subprocess.PIPE)
def put(buf, lay, al=1.0):
    fr = Image.frombuffer("RGB", (W, H), buf).convert("RGBA")
    if al < 1: lay = lay.copy(); lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
    fr.alpha_composite(lay); enc.stdin.write(fr.convert("RGB").tobytes())
T = P["title"]; td = P.get("title_dur", 3.2)
def title_layer(lines):                       # 계단식 배열(사용자 지정): 1·2줄은 왼쪽 맞춤, 마지막 줄은 첫 줄 오른쪽 끝에 맞춤. lines = 지금까지 찍힌 글자(줄별)
    f = ImageFont.truetype(TITLE_FONT, TITLE_SIZE); w1 = max(f.getlength(l) for l in T[:-1]) if len(T) > 1 else f.getlength(T[0])
    x0 = (W - w1) / 2; lh = TITLE_SIZE * 1.3; y0 = TITLE_CY - lh * (len(T) - 1) / 2
    mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
    for i, l in enumerate(lines):
        if i == len(T) - 1 and len(T) > 1: d.text((x0 + w1 - f.getlength(T[i]), y0 + i * lh), l, font=f, fill=255, anchor="lm")
        else: d.text((x0 + (TITLE_SIZE * 0.12 if i else 0), y0 + i * lh), l, font=f, fill=255, anchor="lm")
    if P.get("subtitle"):                     # 소제목(사용자 요청): 제목 아래 가운데, 작은 글씨. 제목과 함께 처음부터 보인다
        d.text((W / 2, y0 + (len(T) - 1) * lh + TITLE_SIZE * 1.35), P["subtitle"], font=ImageFont.truetype(TITLE_FONT, int(TITLE_SIZE * P.get("subtitle_scale", 0.6))), fill=255, anchor="mm")
    tx = Image.new("RGBA", (W, H), (255, 255, 255, 0)); tx.putalpha(mask)
    return Image.alpha_composite(halo(mask, [(5, 9, 0.7), (2, 3, 0.85)]), tx)
# 제목 타이핑(사용자 요청: 스토리텔링 릴스는 제목이 시작될 때 키보드 소리): 0.3초부터 글자당 0.09초, 줄 사이 0.18초 쉼, 글자마다 realkey
KEYT = []; TYPED = []; tk = 0.3
for li, l in enumerate(T):
    for ci, ch in enumerate(l):
        if ch != " ": KEYT.append(round(tk, 3)); TYPED.append((tk, T[:li] + [l[:ci + 1]])); tk += 0.09
    tk += 0.18
td = round(KEYT[-1] + P.get("title_hold", 0.5), 2)      # 제목을 다 치면 0.5초만 보여 주고 바로 본문으로(사용자 요청: 제목→내용 여백 없이)
TLC = {}
def tl(lines):
    k = "|".join(lines)
    if k not in TLC: TLC[k] = title_layer(lines)
    return TLC[k]
th = P.get("thumb", P["title_clip"]); thumb = next(frames(th[0], th[1], 0.1))
for i, b in enumerate(frames(P["title_clip"][0], P["title_clip"][1], td)):
    t = i / FPS
    if i < 3: put(thumb, tl(T)); continue              # 맨 앞 0.1초 = 썸네일(제목이 완성된 예쁜 얼굴 장면) — 공용 규칙
    cur = [x[1] for x in TYPED if x[0] <= t + 1e-6]
    if not cur: enc.stdin.write(b)
    else: put(b, tl(cur[-1]))
tt = td; log = []
for it in P["items"]:
    n = len(it["t"].replace(" ", "").replace("\n", "")); dur = it.get("dur", round(0.85 + 0.06 * n, 2))
    lay = text_layer(wrap(it["t"]), SUB_FONT, SUB_SIZE, SUB_CY, SUB_MAXW + 40, it.get("gap", 1.35), [(4, 6, 0.8), (2, 2, 0.9)])
    for i, b in enumerate(frames(it["clip"], it.get("ss", 0), dur)): put(b, lay, min(1, (i + 1) / 4))
    log.append(f"{tt:5.1f}~{tt + dur:5.1f}  {it['t']}"); tt += dur
enc.stdin.close(); enc.wait(); print("\n".join(log))
import os, sys
ev = OUT + ".keys.json"; tmp = OUT + ".nosfx.mp4"; os.replace(OUT, tmp)
json.dump([[t, "realkey"] for t in KEYT], open(ev, "w"))
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "add_sfx.py"), tmp, OUT, ev], check=True)
os.remove(tmp); os.remove(ev); print(f"총 {tt:.1f}초, 타자음 {len(KEYT)}번 → {OUT}")
