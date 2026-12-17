#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kie.ai 통합 Jobs API 클라이언트 (TTS / 이미지 / 영상 공용).

모든 Kie.ai 모델은 같은 2단계 비동기 흐름을 씁니다:
  1) POST https://api.kie.ai/api/v1/jobs/createTask  -> taskId
  2) GET  https://api.kie.ai/api/v1/jobs/recordInfo?taskId=...  (state 폴링)

그래서 이 파일 하나가 z-image(이미지), Gemini TTS, Veo/Wan(영상)을
모두 처리합니다. 모델이 바뀌어도 model 문자열과 input 딕셔너리만 달라질 뿐,
호출 코드는 동일합니다.

표준 라이브러리만 사용(urllib). 외부 패키지 설치 불필요.

CLI 예시:
  python kie_client.py --model z-image \
      --input "{\"prompt\":\"...\",\"aspect_ratio\":\"9:16\"}" --out out.png
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

# Windows 콘솔(cp949)에서 한글 깨짐 방지
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

BASE = "https://api.kie.ai/api/v1"
CREATE_URL = BASE + "/jobs/createTask"
RECORD_URL = BASE + "/jobs/recordInfo"
# 파일 업로드는 별도 호스트(api.kie.ai 아님). 필요 시 env KIE_UPLOAD_URL 로 교체.
UPLOAD_URL = "https://kieai.redpandaai.co/api/file-stream-upload"

# Kie.ai 공통 에러코드 -> 사람이 읽을 메시지
ERROR_HINTS = {
    401: "API 키 인증 실패 — .env의 KIE_API_KEY를 확인하세요.",
    402: "Kie.ai 잔액 부족 — 크레딧을 충전해야 합니다.",
    404: "리소스를 찾을 수 없음 — 모델 이름이 맞는지 확인하세요.",
    422: "파라미터 검증 실패 — input 필드를 확인하세요.",
    429: "요청이 너무 잦음(rate limit) — 잠시 후 자동 재시도합니다.",
    500: "Kie.ai 서버 내부 오류.",
}


class KieError(RuntimeError):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


def find_key(explicit=None):
    """KIE_API_KEY 를 인자 > 환경변수 > .env 파일 순으로 찾는다."""
    import os

    if explicit:
        return explicit.strip()
    env = os.environ.get("KIE_API_KEY")
    if env:
        return env.strip()
    for p in _env_files():
        try:
            if not p.is_file():
                continue
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if line.startswith("KIE_API_KEY"):
                    val = line.partition("=")[2].strip().strip('"').strip("'")
                    if val:
                        return val
        except OSError:
            continue
    return None


def _request(method, url, key, body=None, timeout=60):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        hint = ERROR_HINTS.get(exc.code, "")
        raise KieError("HTTP %s %s %s" % (exc.code, hint, detail), code=exc.code)
    except urllib.error.URLError as exc:
        raise KieError("네트워크 오류: %s" % exc.reason)


def _check(payload):
    """Kie는 에러도 HTTP 200 + body.code 로 줄 때가 있으므로 code를 항상 확인."""
    code = payload.get("code")
    if code != 200:
        hint = ERROR_HINTS.get(code, "")
        raise KieError("Kie code=%s %s %s" % (code, hint, payload.get("msg", "")), code=code)
    return payload.get("data", {})


def create_task(model, input_obj, key, callback=None):
    body = {"model": model, "input": input_obj}
    if callback:
        body["callBackUrl"] = callback
    data = _check(_request("POST", CREATE_URL, key, body))
    task_id = data.get("taskId")
    if not task_id:
        raise KieError("taskId 없음: %s" % json.dumps(data, ensure_ascii=False))
    return task_id


def record_info(task_id, key):
    url = RECORD_URL + "?taskId=" + urllib.parse.quote(task_id)
    return _check(_request("GET", url, key))


def _extract_urls(data):
    raw = data.get("resultJson")
    if not raw:
        return []
    try:
        obj = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        return []
    for field in ("resultUrls", "result_urls", "urls"):
        if isinstance(obj.get(field), list):
            return obj[field]
    return []


def wait(task_id, key, timeout=900, interval=4, verbose=False):
    """state 가 success/fail 이 될 때까지 폴링. success면 결과 URL 리스트 반환."""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        data = record_info(task_id, key)
        state = (data.get("state") or "").lower()
        if verbose and state != last:
            print("[kie] task %s -> %s" % (task_id[:10], state or "?"))
            last = state
        if state == "success":
            urls = _extract_urls(data)
            if not urls:
                raise KieError("성공했지만 결과 URL이 비어있음")
            return urls
        if state == "fail":
            raise KieError("생성 실패: code=%s msg=%s"
                           % (data.get("failCode"), data.get("failMsg")))
        time.sleep(interval)
    raise KieError("시간 초과(%ss) — task %s" % (timeout, task_id))


def download(url, out_path):
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "coupang-shorts"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        out.write_bytes(resp.read())
    size = out.stat().st_size
    if size == 0:
        raise KieError("다운로드 결과가 0바이트: %s" % url)
    return size


def generate(model, input_obj, out_path, key=None, callback=None,
             timeout=900, verbose=True, max_retries=2):
    """create -> wait -> 첫 결과 다운로드. 429/일시오류는 백오프 재시도.

    성공 시 (out_path, result_urls) 반환.
    """
    key = find_key(key)
    if not key:
        raise KieError("KIE_API_KEY 를 찾을 수 없습니다. .env 에 넣어주세요.")
    attempt = 0
    while True:
        attempt += 1
        try:
            task_id = create_task(model, input_obj, key, callback=callback)
            urls = wait(task_id, key, timeout=timeout, verbose=verbose)
            download(urls[0], out_path)
            return out_path, urls
        except KieError as exc:
            retryable = exc.code in (429, 500, None)
            if retryable and attempt <= max_retries:
                back = 5 * attempt
                if verbose:
                    print("[kie] 재시도 %d/%d (%ss 후): %s"
                          % (attempt, max_retries, back, exc))
                time.sleep(back)
                continue
            raise


def _env_files():
    """.env 탐색 경로(유연): 환경변수 COUPANG_SHORTS_PROJECT > 현재 폴더 >
    스킬 폴더 > ~/.claude > (이 PC 레거시). 다른 PC에서도 동작하도록 함."""
    import os

    files = [Path.cwd() / ".env"]
    proj = os.environ.get("COUPANG_SHORTS_PROJECT")
    if proj:
        files.insert(0, Path(proj) / ".env")
    files.insert(0, Path(__file__).resolve().parents[2] / ".env.local")  # 스킬 루트 비밀값(키) — 최우선
    files.append(Path(__file__).resolve().parents[2] / ".env")  # 스킬 루트
    files.append(Path.home() / ".claude" / ".env")
    files.append(Path.home() / "Desktop" / "클로드 폴더" / "쿠팡숏폼ai자동화" / ".env")
    return files


def load_config():
    """.env(들) + 환경변수에서 KIE_* / COST_* / CREDIT_* 설정을 읽어 dict로."""
    import os

    cfg = {}
    for p in _env_files():
        try:
            if not p.is_file():
                continue
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                k = k.strip()
                v = v.split("#", 1)[0].strip().strip('"').strip("'")
                if k and k not in cfg:
                    cfg[k] = v
        except OSError:
            continue
    for k, v in os.environ.items():
        if k.startswith(("KIE_", "COST_", "CREDIT_")):
            cfg[k] = v
    return cfg


def upload_file(path, key=None, upload_path="images/coupang-shorts", verbose=False):
    """로컬 파일을 Kie 임시 스토리지에 올리고 공개 URL(downloadUrl)을 반환.

    image-to-video 는 입력 이미지를 '파일 URL'로만 받으므로 선업로드가 필요하다.
    """
    key = find_key(key)
    if not key:
        raise KieError("KIE_API_KEY 를 찾을 수 없습니다.")
    p = Path(path)
    content = p.read_bytes()
    ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    boundary = "----coupangshorts" + uuid.uuid4().hex
    crlf = "\r\n"
    parts = []
    parts.append(("--" + boundary + crlf).encode())
    parts.append(('Content-Disposition: form-data; name="file"; filename="%s"%s'
                  % (p.name, crlf)).encode())
    parts.append(("Content-Type: %s%s" % (ctype, crlf + crlf)).encode())
    parts.append(content)
    parts.append(crlf.encode())
    for name, value in (("uploadPath", upload_path), ("fileName", p.name)):
        parts.append(("--" + boundary + crlf).encode())
        parts.append(('Content-Disposition: form-data; name="%s"%s'
                      % (name, crlf + crlf)).encode())
        parts.append((value + crlf).encode())
    parts.append(("--" + boundary + "--" + crlf).encode())
    body = b"".join(parts)
    headers = {
        "Authorization": "Bearer " + key,
        "Accept": "application/json",
        "Content-Type": "multipart/form-data; boundary=" + boundary,
    }
    import os
    url = os.environ.get("KIE_UPLOAD_URL") or load_config().get("KIE_UPLOAD_URL") or UPLOAD_URL
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            payload = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise KieError("업로드 HTTP %s: %s" % (exc.code, detail), code=exc.code)
    data = _check(payload)
    for field in ("downloadUrl", "url", "fileUrl", "downloadURL"):
        if data.get(field):
            if verbose:
                print("[kie] uploaded -> %s" % data[field])
            return data[field]
    raise KieError("업로드 응답에 URL 없음: %s"
                   % json.dumps(data, ensure_ascii=False)[:300])


def _main():
    ap = argparse.ArgumentParser(description="Kie.ai Jobs API 단건 테스트")
    ap.add_argument("--model", required=True)
    ap.add_argument("--input", required=True, help="input JSON 문자열")
    ap.add_argument("--out", required=True)
    ap.add_argument("--key")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    out, urls = generate(args.model, json.loads(args.input), args.out,
                         key=args.key, verbose=not args.quiet)
    print("[done] %s" % out)
    for u in urls:
        print("  " + u)


if __name__ == "__main__":
    _main()
