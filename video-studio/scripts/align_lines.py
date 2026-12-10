"""자막 줄(글자) ↔ 받아쓰기 단어 시간 맞추기: 줄 목록으로 SRT를 만들고, 단어 글자를 줄 글자로 바로잡는다.
사용: python align_lines.py words.json 줄목록.txt 영상길이(초) 출력.srt 출력_words.json
  - 줄목록.txt: 한 줄에 자막 하나(받아쓰기 오인식을 고친 최종 글자). 컷본을 다시 만들어 시간이 바뀌었을 때 같은 줄을 새 시간에 얹는 데 쓴다."""
import sys, re, json, difflib
wj, lf, dur, osrt, owj = sys.argv[1:6]; dur = float(dur)
W = json.load(open(wj, encoding="utf-8"))
L = [l.strip() for l in open(lf, encoding="utf-8") if l.strip()]
clean = lambda t: re.sub(r"[\s.,?!~…]", "", t)
ref, ro = "", []
for i, (a, b, t) in enumerate(W):
    c = clean(t); ref += c; ro += [i] * len(c)
txt, to = "", []
for k, l in enumerate(L):
    c = clean(l); txt += c; to += [k] * len(c)
first = {}                                    # 줄 번호 -> 그 줄에 맞는 첫 단어 번호
for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ref, txt, autojunk=False).get_opcodes():
    if op in ("equal", "replace"):
        for n in range(j2 - j1):
            k = to[j1 + n]; w = ro[min(i1 + n, i2 - 1)]
            if k not in first: first[k] = w
st = [first.get(k) for k in range(len(L))]
for k in range(len(L)):                       # 못 맞춘 줄은 앞 줄 다음 단어로
    if st[k] is None: st[k] = (st[k - 1] + 1) if k else 0
def ts(t):
    ms = int(round(t * 1000)); return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
out = []
for k, l in enumerate(L):
    i = st[k]; j = st[k + 1] if k + 1 < len(L) else len(W)
    s = W[i][0] if k else 0.0; e = min(W[j][0], dur) if k + 1 < len(L) else dur
    out.append(f"{k+1}\n{ts(s)} --> {ts(e)}\n{l}")
    tk = l.split()
    if len(tk) == j - i:
        for n, t in enumerate(tk): W[i + n][2] = " " + t
open(osrt, "w", encoding="utf-8").write("\n\n".join(out) + "\n")
json.dump(W, open(owj, "w", encoding="utf-8"), ensure_ascii=False)
print(len(L), "줄 →", osrt)
