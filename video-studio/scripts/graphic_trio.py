"""대본 설명용 3D 이모지 그래픽 3종 (Microsoft Fluent Emoji 3D, MIT). layer(kind, t): kind 시작 후 경과 초.
  gain  : 💪🧠💰 이득 3종이 말하는 순서대로 통통 튀어 오름(+ 배지)   — rel 시각 [0.25, 0.9, 1.65]
  lose  : ⏰🧘💰 포기 3종이 떠 있다가 '포기' 순간 하나씩 흐려지며 떨어짐(✕ 배지) — 등장 [0.2,0.7,2.25], 낙하 시작 3.8
  power : 🪫→🔋 배터리가 차오르고 노란 형광펜 '체력'이 쓱 그려짐
CN=1이면 중국어 글자·폰트."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 720, 1280
CN = os.environ.get("CN") == "1"
FONT = "폰트/ZCOOLKuaiLe-Regular.ttf" if CN else "폰트/Griun_MyoeunHeullim-Rg.ttf"
IC = lambda n: Image.open(f"그래픽/3d/{n}_3d.png").convert("RGBA")
ICONS = {k: IC(k) for k in ("flexed_biceps", "brain", "money_bag", "alarm_clock", "lotus", "battery", "low_battery", "halo")}
import os
ANGEL = Image.open(os.environ.get("HOOK_IMG", "그래픽/angel_baby.png")).convert("RGBA")   # 후킹용 AI 아기 천사(사용자 제공)
SZ = 118; CY = 790; XS = [185, 360, 535]
YEL = (246, 250, 115, 255)
HH, HY = int(os.environ.get("HOOK_H", 215)), int(os.environ.get("HOOK_Y", 905))   # 후킹 그래픽 높이/세로 위치(제목이 커서 배너가 내려가면 HOOK_Y를 조절)
DUR = {"gain": 3.7, "lose": 5.4, "power": 3.2, "hook": 3.4}
TXT = {
 "gain": [("육체", "身体"), ("정신", "精神"), ("금전", "金钱")],
 "lose": [("시간", "时间"), ("정신 여유", "心理余裕"), ("금전", "金钱")],
}
def pop(x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    return 1 - (1 - x) ** 3 + 0.16 * math.sin(x * math.pi) * (1 - x) * 3
def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def paste_icon(L, img, cx, cy, size, S, a=1.0, rot=0):
    im = img.resize((max(2, int(size * S)), max(2, int(size * S))), Image.LANCZOS)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 110), (0, 0), im.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(5 * S))
    if a < 1:
        im.putalpha(im.split()[3].point(lambda v: int(v * a))); sh.putalpha(sh.split()[3].point(lambda v: int(v * a)))
    x, y = int(cx * S - im.width / 2), int(cy * S - im.height / 2)
    L.alpha_composite(sh, (x, y + 6 * S)); L.alpha_composite(im, (x, y))
def label(L, txt, cx, cy, S, a=1.0, fs=40, fill=(255, 255, 255)):
    d = ImageDraw.Draw(L); f = ImageFont.truetype(FONT, int(fs * S))
    d.text((cx * S, cy * S), txt, font=f, fill=fill + (int(255 * a),), anchor="mm", stroke_width=int(5 * S), stroke_fill=(20, 20, 20, int(230 * a)))
def badge(L, cx, cy, ch, col, S, sc=1.0, a=1.0):
    r = 22 * sc
    d = ImageDraw.Draw(L)
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=col + (int(255 * a),), outline=(255, 255, 255, int(255 * a)), width=int(3 * S))
    w, h = 15 * sc * S, 3.2 * sc * S; c = (255, 255, 255, int(255 * a))        # 글자 대신 도형으로(폰트에 없는 기호 방지)
    d.rectangle([cx * S - w, cy * S - h, cx * S + w, cy * S + h], fill=c)
    if ch == "+": d.rectangle([cx * S - h, cy * S - w, cx * S + h, cy * S + w], fill=c)

_ANG = {}
def angel(S):
    """날개 한 쌍 + 금빛 천사 고리 (직접 그린 벡터 느낌 그래픽, 투명 PNG)"""
    if S in _ANG: return _ANG[S]
    K = 4; w, h = 300 * K, 200 * K
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    def wing(sign):
        L2 = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(L2)
        cx, cy = w / 2 + sign * 24 * K, 128 * K
        for row, (n, r0, r1, col) in enumerate([(5, 112, 62, (214, 232, 255)), (5, 100, 56, (236, 245, 255)), (4, 84, 48, (255, 255, 255))]):
            for k in range(n):
                f = k / (n - 1)
                ang = math.radians(-58 + 54 * f + row * 4)
                ln = (r0 - (r0 - r1) * f) * K * 0.95
                ex, ey = cx + sign * math.cos(ang) * ln, cy + math.sin(ang) * ln
                mx, my = (cx + ex) / 2, (cy + ey) / 2
                nx, ny = -math.sin(ang) * sign, math.cos(ang)
                wd = (15 - row * 1.5) * K
                pts = [(cx, cy), (mx + nx * wd, my + ny * wd * 0.0 + (ny * wd)), (ex, ey), (mx - nx * wd, my - ny * wd)]
                d.polygon(pts, fill=col + (255,), outline=(170, 195, 235, 255))
        return L2
    for sg in (-1, 1): im = Image.alpha_composite(im, wing(sg))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sh.paste((60, 90, 150, 90), (0, 0), im.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(10 * K))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([w / 2 - 70 * K, 6 * K, w / 2 + 70 * K, 40 * K], fill=(255, 215, 90, 150)); glow = glow.filter(ImageFilter.GaussianBlur(9 * K))
    out = Image.alpha_composite(sh, im); out = Image.alpha_composite(glow, out)
    ring = Image.new("RGBA", (w, h), (0, 0, 0, 0)); rd = ImageDraw.Draw(ring)
    for dy, col in ((5, (214, 150, 20, 255)), (0, (255, 214, 64, 255))):
        rd.ellipse([w / 2 - 54 * K, (14 + dy) * K, w / 2 + 54 * K, (46 + dy) * K], outline=col, width=9 * K)
    rd.arc([w / 2 - 44 * K, 17 * K, w / 2 + 12 * K, 30 * K], 190, 300, fill=(255, 250, 200, 255), width=3 * K)
    out = Image.alpha_composite(out, ring)
    _ANG[S] = out.resize((300 * S, 200 * S), Image.LANCZOS); return _ANG[S]
def layer(kind, t):
    D = DUR[kind]
    if t < 0 or t > D: return None
    fade = max(0.0, min(1.0, (D - t) / 0.35)) if kind != "power" else 1.0
    S = 2; L = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    if kind == "gain":
        for i, (key, t0) in enumerate(zip(("flexed_biceps", "brain", "money_bag"), (0.25, 0.9, 1.65))):
            sc = pop((t - t0) / 0.45)
            if sc <= 0: continue
            cx = XS[i]
            paste_icon(L, ICONS[key], cx, CY - 14 * (sc - 1), SZ * sc, S)
            badge(L, cx + SZ * 0.42, CY - SZ * 0.42, "+", (80, 190, 110), S, sc=sc)
            label(L, TXT["gain"][i][CN], cx, CY + 88, S, a=min(1, sc))
    elif kind == "lose":
        for i, (key, t0, tf) in enumerate(zip(("alarm_clock", "lotus", "money_bag"), (0.2, 0.7, 2.25), (3.8, 4.05, 4.3))):
            sc = pop((t - t0) / 0.45)
            if sc <= 0: continue
            cx = XS[i]; cy = CY; a = 1.0; rot = 0
            fall = (t - tf) / 0.9
            if fall > 0:
                k = ease(fall); cy += 150 * k * k; a = max(0.0, 1 - fall * 1.15); rot = (-1) ** i * 30 * k
            paste_icon(L, ICONS[key], cx, cy, SZ * sc, S, a=a, rot=rot)
            if a > 0:
                badge(L, cx + SZ * 0.42, cy - SZ * 0.42, "✕" if fall > 0 else "?", (220, 70, 70) if fall > 0 else (150, 150, 150), S, sc=sc, a=a) if False else None
                label(L, TXT["lose"][i][CN], cx, cy + 88, S, a=min(1, sc) * a)
            if fall > 0 and a > 0:
                badge(L, cx + SZ * 0.42, cy - SZ * 0.42, "−", (220, 70, 70), S, a=a)
    elif kind == "hook":      # 시작 3초 안 후킹: AI로 그린 아기 천사(글자 없음), 통통 튀며 등장만(둥둥·기울임 없음)
        sc = pop(t / 0.5); fl = 0   # 기본: 둥둥 효과 없이 가만히(사용자 요청). HOOK_MOVE=1이면 통통 뛰며 좌우로 흔들림(💸 그래픽, 사용자가 "더 움직이게" 요청)
        rot = 0
        if os.environ.get("HOOK_MOVE") == "1" and t > 0.35:
            tt = t - 0.35
            fl = -26 * abs(math.sin(2 * math.pi * 0.9 * tt))          # 통통 뛰기
            rot = 9 * math.sin(2 * math.pi * 1.5 * tt)                  # 좌우 흔들림
            sc *= 1 + 0.07 * math.sin(2 * math.pi * 1.8 * tt)           # 살짝 커졌다 작아졌다
        im = ANGEL.resize((max(2, int(ANGEL.width * HH / ANGEL.height * sc * S)), max(2, int(HH * sc * S))), Image.LANCZOS)
        if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 90), (0, 0), im.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(5 * S))
        x, y = int(W * S / 2 - im.width / 2), int((HY + fl) * S - im.height / 2)
        L.alpha_composite(sh, (x, y + 6 * S)); L.alpha_composite(im, (x, y))
    else:
        bx, by = 160, 800
        sc = pop(t / 0.4); full = ease((t - 0.8) / 0.3)
        paste_icon(L, ICONS["low_battery"], bx, by, 150 * sc, S, a=1 - full)
        if full > 0: paste_icon(L, ICONS["battery"], bx, by, 150 * (1 + 0.1 * math.sin(min(1, (t - 0.8) / 0.4) * math.pi)), S, a=full)
        # '체력에서 나오는 여유' 두 줄: 핵심 단어(체력, 여유)에 노란 형광펜
        lines = [("来自体力的", "体力", 0.65, 0.75), ("从容", "从容", 1.25, 1.4)] if CN else [("체력에서", "체력", 0.65, 0.75), ("나오는 여유", "여유", 1.25, 1.4)]
        FS = 66; f = ImageFont.truetype(FONT, FS * S); cx = 440
        for li, (line, key, tp, tm) in enumerate(lines):
            ly = by - 40 + li * 86
            lw = f.getlength(line); x0 = cx * S - lw / 2
            k = ease((t - tm) / 0.3)
            if k > 0:
                a0 = line.index(key); kx0 = x0 + f.getlength(line[:a0]) - 8 * S; kw = f.getlength(key) + 16 * S
                rnd = random.Random(5 + li); y0 = (ly + 8) * S; y1 = y0 + 36 * S; x1 = kx0 + kw * k
                pts = [(kx0, y0 + rnd.uniform(-2, 2) * S), (x1, y0 + rnd.uniform(-4, 2) * S), (x1 + rnd.uniform(-3, 4) * S, y1), (kx0 + 4 * S, y1 + rnd.uniform(-2, 3) * S)]
                mk = Image.new("RGBA", L.size, (0, 0, 0, 0)); ImageDraw.Draw(mk).polygon(pts, fill=(246, 250, 115, 245)); L = Image.alpha_composite(L, mk)
            s2 = pop((t - tp) / 0.35)
            if s2 > 0:
                f2 = ImageFont.truetype(FONT, max(2, int(FS * S * s2))); tl = Image.new("RGBA", L.size, (0, 0, 0, 0))
                ImageDraw.Draw(tl).text((cx * S, ly * S), line, font=f2, fill=(15, 15, 15, 255), anchor="mm", stroke_width=4 * S, stroke_fill=(255, 255, 255, 255)); L = Image.alpha_composite(L, tl)
    out = L.resize((W, H), Image.LANCZOS)
    if fade < 1: out.putalpha(out.split()[3].point(lambda v: int(v * fade)))
    return out
