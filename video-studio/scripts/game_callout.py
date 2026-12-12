"""게임 화면 한 곳을 노란 테두리로 강조 + 손글씨(묘은흘림체) 설명 글자 → 투명 PNG(720x1280).
사용: python game_callout.py 출력.png x0 y0 x1 y1 "글자" 글자x 글자y(왼쪽·세로 가운데) [글자크기=40]
game_render.py 의 OVL='[[시작초, 길이초, "파일.png"], ...]' 로 얹는다."""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
out = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); txt = sys.argv[6]; tx, ty = int(sys.argv[7]), int(sys.argv[8])
size = int(sys.argv[9]) if len(sys.argv) > 9 else 40
W, H, YEL = 720, 1280, (246, 250, 115)
mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask)
d.rounded_rectangle((x0, y0, x1, y1), radius=8, outline=255, width=4)
d.text((tx, ty), txt, font=ImageFont.truetype(os.environ.get("CALLOUT_FONT", "폰트/Griun_MyoeunHeullim-Rg.ttf"), size), fill=255, anchor="lm")
acc = Image.new("L", (W, H), 0)                    # 전체를 감싸는 검은 음영(글자가 게임 화면 위에서도 읽히게)
for grow, blur, op in [(4, 5, 0.9), (2, 2, 1.0)]:
    acc = ImageChops.lighter(acc, mask.filter(ImageFilter.MaxFilter(grow * 2 + 1)).filter(ImageFilter.GaussianBlur(blur)).point(lambda v, o=op: int(v * o)))
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(acc)
fg = Image.new("RGBA", (W, H), YEL + (0,)); fg.putalpha(mask)
Image.alpha_composite(sh, fg).save(out); print(out)
