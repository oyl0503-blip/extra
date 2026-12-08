"""'문자' / '언어' 둥근 공 그래픽: 두 손이 둥글게 잡는 제스처에 맞춰 각 손 안에 공이 톡 나타난다. layer(t): t=시작 후 경과 초."""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 720, 1280
DUR = 1.4
R = 70
BALLS = [  # (글자, 중심 x, y, 시작 시각, 색)
    ("문자", 120, 555, 0.0, (246, 250, 115)),
    ("언어", 350, 805, 0.3, (150, 205, 245)),
]
def F(s): return ImageFont.truetype("폰트/font_B.ttf", s)
def pop(x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    return 1 - (1 - x) ** 3 + 0.12 * math.sin(x * math.pi) * (1 - x) * 3
def layer(t):
    if t < 0 or t > DUR: return None
    fade = max(0.0, min(1.0, (DUR - t) / 0.3))
    S = 2
    L = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    sh = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    for txt, cx, cy, t0, col in BALLS:
        x = (t - t0) / 0.35
        if x <= 0: continue
        sc = pop(x); r = R * sc * S; a = int(255 * min(1, x * 2.5))
        cy2 = cy + 5 * math.sin((t - t0) * 4)                     # 살짝 둥실둥실
        c = (cx * S, cy2 * S)
        sd.ellipse((c[0] - r, c[1] - r + 8 * S, c[0] + r, c[1] + r + 8 * S), fill=(0, 0, 0, int(120 * a / 255)))
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=col + (a,), outline=(20, 20, 20, a), width=3 * S)
        d.ellipse((c[0] - r * 0.55, c[1] - r * 0.7, c[0] - r * 0.15, c[1] - r * 0.4), fill=(255, 255, 255, int(150 * a / 255)))   # 광택
        if sc > 0.3: d.text(c, txt, font=F(int(40 * S * min(sc, 1.05))), fill=(15, 15, 15, a), anchor="mm")
    sh = sh.filter(ImageFilter.GaussianBlur(6 * S))
    out = Image.alpha_composite(sh, L).resize((W, H), Image.LANCZOS)
    if fade < 1: out.putalpha(out.split()[3].point(lambda v: int(v * fade)))
    return out
