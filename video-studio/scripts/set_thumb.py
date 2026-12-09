"""썸네일 프레임 교체: 영상 맨 앞 0.1초를 '예쁜 얼굴' 프레임(원하는 시각의 장면)으로 덮는다. 소리·나머지 화면은 그대로.
사용: python set_thumb.py 입력.mp4 프레임시각(초) 출력.mp4 [덮는길이=0.1]   (눈 뜬 정면 프레임을 contact sheet로 골라 그 시각을 준다)"""
import sys, subprocess
src, t, dst = sys.argv[1], sys.argv[2], sys.argv[3]; dur = sys.argv[4] if len(sys.argv) > 4 else "0.1"
subprocess.run(["ffmpeg","-loglevel","error","-y","-ss",t,"-i",src,"-frames:v","1","/tmp/_thumb_still.png"], check=True)
subprocess.run(["ffmpeg","-loglevel","error","-y","-i",src,"-i","/tmp/_thumb_still.png","-filter_complex",f"[0:v][1:v]overlay=enable='lt(t,{dur})'[v]","-map","[v]","-map","0:a","-c:v","libx264","-crf","16","-pix_fmt","yuv420p","-c:a","copy",dst], check=True)
