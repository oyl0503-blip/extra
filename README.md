# SOXL 매매 신호 알림

반도체지수(SOX) 200일선 전략을 매일 미국장 마감 후 자동 점검하고, 신호가 바뀌면 텔레그램으로 알려줍니다.

## 설정 (한 번만)
1. 텔레그램 `@BotFather`로 봇 생성 → 토큰 확인, 봇과 대화 시작 후 chat id 확인
2. GitHub repo → Settings → Secrets and variables → Actions 에 추가
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
3. Actions 탭 → `SOXL signal` → Run workflow 로 테스트 (현재 상태가 전송됨)

## 규칙
- 매수: SOX > 200일선 / SOX 이격률 > S&P500 이격률 / SOXL 20일 평균 등락폭 < 5% (3개 모두)
- 매도: SOX < 200일선 / SOXL 20일 평균 등락폭 > 10% / SOX 주간 -10% 이하 (하나라도)
