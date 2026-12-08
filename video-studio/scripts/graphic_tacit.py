"""암묵지 설명 모션그래픽(빙산): 글·말로 표현되는 지식(수면 위) vs 경험 속에 내재된 지식(수면 아래).
layer(t)  t = 그래픽 시작 후 경과 시간(초), 총 길이 DUR. 720x1280 RGBA 레이어를 돌려준다(그래픽이 없을 때 None)."""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
W, H = 720, 1280
FD = "폰트/"
DUR = 6.1                                     # (내부 시간 기준) 실제 길이 = DUR / SPEED ≈ 4.4초
CX0, CY0, CW, CH = 50, 715, 620, 240          # 카드 위치/크기
WATER = 82                                   # 카드 안 수면 높이
import os
CN = os.environ.get("CN") == "1"
def F(s): return ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc" if CN else FD + "Griun_MyoeunHeullim-Rg.ttf", s)
def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(x):                                    # 살짝 튀어나왔다 자리잡는 효과
    x = max(0, min(1, x)); return 1 + 0.18 * math.sin(x * math.pi) * (1 - x) if x < 1 else 1
def text_c(d, xy, txt, f, fill, anchor="mm"):
    d.text(xy, txt, font=f, fill=fill, anchor=anchor)

SPEED = 1.38                                  # 같은 움직임을 더 빠르게(공 그래픽 뒤 21.2초에 시작해 25.7초에 끝)
def layer(t):
    t = t * SPEED
    if t < 0 or t > DUR: return None
    a_card = ease(t / 0.35) * ease((DUR - t) / 0.35)
    if a_card <= 0: return None
    S = 2
    card = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, CW * S - 1, CH * S - 1), 26 * S, fill=(14, 22, 38, 244))
    m = Image.new("L", (CW * S, CH * S), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, CW * S - 1, CH * S - 1), 26 * S, fill=255)
    water = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); ImageDraw.Draw(water).rectangle((0, WATER * S, CW * S, CH * S), fill=(40, 110, 170, 120))
    water.putalpha(ImageChops.multiply(water.split()[3], m))
    card = Image.alpha_composite(card, water); d = ImageDraw.Draw(card)
    cx = 175 * S                                   # 빙산은 왼쪽, 글자는 오른쪽
    LX = 335 * S                                   # 라벨 왼쪽 시작
    k1 = ease((t - 0.3) / 0.6)
    if k1 > 0:
        top = WATER - 44 * k1
        d.polygon([(cx - 38 * S, WATER * S), (cx - 8 * S, top * S), (cx + 13 * S, (top + 10) * S), (cx + 38 * S, WATER * S)], fill=(245, 248, 252, 255))
    wl = ease((t - 0.2) / 0.5)
    d.line([(20 * S, WATER * S), ((20 + (CW - 40) * wl) * S, WATER * S)], fill=(160, 210, 245, 230), width=2 * S)
    k2 = ease((t - 0.7) / 0.5)
    if k2 > 0:
        d.text((LX, (WATER - 30) * S), ("能说出口的知识" if CN else "말로 표현되는 지식"), font=F(34 * S), fill=(255, 255, 255, int(255 * k2)), anchor="lm")
        d.line([(LX - 8 * S, (WATER - 30) * S), (cx + 50 * S, (WATER - 18) * S)], fill=(255, 255, 255, int(200 * k2)), width=2 * S)
    k3 = ease((t - 1.0) / 1.0)
    if k3 > 0:
        bot = WATER + 138 * k3
        pts = [(cx - 38 * S, WATER * S), (cx - 108 * S, (WATER + 48 * k3) * S), (cx - 86 * S, (WATER + 104 * k3) * S),
               (cx - 28 * S, bot * S), (cx + 42 * S, (bot - 10 * k3) * S), (cx + 100 * S, (WATER + 92 * k3) * S),
               (cx + 92 * S, (WATER + 42 * k3) * S), (cx + 38 * S, WATER * S)]
        ice = Image.new("RGBA", card.size, (0, 0, 0, 0)); idr = ImageDraw.Draw(ice)
        idr.polygon(pts, fill=(150, 205, 245, 235))
        k4 = ease((t - 2.1) / 1.2)
        if k4 > 0:
            import random; rnd = random.Random(3)
            for j in range(22):
                px = cx + rnd.uniform(-70, 70) * S; py = (WATER + 18 + rnd.uniform(0, 100)) * S
                tw = 0.5 + 0.5 * math.sin(t * 5 + j); r = (2 + 2 * tw) * S
                if rnd.random() < k4: idr.ellipse((px - r, py - r, px + r, py + r), fill=(255, 255, 255, int(120 + 120 * tw)))
        im = Image.new("L", card.size, 0); ImageDraw.Draw(im).polygon(pts, fill=255)
        ice.putalpha(ImageChops.multiply(ice.split()[3], im)); card = Image.alpha_composite(card, ice); d = ImageDraw.Draw(card)
        k5 = ease((t - 1.6) / 0.5)
        if k5 > 0:
            d.multiline_text((LX, (WATER + 62) * S), ("无法言说的\n经验中的知识" if CN else "말로 안 되는\n경험 속 지식"), font=F(34 * S), fill=(205, 232, 255, int(255 * k5)), anchor="lm", spacing=8 * S)
    k6 = (t - 2.5) / 0.45
    if k6 > 0:
        sc = pop(k6); al = int(255 * min(1, k6 * 2))
        f = F(int(44 * S * sc)); txt = "隐性知识" if CN else "암묵지"; pos = (cx - 6 * S, (WATER + 62) * S)
        bb = d.textbbox(pos, txt, font=f, anchor="mm"); pad = 12 * S
        d.rounded_rectangle((bb[0] - pad, bb[1] - pad // 2, bb[2] + pad, bb[3] + pad // 2), 10 * S, fill=(246, 250, 115, al))
        d.text(pos, txt, font=f, fill=(15, 15, 15, al), anchor="mm")
    card = card.resize((CW, CH), Image.LANCZOS)
    if a_card < 1: card.putalpha(card.split()[3].point(lambda v: int(v * a_card)))
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); L.paste(card, (CX0, CY0), card)
    return L
