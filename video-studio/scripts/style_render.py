"""레퍼런스 스타일 입히기: 타이핑 제목 + 손글씨 + 체크 붓터치 + 하단 자막.
사용: python style_render.py 입력.mp4 자막.srt 출력.mp4 [제목] [아래캡션] [빙산시작초] [벽돌시작초] [공시작초]
"""
import os, sys, re, subprocess, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

SRC, SRT, OUT = sys.argv[1:4]
T1 = sys.argv[4] if len(sys.argv) > 4 else "고수를 너무 믿지 마세요"
T2 = ""
if "\\n" in T1 or "\n" in T1:                      # 제목 두 줄: "첫째 줄\n둘째 줄" (사용자 요청: 긴 제목을 크게)
    T1, T2 = T1.replace("\\n", "\n").split("\n", 1)
CAP = sys.argv[5] if len(sys.argv) > 5 else "치과의사 솔직토크"
def _f(i): return float(sys.argv[i]) if len(sys.argv) > i and sys.argv[i] != '-' else None
GFX_T0 = _f(6)   # 모션그래픽(암묵지 빙산) 시작 시간(초). 없으면 안 넣음
sys.path.insert(0, "scripts"); import graphic_tacit as GFX, graphic_bricks as BRK, graphic_balls as BAL
BAL_T0 = _f(8)
import graphic_bricks3d as BRK3, graphic_typo as TYPO
import graphic_trio as GT
TRIO = [(s.split(":")[0], float(s.split(":")[1])) for s in os.environ.get("TRIO", "").split(",") if s]
BRK3_T0 = _f(9); TYPO_T0 = _f(10)   # 3D 벽돌 / 모션 타이포(암묵지) 시작 시간   # '문자/언어 공' 그래픽 시작 시간(초)
BRK_T0 = _f(7)   # '경험 벽돌 쌓기' 그래픽 시작 시간(초)
W, H, FPS = 720, 1280, 30
FD = "폰트/"
# ---- 스타일 값 (레퍼런스 측정 기반) ----
TITLE_SIZE, TITLE_SCALEX = int(os.environ.get("TITLE_SIZE", 98)), 1.0       # 느좋체 B 원형 그대로 (늘리기/외곽선 없음)
TITLE_Y = (620, 710)
CAP_SIZE, CAP_Y = 46, 730 + int((int(os.environ.get("TITLE_SIZE", 98)) - 98) * 0.8) + int(0.5 * (28 + 0.33 * (int(os.environ.get("TITLE_SIZE", 98)) - 98)))   # 제목-배너 간격을 기존의 1.5배로   # 두 줄의 세로 중심 (제목을 키우면 배너도 같이 내려 여백 유지)
HAND_SIZE, HAND_ROT, HAND_POS = 50, 20, (215, 468)
SUB_SIZE, SUB_Y = 34, 1000                # 조선굴림체, 하단 78%
THUMB = 0.1                                   # 맨 앞 0.1초: 제목+캡션이 완성된 '썸네일 프레임'(업로드 때 썸네일로 잡힘)
T_START, T_TYPE_END, T_END = 0.1, 1.45, 3.15
random.seed(7)

import os
CN = os.environ.get("CN") == "1"      # 중국어(샤오홍슈) 버전: 한글 폰트 대신 중국어 폰트
CN_FONT = "폰트/ZCOOLKuaiLe-Regular.ttf"
def font(f, s): return ImageFont.truetype(CN_FONT if CN else FD + f, s)

def shadow(layer, blur, off=(0, 0), gain=1.0):
    """(구버전 호환) 단일 후광"""
    return halo(layer, [(blur, gain, 1.0)], off)

def halo(layer, specs, off=(0, 0)):
    """글자 사방(360도)을 감싸는 은은한 어두운 음영. specs=[(번짐 반경, 진하기 배율, 불투명도), ...]
    각 번짐을 '글자 원본'에서 따로 만들어 겹치지 않고 합쳐서(가장 진한 값) 스티커처럼 두꺼워지지 않게 함"""
    a0 = layer.split()[3]; acc = Image.new("L", layer.size, 0)
    for blur, gain, op in specs:
        a = a0.filter(ImageFilter.GaussianBlur(blur)).point(lambda v, g=gain, o=op: min(255, int(v * g * o)))
        acc = ImageChops.lighter(acc, a)
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0)); sh.putalpha(acc)
    big = Image.new("RGBA", layer.size, (0, 0, 0, 0)); big.paste(sh, off, sh)
    return Image.alpha_composite(big, layer)

def outline_halo(layer, rings):
    """글자를 바깥으로 부풀린(dilate) 뒤 흐리게 해서, 가는 획까지 모든 글자 테두리를 균일하게 감싸는 음영.
    rings=[(부풀림px, 번짐px, 불투명도), ...]"""
    a0 = layer.split()[3]; acc = Image.new("L", layer.size, 0)
    for grow, blur, op in rings:
        a = a0.filter(ImageFilter.MaxFilter(grow * 2 + 1)) if grow > 0 else a0
        a = a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v, o=op: int(v * o))
        acc = ImageChops.lighter(acc, a)
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0)); sh.putalpha(acc)
    return Image.alpha_composite(sh, layer)

def text_layer(txt, fnt, cx, cy, scalex=1.0, rot=0, stroke=0, color=(255, 255, 255)):
    """글자를 흑백 마스크로 그린 뒤 색을 입혀서, 가장자리에 어두운 테두리(깨짐)가 생기지 않게 함"""
    w = int(fnt.getlength(txt)) + 40 + stroke * 2; h = int(fnt.size * 1.5)
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((20, h // 2), txt, font=fnt, fill=255, anchor="lm", stroke_width=stroke, stroke_fill=255)
    if scalex != 1.0: m = m.resize((int(w * scalex), h), Image.LANCZOS)
    if rot: m = m.rotate(rot, expand=True, resample=Image.BICUBIC)
    L = Image.new("RGBA", (W, H), color + (0,)); big = Image.new("L", (W, H), 0)
    big.paste(m, (int(cx - m.width / 2), int(cy - m.height / 2)))
    L.putalpha(big); return L

# ---- 체크 붓터치 ----
def brush():
    L = Image.new("L", (W, H), 0); d = ImageDraw.Draw(L)
    pts = [(40, 452), (92, 566), (270, 420)]
    def seg(p, q, r0, r1, n=60):
        for i in range(n + 1):
            t = i / n; x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
            r = r0 + (r1 - r0) * t + random.uniform(-1.2, 1.2)
            d.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], fill=255)
    seg(pts[0], pts[1], 7, 15); seg(pts[1], pts[2], 15, 6)
    arr = L.load()                       # 마른 붓 결: 진행 방향 따라 가는 줄 지우기
    for _ in range(26):
        x0 = random.randint(60, 260); y0 = int(pts[1][1] + (pts[2][1] - pts[1][1]) * (x0 - 92) / 178) + random.randint(-12, 12)
        for k in range(random.randint(25, 60)):
            x = x0 + k; y = int(y0 - k * 0.24)
            if 0 <= x < W and 0 <= y < H: arr[x, y] = 0
    L = L.filter(ImageFilter.GaussianBlur(0.8)).point(lambda v: 255 if v > 120 else int(v * 2))
    return L
BR = brush()
def brush_layer(progress):
    m = BR.copy()
    if progress < 1:                     # 왼쪽에서 오른쪽으로 쓱 그려지는 효과
        mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).rectangle([0, 0, int(30 + 270 * progress), H], fill=255)
        m = Image.composite(m, Image.new("L", (W, H), 0), mask)
    L = Image.new("RGBA", (W, H), (255, 255, 255, 0)); L.putalpha(m); return L

# ---- 제목 레이어 (타이핑) ----
ft = font("font_B.ttf", TITLE_SIZE)
_wmax = max(ft.getlength(T1), ft.getlength(T2) if T2 else 0)
if _wmax > 540:                                # 제목이 화면보다 넓으면(한자 등) 폭에 맞춰 글자 크기를 줄임
    TITLE_SIZE = int(TITLE_SIZE * 540 / _wmax); ft = font("font_B.ttf", TITLE_SIZE)
if T2:                                         # 두 줄: 줄 간격 1.04배, 배너는 둘째 줄 아래(간격 42px)
    TITLE_Y = (int(640 - TITLE_SIZE * 0.52), int(640 + TITLE_SIZE * 0.52))
    CAP_Y = TITLE_Y[1] + TITLE_SIZE // 2 + 42 + 35
total = len(T1) + len(T2)
def title_layer(n_chars, cursor):
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for line, y, off in ((T1, TITLE_Y[0], 0), (T2, TITLE_Y[1], len(T1))):
        k = max(0, min(len(line), n_chars - off))
        if k <= 0: continue
        full_w = ft.getlength(line) * TITLE_SCALEX
        part = line[:k]
        lay = text_layer(part, ft, 0, 0)  # 폭 계산용 아님
        # 전체 줄 기준 가운데 정렬 유지: 전체 폭의 왼쪽 시작점에 맞춰 부분 문자열 배치
        w_part = ft.getlength(part) * TITLE_SCALEX
        left = 360 - full_w / 2
        cx = left + w_part / 2
        L = Image.alpha_composite(L, text_layer(part, ft, cx, y, TITLE_SCALEX))
        if cursor and n_chars - off == k and n_chars < total and k > 0 and (k < len(line) or off == 0 and n_chars <= len(T1)):
            cl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(cl).rectangle([left + w_part + 4, y - 48, left + w_part + 44, y + 48], fill=(255, 255, 255, 255))
            L = Image.alpha_composite(L, cl)
    return outline_halo(L, [(7, 9, 0.65)])   # 글자 테두리 전체를 감싸는 음영
fh = font("Griun_MyoeunHeullim-Rg.ttf", CAP_SIZE)
def cap_box(txt, fnt, cy, bg=(246, 250, 115), grid=(188, 224, 98), step=6, fg=(15, 15, 15, 255), padx=18, pady=9):
    """연노랑 바탕 + 옅은 초록 모눈 + 마커로 칠한 듯한 거친 가장자리 (레퍼런스 측정값)"""
    w = fnt.getlength(txt); asc, desc = fnt.getmetrics()
    x0, x1 = 360 - w / 2 - padx, 360 + w / 2 + padx
    y0, y1 = cy - (asc + desc) / 2 - pady, cy + (asc + desc) / 2 + pady
    rnd = random.Random(3); j = lambda: rnd.uniform(-1.6, 1.6)
    pts = []
    n = int((x1 - x0) / 14)
    for i in range(n + 1): pts.append((x0 + (x1 - x0) * i / n + j(), y0 + j()))
    m = int((y1 - y0) / 14)
    for i in range(1, m + 1): pts.append((x1 + j(), y0 + (y1 - y0) * i / m + j()))
    for i in range(n - 1, -1, -1): pts.append((x0 + (x1 - x0) * i / n + j(), y1 + j()))
    for i in range(m - 1, 0, -1): pts.append((x0 + j(), y0 + (y1 - y0) * i / m + j()))
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 150 else v * 1)
    pat = Image.new("RGBA", (W, H), bg + (255,)); dp = ImageDraw.Draw(pat)
    gx = int(x0) - int(x0) % step
    for x in range(gx, int(x1) + step, step): dp.line([(x, y0 - 4), (x, y1 + 4)], fill=grid + (150,), width=1)
    for y in range(int(y0), int(y1) + step, step): dp.line([(x0 - 4, y), (x1 + 4, y)], fill=grid + (150,), width=1)
    pat.putalpha(mask)
    Tm = Image.new("L", (W, H), 0); ImageDraw.Draw(Tm).text((360, cy), txt, font=fnt, fill=255, anchor="mm")
    T = Image.new("RGBA", (W, H), fg[:3] + (0,)); T.putalpha(Tm)
    return Image.alpha_composite(pat, T)
cap_base = cap_box(CAP, fh, CAP_Y)

# ---- 자막 ----
def parse_srt(p):
    """SRT(HH:MM:SS,mmm) 또는 편집기 수정본(m:ss.s ~ m:ss.s) 둘 다 읽는다. 빈 자막은 건너뛴다. 줄바꿈은 한 줄로 합친다."""
    cues = []
    for b in open(p, encoding="utf-8").read().strip().split("\n\n"):
        l = b.strip().split("\n")
        if len(l) < 3 or not " ".join(l[2:]).strip(): continue
        m = re.match(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", l[1])
        if m:
            g = list(map(int, m.groups()))
            a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000; e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        else:
            m = re.match(r"(\d+):([\d.]+)\s*~\s*(\d+):([\d.]+)", l[1])
            a = int(m[1]) * 60 + float(m[2]); e = int(m[3]) * 60 + float(m[4])
        cues.append((a, e, re.sub(r"(?<!\d)\.|\.(?!\d)", "", " ".join(x.strip() for x in l[2:]))))
    return cues
cues = parse_srt(SRT); fs = font("ChosunGu.ttf", SUB_SIZE)
_sub = {}
def bounce_layer(full, tt, dur, emph=False):
    """단어가 하나씩 위에서 통통 튀며 떨어지고(스프링 오버슈트), 다 나온 뒤에도 살짝 출렁인다. tt=자막이 뜬 뒤 경과 초"""
    words = full.split(" "); n = len(words); step = min(0.32, 0.8 * dur / max(1, n)); x0 = 360 - fs.getlength(full) / 2
    acc = Image.new("L", (W, H), 0); pos = 0
    for i, w in enumerate(words):
        wx = x0 + fs.getlength(full[:pos]) + fs.getlength(w) / 2; pos += len(w) + 1
        u = (tt - i * step) / 0.45
        if u < 0: continue
        sp = 1 - math.exp(-5.5 * u) * math.cos(9.5 * u)                # 0→1.2→0.95→1 스프링
        dy = -56 * (1 - sp) + (3.2 * math.sin(tt * 7.5 + i * 0.9) if u > 1 else 0)   # 떨어지는 높이 + 다 나온 뒤 출렁임
        sc = max(0.3, 0.55 + 0.45 * sp); al = min(1.0, u * 5)
        wm = Image.new("L", (int(fs.getlength(w)) + 40, int(fs.size * 1.5)), 0); ImageDraw.Draw(wm).text((20, wm.height // 2), w, font=fs, fill=255, anchor="lm")
        if sc != 1.0: wm = wm.resize((max(2, int(wm.width * sc)), max(2, int(wm.height * sc))), Image.LANCZOS)
        if al < 1: wm = wm.point(lambda v, a=al: int(v * a))
        m = Image.new("L", (W, H), 0); m.paste(wm, (int(wx - wm.width / 2), int(SUB_Y + dy - wm.height / 2))); acc = ImageChops.lighter(acc, m)
    Lw = Image.new("RGBA", (W, H), (EMPH if emph else (255, 255, 255)) + (0,)); Lw.putalpha(acc)   # 강조 줄이면 노란색
    return outline_halo(Lw, [(4, 6, 0.85)])
EMPH = (246, 250, 115)                       # 강조 단어 색: 캡션과 같은 연노랑
def parse_emph(txt):
    """'<<단어@시각>>' 표시 → (일반글자, [(시작글자, 끝글자, 팝 시작 시각 또는 None)])"""
    plain, spans, pos = "", [], 0
    for m in re.finditer(r"<<(.+?)(?:@([\d.]+))?>>", txt):
        plain += txt[pos:m.start()]; a = len(plain); plain += m.group(1); spans.append((a, len(plain), float(m.group(2)) if m.group(2) else None)); pos = m.end()
    return plain + txt[pos:], spans
POP_T = 0.4
REV_T = 0.5                                  # 글자가 주루룩 나오는 데 걸리는 시간
def pop_scale(dt):                           # 강조 단어가 톡 커졌다 돌아오는 정도(0.4초, 최대 1.137배)
    if dt < 0 or dt > POP_T: return 1.0
    return 1.0 + float(os.environ.get("EMPH_POP", 0)) * math.sin(dt / POP_T * math.pi)   # 사용자 요청으로 강조 확대 애니메이션 제거(기본 0). 필요하면 EMPH_POP=0.137
def seg_mask(seg_txt, x, scale=1.0):
    m = Image.new("L", (W, H), 0); w = int(fs.getlength(seg_txt)) + 40; mm = Image.new("L", (w, int(fs.size * 1.5)), 0)
    ImageDraw.Draw(mm).text((20, mm.height // 2), seg_txt, font=fs, fill=255, anchor="lm")
    if scale != 1.0: mm = mm.resize((int(mm.width * scale), int(mm.height * scale)), Image.LANCZOS)
    m.paste(mm, (int(x - 20 * scale - (mm.width / scale - w) * 0 ), int(SUB_Y - mm.height / 2))); return m
def sub_layer(txt, pk=0.0):
    key = (txt, round(pk, 2))
    if key not in _sub and isinstance(txt, tuple):
        _sub[key] = bounce_layer(*txt[1:])
    if key not in _sub:
        plain, spans = parse_emph(txt)
        if not spans:                       # 강조 단어는 처음부터 노란색(시각이 되면 톡 팝만)
            L = outline_halo(text_layer(plain, fs, 360, SUB_Y), [(4, 6, 0.85)])
        else:
            x0 = 360 - fs.getlength(plain) / 2; white = Image.new("L", (W, H), 0); yel = Image.new("L", (W, H), 0); pos = 0
            for a, b, _ in sorted(spans):
                if a > pos: white = ImageChops.lighter(white, seg_mask(plain[pos:a], x0 + fs.getlength(plain[:pos]) + 0))
                sc = pop_scale(pk * POP_T) if 0 <= pk <= 1 else 1.0                      # 팝 중이면 단어 중심 기준으로 확대
                cxs = x0 + fs.getlength(plain[:a]) + fs.getlength(plain[a:b]) / 2
                mm = seg_mask(plain[a:b], x0 + fs.getlength(plain[:a]), 1.0)
                if sc != 1.0:
                    bb = mm.getbbox()
                    if bb:
                        cr = mm.crop(bb); cr = cr.resize((int(cr.width * sc), int(cr.height * sc)), Image.LANCZOS); mm = Image.new("L", (W, H), 0)
                        mm.paste(cr, (int((bb[0] + bb[2]) / 2 - cr.width / 2), int((bb[1] + bb[3]) / 2 - cr.height / 2)))
                yel = ImageChops.lighter(yel, mm); pos = b
            if pos < len(plain): white = ImageChops.lighter(white, seg_mask(plain[pos:], x0 + fs.getlength(plain[:pos])))
            Lw = Image.new("RGBA", (W, H), (255, 255, 255, 0)); Lw.putalpha(white); Ly = Image.new("RGBA", (W, H), EMPH + (0,)); Ly.putalpha(yel)
            L = outline_halo(Image.alpha_composite(Lw, Ly), [(4, 6, 0.85)])
        _sub[key] = L
    return _sub[key]

dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", SRC]))
nf = int(dur * FPS) + 1
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1[v]", "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
    "-pix_fmt", "yuv420p", "-c:a", "copy", OUT], stdin=subprocess.PIPE)
cache = {}
for i in range(nf):
    t = i / FPS; key = None; layers = []
    c = next((c for c in cues if c[0] <= t < c[1]), None)
    sub = c[2] if c else None
    pk = 0.0
    if sub and "<<" in sub:
        for _a, _b, _t in parse_emph(sub)[1]:
            t_on = _t if _t is not None else c[0]
            pk = -1.0 if t < t_on else ((t - t_on) / POP_T if t - t_on <= POP_T else 2.0)
    if sub and sub.startswith("{{"):          # 글자가 주루룩 나오는 자막
        _in = sub[2:-2]; _em = "<<" in _in; pk = 0.0
        _in = re.sub(r"<<|>>|@[\d.]+", "", _in)
        sub = ("bounce", _in, round(t - c[0], 3), round(c[1] - c[0], 3), _em)
    if t < THUMB:
        key = (("t", total, False), 1.0, None, 0.0); sub = None
    elif T_START <= t < T_END:
        if t < T_TYPE_END:
            n = min(total, int((t - T_START) / (T_TYPE_END - T_START) * total) + 1)
            tl = ("t", n, int(t * 6) % 2 == 0)
        else: tl = ("t", total, False)
        bp = min(1, (t - T_START) / 0.3)
        key = (tl, round(bp, 2), sub, round(pk, 2))
    else: key = (None, sub, round(pk, 2))
    gl = GFX.layer(t - GFX_T0) if GFX_T0 is not None else None
    bl = BRK.layer(t - BRK_T0) if BRK_T0 is not None else None
    if bl is not None: gl = bl if gl is None else Image.alpha_composite(gl, bl)
    b3 = BRK3.layer(t - BRK3_T0) if BRK3_T0 is not None else None
    if b3 is not None: gl = b3 if gl is None else Image.alpha_composite(gl, b3)
    ty = TYPO.layer(t - TYPO_T0) if TYPO_T0 is not None else None
    if ty is not None: gl = ty if gl is None else Image.alpha_composite(gl, ty)
    for _k, _t0 in TRIO:                                  # 대본 설명 3D 이모지 그래픽(gain/lose/power), 환경변수 TRIO="gain:11.4,lose:20.9,power:29.8"
        _l = GT.layer(_k, t - _t0)
        if _l is not None: gl = _l if gl is None else Image.alpha_composite(gl, _l)
    bal = BAL.layer(t - BAL_T0) if BAL_T0 is not None else None
    if bal is not None: gl = bal if gl is None else Image.alpha_composite(gl, bal)
    if gl is not None: key = key + (i,)
    if key not in cache:
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if key[0] is not None:
            L = Image.alpha_composite(L, title_layer(key[0][1], key[0][2]))
            L = Image.alpha_composite(L, cap_base)          # 치과의사 솔직토크 로고는 처음부터 계속 보임
        if gl is not None: L = Image.alpha_composite(L, gl)
        if sub: L = Image.alpha_composite(L, sub_layer(sub, key[2] if key[0] is None else key[3]))
        cache = {key: L.tobytes()} if len(cache) > 40 else cache; cache[key] = L.tobytes()
    ff.stdin.write(cache[key])
    if gl is not None: del cache[key]
ff.stdin.close(); ff.wait(); print("done", OUT, nf, "frames")
