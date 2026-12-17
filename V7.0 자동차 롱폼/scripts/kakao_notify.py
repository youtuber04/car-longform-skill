# -*- coding: utf-8 -*-
"""카카오톡 '나에게 보내기' 알림 (사용자 지시 2026-10-31 — 영상이 완성되면 카카오톡으로 알려 주기).

카카오 REST API(https://kapi.kakao.com/v2/api/talk/memo/default/send)로 **내 카카오톡(나와의 채팅)** 에 글을 보낸다.
다른 사람에게는 보내지 않는다. 인증 파일은 공용 폴더 C:\\Users\\mycom\\.claude\\kakao_oauth\\ (모든 팡피디 스킬 공유).

최초 1회 준비(사용자가 직접 — 로그인·동의는 사용자 몫):
  1) https://developers.kakao.com → 내 애플리케이션 → 애플리케이션 추가(이름 예: 팡피디 알림)
  2) [앱 키] 의 **REST API 키** 복사
  3) [카카오 로그인] 활성화 ON, Redirect URI 에 **http://localhost:5017/kakao** 등록
  4) [카카오 로그인 > 동의항목] 에서 **카카오톡 메시지 전송(talk_message)** 을 '선택 동의'로 설정
  5) [플랫폼 > Web] 사이트 도메인에 **https://www.youtube.com** 과 **https://youtu.be** 등록(메시지 안 버튼 링크용)
  6) python kakao_notify.py setup            → 메모장이 열리면 REST API 키를 붙여 넣고 저장·닫기
     (또는 setup --rest-key <키>)            → 브라우저에서 카카오 로그인·동의 → 자동으로 토큰 저장 → 테스트 메시지 발송
     [보안] 클라이언트 시크릿을 켰다면 setup --client-secret <값> 도 함께.

사용:
  python kakao_notify.py status                       # 연결 상태
  python kakao_notify.py send --text "..." [--url URL] [--button "영상 보기"]
  python kakao_notify.py done "OUT"                   # 영상 완성 알림(제목·길이·폴더, 업로드됐으면 유튜브 링크)
  python kakao_notify.py uploaded "OUT"               # 업로드 완료 알림(youtube_upload.json 기준)
액세스 토큰(약 6시간)은 리프레시 토큰(약 2개월)으로 자동 갱신한다. 리프레시 토큰까지 만료되면 setup 을 다시 한다.
연결이 안 돼 있으면 안내만 출력하고 종료 코드 3 — 스킬은 알림 실패와 상관없이 다음 단계로 계속 간다.
키·토큰 값은 절대 화면에 출력하지 않는다.
"""
from __future__ import annotations

import argparse
import http.server
import json
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

DIR = Path.home() / ".claude" / "kakao_oauth"
CFG = DIR / "config.json"
TOK = DIR / "token.json"
KEYTXT = DIR / "kakao_key.txt"
PORT = 5017
REDIRECT = "http://localhost:%d/kakao" % PORT
AUTH = "https://kauth.kakao.com/oauth/authorize"
TOKEN = "https://kauth.kakao.com/oauth/token"
SEND = "https://kapi.kakao.com/v2/api/talk/memo/default/send"
NOT_READY = 3


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _save(p: Path, d: dict):
    DIR.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def _post(url: str, data: dict, token: str | None = None) -> dict:
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode("utf-8"), method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded;charset=utf-8")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            j = json.loads(body)
        except Exception:
            j = {"msg": body[:200]}
        j["_http"] = e.code
        return j


def _store_token(j: dict, old: dict | None = None):
    t = dict(old or {})
    t["access_token"] = j["access_token"]
    t["expires_at"] = time.time() + int(j.get("expires_in", 21599)) - 120
    if j.get("refresh_token"):   # 리프레시 토큰은 만료 1개월 전부터만 새로 내려온다
        t["refresh_token"] = j["refresh_token"]
        t["refresh_expires_at"] = time.time() + int(j.get("refresh_token_expires_in", 5183999)) - 600
    _save(TOK, t)


def _access_token() -> str | None:
    cfg, t = _load(CFG), _load(TOK)
    if not cfg.get("rest_api_key") or not t.get("refresh_token"):
        return None
    if t.get("access_token") and time.time() < t.get("expires_at", 0):
        return t["access_token"]
    if time.time() > t.get("refresh_expires_at", 0):
        print("[카카오] 리프레시 토큰이 만료됐습니다 — kakao_notify.py setup 을 다시 해 주세요.")
        return None
    data = {"grant_type": "refresh_token", "client_id": cfg["rest_api_key"], "refresh_token": t["refresh_token"]}
    if cfg.get("client_secret"):
        data["client_secret"] = cfg["client_secret"]
    j = _post(TOKEN, data)
    if "access_token" not in j:
        print("[카카오] 토큰 갱신 실패:", j.get("error_description") or j.get("msg") or j)
        return None
    _store_token(j, t)
    return j["access_token"]


def guide():
    print("[카카오] 아직 카카오톡 알림이 연결되지 않았습니다. 최초 1회:")
    print("  1) developers.kakao.com → 내 애플리케이션 추가 → REST API 키 복사")
    print("  2) 카카오 로그인 ON + Redirect URI '%s' 등록" % REDIRECT)
    print("  3) 동의항목 '카카오톡 메시지 전송' 선택 동의, 플랫폼 Web 도메인 https://www.youtube.com · https://youtu.be 등록")
    print("  4) python kakao_notify.py setup  (메모장에 키 붙여 넣기 → 브라우저에서 로그인·동의)")


def send(text: str, url: str | None = None, button: str | None = None) -> int:
    tok = _access_token()
    if not tok:
        guide()
        return NOT_READY
    link = url or "https://www.youtube.com"
    tmpl = {"object_type": "text", "text": text[:200], "link": {"web_url": link, "mobile_web_url": link}}
    if button:
        tmpl["button_title"] = button[:14]
    j = _post(SEND, {"template_object": json.dumps(tmpl, ensure_ascii=False)}, tok)
    if j.get("result_code") == 0:
        print("[카카오] 나에게 보내기 완료")
        return 0
    print("[카카오] 보내기 실패:", j.get("msg") or j)
    if j.get("code") == -402 or "insufficient" in str(j).lower():
        print("  → 동의항목 '카카오톡 메시지 전송' 이 꺼져 있거나 동의하지 않았습니다. setup 을 다시 해 주세요.")
    return 1


class _H(http.server.BaseHTTPRequestHandler):
    code = None

    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        _H.code = (q.get("code") or [None])[0]
        err = (q.get("error_description") or q.get("error") or [""])[0]
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        msg = "카카오톡 알림 연결 완료! 이 창은 닫아도 됩니다." if _H.code else "연결 실패: %s" % err
        self.wfile.write(("<html><body style='font-family:sans-serif;font-size:22px;padding:40px'>%s</body></html>" % msg).encode("utf-8"))

    def log_message(self, *a):
        pass


def setup(rest_key: str | None, client_secret: str | None) -> int:
    cfg = _load(CFG)
    if rest_key:
        cfg["rest_api_key"] = rest_key.strip()
    if client_secret:
        cfg["client_secret"] = client_secret.strip()
    if not cfg.get("rest_api_key"):
        DIR.mkdir(parents=True, exist_ok=True)
        KEYTXT.write_text("", encoding="utf-8")
        print("[카카오] 메모장이 열립니다 — REST API 키 한 줄을 붙여 넣고 저장한 뒤 메모장을 닫아 주세요.")
        subprocess.run(["notepad.exe", str(KEYTXT)])
        k = KEYTXT.read_text(encoding="utf-8").strip()
        KEYTXT.unlink(missing_ok=True)
        if not k:
            print("[카카오] 키가 비어 있어 중단합니다.")
            return NOT_READY
        cfg["rest_api_key"] = k
    cfg["redirect_uri"] = REDIRECT
    _save(CFG, cfg)
    srv = http.server.HTTPServer(("127.0.0.1", PORT), _H)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    url = AUTH + "?" + urllib.parse.urlencode({"client_id": cfg["rest_api_key"], "redirect_uri": REDIRECT,
                                                "response_type": "code", "scope": "talk_message"})
    print("[카카오] 브라우저에서 카카오 로그인 → '카카오톡 메시지 전송' 동의 → 완료 화면이 뜨면 됩니다(최대 5분 대기).")
    webbrowser.open(url)
    t0 = time.time()
    while _H.code is None and time.time() - t0 < 300:
        time.sleep(1)
    srv.shutdown()
    if not _H.code:
        print("[카카오] 인증 코드를 받지 못했습니다(시간 초과 또는 거부). Redirect URI 등록을 확인해 주세요:", REDIRECT)
        return NOT_READY
    data = {"grant_type": "authorization_code", "client_id": cfg["rest_api_key"], "redirect_uri": REDIRECT, "code": _H.code}
    if cfg.get("client_secret"):
        data["client_secret"] = cfg["client_secret"]
    j = _post(TOKEN, data)
    if "access_token" not in j:
        print("[카카오] 토큰 발급 실패:", j.get("error_description") or j.get("msg") or j)
        return 1
    _store_token(j)
    print("[카카오] 연결 완료. 테스트 메시지를 보냅니다.")
    return send("✅ 팡피디 카카오톡 알림이 연결됐습니다.\n영상이 완성되면 여기로 알려 드릴게요.")


def _dur_text(p: Path) -> str:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import toolpaths
        d = float(subprocess.run([toolpaths.ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                 capture_output=True, text=True).stdout)
        return "%d분 %02d초" % (d // 60, d % 60)
    except Exception:
        return ""


def done(out: Path) -> int:
    sc = _load(out / "scenes.json")
    title = sc.get("title") or out.name
    vids = sorted((out / "완성본영상").glob("*.mp4")) if (out / "완성본영상").is_dir() else []
    main = next((v for v in vids if "휴대폰용" not in v.name), None)
    up = _load(out / "youtube_upload.json")
    lines = ["🎬 영상 완성!", title]
    if main:
        dt = _dur_text(main)
        lines.append("길이 %s · %.0fMB" % (dt, main.stat().st_size / 1e6) if dt else "")
    nthumb = len(list((out / "썸네일").glob("썸네일_*.jpg"))) if (out / "썸네일").is_dir() else 0
    if nthumb:
        lines.append("썸네일 %d장 · 제목/설명/해시태그 메모장 준비됨" % nthumb)
    if up.get("status") == "uploaded":
        lines.append("유튜브(%s): %s" % (up.get("privacy", ""), up.get("url", "")))
        return send("\n".join(l for l in lines if l), up.get("url"), "영상 보기")
    lines.append("PC에서 미리보기 확인 후 업로드를 승인해 주세요.")
    return send("\n".join(l for l in lines if l))


def uploaded(out: Path) -> int:
    up = _load(out / "youtube_upload.json")
    if up.get("status") != "uploaded":
        print("[카카오] youtube_upload.json 에 업로드 기록이 없습니다.")
        return 1
    text = "📤 유튜브 업로드 완료\n%s\n채널: %s · 공개 범위: %s\n%s" % (up.get("title", ""), up.get("channel", ""),
                                                             up.get("privacy", ""), up.get("url", ""))
    return send(text, up.get("url"), "영상 보기")


def status() -> int:
    cfg, t = _load(CFG), _load(TOK)
    if not cfg.get("rest_api_key"):
        print("[카카오] 미연결 (REST API 키 없음)")
        guide()
        return NOT_READY
    if not t.get("refresh_token"):
        print("[카카오] 키는 있으나 로그인·동의 전 — setup 을 실행해 주세요.")
        return NOT_READY
    left = (t.get("refresh_expires_at", 0) - time.time()) / 86400
    print("[카카오] 연결됨 · 리프레시 토큰 남은 기간 약 %.0f일" % left)
    return 0 if left > 0 else NOT_READY


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("setup"); s.add_argument("--rest-key"); s.add_argument("--client-secret")
    sp.add_parser("status")
    s = sp.add_parser("send"); s.add_argument("--text", required=True); s.add_argument("--url"); s.add_argument("--button")
    s = sp.add_parser("done"); s.add_argument("out_dir")
    s = sp.add_parser("uploaded"); s.add_argument("out_dir")
    a = ap.parse_args()
    if a.cmd == "setup":
        sys.exit(setup(a.rest_key, a.client_secret))
    if a.cmd == "status":
        sys.exit(status())
    if a.cmd == "send":
        sys.exit(send(a.text, a.url, a.button))
    if a.cmd == "done":
        sys.exit(done(Path(a.out_dir).resolve()))
    if a.cmd == "uploaded":
        sys.exit(uploaded(Path(a.out_dir).resolve()))


if __name__ == "__main__":
    main()
