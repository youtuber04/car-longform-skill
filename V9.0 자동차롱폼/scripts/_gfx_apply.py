"""조립 직전: 전체 화면 그래픽(gfx/gNNN.mp4)을 그 장면 화면으로 연결 + 조각마다 짧은 효과음"""
import json,os
from _gfx import times,IDS
d=json.load(open("scenes.json",encoding="utf-8"));n=0
for s in d["scenes"]:
    f="gfx/g%03d.mp4"%s["id"]
    if s["id"] in IDS:
        assert os.path.getsize(f)>50000,f
        s["media"]={"type":"footage","src":f,"subj":"gfx"}
        s["sfx"]=[{"at":round(c+.1,2),"src":"sfx_calm/kenney-interface-select-002.wav","volume":.2,"kind":"node"} for c in times(s["id"])["c"]];n+=1
json.dump(d,open("scenes.json","w",encoding="utf-8"),ensure_ascii=False,indent=2);print("전체 화면 그래픽 연결",n)
