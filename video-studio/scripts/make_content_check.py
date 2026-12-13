"""내용 컨펌 체크 페이지 생성 (사용자 요청: "앞으론 내가 넣을거 뺄거 체크하게 해").
사용: python make_content_check.py sections.json out.html [제목]
sections.json: [{"t":"0~5초","text":"원문 요약","rec":"keep|cut|ask","note":"제안 이유"}, ...]
페이지에서 구간마다 [넣기/빼기] 체크 → '✅ 컨펌 완료' 버튼이 댓글로 선택 결과를 보내 이 세션을 깨운다."""
import sys, json
sec = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]; title = sys.argv[3] if len(sys.argv) > 3 else "내용 컨펌"
html = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>__T__</title>
<meta name="claude:search" content="영상 구간별로 넣을 내용과 뺄 내용을 체크하는 컨펌 화면입니다.">
<style>body{font-family:system-ui,'Apple SD Gothic Neo',sans-serif;margin:0;background:#f6f6f3;color:#1d1d1f}header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:12px 16px;z-index:5}
h1{font-size:18px;margin:0 0 6px}.sub{font-size:13px;color:#666}main{padding:12px 16px 80px;max-width:760px;margin:auto}
.sec{background:#fff;border:1px solid #ddd;border-radius:14px;padding:12px;margin:10px 0}.sec.cut{opacity:.55;background:#f0f0f0}
.t{font-size:12px;color:#888}.tx{font-size:15px;line-height:1.5;margin:4px 0}.nt{font-size:12px;color:#8a6d00}
.sw{display:flex;gap:8px;margin-top:8px}.sw label{flex:1;text-align:center;border:2px solid #ddd;border-radius:10px;padding:8px;font-size:14px;cursor:pointer}
.sw input{display:none}.sw input:checked+span{font-weight:700}.sw label.k:has(input:checked){border-color:#2e9e5b;background:#e8f7ee}.sw label.c:has(input:checked){border-color:#d64545;background:#fdeaea}
button{font-size:15px;padding:10px 16px;border-radius:10px;border:0;background:#1d1d1f;color:#fff;cursor:pointer}textarea{width:100%;box-sizing:border-box;border:1px solid #ddd;border-radius:10px;padding:8px;font:inherit;margin-top:6px}
.len{font-size:13px;margin-left:10px;color:#444}</style></head><body>
<header><h1>🎬 __T__</h1><div class="sub">구간마다 <b>✅ 넣기</b> / <b>✂️ 빼기</b>를 골라 주세요. 다 고르면 아래 <b>컨펌 완료</b>를 눌러 주세요.</div></header>
<main><div id="list"></div><div><b>메모</b> (순서 바꾸기·살릴 말 등)<textarea id="memo" rows="3"></textarea></div>
<p><button id="ok">✅ 컨펌 완료 (컷편집 시작)</button><span class="len" id="len"></span></p></main>
<script>
const S = __D__; const KEY = "content-check-" + document.title;
let st = {}; try { st = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch(e) {}
const list = document.getElementById("list");
S.forEach((s, i) => { const v = st[i] || (s.rec === "cut" ? "cut" : "keep"); const d = document.createElement("div"); d.className = "sec " + (v === "cut" ? "cut" : "");
  d.innerHTML = '<div class="t">' + s.t + '</div><div class="tx">' + s.text + '</div>' + (s.note ? '<div class="nt">💡 ' + s.note + '</div>' : '') +
  '<div class="sw"><label class="k"><input type="radio" name="r' + i + '" value="keep"' + (v === "keep" ? " checked" : "") + '><span>✅ 넣기</span></label><label class="c"><input type="radio" name="r' + i + '" value="cut"' + (v === "cut" ? " checked" : "") + '><span>✂️ 빼기</span></label></div>';
  d.querySelectorAll("input").forEach(r => r.addEventListener("change", () => { st[i] = r.value; d.className = "sec " + (r.value === "cut" ? "cut" : ""); localStorage.setItem(KEY, JSON.stringify(st)); calc(); }));
  list.appendChild(d); });
function calc(){ let sec = 0; S.forEach((s, i) => { if ((st[i] || (s.rec === "cut" ? "cut" : "keep")) === "keep") sec += (s.sec || 0); }); document.getElementById("len").textContent = "예상 길이 약 " + Math.round(sec / 1.2) + "초 (1.2배속)"; }
calc();
document.getElementById("ok").addEventListener("click", async () => {
  const lines = S.map((s, i) => (st[i] || (s.rec === "cut" ? "cut" : "keep")) === "keep" ? "✅ 넣기 | " + s.t + " | " + s.text : "✂️ 빼기 | " + s.t + " | " + s.text);
  const msg = "[내용 컨펌 완료]\\n" + lines.join("\\n") + "\\n메모: " + document.getElementById("memo").value;
  const btn = document.getElementById("ok");
  try { const c = await claude.use("comments"); if (!c) throw new Error("none"); btn.disabled = true; const anchor = await c.anchorFor(document.querySelector("header")); let sent = false;
    try { if ((await c.canSendToClaude()) === "available") { await c.sendToClaude({ anchor, text: msg }); sent = true; } } catch(e) {}
    if (!sent) await c.create({ anchor, text: msg });
    btn.textContent = "✅ 전송됨!"; }
  catch(e) { try { await navigator.clipboard.writeText(msg); } catch(_) {} alert("복사했어요. 채팅에 붙여넣어 주세요!"); }
  btn.disabled = false; });
</script></body></html>"""
open(out, "w", encoding="utf-8").write(html.replace("__T__", title).replace("__D__", json.dumps(sec, ensure_ascii=False)))
print(len(sec), "sections ->", out)
