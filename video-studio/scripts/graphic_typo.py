"""모션 타이포: 핵심 단어가 톡 튀어나오고 노란 형광펜이 쓱 칠해진다(+3D 이모지). layer(t): 시작 후 경과 초."""
import math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 720, 1280
DUR = 2.6
WORD, FS = "암묵지", 128
CX, CY = 330, 830
EMOJI = "그래픽/3d/brain_3d.png"
FONT = "폰트/Griun_MyoeunHeullim-Rg.ttf"
def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    return 1 - (1 - x) ** 3 + 0.14 * math.sin(x * math.pi) * (1 - x) * 3
def layer(t):
    if t < 0 or t > DUR: return None
    fade = max(0.0, min(1.0, (DUR - t) / 0.35)); S = 2
    L = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    f = ImageFont.truetype(FONT, FS * S); bb = d.textbbox((0, 0), WORD, font=f, anchor="lm")
    tw, th = bb[2] - bb[0], FS * S
    # 형광펜: 글자 아래에서 왼→오 쓱 칠해짐(0.12초 뒤 시작, 0.3초 동안)
    k = ease((t - 0.12) / 0.3)
    if k > 0:
        rnd = random.Random(2); x0 = CX * S - tw / 2 - 20 * S; x1 = x0 + (tw + 40 * S) * k; y0 = CY * S + 4 * S; y1 = y0 + 62 * S
        pts = [(x0, y0 + rnd.uniform(-3, 3) * S), (x1, y0 + rnd.uniform(-6, 2) * S), (x1 + rnd.uniform(-4, 6) * S, y1), (x0 + 6 * S, y1 + rnd.uniform(-3, 5) * S)]
        mk = Image.new("RGBA", L.size, (0, 0, 0, 0)); ImageDraw.Draw(mk).polygon(pts, fill=(246, 250, 115, 245)); L = Image.alpha_composite(L, mk)
    sc = pop(t / 0.3)
    if sc > 0:
        f2 = ImageFont.truetype(FONT, max(2, int(FS * S * sc))); tl = Image.new("RGBA", L.size, (0, 0, 0, 0)); td = ImageDraw.Draw(tl)
        td.text((CX * S, CY * S), WORD, font=f2, fill=(15, 15, 15, 255), anchor="mm", stroke_width=4 * S, stroke_fill=(255, 255, 255, 255))
        L = Image.alpha_composite(L, tl)
    se = pop((t - 0.25) / 0.35)
    if se > 0:   # 3D 뇌 이모지가 글자 오른쪽 위에서 톡
        sz = int(150 * se * S); em = Image.open(EMOJI).convert("RGBA").resize((max(2, sz), max(2, sz)), Image.LANCZOS).rotate(-8, expand=True, resample=Image.BICUBIC)
        sh = Image.new("RGBA", em.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 110), (0, 0), em.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(5 * S))
        px = int((CX + 180) * S - em.size[0] / 2); py = int((CY - 105) * S - em.size[1] / 2)
        L.alpha_composite(sh, (px, py + 6 * S)); L.alpha_composite(em, (px, py))
    out = L.resize((W, H), Image.LANCZOS)
    if fade < 1: out.putalpha(out.split()[3].point(lambda v: int(v * fade)))
    return out
