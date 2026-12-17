# -*- coding: utf-8 -*-
"""TTS 읽기용 한국어 정규화 — 숫자·단위·영문 차명을 한글 읽기로 (VoxCPM2 로컬 TTS용, 2026-11-21).
kn(text, extra=None) → 읽기 문자열. extra = 영상별 추가 사전 {원문: 읽기}.
"""
import re

DIG = "영일이삼사오육칠팔구"
NAT = {1: "한", 2: "두", 3: "세", 4: "네", 5: "다섯", 6: "여섯", 7: "일곱", 8: "여덟", 9: "아홉"}
NAT10 = {1: "열", 2: "스물", 3: "서른", 4: "마흔", 5: "쉰", 6: "예순", 7: "일흔", 8: "여든", 9: "아흔"}
NATIVE_COUNTERS = ("개", "명", "가지", "번째", "번", "살", "곳", "시간", "달", "마리", "잔", "줄", "권", "벌", "채", "척", "군데")

BASE = {
    "BYD": "비와이디", "SUV": "에스유브이", "EV3": "이브이 쓰리", "EV6": "이브이 식스", "EV9": "이브이 나인", "EV4": "이브이 포", "EV5": "이브이 파이브",
    "7X": "세븐엑스", "7GT": "세븐지티", "AMG": "에이엠지", "BMW": "비엠더블유", "EQE": "이큐이", "EQS": "이큐에스", "EQA": "이큐에이", "EQB": "이큐비",
    "GLC": "지엘씨", "GLE": "지엘이", "GLS": "지엘에스", "GLB": "지엘비", "GLA": "지엘에이", "CLA": "씨엘에이",
    "C300": "씨 삼백", "E220d": "이 이백이십 디", "E250": "이 이백오십", "E300": "이 삼백", "E350": "이 삼백오십", "E450": "이 사백오십",
    "G80": "지 팔십", "G90": "지 구십", "GV80": "지브이 팔십", "GV90": "지브이 구십", "GV70": "지브이 칠십", "523d": "오이삼 디", "520i": "오이공 아이",
    "iX3": "아이엑스 쓰리", "iX": "아이엑스", "X3": "엑스 쓰리", "X5": "엑스 파이브", "IIHS": "아이아이에이치에스", "NCAP": "앤캡", "KNCAP": "케이앤캡",
    "WLTP": "더블유엘티피", "EPA": "이피에이", "MBUX": "엠비유엑스", "LED": "엘이디", "OTA": "오티에이", "ADAS": "에이다스", "FSD": "에프에스디",
    "SK": "에스케이", "LG": "엘지", "CATL": "씨에이티엘", "LFP": "엘에프피", "NCM": "엔씨엠", "PHEV": "피에이치이브이", "HEV": "에이치이브이",
    "AS": "에이에스", "TV": "티브이", "PDI": "피디아이",
    "C클래스": "씨클래스", "E클래스": "이클래스", "S클래스": "에스클래스", "G클래스": "지클래스", "5시리즈": "오시리즈", "3시리즈": "삼시리즈", "7시리즈": "칠시리즈",
    "4매틱": "포매틱", "모델Y": "모델 와이", "모델3": "모델 쓰리", "모델 Y": "모델 와이", "모델 3": "모델 쓰리",
}
UNITS = [("km/h", "킬로미터"), ("kWh", "킬로와트시"), ("kW", "킬로와트"), ("km", "킬로미터"), ("mm", "밀리미터"), ("cm", "센티미터"), ("kg", "킬로그램"),
         ("%포인트", "퍼센트포인트"), ("%p", "퍼센트포인트"), ("%", "퍼센트")]
LETTER = {"A": "에이", "B": "비", "C": "씨", "D": "디", "E": "이", "F": "에프", "G": "지", "H": "에이치", "I": "아이", "J": "제이", "K": "케이", "L": "엘",
          "M": "엠", "N": "엔", "O": "오", "P": "피", "Q": "큐", "R": "알", "S": "에스", "T": "티", "U": "유", "V": "브이", "W": "더블유", "X": "엑스", "Y": "와이", "Z": "제트"}


def sino4(n):
    s = ""
    for unit, v in (("천", 1000), ("백", 100), ("십", 10)):
        q, n = divmod(n, v)
        if q:
            s += ("" if q == 1 else DIG[q]) + unit
    if n:
        s += DIG[n]
    return s


def sino(n):
    if n == 0:
        return "영"
    out = ""
    for unit, v in (("조", 10 ** 12), ("억", 10 ** 8), ("만", 10 ** 4)):
        q, n = divmod(n, v)
        if q:
            out += ("" if (q == 1 and unit == "만") else sino4(q)) + unit + " "
    if n:
        out += sino4(n)
    return out.strip()


def native(n):
    if n == 20:
        return "스무"
    t, o = divmod(n, 10)
    return (NAT10.get(t, "") + NAT.get(o, "")) or sino(n)


def num_read(m):
    raw, dec, after = m.group(1), m.group(2), m.group(3) or ""
    n = int(raw.replace(",", ""))
    if dec:
        return sino(n) + " 점 " + "".join(DIG[int(c)] for c in dec[1:]) + after
    for c in NATIVE_COUNTERS:
        if after.startswith(c) and 0 < n < 100 and not after.startswith("개월"):
            return native(n) + " " + after
    if after.startswith("시") and not after.startswith(("시리즈", "시간")) and 0 < n <= 12:
        return native(n) + " " + after
    if after[:1] in ("만", "억", "조", "천", "백"):
        big = after[0]
        if big == "만" and n == 1:
            return after
        if big in ("천", "백") and n == 1:
            return after
        return sino(n) + after
    if after.startswith("월") and n in (6, 10):
        return ("유" if n == 6 else "시") + after
    return sino(n) + after


def kn(text, extra=None):
    t = text
    d = dict(BASE)
    if extra:
        d.update(extra)
    for k in sorted(d, key=len, reverse=True):
        t = re.sub(r"(?<![A-Za-z0-9])" + re.escape(k) + r"(?![A-Za-z0-9])", d[k], t)
    for u, r in UNITS:
        t = re.sub(r"(\d)\s*" + re.escape(u), r"\1" + r, t)
    t = re.sub(r"(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?([가-힣]*)", num_read, t)
    t = re.sub(r"[A-Z]{2,}", lambda m: "".join(LETTER[c] for c in m.group(0)), t)
    t = re.sub(r"(?<![A-Za-z])[A-Z](?![A-Za-z])", lambda m: LETTER[m.group(0)], t)
    t = t.replace("·", ", ").replace("~", "에서 ")
    return re.sub(r"\s+", " ", t).strip()


if __name__ == "__main__":
    import sys
    for s in sys.argv[1:]:
        print(s, "→", kn(s))
