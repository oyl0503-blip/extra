# 펠리체홀 웨딩 영상 템플릿 도구 💍

이름·날짜만 넣으면 4032×1680 영상(웨딩홀 / 불꽃놀이 / 안개꽃 / 벚꽃 / 겨울 눈)을 만들어줘요.
AI 업스케일은 `masters/`에 이미 끝나 있어서, 글자만 얹으면 되니까 **영상 1개당 약 1분**이에요!

## 준비 (처음 한 번)
1. Python 3 설치
2. ffmpeg 설치 (Mac: `brew install ffmpeg` / Windows: `winget install ffmpeg`)
3. `pip install -r requirements.txt`

## 사용법
```
python make_videos.py --groom "KIM JUNHEE" --bride "OH YERIM" --date "January 30, 2027"
```
- 실행하면 **만들 영상을 번호로 고르는 메뉴**가 떠요. (엔터 = 전부)
  ```
  [1] 웨딩홀  [2] 불꽃놀이  [3] 안개꽃  [4] 벚꽃
  번호: 1 4
  ```
- 메뉴 없이 바로: `--only wedding cherryblossom`
  (`wedding` `fireworks` `babysbreath` `cherryblossom` `snow`)
- 결과는 `out/` 폴더에 저장돼요. (`--out 폴더`로 변경)

## 먼저 글자 배치만 확인하기 (몇 초)
```
python make_videos.py --groom "KIM JUNHEE" --bride "OH YERIM" --date "January 30, 2027" --preview
```
`out/preview_*.png`에 빨간 선(가운데 스크린 경계)과 함께 저장돼요.

## 알아둘 점
- 글자는 가운데 스크린(x 1008~3024) 안에 자동으로 맞춰져요. 이름이 너무 길면 자동으로 줄어들고, 그래도 안 들어가면 오류로 알려줘요.
- 폰트(Cormorant SC)는 **영문·숫자만** 지원해요. 한글 이름은 안 나와요.
- 글자는 0초부터 고정 표시예요 (페이드·움직임 없음).
- 화질/용량: `--crf 16`(기본). 숫자가 작을수록 고화질·대용량.
- 원본 영상 파일명은 `masters/master_*.mp4` 이고, 소리도 그대로 들어가요.
- 폰트 라이선스: SIL OFL 1.1 (`fonts/OFL-LICENSE.txt`)
