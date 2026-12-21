#!/usr/bin/env python3
"""펠리체홀 3분할 스크린용 웨딩 영상 템플릿 도구.

이름/날짜를 넣으면 masters/ 의 글자 없는 영상 4개 위에 글자를 얹어
4032x1680 영상 4개를 만들어요. (AI 업스케일은 이미 끝나 있어서 몇 분이면 끝!)

사용 예)
  python make_videos.py --groom "KIM JUNHEE" --bride "OH YERIM" --date "January 30, 2027"
  python make_videos.py --groom "KIM JUNHEE" --bride "OH YERIM" --date "January 30, 2027" --preview
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 4032, 1680
CX0, CX1 = 1008, 3024            # 가운데 스크린 x 범위
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'fonts', 'CormorantSC-SemiBold-latin.ttf')

# 영상별 중앙 어두운 음영(0~1). 0.10 = 10%
VIDEOS = {
    'wedding':       dict(master='master_wedding.mp4',       dim=0.10, out='wedding_{tag}_4032x1680.mp4'),
    'fireworks':     dict(master='master_fireworks.mp4',     dim=0.40, out='fireworks_{tag}_4032x1680.mp4'),
    'babysbreath':   dict(master='master_babysbreath.mp4',   dim=0.00, out='babysbreath_{tag}_4032x1680.mp4'),
    'cherryblossom': dict(master='master_cherryblossom.mp4', dim=0.00, out='cherryblossom_{tag}_4032x1680.mp4'),
    'fireworks_lilac': dict(master='master_fireworks_lilac.mp4', dim=0.00,
                            shadow=dict(sh_dilate=2, sh_sigma=6, sh_gain=0.80, sh_clamp=0.40, sh_rgb=(0, 0, 0)), out='fireworks_lilac_{tag}_4032x1680.mp4'),
    'lake':          dict(master='master_lake.mp4',          dim=0.00,
                            shadow=dict(sh_dilate=2, sh_sigma=6, sh_gain=0.80, sh_clamp=0.40, sh_rgb=(0, 0, 0)), out='lake_{tag}_4032x1680.mp4'),
    'mylake':        dict(master='master_mylake.mp4',        dim=0.00,
                            shadow=dict(sh_dilate=2, sh_sigma=6, sh_gain=0.80, sh_clamp=0.40, sh_rgb=(0, 0, 0)), out='mylake_{tag}_4032x1680.mp4'),
    'willow':        dict(master='master_willow.mp4',        dim=0.00,
                            shadow=dict(sh_dilate=3, sh_sigma=7.2, sh_gain=1.0, sh_clamp=0.50, sh_rgb=(0, 0, 0)), out='willow_{tag}_4032x1680.mp4'),
    'snow':          dict(master='master_snow.mp4',          dim=0.10, out='snow_{tag}_4032x1680.mp4'),
}


def spaced(d, cx, y, txt, font, sp, fill):
    widths = [font.getlength(c) for c in txt]
    total = sum(widths) + sp * (len(txt) - 1)
    x = cx - total / 2
    for c, w in zip(txt, widths):
        d.text((x, y), c, font=font, fill=fill, anchor='lm')
        x += w + sp


def text_width(txt, size, sp):
    f = ImageFont.truetype(FONT, size)
    return sum(f.getlength(c) for c in txt) + sp * (len(txt) - 1)


def build_overlay(lines, dim, shadow=0.9, maxw=1800, cy=0.50, dim_rgb=(0, 0, 0),
                  sh_sigma=11, sh_gain=2.0, sh_clamp=0.85, sh_rgb=(0, 0, 0), sh_dilate=0):
    """배경 음영 → 글자 그림자 → 흰 글자 순으로 합성한 RGBA(4032x1680) 이미지를 만든다."""
    k = min(1.0, min(maxw / text_width(t, z, p) for t, z, p, _ in lines))
    cyp = cy * H
    # 1) 타원 음영
    if dim > 0:
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).ellipse((1048, cyp - 320, 2984, cyp + 320), fill=255)
        m = np.asarray(m.filter(ImageFilter.GaussianBlur(130))).astype(np.float32) / 255 * dim
    else:
        m = np.zeros((H, W), np.float32)
    # 알파 합성은 float 로: out_rgb, out_a (straight alpha)
    rgb = np.zeros((H, W, 3), np.float32) + np.array(dim_rgb, np.float32) / 255   # 음영 색(기본 검정)
    a_out = m.copy()                       # 검정(0,0,0)
    for txt, sz, sp, dy in lines:
        sz = int(sz * k); sp = sp * k; y = cyp + dy * H
        im = Image.new('L', (W, H), 0)
        f = ImageFont.truetype(FONT, sz)
        spaced(ImageDraw.Draw(im), (CX0 + CX1) / 2, y, txt, f, sp, 255)
        bb = im.getbbox()
        assert bb and bb[0] >= CX0 and bb[2] <= CX1, f'가운데 스크린을 벗어나요: {txt} {bb}'
        a = np.asarray(im).astype(np.float32) / 255
        src = im.filter(ImageFilter.MaxFilter(2 * sh_dilate + 1)) if sh_dilate else im   # 글자를 살짝 굵게 → 균일하고 얇은 테두리 그림자
        sh = np.clip(np.asarray(src.filter(ImageFilter.GaussianBlur(sh_sigma))).astype(np.float32) / 255 * shadow * sh_gain, 0, sh_clamp)
        # 그림자(검정) over 현재
        na = sh + a_out * (1 - sh)
        rgb = (rgb * (a_out * (1 - sh))[..., None] + np.array(sh_rgb, np.float32) / 255 * sh[..., None]) / np.maximum(na, 1e-6)[..., None]
        a_out = na
        # 흰 글자 over 현재
        na = a + a_out * (1 - a)
        rgb = (rgb * (a_out * (1 - a))[..., None] + a[..., None]) / np.maximum(na, 1e-6)[..., None]
        a_out = na
    out = np.dstack([np.clip(rgb * 255, 0, 255), np.clip(a_out * 255, 0, 255)]).round().astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


def guide_lines(img):
    d = ImageDraw.Draw(img)
    for x in (CX0, CX1):
        d.line([(x, 0), (x, H)], fill=(255, 60, 60, 255), width=4)
    return img


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit('ffmpeg 오류:\n' + r.stderr[-1500:])


LABELS = {'wedding': '웨딩홀', 'fireworks': '불꽃놀이', 'babysbreath': '안개꽃', 'cherryblossom': '벚꽃', 'snow': '겨울 눈', 'fireworks_lilac': '불꽃놀이(라일락)', 'lake': '호수', 'mylake': '호수(꽃다발 영상)', 'willow': '버드나무 호수'}


def choose():
    """--only 가 없으면 만들 영상을 번호로 체크해서 고르게 한다. (터미널이 아니면 전부)"""
    keys = list(VIDEOS)
    if not sys.stdin.isatty():
        return keys
    print('만들 영상을 골라주세요! (예: 1 3  /  그냥 엔터 = 전부)')
    for i, k in enumerate(keys, 1):
        print(f'  [{i}] {LABELS[k]}')
    s = input('번호: ').strip()
    if not s:
        return keys
    try:
        pick = [keys[int(t) - 1] for t in s.replace(',', ' ').split()]
    except (ValueError, IndexError):
        sys.exit('번호를 다시 확인해 주세요~')
    return pick


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--groom', required=True, help='예: "KIM JUNHEE"')
    ap.add_argument('--bride', required=True, help='예: "OH YERIM"')
    ap.add_argument('--date', required=True, help='예: "January 30, 2027"')
    ap.add_argument('--header', default='The Wedding of', help='윗줄 문구')
    ap.add_argument('--only', nargs='*', choices=list(VIDEOS), help='일부 영상만 만들기')
    ap.add_argument('--out', default=os.path.join(HERE, 'out'), help='저장 폴더')
    ap.add_argument('--masters', default=os.path.join(HERE, 'masters'))
    ap.add_argument('--preview', action='store_true', help='영상 대신 빠른 확인용 이미지(+가이드선)만 만들기')
    ap.add_argument('--crf', type=int, default=16, help='화질(낮을수록 고화질/큰 파일, 기본 16)')
    a = ap.parse_args()

    names = f'{a.groom.strip()} & {a.bride.strip()}'
    lines = [(a.header.strip().upper() if False else a.header.strip(), 100, 14, -0.095),
             (names, 150, 10, 0),
             (a.date.strip(), 92, 22, 0.105)]
    # 소문자는 Cormorant SC 가 작은 대문자로 그려줘요
    os.makedirs(a.out, exist_ok=True)
    tag = ''.join(c.lower() if c.isalnum() else '' for c in a.groom.split()[0] + a.bride.split()[0])[:20] or 'name'
    keys = a.only or choose()

    for k in keys:
        v = VIDEOS[k]
        ov = build_overlay(lines, v['dim'], dim_rgb=v.get('dim_rgb', (0, 0, 0)), **v.get('shadow', {}))
        if a.preview:
            # 마스터의 첫 프레임 위에 얹어서 확인
            with tempfile.TemporaryDirectory() as td:
                ovp = os.path.join(td, 'ov.png'); ov.save(ovp)
                dst = os.path.join(a.out, f'preview_{k}.png')
                run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(a.masters, v['master']), '-i', ovp,
                     '-filter_complex', '[0:v][1:v]overlay=format=auto', '-frames:v', '1', dst])
                g = Image.open(dst).convert('RGBA'); guide_lines(g).convert('RGB').save(dst)
            print('미리보기:', dst)
            continue
        dst = os.path.join(a.out, v['out'].format(tag=tag))
        with tempfile.TemporaryDirectory() as td:
            ovp = os.path.join(td, 'ov.png'); ov.save(ovp)
            print('만드는 중:', dst, flush=True)
            run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(a.masters, v['master']), '-loop', '1', '-i', ovp,
                 '-filter_complex', '[0:v][1:v]overlay=format=auto:shortest=1,format=yuv420p[v]',
                 '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(a.crf),
                 '-c:a', 'copy', '-movflags', '+faststart', dst])
        print('완료:', dst, flush=True)


if __name__ == '__main__':
    main()
