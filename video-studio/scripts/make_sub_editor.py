"""SRT + 단어별 시간(words.json) -> 자막 편집기 HTML 생성.
사용: python make_sub_editor.py 자막.srt words.json 출력.html [원본소리.mp3]
- words.json: transcribe.py 의 4번째 인자로 만든 [[시작,끝,단어],...] (자막과 같은 영상 타임라인이어야 함)
- 편집기는 글자가 다른 자막으로 넘어가면 말하는 시점(글자별 시간표)에 맞춰 자막 시간을 자동으로 다시 계산한다."""
import sys, re, json, difflib
srt, wjson, out = sys.argv[1:4]
import base64
# 선택: 4번째 인자 = 소리 파일(mp3) → 자막마다 ▶ 듣기 버튼 + 상단 플레이어
AUDIO = ("data:audio/mpeg;base64," + base64.b64encode(open(sys.argv[4], "rb").read()).decode()) if len(sys.argv) > 4 else ""
cues = []
for b in open(srt, encoding="utf-8").read().strip().split("\n\n"):
    l = b.split("\n"); g = list(map(int, re.match(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", l[1]).groups()))
    cues.append({"n": int(l[0]), "s": round(g[0]*3600+g[1]*60+g[2]+g[3]/1000, 2), "e": round(g[4]*3600+g[5]*60+g[6]+g[7]/1000, 2), "t": "\n".join(l[2:])})
# 단어 -> 글자별 시간 (한 단어 안에서는 균등 분배, 정적으로 늘어난 끝 시간은 제한)
W = []
for a, b, t in json.load(open(wjson, encoding="utf-8")):
    cs = [c for c in t if not c.isspace() and c not in ".。"]
    if not cs: continue
    dur = min(b - a, 0.3 * len(cs) + 0.2)
    for j, c in enumerate(cs): W.append([c, a + dur * j / len(cs), a + dur * (j + 1) / len(cs)])
S = [c for cu in cues for c in cu["t"] if not c.isspace()]
ch = [None] * len(S)
sm = difflib.SequenceMatcher(None, "".join(w[0] for w in W), "".join(S), autojunk=False)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        for k in range(i2 - i1): ch[j1 + k] = [S[j1 + k], W[i1 + k][1], W[i1 + k][2]]
    elif tag == "replace":
        for k in range(j2 - j1):
            w = W[min(i1 + int(k * (i2 - i1) / max(1, j2 - j1)), i2 - 1)]; ch[j1 + k] = [S[j1 + k], w[1], w[2]]
for k in range(len(S)):                      # 못 맞춘 글자는 앞뒤 글자 사이를 보간
    if ch[k] is None:
        p = next((x for x in range(k - 1, -1, -1) if ch[x]), None); q = next((x for x in range(k + 1, len(S)) if ch[x]), None)
        t0 = ch[p][2] if p is not None else (ch[q][1] if q is not None else 0); t1 = ch[q][1] if q is not None else t0
        f = (k - (p if p is not None else k)) / max(1, (q if q is not None else k) - (p if p is not None else k)); tt = t0 + (t1 - t0) * f
        ch[k] = [S[k], tt, tt + 0.1]
tpl = open(__file__.replace("make_sub_editor.py", "sub_editor_template.html"), encoding="utf-8").read()
html = tpl.replace("__AUDIO__", AUDIO).replace("__DATA__", json.dumps(cues, ensure_ascii=False)).replace("__CHARS__", json.dumps([[c, round(a, 3), round(b, 3)] for c, a, b in ch], ensure_ascii=False))
open(out, "w", encoding="utf-8").write(html); print(len(cues), "cues,", len(ch), "chars ->", out)
