"""SOXL 매수/매도 신호 알림 (반도체지수 200일선 전략)

규칙 (트윗 요약)
  매수: 아래 3개가 모두 충족
    1) SOX(반도체지수) 종가 > 200일선
    2) SOX가 S&P500보다 200일선 위로 더 높음 (200일선 대비 이격률 비교)
    3) SOXL 최근 20거래일 하루 평균 등락폭(|일간수익률| 평균) < 5%
  매도: 아래 중 하나라도 충족
    1) SOX 종가 < 200일선
    2) SOXL 최근 20거래일 하루 평균 등락폭 > 10%
    3) SOX가 최근 5거래일(한 주) 10% 넘게 하락
신호는 매일 장 마감 종가 기준으로 판단하고, 전날 대비 '새로' 바뀐 때만 알림을 보냅니다.
"""
import os
import sys
import urllib.parse
import urllib.request

import pandas as pd
import yfinance as yf

VOL_WINDOW = 20      # 변동성 측정 기간(약 1개월)
BUY_VOL_MAX = 5.0    # %
SELL_VOL_MAX = 10.0  # %
WEEK_DROP = -10.0    # %


def load(ticker: str) -> pd.Series:
    df = yf.download(ticker, period="2y", interval="1d", auto_adjust=True, progress=False)
    s = df["Close"]
    if isinstance(s, pd.DataFrame):
        s = s.iloc[:, 0]
    return s.dropna()


def evaluate(sox: pd.Series, spx: pd.Series, soxl: pd.Series, i: int) -> dict:
    """공통 인덱스 기준 i번째 날(음수 인덱스 가능)의 신호 계산."""
    n = len(sox) + i + 1  # i=-1 이면 마지막 날까지
    sox, spx, soxl = sox.iloc[:n], spx.iloc[:n], soxl.iloc[:n]
    ma_sox = sox.rolling(200).mean().iloc[-1]
    ma_spx = spx.rolling(200).mean().iloc[-1]
    gap_sox = (sox.iloc[-1] / ma_sox - 1) * 100
    gap_spx = (spx.iloc[-1] / ma_spx - 1) * 100
    vol = soxl.pct_change().abs().tail(VOL_WINDOW).mean() * 100
    week = (sox.iloc[-1] / sox.iloc[-6] - 1) * 100

    buy = {
        "SOX가 200일선 위": gap_sox > 0,
        "SOX가 S&P500보다 강함": gap_sox > gap_spx,
        f"SOXL 변동성 {BUY_VOL_MAX:.0f}% 미만": vol < BUY_VOL_MAX,
    }
    sell = {
        "SOX가 200일선 아래": gap_sox < 0,
        f"SOXL 변동성 {SELL_VOL_MAX:.0f}% 초과": vol > SELL_VOL_MAX,
        f"SOX 주간 {WEEK_DROP:.0f}% 이상 하락": week <= WEEK_DROP,
    }
    return dict(date=sox.index[-1].date(), gap_sox=gap_sox, gap_spx=gap_spx, vol=vol,
                week=week, buy=buy, sell=sell,
                is_buy=all(buy.values()), is_sell=any(sell.values()))


def fmt(r: dict, header: str) -> str:
    ck = lambda ok: "✅" if ok else "❌"
    lines = [header, f"기준일 {r['date']}", "",
             "[매수 신호] (3개 모두 ✅ 이어야 함)"]
    lines += [f"{ck(v)} {k}" for k, v in r["buy"].items()]
    lines += ["", "[매도 신호] (하나라도 ✅ 이면 매도)"]
    lines += [f"{ck(v)} {k}" for k, v in r["sell"].items()]
    lines += ["", f"SOX 200일선 이격 {r['gap_sox']:+.1f}% / S&P500 {r['gap_spx']:+.1f}%",
              f"SOXL 20일 평균 등락폭 {r['vol']:.1f}% / SOX 주간 {r['week']:+.1f}%"]
    return "\n".join(lines)


def telegram(text: str) -> None:
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("[텔레그램 설정 없음 - 콘솔 출력만]\n" + text)
        return
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=30)


def main() -> int:
    always = os.environ.get("ALWAYS_SEND") == "1" or "--always" in sys.argv
    sox, spx, soxl = load("^SOX"), load("^GSPC"), load("SOXL")
    idx = sox.index.intersection(spx.index).intersection(soxl.index)
    sox, spx, soxl = sox.loc[idx], spx.loc[idx], soxl.loc[idx]
    today, prev = evaluate(sox, spx, soxl, -1), evaluate(sox, spx, soxl, -2)

    msgs = []
    if today["is_sell"] and not prev["is_sell"]:
        msgs.append(fmt(today, "🚨 SOXL 매도 신호 발생!"))
    if today["is_buy"] and not prev["is_buy"]:
        msgs.append(fmt(today, "🟢 SOXL 매수 신호 3개 모두 충족!"))
    if always and not msgs:
        state = "매수 구간" if today["is_buy"] else "매도 구간" if today["is_sell"] else "관망 (매수 신호 미충족)"
        msgs.append(fmt(today, f"📊 SOXL 현재 상태: {state}"))
    for m in msgs:
        telegram(m)
    if not msgs:
        print(fmt(today, "변화 없음"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
