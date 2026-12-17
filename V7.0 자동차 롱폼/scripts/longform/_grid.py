# -*- coding: utf-8 -*-
"""python _grid.py <stem> <간격초> [시작 끝] → _check/g_<stem>.jpg (시각 표시 격자, 8열)"""
import subprocess, sys, io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
FF=str(Path.home()/"ffmpeg/bin/ffmpeg.exe"); FP=FF.replace("ffmpeg.exe","ffprobe.exe")
stem=sys.argv[1]; step=float(sys.argv[2]); f="source/%s.mp4"%stem
d=float(subprocess.run([FP,"-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout)
a=float(sys.argv[3]) if len(sys.argv)>3 else 0; b=float(sys.argv[4]) if len(sys.argv)>4 else d
ts=[];t=a
while t<b-0.3: ts.append(t); t+=step
W,H=240,135; F=ImageFont.truetype(str(Path.home()/".claude/skills/V7.0 자동차 롱폼/assets/fonts_pretendard/Pretendard-Bold.otf"),20)
cols=8; sheet=Image.new("RGB",(W*cols,H*((len(ts)+cols-1)//cols)),"black"); dr=ImageDraw.Draw(sheet)
for i,t in enumerate(ts):
    r=subprocess.run([FF,"-v","error","-ss",str(t),"-i",f,"-frames:v","1","-vf","scale=%d:%d"%(W,H),"-f","image2","-c:v","png","-"],capture_output=True).stdout
    if r: sheet.paste(Image.open(io.BytesIO(r)).convert("RGB"),((i%cols)*W,(i//cols)*H))
    x,y=(i%cols)*W,(i//cols)*H; dr.rectangle([x,y,x+62,y+24],fill="black"); dr.text((x+3,y+1),"%.0f"%t,font=F,fill="yellow")
sheet.save("_check/g_%s.jpg"%stem,quality=80); print(stem,len(ts),"칸")
