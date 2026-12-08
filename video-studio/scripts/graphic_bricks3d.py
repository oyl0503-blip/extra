"""3D 벽돌(Microsoft Fluent Emoji 3D, MIT)이 한 장씩 떨어져 쌓이고 '경험' 글씨가 올라간다. layer(t): 시작 후 경과 초."""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
W, H = 720, 1280
DUR = 2.4
SZ, STEP = 76, 78                               # 벽돌 크기, 층 간격(겹치지 않게 쌓임)
CX, BOTTOM = 410, 910
DROPS = [0.0, 0.4, 0.8, 1.2]
OFFS = [0, 3, -3, 2]
BRICK = Image.open("그래픽/3d/brick_3d.png").convert("RGBA").resize((SZ, SZ), Image.LANCZOS)
import os
CN = os.environ.get("CN") == "1"
FONT = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc" if CN else "폰트/Griun_MyoeunHeullim-Rg.ttf"
def bounce(x):
    if x <= 0: return 1.0
    if x < 0.6: y = x / 0.6; return 1 - y * y
    y = (x - 0.6) / 0.4
    return 0.02 * math.sin(y * math.pi) * (1 - y)
def layer(t):
    if t < 0 or t > DUR: return None
    fade = max(0.0, min(1.0, (DUR - t) / 0.4))
    S = 2
    L = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    f = ImageFont.truetype(FONT, 29 * S)
    for i, t0 in enumerate(DROPS):
        x = (t - t0) / 0.5
        if x < 0: continue
        y_final = BOTTOM - SZ - i * STEP
        y = y_final - 150 * bounce(x)
        a = min(1, x * 3)
        x0 = CX + OFFS[i] - SZ // 2
        img = BRICK.resize((SZ * S, SZ * S), Image.LANCZOS)
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 120), (0, 0), img.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(5 * S))
        if a < 1: img.putalpha(img.split()[3].point(lambda v: int(v * a))); sh.putalpha(sh.split()[3].point(lambda v: int(v * a)))
        L.alpha_composite(sh, (int(x0 * S), int((y + 6) * S))); L.alpha_composite(img, (int(x0 * S), int(y * S)))
        tl = Image.new("RGBA", L.size, (0, 0, 0, 0)); d = ImageDraw.Draw(tl)
        d.text(((x0 + SZ / 2) * S, (y + SZ / 2) * S), "经验" if CN else "경험", font=f, fill=(15, 15, 15, int(255 * a)), anchor="mm", stroke_width=4 * S, stroke_fill=(255, 255, 255, int(255 * a)))
        L = Image.alpha_composite(L, tl)
    out = L.resize((W, H), Image.LANCZOS)
    if fade < 1: out.putalpha(out.split()[3].point(lambda v: int(v * fade)))
    return out
