"""치과의사 게임 시리즈 렌더: 게임 화면 아래 한 줄 자막(조선굴림체) + 엔딩 문구(느좋체 B).
사용: python game_render.py 입력.mp4 자막.txt 출력.mp4 ["엔딩 문구"] [엔딩 시작초]
  - 입력은 캡컷에서 배치가 끝난 720×1280 영상(검은 배경 + 제목 + 게임 화면 + 누끼 얼굴).
  - 자막.txt: 편집기 형식 'm:ss.s ~ m:ss.s'. 이모지 👏 는 3D 이모지 그림으로 그린다.
  - 엔딩 시작초를 안 주면 마지막 자막이 뜰 때부터 끝까지 띄운다."""
import sys, re, subprocess, os, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

SRC, SUB, OUT = sys.argv[1:4]
END_TXT = sys.argv[4] if len(sys.argv) > 4 else "다음이 궁금하면 팔로우.."
W, H, FPS = 720, 1280, 30
SUB_SIZE, SUB_CY, SUB_MAXW = 33, 876, 660        # 1편 실측: 글자 y 860~890
END_SIZE, END_CY, END_MAXW = 96, 638, 560        # 게임 화면(y 438~842) 가운데
CN = os.environ.get("CN") == "1"                 # 중국어판: 자막·엔딩·제목 전부 站酷快乐体
SUB_FONT = "폰트/ZCOOLKuaiLe-Regular.ttf" if CN else "폰트/ChosunGu.ttf"
END_FONT = "폰트/ZCOOLKuaiLe-Regular.ttf" if CN else "폰트/font_B.ttf"
EMOJI = {"👏": "그래픽/3d/clapping_hands_3d.png"}

def tm(m, s): return int(m) * 60 + float(s)
cues = []
for b in open(SUB, encoding="utf-8").read().strip().split("\n\n"):
    l = b.split("\n"); m = re.match(r"(\d+):([\d.]+)\s*~\s*(\d+):([\d.]+)", l[1])
    cues.append((tm(m[1], m[2]), tm(m[3], m[4]), " ".join(l[2:])))
END_T0 = float(sys.argv[5]) if len(sys.argv) > 5 else cues[-1][0]

def runs(t):                                   # 글자/이모지 덩어리로 나눔
    out, cur = [], ""
    for ch in t:
        if ch in EMOJI:
            if cur: out.append(("t", cur)); cur = ""
            out.append(("e", ch))
        elif ch == "️": continue
        else: cur += ch
    if cur: out.append(("t", cur))
    return out

def sub_layer(t):
    size = SUB_SIZE
    while True:
        f = ImageFont.truetype(SUB_FONT, size); es = int(size * 1.15)
        R = runs(t); w = sum(f.getlength(x) if k == "t" else es + 2 for k, x in R)
        if w <= SUB_MAXW or size <= 22: break
        size -= 1
    mask = Image.new("L", (W, 80), 0); d = ImageDraw.Draw(mask); em = []
    x = (W - w) / 2
    for k, v in R:
        if k == "t": d.text((x, 40), v, font=f, fill=255, anchor="lm"); x += f.getlength(v)
        else: em.append((int(x + 1), 40 - es // 2, es, v)); x += es + 2
    lay = Image.new("RGBA", (W, 80), (255, 255, 255, 0)); lay.putalpha(mask)
    for ex, ey, s, v in em:
        im = Image.open(EMOJI[v]).convert("RGBA").resize((s, s), Image.LANCZOS); lay.alpha_composite(im, (ex, ey))
    return lay

def end_layer(t):
    size = END_SIZE
    while ImageFont.truetype(END_FONT, size).getlength(t) > END_MAXW: size -= 2
    f = ImageFont.truetype(END_FONT, size)
    mask = Image.new("L", (W, 200), 0); ImageDraw.Draw(mask).text((W / 2, 100), t, font=f, fill=255, anchor="mm")
    acc = Image.new("L", mask.size, 0)           # 글자 전체를 감싸는 검은 음영
    for grow, blur, op in [(5, 6, 0.9), (2, 2, 1.0)]:
        a = mask.filter(ImageFilter.MaxFilter(grow * 2 + 1)).filter(ImageFilter.GaussianBlur(blur)).point(lambda v, o=op: int(v * o))
        acc = ImageChops.lighter(acc, a)
    sh = Image.new("RGBA", mask.size, (0, 0, 0, 0)); sh.putalpha(acc)
    tx = Image.new("RGBA", mask.size, (255, 255, 255, 0)); tx.putalpha(mask)
    return Image.alpha_composite(sh, tx)

L = [sub_layer(c[2]) for c in cues]; E = end_layer(END_TXT)
# 그래픽(3D 이모지): 환경변수 GFX='[[시작초, 길이초, "파일.png", 중심x, 중심y, 크기], ...]' — 톡 튀어나왔다가 가만히, 끝에 0.15초 사라짐
import os, json, math
GFX = [(g[0], g[1], Image.open("그래픽/3d/" + g[2]).convert("RGBA"), g[3], g[4], g[5]) for g in json.loads(os.environ.get("GFX", "[]"))]
# 강조 표시(game_callout.py 로 만든 720x1280 투명 PNG): 환경변수 OVL='[[시작초, 길이초, "파일.png"], ...]' — 0.12초 페이드 인/아웃
OVL = [(o[0], o[1], Image.open(o[2]).convert("RGBA")) for o in json.loads(os.environ.get("OVL", "[]"))]
def ovl_draw(fr, t):
    for t0, d, im in OVL:
        u = t - t0
        if not 0 <= u < d: continue
        al = min(1, u / 0.12, (d - u) / 0.12)
        if al < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * al)))
        fr.alpha_composite(im)
def gfx_draw(fr, t):
    for t0, d, im, cx, cy, sz in GFX:
        u = t - t0
        if not 0 <= u < d: continue
        k = 1 + 0.25 * math.exp(-u / 0.09) * math.cos(u * 26) - math.exp(-u / 0.045)      # 등장 팝(살짝 넘쳤다 돌아옴)
        al = min(1, (d - u) / 0.15); s = max(2, int(sz * max(k, 0.05)))
        g = im.resize((s, s), Image.LANCZOS)
        if al < 1: g.putalpha(g.getchannel("A").point(lambda v: int(v * al)))
        fr.alpha_composite(g, (int(cx - s / 2), int(cy - s / 2)))
# 제목 덮어쓰기(중국어판): 환경변수 TITLE='["줄1","줄2"]' — 원본에 박힌 제목(y 250~430)을 검게 가리고 같은 자리에 새 제목
TITLE = json.loads(os.environ.get("TITLE", "[]")); TL = None
if TITLE:
    TL = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(TL); d.rectangle((0, 250, W, 430), fill=(0, 0, 0, 255))
    ts = int(os.environ.get("TITLE_SIZE", 60))
    while max(ImageFont.truetype(END_FONT, ts).getlength(l) for l in TITLE) > 560: ts -= 2
    for i, l in enumerate(TITLE): d.text((W / 2, 302 + i * 83), l, font=ImageFont.truetype(END_FONT, ts), fill=(255, 255, 255, 255), anchor="mm")
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"scale={W}:{H},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    "-i", SRC, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
    "-c:a", "copy", "-shortest", OUT], stdin=subprocess.PIPE)
n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    t = n / FPS; fr = None
    k = next((i for i, c in enumerate(cues) if c[0] <= t < c[1]), None)
    if k is None and t >= cues[-1][0]: k = len(cues) - 1          # 마지막 자막은 끝까지
    if k is not None or t >= END_T0 or GFX or OVL or TL:
        fr = Image.frombuffer("RGB", (W, H), buf).convert("RGBA")
        if TL: fr.alpha_composite(TL)
        if k is not None and n >= 3: fr.alpha_composite(L[k], (0, SUB_CY - 40))
        gfx_draw(fr, t); ovl_draw(fr, t)
        if t >= END_T0: fr.alpha_composite(E, (0, END_CY - 100))
        buf = fr.convert("RGB").tobytes()
    enc.stdin.write(buf); n += 1
enc.stdin.close(); enc.wait(); print(n, "frames,", len(cues), "자막 →", OUT)
