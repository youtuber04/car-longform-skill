# -*- coding: utf-8 -*-
"""V7.0 자동차 롱폼 썸네일 = kie.ai GPT Image 2.5 Sunburst 로 **1장**(사용자 지시 2026-11-08 — V2.3 은 3장).
(variants 를 1개만 넣는다. 다시 만들 땐 --only 1. 예전 3장 spec 을 넣으면 첫 장만 만든다)

고정(3장 모두 같게): 컬러 톤앤매너 + 하단 자막 스타일
  - 톤: 고채도·고대비 한국 유튜브 썸네일, 파란 하늘·흰 구름, 전기 블루 빛줄기, 젖은 도로 반사,
        포인트색 = 빨강(붓터치)·노랑(강조 글자). 메인 컬러는 블루.
  - 하단 자막: 작은 1줄(흰색+검은 테두리) + 거대 헤드라인 1줄
        (앞 단어 = 흰색+두꺼운 검은 테두리 / 뒤 단어 = 하늘색→파랑 광택 그라데이션+남색 테두리+3D 깊이)
다르게(장마다): 문구 전부 + 디자인(구도·차 각도·배경 장소·상단 강조 요소 모양·배치)

레퍼런스: 스타일 = assets/thumbnail_ref/gpt_style_ref.png(사용자 지정 2026-10-26),
          실차 = --car 로 넘긴 실제 영상 프레임 1~3장(차 형태를 실제 신형 모델 그대로 지키게).

사용:
  python thumb_gpt3.py "OUT" --spec "OUT/썸네일/thumb_spec.json" --car footage/s085.mp4@1.5 --car 캡처/front.png
spec.json 형식(variants 1개):
  {"car_desc": "2026 Lexus ES (grille-less spindle body, thin L-shaped LED headlights)",
   "plate": "ES350e",                       # 번호판 글자(없으면 "")
   "variants": [
     {"top": ["드디어", "공개!"], "sub": "하이브리드 vs 전기차", "head": ["렉서스", "신형 ES"],
      "design": "front three-quarter view, car on the right, Seoul skyline with Lotte Tower and river on the left, red jagged brush banner tilted top-left"},
     ...]}
  top[0]=흰색, top[1]=노랑(강조). head[0]=흰색, head[1]=하늘→파랑 3D.
결과: OUT/썸네일/썸네일_1.jpg (1920x1080, 유튜브 커스텀 썸네일 2MB 이하) + 썸네일/_원본/*.png
API 키는 스킬 .env(.env.local) 의 KIE_API_KEY — 출력하지 않는다.
"""
import argparse, json, subprocess, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE / "engines"))
sys.path.insert(0, str(HERE))
import kie_client as K
try:
    import toolpaths
    FFMPEG = toolpaths.ffmpeg()
except Exception:
    FFMPEG = "ffmpeg"
from PIL import Image

MODEL = "gpt-image-2-5-sunburst-image-to-image"   # GPT Image 2.5 최신·최고(아레나 1위), 참고 이미지 최대 16장
STYLE_REF = SKILL / "assets" / "thumbnail_ref" / "gpt_style_ref.png"

TONE = """DESIGN STYLE (identical across the whole series — copy the look of reference image 1): hyper-saturated, high-contrast Korean YouTube car thumbnail. Main colour = vivid blue: bright blue sky with puffy white clouds, glowing electric-blue light streaks and sparks on a wet reflective road, cinematic sunlight. Accent colours only red (brush-stroke banner) and yellow (highlight word). Crisp, sharp, 4K detail."""

CAPTION = """BOTTOM CAPTION STYLE (must be exactly this style): one small line "{sub}" in white with a black outline, and under it one giant bold headline on a single line: "{h0}" in white with a heavy black outline, followed by "{h1}" in a glossy cyan-to-blue gradient with a dark navy outline and 3D depth. The headline spans most of the bottom width."""

TEMPLATE = """Create a 16:9 YouTube thumbnail for a Korean car review channel.

{tone}

THE CAR: it must be the real {car} shown in the car reference images — keep its true design exactly (front face, headlights, emblem, body shape, wheels). Do NOT invent a different car or an older model. {plate}

THIS THUMBNAIL'S OWN DESIGN (different from the other thumbnails in the series): {design}

TOP HOOK TEXT: "{t0}" in white and "{t1}" in bright yellow, both huge, bold, thick black outline and drop shadow, placed on the accent element described above.

{caption}

TEXT RULES: Korean text must be spelled exactly character by character; write only the texts given above and nothing else. No watermark, no channel logo, no other brand logos besides the car's own emblem. No real people's faces."""


def frame(out: Path, spec: str, dst: Path) -> Path:
    """'경로' 또는 '영상경로@초' → PNG 프레임."""
    p, _, t = spec.partition("@")
    src = Path(p) if Path(p).is_absolute() else out / p
    if not t:
        return src
    subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", t, "-i", str(src), "-frames:v", "1", str(dst)], check=True)
    return dst


def to_jpg(png: Path, jpg: Path, limit=1.9e6):
    im = Image.open(png).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    for q in (92, 88, 84, 80, 75):
        im.save(jpg, quality=q, optimize=True)
        if jpg.stat().st_size < limit:
            return q
    return q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--spec", required=True, help="썸네일 1장 문구·디자인 JSON")
    ap.add_argument("--car", action="append", required=True, help="실차 프레임(OUT 기준, 영상이면 @초) 1~3개")
    ap.add_argument("--only", default="", help="예: 2,3 (다시 만들 번호만)")
    ap.add_argument("--resolution", default="2K", choices=["1K", "2K", "4K"])
    a = ap.parse_args()
    out = Path(a.out_dir).resolve()
    sp = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    vs = sp["variants"]
    if not vs:
        raise SystemExit("variants 가 비었습니다(썸네일 1장 문구·디자인 필요).")
    vs = vs[:1]   # V3.0: 썸네일 1장만(사용자 지시 2026-11-08)
    sp["variants"] = vs
    tdir = out / "썸네일"; raw = tdir / "_원본"; raw.mkdir(parents=True, exist_ok=True)
    if not STYLE_REF.is_file():
        raise SystemExit("스타일 레퍼런스 없음: %s" % STYLE_REF)
    cars = [frame(out, c, raw / ("_car_%d.png" % i)) for i, c in enumerate(a.car[:3])]
    refs = [K.upload_file(STYLE_REF, upload_path="images/thumb-ref")] + \
           [K.upload_file(c, upload_path="images/thumb-ref") for c in cars]
    plate = ('Front license plate reads "%s".' % sp["plate"]) if sp.get("plate") else "No readable license plate text."
    only = {int(x) for x in a.only.split(",") if x.strip()}

    def run(i):
        n = i + 1
        if only and n not in only:
            return n, "skip"
        v = vs[i]
        prompt = TEMPLATE.format(tone=TONE, car=sp["car_desc"], plate=plate, design=v["design"],
                                 t0=v["top"][0], t1=v["top"][1],
                                 caption=CAPTION.format(sub=v["sub"], h0=v["head"][0], h1=v["head"][1]))
        png = raw / ("썸네일_%d.png" % n)
        t = time.time()
        try:
            K.generate(MODEL, {"prompt": prompt, "input_urls": refs, "aspect_ratio": "16:9",
                               "resolution": a.resolution}, str(png), verbose=False, timeout=900)
        except Exception as e:
            return n, "FAIL %s" % str(e)[:200]
        q = to_jpg(png, tdir / ("썸네일_%d.jpg" % n))
        return n, "ok %.0fs (jpg q%d)" % (time.time() - t, q)

    with ThreadPoolExecutor(3) as ex:
        for n, st in ex.map(run, range(len(vs))):
            print("썸네일_%d %s" % (n, st), flush=True)
    # 예전 4번째 썸네일이 남아 있으면 선정에서 빠지게 치운다
    old4 = tdir / "썸네일_4.jpg"
    if old4.is_file():
        old4.rename(raw / "_old_썸네일_4.jpg")
    print("완료 → %s (생성 후 Claude 가 썸네일을 눈으로 보고 한글 오탈자·차 형태를 확인, 틀린 장은 --only N 으로 재생성)" % tdir)


if __name__ == "__main__":
    main()
