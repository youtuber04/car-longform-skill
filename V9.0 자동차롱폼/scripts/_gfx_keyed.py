"""전체 화면 설명 그래픽 렌더: python _gfx.py times | sheet | render [--only 4,5]"""
import sys,json,re,wave,subprocess,os,base64
import numpy as np
from pathlib import Path
from multiprocessing import Pool
OUT=Path(__file__).parent;os.chdir(OUT);FPS=30
FD=Path.home()/".claude/skills/V7.0 자동차 롱폼/assets/fonts_pretendard"
SC={s["id"]:s for s in json.load(open("scenes_script.json",encoding="utf-8"))["scenes"]}
IDS=[i for i in SC if SC[i].get("gfx")]   # make_scenes.py 의 add(문장, "그래픽키")
def times(i):
    w=wave.open("audio/%02d.wav"%i);sr=w.getframerate();a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
    if w.getnchannels()>1:a=a.reshape(-1,w.getnchannels()).mean(1)
    D=len(a)/sr;h=sr//100;r=np.sqrt((a[:len(a)//h*h].reshape(-1,h)**2).mean(1));q=r<max(60,r.max()*.03)
    runs=[];s=None
    for k,v in enumerate(list(q)+[False]):
        if v and s is None:s=k
        if not v and s is not None:
            if k-s>=7 and s>15:runs.append((s/100,k/100))
            s=None
    ps=[p for p in re.split(r"(?<=[,.?])\s+",SC[i]["narration"]) if p];n=[len(re.sub(r"\W","",p)) for p in ps];c=[0.0];cum=0
    for m in n[:-1]:
        cum+=m;x=D*cum/sum(n);R=[(abs((u+v)/2-x)-1.2*(v-u),v) for u,v in runs if v>c[-1]+.3 and v<D-.2 and abs(v-x)<1.6]
        c.append(round(min(R)[1] if R else x,2))
    c=json.load(open('_gfx_times.json')).get(str(i),c) if os.path.isfile('_gfx_times.json') else c
    return dict(T=D,c=c,ps=ps)
HTML=lambda:"<style>"+"".join("@font-face{font-family:PT;font-weight:%s;src:url(data:font/otf;base64,%s)}"%(w,base64.b64encode((FD/f).read_bytes()).decode()) for w,f in(("600","Pretendard-SemiBold.otf"),("700","Pretendard-Bold.otf"),("800","Pretendard-ExtraBold.otf"),("900","Pretendard-Black.otf")) if (FD/f).is_file())+"body{margin:0;overflow:hidden}</style><div id=a></div><script>"+Path("_gfx_lib.js").read_text(encoding="utf-8")+Path("_gfx.js").read_text(encoding="utf-8")+"</script>"
def go(a):
    ids,mode=a
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch();pg=b.new_page(viewport=dict(width=1920,height=1080));pg.set_content(HTML())
        pg.evaluate("async()=>{for(const w of[600,700,800,900])await document.fonts.load(w+' 50px PT','가A1')}")
        def shot(i,t,m,**k):
            pg.evaluate("([i,t,T,c])=>{document.getElementById('a').innerHTML=frame(i,t,T,c)}",[SC[i]["gfx"],t,m["T"],m["c"]]);return pg.screenshot(type="jpeg",quality=94,**k)
        for i in ids:
            m=times(i)
            if mode=="sheet":
                for k,f in enumerate((.35,.93)):Path("_check/gfx/%03d_%d.jpg"%(i,k)).write_bytes(shot(i,m["T"]*f,m))
            else:
                n=int((m["T"]+.5)*FPS);o="gfx/g%03d.mp4"%i
                f=subprocess.Popen(["ffmpeg","-v","error","-y","-f","image2pipe","-c:v","mjpeg","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","15","-pix_fmt","yuv420p",o],stdin=subprocess.PIPE)
                for k in range(n):f.stdin.write(shot(i,k/FPS,m))
                f.stdin.close();f.wait();print("그래픽",i,n,flush=True)
        b.close()
if __name__=="__main__":
    ids=IDS
    if "--only" in sys.argv:ids=[int(x) for x in sys.argv[-1].split(",")]
    if sys.argv[1]=="times":
        for i in ids:m=times(i);print(i,round(m["T"],2),m["c"],len(m["ps"]))
    else:
        os.makedirs("_check/gfx",exist_ok=True);n=4
        with Pool(n) as p:p.map(go,[(ids[k::n],sys.argv[1]) for k in range(n) if ids[k::n]])
