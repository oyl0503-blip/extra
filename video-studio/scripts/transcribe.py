"""영상 음성 -> 짧게 끊은 SRT 자막. 사용: python scripts/transcribe.py 입력.mp4 출력.srt [모델]"""
import sys
import subprocess
import numpy as np
from faster_whisper import WhisperModel

src, out = sys.argv[1], sys.argv[2]
model = sys.argv[3] if len(sys.argv) > 3 else "medium"
PROMPT = "고수, 뉴비, 생초보, 암묵지, 노력, 경험, 지식을 쉽게 설명하는 한국어 말하기 영상입니다."
MAXC, MAXGAP = 16, 0.6  # 한 줄 최대 글자 수, 이 간격 이상 쉬면 줄 바꿈

m = WhisperModel(model, device="cpu", compute_type="int8")
raw = subprocess.run(["ffmpeg","-v","error","-i",src,"-vn","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True,check=True).stdout
audio = np.frombuffer(raw, np.float32)
segs, info = m.transcribe(audio, language="ko", word_timestamps=True,
                          vad_filter=True, beam_size=5, condition_on_previous_text=False, initial_prompt=PROMPT, vad_parameters={"min_silence_duration_ms": 300})
words = [w for s in segs for w in s.words]
if len(sys.argv) > 4:
    import json
    json.dump([[round(w.start,3), round(w.end,3), w.word] for w in words], open(sys.argv[4], "w", encoding="utf-8"), ensure_ascii=False)

lines, cur = [], []
def flush():
    global cur
    if cur:
        lines.append((cur[0].start, cur[-1].end, "".join(w.word for w in cur).strip()))
        cur = []
for w in words:
    text = "".join(x.word for x in cur) + w.word
    if cur and (len(text.strip()) > MAXC or w.start - cur[-1].end > MAXGAP):
        flush()
    cur.append(w)
flush()

# 문맥 기반 교정 (자주 틀리는 단어). 새 오류를 발견하면 여기에 추가
CORR = {"생초차": "생초짜", "생조차": "생초짜", "생초보": "생초짜", "안목적으로": "암묵적으로", "안목지": "암묵지", "숙련된 포트": "숙련된 포인트", "성격과를": "성과를", "내지되어": "내재되어", "모르면 생초짜": "모르는 생초짜", "그 이만의": "그 이면에", "일을 시켜보면": "일을 쉽게 보면", "이면의 숙련된": "이면에 숙련된"}
def fix(t):
    for a, b in CORR.items():
        t = t.replace(a, b)
    return t.replace(".", "").strip()   # 자막에는 마침표를 쓰지 않음
# 말 사이 긴 정적에 끝 시간이 늘어나는 문제 방지: 글자 수 기반 상한
lines = [(a, min(b, a + 0.28 * len(t.replace(" ", "")) + 0.6), fix(t)) for a, b, t in lines]

def ts(t):
    h, r = divmod(t, 3600); m_, s = divmod(r, 60)
    return f"{int(h):02}:{int(m_):02}:{int(s):02},{int((s % 1) * 1000):03}"
with open(out, "w", encoding="utf-8") as f:
    for i, (a, b, t) in enumerate(lines, 1):
        f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
print(f"{len(lines)} lines, {info.duration:.1f}s, {sum(len(l[2].replace(' ','')) for l in lines)} chars")
