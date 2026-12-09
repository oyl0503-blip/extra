"""'경험을 쌓는다' 제스처용 모션그래픽: '경험' 벽돌이 한 장씩 떨어져 쌓인다. layer(t): t=시작 후 경과 초."""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
W, H = 720, 1280
DUR = 2.4
BW, BH, GAP = 210, 56, 6
CX, BOTTOM = 410, 905                           # 쌓이는 기둥 가운데 x, 맨 아래 벽돌의 아래쪽 y
DROPS = [0.0, 0.4, 0.8, 1.2]                    # 각 벽돌이 떨어지는 시각
COLORS = [(246, 250, 115), (150, 205, 245), (255, 255, 255), (246, 250, 115)]
OFFS = [0, 6, -6, 4]                         # 벽돌 쌓기처럼 살짝 엇갈리게
def F(s): return ImageFont.truetype("폰트/Griun_MyoeunHeullim-Rg.ttf", s)
def ease_in(x): x = max(0, min(1, x)); return x * x
def bounce(x):
    """떨어지는 높이 비율 1→0, 닿은 뒤 살짝 튕김"""
    if x <= 0: return 1.0
    if x < 0.6: return 1 - ease_in(x / 0.6)
    y = (x - 0.6) / 0.4
    return 0.025 * math.sin(y * math.pi) * (1 - y)      # 닿은 뒤 거의 흔들리지 않게(사용자 요청)
def layer(t):
    if t < 0 or t > DUR: return None
    fade = max(0.0, min(1.0, (DUR - t) / 0.4))
    S = 2
    L = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    sh = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    f = F(42 * S)
    for i, t0 in enumerate(DROPS):
        x = (t - t0) / 0.5
        if x < 0: continue
        y_final = BOTTOM - (i + 1) * BH - i * GAP
        y = y_final - 150 * bounce(x) - 0                       # 위에서 떨어짐
        a = int(255 * min(1, x * 3))
        x0 = CX + OFFS[i] - BW // 2
        box = (x0 * S, y * S, (x0 + BW) * S, (y + BH) * S)
        sd.rounded_rectangle((box[0], box[1] + 4 * S, box[2], box[3] + 4 * S), 10 * S, fill=(0, 0, 0, int(110 * a / 255)))
        d.rounded_rectangle(box, 10 * S, fill=COLORS[i] + (a,), outline=(20, 20, 20, a), width=2 * S)
        d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2 + 1 * S), "경험", font=f, fill=(15, 15, 15, a), anchor="mm")
    sh = sh.filter(ImageFilter.GaussianBlur(5 * S))
    out = Image.alpha_composite(sh, L).resize((W, H), Image.LANCZOS)
    if fade < 1: out.putalpha(out.split()[3].point(lambda v: int(v * fade)))
    return out
