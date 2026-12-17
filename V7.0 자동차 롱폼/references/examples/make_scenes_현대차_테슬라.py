# -*- coding: utf-8 -*-
"""현대차 위기 · 테슬라 모델Y 1위 — scenes.json + map.json 생성기."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
SRC = "source/"

# ---------------------------------------------------------------- 클립(map.json)
F16 = [0.19, 0.0, 0.62, 0.62]
CLIPS = {
    "t_studio":   (SRC + "youtube_Jt7DqX2AlNo.mp4", 9.5, 8.5, None),
    "t_interior": (SRC + "youtube_Jt7DqX2AlNo.mp4", 18, 14, None),
    "t_road2":    (SRC + "youtube_Jt7DqX2AlNo.mp4", 42, 13, None),
    "t_desert":   (SRC + "youtube__OiEwIUQzDk.mp4", 8, 15, None),
    "t_curve":    (SRC + "youtube__OiEwIUQzDk.mp4", 53, 14, None),
    "t_aerial":   (SRC + "youtube__OiEwIUQzDk.mp4", 68, 21, None),
    "t_end":      (SRC + "youtube__OiEwIUQzDk.mp4", 243, 16, None),
    "t_perf":     (SRC + "youtube__XvHhFjrbn0.mp4", 14, 12, None),
    "t_yl":       (SRC + "youtube_WkxYfx6_TD4.mp4", 6, 52, None),
    "t_fsd":      (SRC + "youtube_TUDiG7PcLBs.mp4", 10, 48, F16),
    "t_fsd_kr":   (SRC + "youtube_740QA8YGDgw.webm", 2, 150, [0.15, 0.12, 0.7, 0.7]),
    "t_giga":     (SRC + "youtube_-Ds1xV7M2gI.mp4", 0, 58, None),
    "t_giga2":    (SRC + "youtube_m3wTdveV_XY.mp4", 2, 14, [0.0, 0.15, 0.8, 0.8]),
    "h_launch":   (SRC + "youtube_cxsUc0DzoNw.mp4", 1.8, 4.2, None),
    "h_detail":   (SRC + "youtube_cxsUc0DzoNw.mp4", 36.6, 8, None),
    "h_rear":     (SRC + "youtube_cxsUc0DzoNw.mp4", 25.2, 4.6, None),
    "h_int":      (SRC + "youtube_cxsUc0DzoNw.mp4", 52, 25, None),
    "h_studio":   (SRC + "youtube_cxsUc0DzoNw.mp4", 82, 38, None),
    "h_tucson":   (SRC + "youtube_0afRoi4GiUg.mp4", 9, 5.2, [0.0, 0.0, 0.86, 0.86])  # 슬로 0.6배로 직접 변환(8.7초),
    "h_tucson2":  (SRC + "youtube_0afRoi4GiUg.mp4", 58.3, 2.1, [0.0, 0.0, 0.86, 0.86])  # 슬로 0.45배(5.3초),
    "h_ulsan":    (SRC + "youtube_mbGukMPPvl0.mp4", 48, 12, [0.04, 0.07, 0.8, 0.8]),
    "byd":        (SRC + "youtube_AHXBwSo9Xsk.mp4", 1.5, 21, None),
    "seoul":      (SRC + "youtube__N0LJaYUM-0.mp4", 0, 18.8, None),
}

# ---------------------------------------------------------------- 대본 + 화면
# (내레이션, 화면) — 화면: ("kind", vars, 배경클립, 추가옵션) / ("footage", 클립)
S = []
def m(text, kind, v=None, bg=None, **kw):
    S.append((text, ("motion", kind, v or {}, bg, kw)))
def f(text, clip):
    S.append((text, ("footage", clip)))

# ===== 훅
m("지난 9월, 한국에서 가장 많이 팔린 수입차가 새 기록을 세웠습니다. 그 주인공은 국산차가 아니라 테슬라 모델Y였습니다.",
  "type3d", {"kicker": "2026년 9월", "text": "한 달 1위 국산차가 아니었다", "accent_word_index": 4})
m("모델Y는 9월 한 달에만 1만 1421대가 팔렸습니다. 수입차 월간 판매 최다 기록입니다.",
  "stat3d", {"label": "테슬라 모델Y 9월 판매", "end": 11421, "suffix": "대", "sub": "수입차 월간 최다 기록"}, "t_road2")
m("같은 기간 현대차는 정반대의 길을 걸었습니다. 올해 들어 국내 판매가 지난해보다 16%나 줄었습니다.",
  "counter", {"label": "현대차 1~9월 국내 판매", "end": 16, "prefix": "-", "suffix": "%", "sub": "지난해 같은 기간 대비"}, "seoul")
m("소비자들은 지금 묻고 있습니다. 같은 돈이면 왜 현대차를 사야 하느냐고요.",
  "quote", {"quote": "같은 돈이면, 왜 현대차를 사야 하죠?", "speaker": "소비자들의 질문", "role": "2026년 국내 자동차 시장"}, "h_studio")
m("한때 안방 시장에서 적수가 없던 현대차에게 지금 무슨 일이 벌어지고 있는 걸까요.",
  "kinetic", {"text": "현대차에 무슨 일이"}, "h_ulsan")
m("비싸진 아반떼, 아직 오지 않은 자율주행, 그리고 밀려오는 테슬라와 중국차까지.",
  "list", {"title": "현대차가 맞은 세 가지 위기", "items": ["비싸진 아반떼", "늦어진 자율주행", "테슬라와 중국차 공세"]}, "h_detail")
m("오늘은 숫자로 현대차의 위기를 짚어 보겠습니다. 그리고 모델Y가 한국에서 1위에 오른 이유를 정리해 보겠습니다.",
  "type3d", {"kicker": "오늘의 질문", "text": "모델Y는 왜 한국에서 1위가 됐나", "accent_word_index": 0, "sub": "숫자로 보는 현대차의 위기"})

m("이 영상은 KBS 보도와 각 회사 발표, 업계 집계를 바탕으로 정리했습니다.",
  "headline", {"text": "보도와 공식 집계로 본 사실", "accent_word_index": 3}, "t_aerial")
# ===== PART 1 모델Y 돌풍
m("먼저 모델Y가 지금 얼마나 팔리고 있는지부터 보겠습니다.",
  "type3d", {"kicker": "PART 1", "text": "모델Y 돌풍", "accent_word_index": 0, "sub": "숫자로 보는 판매 기록"})
m("한국수입자동차협회 집계를 보면 놀라운 숫자가 나옵니다. 9월 수입차 판매에서 모델Y 한 차종의 비중이 32.7%였습니다.",
  "stat3d", {"label": "9월 수입차 판매 중 모델Y 비중", "end": 32.7, "decimals": 1, "suffix": "%", "sub": "한국수입자동차협회 집계"}, "t_desert")
m("수입차 세 대 가운데 한 대가 모델Y였다는 뜻입니다.",
  "headline", {"text": "수입차 3대 중 1대가 모델Y", "accent_word_index": 3}, "t_curve")
m("판매량은 지난해 같은 달보다 55% 가까이 늘었습니다. 한 달 판매로는 역대 최다입니다.",
  "counter", {"label": "모델Y 9월 판매 증가율", "end": 55, "suffix": "%", "sub": "지난해 9월 대비 (약)"}, "t_aerial")
m("사실 모델Y가 국산차를 꺾은 건 이번이 처음이 아닙니다.",
  "kinetic", {"text": "처음이 아니다"}, "t_perf")
m("올해 6월, 모델Y는 수입차로는 처음으로 국산차를 모두 제쳤습니다. 국내 전체 월간 판매 1위에 오른 겁니다.",
  "type3d", {"kicker": "2026년 6월", "text": "수입차 최초 국내 월간 판매 1위", "accent_word_index": 1})
m("그랜저도, 쏘렌토도 한 달 판매량에서는 모델Y를 넘지 못했습니다. KBS는 9월에도 모델Y가 국내 승용차 판매 1위에 올랐다고 보도했습니다.",
  "headline", {"text": "그랜저도 쏘렌토도 넘지 못했다", "accent_word_index": 3}, "t_yl")
m("1월부터 9월까지 누적으로 봐도 모델Y는 7만 3123대가 팔렸습니다.",
  "counter", {"label": "모델Y 1~9월 누적 판매", "end": 73123, "suffix": "대"}, "t_end")
m("누적 1위 쏘렌토와의 차이는 불과 1810대입니다.",
  "compare", {"title": "1~9월 누적 판매", "left_label": "기아 쏘렌토", "left_value": "7만 4933대",
              "right_label": "테슬라 모델Y", "right_value": "7만 3123대", "note": "격차 1810대"}, "t_road2")
m("남은 석 달의 판매에 따라 연간 1위가 바뀔 수도 있는 격차입니다.",
  "headline", {"text": "석 달이면 뒤집힐 격차", "accent_word_index": 2}, "t_aerial")
m("수입차가 한 해 판매 1위에 오른 적은 지금까지 한 번도 없습니다. 올해 그 기록이 처음 깨질 수 있다는 말까지 나옵니다.",
  "type3d", {"kicker": "사상 처음", "text": "수입차 연간 1위 가능성", "accent_word_index": 1})
f("도대체 모델Y는 어떤 차이길래 이렇게 팔리는 걸까요.", "t_studio")
m("테슬라 공식 영상을 보면 새 모델Y는 얼굴부터 달라졌습니다. 앞뒤 램프를 한 줄로 길게 이어 디자인을 바꿨습니다.",
  "headline", {"text": "한 줄로 이어진 새 얼굴", "accent_word_index": 3}, "t_studio")
m("뒷좌석에는 8인치 화면을 따로 달았습니다. 앞좌석 통풍 시트와 전동으로 접히는 2열 시트도 넣었습니다.",
  "list", {"title": "테슬라가 소개한 새 모델Y", "items": ["2열 8인치 터치스크린", "앞좌석 통풍 시트", "전동 폴딩 2열 시트", "방음 유리로 더 조용한 실내"]}, "t_interior")
m("방음 유리로 실내를 더 조용하게 만들었습니다. 서스펜션도 손봐 승차감을 높였다고 설명합니다.",
  "kinetic", {"text": "더 조용하게 더 부드럽게"}, "t_desert")
m("중국에서는 3열 6인승 모델Y L까지 나오며 가족용 수요까지 노리고 있습니다.",
  "headline", {"text": "3열 6인승 모델Y L까지", "accent_word_index": 1}, "t_yl")

m("미국 공식 영상 기준, 한 번 충전에 327마일을 달립니다. 약 526킬로미터입니다.",
  "stat3d", {"label": "새 모델Y 주행 가능 거리 (미국 기준)", "end": 526, "suffix": "km", "sub": "327마일 · 테슬라 공식 영상"}, "t_curve")
m("넓은 트렁크와 앞쪽 수납 공간, 무선 충전과 고출력 USB C 포트까지 갖췄습니다.",
  "list", {"title": "실용성도 챙겼다", "items": ["넓은 트렁크와 앞 트렁크", "무선 충전 패드", "고출력 USB-C 포트"]}, "t_end")
m("디자인과 실용성, 그리고 브랜드 이미지까지. 소비자가 원하는 걸 한 차에 담은 셈입니다.",
  "kinetic", {"text": "한 차에 다 담았다"}, "t_perf")
# ===== PART 2 현대차 성적표
m("그렇다면 같은 시기 현대차의 성적표는 어땠을까요.",
  "type3d", {"kicker": "PART 2", "text": "현대차의 성적표", "accent_word_index": 1, "sub": "두 달 연속 두 자릿수 감소"})
m("현대차는 오랫동안 국내 시장에서 압도적인 1위를 지켜 온 회사입니다.",
  "headline", {"text": "부동의 1위였던 현대차", "accent_word_index": 2}, "h_ulsan")
f("그런데 올해는 숫자가 계속 아래를 가리키고 있습니다.", "seoul")
m("현대차는 9월 한 달 동안 국내외에서 약 30만 8천 대를 팔았습니다. 1년 전보다 16% 줄어든 숫자입니다.",
  "stat3d", {"label": "현대차 9월 국내외 판매", "end": 30.8, "decimals": 1, "suffix": "만 대", "sub": "1년 전보다 16% 감소"}, "h_ulsan")
m("8월 14% 감소에 이어 두 달 연속 두 자릿수 감소입니다.",
  "wbars", {"title": "현대차 판매 증감 (전년 같은 달 대비)", "items": [
      {"label": "8월", "value": 14, "display": "-14%"}, {"label": "9월", "value": 16, "display": "-16%"}],
      "highlight": 1, "note": "두 달 연속 두 자릿수 감소"}, "h_ulsan")
m("1월부터 9월까지 판매량은 288만여 대로, 지난해보다 7% 적습니다.",
  "counter", {"label": "현대차 1~9월 글로벌 판매", "end": 288, "suffix": "만 대", "sub": "지난해보다 7% 감소"}, "seoul")
m("코로나로 수요가 꺾였던 2020년을 빼면, 2010년 이후 가장 적은 숫자입니다.",
  "headline", {"text": "2010년 이후 최저 판매", "accent_word_index": 2}, "h_ulsan")
m("특히 국내 판매는 더 심각합니다. 금융위기였던 2008년 이후 18년 만에 가장 낮은 수준입니다.",
  "type3d", {"kicker": "국내 판매", "text": "18년 만에 최저", "accent_word_index": 0, "sub": "2008년 금융위기 이후 최저 수준"})
m("3분기에는 더 상징적인 일이 벌어졌습니다. 기아가 처음으로 국내 판매에서 현대차를 앞지른 겁니다.",
  "headline", {"text": "동생 기아가 형을 앞질렀다", "accent_word_index": 2}, "seoul")
m("KBS에 따르면 기아가 현대차그룹에 들어온 지 28년 만에 처음 있는 일입니다.",
  "stat3d", {"label": "기아 국내 판매 첫 역전", "end": 28, "suffix": "년 만", "sub": "현대차그룹 편입 이후 처음"}, "seoul")
m("현대차는 노조 파업으로 생산이 막혔다고 설명했습니다. 추석 연휴로 영업일이 줄어든 것도 이유로 들었습니다.",
  "list", {"title": "현대차가 밝힌 부진 이유", "items": ["노조 파업에 따른 생산 차질", "추석 연휴로 줄어든 영업일", "신차 대기 수요"]}, "h_ulsan")
m("하지만 같은 조건에서도 기아는 판매를 늘렸습니다. 그래서 이 설명은 설득력이 약하다는 지적이 나옵니다.",
  "compare", {"title": "1~9월 글로벌 판매 증감", "left_label": "현대차", "left_value": "-7.0%",
              "right_label": "기아", "right_value": "+4.4%", "note": "같은 환경, 다른 결과"}, "seoul")
m("기아의 1월부터 9월까지 글로벌 판매는 247만 8천여 대로, 4.4% 늘었습니다.",
  "counter", {"label": "기아 1~9월 글로벌 판매", "end": 247.8, "decimals": 1, "suffix": "만 대", "sub": "지난해보다 4.4% 증가"}, "seoul")
m("KBS는 올해 상반기 현대차의 영업이익률이 5%대까지 떨어졌다고 전했습니다.",
  "stat3d", {"label": "현대차 상반기 영업이익률", "end": 5, "suffix": "%대", "sub": "KBS 보도"}, "h_ulsan")
m("팔리는 양도 줄고, 남는 돈도 줄어드는 이중고입니다.",
  "headline", {"text": "판매도 이익도 줄었다", "accent_word_index": 2}, "seoul")
m("소비자들은 부진의 진짜 이유를 다른 곳에서 찾습니다. 바로 가격, 그리고 기술입니다.",
  "type3d", {"kicker": "소비자가 본 진짜 이유", "text": "가격 그리고 기술", "accent_word_index": 0})

# ===== PART 3 비싸진 아반떼
m("가격 논란의 중심에는 국민 첫 차라고 불리던 아반떼가 있습니다.",
  "type3d", {"kicker": "PART 3", "text": "비싸진 국민 첫 차", "accent_word_index": 0, "sub": "8세대 신형 아반떼"})
m("아반떼는 1990년 엘란트라로 시작했습니다. 30년 넘게 사회 초년생의 첫 차로 사랑받았습니다.",
  "headline", {"text": "30년 넘은 국민 첫차", "accent_word_index": 3}, "h_rear")
f("그만큼 가격에 가장 민감한 차이기도 합니다.", "h_rear")
f("지난 8월 계약을 시작한 8세대 신형 아반떼입니다.", "h_launch")
m("가솔린 기본 트림인 모던의 가격은 2398만 원부터 시작합니다.",
  "stat3d", {"label": "신형 아반떼 가솔린 모던", "end": 2398, "suffix": "만 원", "sub": "기본 트림 시작 가격"}, "h_studio")
m("현대차는 이번 아반떼에 인공지능 기반 기능과 첨단 사양을 대거 넣었다고 강조합니다.",
  "headline", {"text": "AI와 첨단 사양을 담았다", "accent_word_index": 0}, "h_int")
m("이전 모델과 비교해 볼까요. 가솔린은 336만 원, 하이브리드는 387만 원이나 올랐습니다.",
  "wbars", {"title": "이전 모델보다 오른 가격", "items": [
      {"label": "가솔린", "value": 336, "display": "+336만 원"}, {"label": "하이브리드", "value": 387, "display": "+387만 원"}],
      "highlight": 1}, "h_detail")
m("윗급인 프리미엄은 2771만 원, 최상위 인스퍼레이션은 3152만 원입니다.",
  "wbars", {"title": "신형 아반떼 가솔린 트림별 가격", "full": True, "items": [
      {"label": "모던", "value": 2398, "display": "2398만"}, {"label": "프리미엄", "value": 2771, "display": "2771만"},
      {"label": "인스퍼레이션", "value": 3152, "display": "3152만"}], "highlight": 2, "note": "세제 혜택 전 기준"})
m("사실상 프리미엄부터 골라야 쓸 만하다는 평가가 많습니다.",
  "headline", {"text": "사실상 프리미엄부터", "accent_word_index": 1}, "h_rear")
m("여기에 주차 보조 같은 옵션을 더하면 가격은 3400만 원을 훌쩍 넘습니다.",
  "counter", {"label": "옵션을 더한 아반떼", "end": 3400, "suffix": "만 원+", "sub": "주차 보조 등 선택 사양 포함"}, "h_int")
m("KBS는 준중형차인데 계기판조차 옵션이라는 비판이 나왔다고 전했습니다.",
  "quote", {"quote": "준중형차인데 계기판조차 옵션", "speaker": "KBS 보도", "role": "소비자 비판"}, "h_int")
m("하이브리드에 웬만한 옵션을 붙이면 3800만 원 이상이 된다는 지적도 나왔습니다.",
  "counter", {"label": "아반떼 하이브리드 + 옵션", "end": 3800, "suffix": "만 원+", "sub": "KBS 인터뷰 속 업계 지적"}, "h_studio")
m("그런데 같은 시장에 중국 BYD의 SUV가 있습니다. 플러그인 하이브리드 씨라이언6의 가격은 3750만 원입니다.",
  "duo3d", {"title": "같은 가격, 다른 선택", "left_label": "아반떼 하이브리드 + 옵션", "left_value": "3800만 원+",
            "right_label": "BYD 씨라이언6", "right_value": "3750만 원", "hot": "right"}, "h_studio", bg2="byd")
m("준중형 세단을 사려던 돈으로, 중국산 중형 SUV를 고를 수 있게 된 겁니다.",
  "headline", {"text": "세단 값으로 SUV를 산다", "accent_word_index": 3}, "byd")
m("중국차라는 이유로 망설이던 소비자들도, 가격표 앞에서는 흔들릴 수밖에 없습니다.",
  "headline", {"text": "가격표 앞에서 흔들린다", "accent_word_index": 2}, "byd")
m("물론 현대차는 할 말이 있습니다. 차체를 키우고, 14.6인치 대화면 플레오스 커넥트를 기본으로 넣었다는 겁니다.",
  "list", {"title": "현대차의 설명", "items": ["더 커진 차체", "14.6인치 플레오스 커넥트 기본", "높아진 상품성"]}, "h_int")
m("그래도 소비자 사이에서는 이 가격이 정말 아반떼가 맞느냐는 반응이 나옵니다.",
  "quote", {"quote": "이 가격이 정말 아반떼 맞나요?", "speaker": "소비자 반응", "role": "신형 아반떼 가격 공개 후"}, "h_studio")

# ===== PART 4 투싼까지
m("가격 논란은 아반떼에서 끝나지 않습니다. 6년 만에 완전히 바뀐 신형 투싼도 마찬가지입니다.",
  "type3d", {"kicker": "PART 4", "text": "투싼까지 오른 가격", "accent_word_index": 0, "sub": "6년 만의 완전 변경"})
f("10월 21일 계약을 시작한 디 올 뉴 투싼입니다.", "h_tucson")
m("가솔린은 3140만 원, 하이브리드는 3615만 원부터 시작합니다.",
  "compare", {"title": "신형 투싼 시작 가격", "left_label": "가솔린", "left_value": "3140만 원",
              "right_label": "하이브리드", "right_value": "3615만 원", "note": "세제 혜택 적용 기준"}, "h_tucson")
m("하이브리드는 1.6 터보 엔진에 시스템 출력 245마력입니다. 복합 연비는 리터당 17.4킬로미터입니다.",
  "list", {"title": "신형 투싼 하이브리드", "items": ["1.6 터보 하이브리드", "시스템 출력 245마력", "복합 연비 17.4km/L"]}, "h_tucson2")
m("KBS는 이번 투싼이 가격 인상 폭을 줄였다고 평가했습니다. 기본 사양이 늘어난 걸 생각하면 그렇다는 겁니다.",
  "headline", {"text": "인상 폭은 줄였지만", "accent_word_index": 2}, "h_tucson")
m("실적이 부진하다 보니 소비자 눈치를 볼 수밖에 없다는 분석입니다.",
  "kinetic", {"text": "소비자 눈치 보기"}, "h_tucson2")
m("하이브리드 최상위 트림인 인스퍼레이션은 4270만 원입니다. 여기에 선택 사양이 더 붙습니다.",
  "counter", {"label": "투싼 하이브리드 인스퍼레이션", "end": 4270, "suffix": "만 원", "sub": "선택 사양 별도"}, "h_tucson2")
m("반면 테슬라 모델Y 프리미엄 후륜구동 모델은 4999만 원입니다.",
  "duo3d", {"title": "풀옵션 투싼 vs 모델Y", "left_label": "투싼 하이브리드 최상위", "left_value": "4270만 원 + 옵션",
            "right_label": "모델Y 프리미엄 RWD", "right_value": "4999만 원", "hot": "right"}, "h_tucson", bg2="t_yl")
m("투싼 하이브리드에 옵션을 다 넣으면, 모델Y와 비슷한 가격대가 되는 겁니다.",
  "headline", {"text": "풀옵션이면 모델Y 가격대", "accent_word_index": 1}, "t_desert")
m("KBS는 이렇게 짚었습니다. 그 값에 굳이 투싼을 살 이유가 있느냐는 물음표가 붙는다는 겁니다.",
  "type3d", {"kicker": "KBS 보도", "text": "그 값에 살 이유가 있나", "accent_word_index": 3})

# ===== PART 5 모델Y 1위의 이유
m("그렇다면 소비자들은 모델Y에서 무엇을 보고 있을까요. 이유는 크게 세 가지로 정리됩니다.",
  "type3d", {"kicker": "PART 5", "text": "모델Y가 1위인 이유", "accent_word_index": 0, "sub": "가격 · 소프트웨어 · 경험"})
m("첫 번째는 가격 경쟁력입니다.",
  "kinetic", {"text": "첫째 가격 경쟁력"}, "t_giga")
m("국내에서 팔리는 모델Y는 주로 중국 상하이 공장에서 만들어집니다.",
  "headline", {"text": "상하이에서 온 모델Y", "accent_word_index": 0}, "t_giga")
m("KBS에 따르면 상하이산 모델3와 모델Y는 지난해 5만 9천 대가 팔렸습니다.",
  "counter", {"label": "중국산 모델3·모델Y 지난해 국내 판매", "end": 59000, "suffix": "대"}, "t_giga")
m("테슬라는 최대 940만 원을 깎아 주며 가격 전쟁에 불을 붙였습니다.",
  "stat3d", {"label": "테슬라 가격 인하 폭", "end": 940, "prefix": "최대 ", "suffix": "만 원", "sub": "KBS 보도 기준"}, "t_giga2")
m("중국은 전기차 생태계가 잘 갖춰져 있습니다. 부품을 싸게 구할 수 있고 인건비도 낮다는 게 전문가들의 설명입니다.",
  "list", {"title": "중국 생산이 싼 이유", "items": ["잘 갖춰진 전기차 생태계", "싼 소재와 부품 조달", "낮은 인건비"]}, "t_giga")
m("모델Y 프리미엄은 올해 300만 원 내린 4999만 원으로 값을 다시 매겼습니다.",
  "stat3d", {"label": "모델Y 프리미엄 RWD", "end": 4999, "suffix": "만 원", "sub": "300만 원 인하"}, "t_white" if False else "t_curve")
m("여기에 지역별 전기차 보조금을 받으면 실제 부담은 더 줄어듭니다.",
  "headline", {"text": "보조금까지 받으면", "accent_word_index": 1}, "t_desert")
m("가격표만 보면, 국산 하이브리드 SUV와 맞붙을 수준까지 내려온 겁니다.",
  "headline", {"text": "국산 하이브리드와 맞붙는 가격", "accent_word_index": 1}, "t_aerial")
m("두 번째는 소프트웨어입니다.",
  "kinetic", {"text": "둘째 소프트웨어"}, "t_fsd")
m("테슬라는 지난해 11월, 한국에서 FSD 감독형을 처음 열었습니다. 운전자가 지켜보는 조건에서 차가 스스로 길을 찾아가는 기능입니다.",
  "type3d", {"kicker": "2025년 11월", "text": "FSD 감독형 한국 상륙", "accent_word_index": 0, "sub": "운전자 감독이 필요한 주행 보조"})
m("테슬라 공식 영상에는 이 기능이 하는 일이 나옵니다. 차선 변경과 비보호 회전, 회전 교차로와 정지 신호까지 처리합니다.",
  "list", {"title": "FSD 감독형이 하는 일 (테슬라 공식 영상)", "items": ["차선 변경", "비보호 회전", "회전 교차로", "정지 신호"]}, "t_fsd")
m("처음에는 미국에서 만든 모델S와 모델X 같은 일부 차종만 쓸 수 있었습니다.",
  "headline", {"text": "처음엔 미국산 일부 차종만", "accent_word_index": 1}, "t_fsd")
m("그리고 올해 7월부터는 미국산 모델3와 모델Y에도 v14 라이트가 배포됐습니다.",
  "type3d", {"kicker": "2026년 7월 10일", "text": "FSD v14 라이트 배포", "accent_word_index": 1, "sub": "미국산 모델3 · 모델Y 대상"})
m("물론 운전자는 항상 앞을 봐야 합니다. 언제든 개입할 준비를 해야 한다고 테슬라는 안내합니다.",
  "headline", {"text": "운전자 감독은 필수", "accent_word_index": 1}, "t_fsd")
m("한국 유튜버들은 FSD로 서울 도로를 달리는 영상을 앞다퉈 올리고 있습니다.",
  "headline", {"text": "서울 도로 위의 FSD", "accent_word_index": 3}, "t_fsd_kr")
f("차가 스스로 차선을 바꾸고, 속도를 줄이고, 다시 흐름을 탑니다.", "t_fsd_kr")
m("다만 짚고 넘어갈 점이 있습니다. 국내에 많이 팔린 중국산 모델Y는 아직 FSD를 못 쓰는 경우가 많습니다.",
  "headline", {"text": "중국산 모델Y는 아직", "accent_word_index": 3}, "t_fsd_kr")
m("그런데도 소비자들은 언젠가 내 차도 이렇게 될 수 있다는 가능성에 돈을 씁니다.",
  "kinetic", {"text": "가능성에 돈을 쓴다"}, "t_fsd_kr")
m("무선 업데이트 하나로 차가 계속 새로워진다는 점도 큽니다.",
  "headline", {"text": "업데이트로 새로워진다", "accent_word_index": 0}, "t_interior")
m("세 번째는 경험의 차이입니다.",
  "kinetic", {"text": "셋째 경험의 차이"}, "t_yl")
m("한 번 테슬라를 타 본 사람은 다시 테슬라를 고르는 경우가 많습니다.",
  "headline", {"text": "한 번 타면 다시 테슬라", "accent_word_index": 4}, "t_yl")
m("KBS 인터뷰에서 한 전문가는 이렇게 말했습니다.",
  "kinetic", {"text": "전문가의 경고"}, "t_end")
m("1세대 때 테슬라를 산 사람은 2세대 때도 또 테슬라를 살 가능성이 높다는 겁니다.",
  "quote", {"quote": "1세대 때 테슬라를 산 사람은 2세대 때 또 테슬라를 살 가능성이 높다", "speaker": "자동차 업계 전문가", "role": "KBS 인터뷰"}, "t_road2")
m("그래서 이런 경고가 나옵니다. 내수 시장을 지키지 못하면 세계 시장에서 테슬라나 BYD를 이기기 어렵다는 겁니다.",
  "type3d", {"kicker": "전문가 경고", "text": "안방을 잃으면 세계도 잃는다", "accent_word_index": 0})

# ===== PART 6 자율주행 격차
m("하지만 더 큰 문제는 지금의 판매량이 아니라 미래 기술입니다.",
  "type3d", {"kicker": "PART 6", "text": "자율주행 격차", "accent_word_index": 0, "sub": "더 큰 문제는 미래 기술"})
m("현대차는 엔비디아 기술을 바탕으로 한 레벨2 플러스 주행 보조를 준비하고 있습니다. 목표 시점은 2028년 상반기입니다.",
  "headline", {"text": "레벨2 플러스는 2028년", "accent_word_index": 1}, "h_int")
m("한 단계 위인 레벨2 플러스플러스는 2028년 하반기가 목표입니다. 자체 개발한 아트리아 AI를 단 양산차는 2029년 하반기 전후입니다.",
  "list", {"title": "현대차 자율주행 로드맵", "items": ["2028 상반기 레벨2+ (엔비디아)", "2028 하반기 레벨2++", "2029 하반기 아트리아 AI 양산"]}, "h_int")
m("레벨2 플러스는 국제 표준 등급은 아닙니다. 업계가 주행 보조 기능의 범위를 나누려고 쓰는 말입니다.",
  "headline", {"text": "레벨2 플러스란", "accent_word_index": 0}, "h_int")
m("테슬라가 이미 한국 도로에서 내놓은 기능을, 몇 년 뒤에야 따라가는 그림입니다.",
  "duo3d", {"title": "같은 질문, 다른 시간표", "left_label": "현대차 도심 주행 보조", "left_value": "2028~2029년",
            "right_label": "테슬라 FSD 감독형", "right_value": "지금 한국 도로에", "hot": "right"}, "h_studio", bg2="t_fsd_kr")
m("현대차는 늦은 게 아니라 전략적인 선택이라고 말합니다. 어정쩡한 기능을 서두르기보다 최종 목표에 힘을 쏟겠다는 겁니다.",
  "headline", {"text": "늦은 게 아니라 전략", "accent_word_index": 3}, "h_detail")
m("박민우 현대차 사장은 5년 안에 데이터 격차를 넘어서겠다고 밝혔습니다.",
  "quote", {"quote": "5년 안에 데이터에서 앞서겠다", "speaker": "박민우", "role": "현대차 사장 (SBS 보도)"}, "h_studio")
m("하지만 주행 데이터가 부족한 것도 사실입니다. 다른 완성차 업체와 데이터를 나누는 방안까지 검토 중이라고 전해졌습니다.",
  "headline", {"text": "부족한 주행 데이터", "accent_word_index": 2}, "seoul")
m("최근 익명 커뮤니티에는 이런 글도 올라왔습니다. 현대차 내부 직원이라는 사람이 2030년 위기를 경고한 겁니다.",
  "type3d", {"kicker": "익명 커뮤니티", "text": "2030년 위기설", "accent_word_index": 0, "sub": "내부 직원이 올린 경고 글 (KBS 보도)"})
m("현대차가 편의 사양에 매달리는 사이, 경쟁사는 차의 개념을 바꾼다는 내용입니다.",
  "quote", {"quote": "편의 사양에 집중하는 사이, 경쟁사는 자동차의 개념을 바꾸고 있다", "speaker": "익명 게시글", "role": "KBS 보도 내용 요약"}, "t_giga")

# ===== PART 7 중국차
m("위협은 테슬라만이 아닙니다. 중국 BYD가 조용히 한국 시장을 파고들고 있습니다.",
  "type3d", {"kicker": "PART 7", "text": "중국차의 공세", "accent_word_index": 0, "sub": "BYD의 한국 진출"})
m("BYD는 지난해 1월 한국 승용차 시장에 정식으로 들어왔습니다. 그리고 첫해에만 6천 대 넘게 팔았습니다.",
  "counter", {"label": "BYD 한국 진출 첫해 판매", "end": 6000, "suffix": "대+", "sub": "KBS 보도"}, "byd")
m("최근에는 한 달 1347대가 팔려 수입차 판매 상위 5위 안에 들었습니다.",
  "stat3d", {"label": "BYD 월간 판매", "end": 1347, "suffix": "대", "sub": "수입차 상위 5위권"}, "byd")
m("BYD가 내놓은 소형 전기차는 2450만 원입니다. 비슷한 현대차와 기아 전기차보다 수백만 원 쌉니다.",
  "compare", {"title": "소형 전기차 가격", "left_label": "현대·기아 비슷한 차", "left_value": "수백만 원 더 비쌈",
              "right_label": "BYD 소형 전기차", "right_value": "2450만 원", "note": "보조금 적용 시 비슷한 수준"}, "byd")
m("시승해 본 고객의 구매 전환율이 굉장히 높다는 게 판매 현장의 설명입니다.",
  "quote", {"quote": "시승을 경험한 고객의 구매 전환율이 굉장히 높다", "speaker": "BYD 판매 현장", "role": "KBS 인터뷰"}, "byd")
m("지난해 한국 전기차 신차 시장에서 중국산 비중은 34%까지 치솟았습니다.",
  "stat3d", {"label": "한국 전기차 신차 중 중국산 비중", "end": 34, "suffix": "%", "sub": "지난해 기준"}, "t_giga2")
m("한 전문가는 중국 정부가 생산의 절반을 수출로 채우라고 요구한다고 설명했습니다.",
  "headline", {"text": "절반은 수출로", "accent_word_index": 0}, "t_giga2")
m("중국에서 다 팔지 못한 차가 한국 같은 시장으로 더 들어올 수 있다는 뜻입니다.",
  "kinetic", {"text": "더 많이 들어온다"}, "byd")
m("반면 현대차그룹은 중국을 뺀 세계 전기차 시장에서도 BYD에 추월당했습니다.",
  "headline", {"text": "세계 시장에서도 BYD에 밀렸다", "accent_word_index": 3}, "byd")
m("정부는 2년 전부터 중국산 배터리를 단 전기차의 보조금을 낮췄습니다. 그래도 더 싼 중국산이 자리를 넓히는 흐름은 바뀌지 않았습니다.",
  "headline", {"text": "보조금을 낮춰도 막지 못했다", "accent_word_index": 3}, "t_giga")
m("전문가들은 더 큰 걱정을 합니다. 배터리와 모터, 전장 부품까지 산업 생태계 전체가 흔들릴 수 있다는 겁니다.",
  "list", {"title": "흔들리는 산업 생태계", "items": ["배터리", "모터", "컨트롤러와 전장 부품"]}, "h_ulsan")

# ===== PART 8 비싼 차값과 청년
m("비싸진 차값은 젊은 소비자들의 선택도 바꾸고 있습니다.",
  "type3d", {"kicker": "PART 8", "text": "차를 사지 않는 청년들", "accent_word_index": 2})
m("최근 4년 사이 신차 평균 가격은 1천만 원 넘게 올랐습니다. 여기에 취득세와 보험료, 기름값까지 유지비 부담이 커졌습니다.",
  "counter", {"label": "4년 사이 오른 신차 평균 가격", "end": 1000, "suffix": "만 원+", "sub": "KBS 보도"}, "seoul")
m("그래서 차를 사는 대신 필요할 때만 빌리는 사람이 늘고 있습니다. 30대의 60% 이상이 차량 공유 서비스를 써 봤습니다.",
  "wbars", {"title": "차량 공유 서비스 이용 경험", "items": [
      {"label": "30대", "value": 60, "display": "60% 이상"}, {"label": "20대", "value": 50, "display": "절반 이상"}],
      "highlight": 0}, "seoul")
m("20대도 절반 넘게 이용해 본 것으로 나타났습니다. 차가 꼭 있어야 한다는 생각 자체가 흔들리고 있는 겁니다.",
  "headline", {"text": "소유보다 이용", "accent_word_index": 1}, "seoul")
m("운전면허를 따려는 수요에도 변화가 나타나고 있습니다. 당장 차를 살 계획이 없으면 면허도 필요 없다는 인식이 퍼진 겁니다.",
  "headline", {"text": "면허도 필요 없다", "accent_word_index": 0}, "seoul")
m("한 전문가는 이렇게 말합니다. Z세대는 공유 경제와 디지털 환경에서 자라 차를 필수로 여기지 않는다고요.",
  "quote", {"quote": "소유는 곧 책임이라는 부담이 있다", "speaker": "전문가", "role": "KBS 인터뷰"}, "seoul")
m("그들에게 소유는 곧 책임이고, 공유는 가볍고 자유로운 선택입니다.",
  "kinetic", {"text": "소유는 책임 공유는 자유"}, "seoul")
m("결국 차를 사는 소비자는 같은 돈에 더 많은 걸 주는 차를 찾게 됩니다.",
  "type3d", {"kicker": "소비자의 기준", "text": "같은 돈 더 많은 가치", "accent_word_index": 3})

# ===== PART 9 주가
f("시장의 평가도 냉정합니다.", "h_ulsan")
m("KBS에 따르면 한때 78만 원까지 갔던 현대차 주가는 반토막 이하가 됐습니다. 실적 악화 우려 때문입니다.",
  "compare", {"title": "현대차 주가 (KBS 보도)", "left_label": "한때 최고", "left_value": "78만 원",
              "right_label": "지금", "right_value": "반토막 이하", "note": "실적 악화 우려"}, "h_ulsan")

m("투자자들은 지금의 부진이 일시적인지, 아니면 구조적인 문제인지를 묻고 있습니다.",
  "compare", {"title": "투자자들의 질문", "left_label": "일시적 부진", "left_value": "파업·연휴",
              "right_label": "구조적 위기", "right_value": "가격·기술"}, "seoul")
# ===== PART 10 정리
m("물론 현대차에게도 반등 카드는 있습니다.",
  "type3d", {"kicker": "PART 9", "text": "현대차의 반격 카드", "accent_word_index": 1})
m("신형 투싼과 GV80 하이브리드 같은 신차가 하반기에 줄줄이 나옵니다. 현대차는 상품성 좋은 신차로 판매를 늘리겠다고 밝혔습니다.",
  "list", {"title": "하반기 반등 카드", "items": ["디 올 뉴 투싼", "GV80 하이브리드", "8세대 아반떼"]}, "h_tucson")
m("하이브리드 기술과 전국 서비스망은 여전히 현대차가 가진 강점입니다.",
  "headline", {"text": "하이브리드와 서비스망", "accent_word_index": 0}, "h_studio")
m("문제는 소비자의 기준이 이미 바뀌었다는 점입니다.",
  "type3d", {"kicker": "진짜 문제", "text": "기준이 바뀌었다", "accent_word_index": 0})
m("한때 사람들은 같은 돈이면 국산차가 낫다고 말했습니다. 넓고, 옵션이 많고, 정비하기도 편했기 때문입니다.",
  "list", {"title": "예전에 국산차를 고른 이유", "items": ["넓은 실내", "많은 옵션", "편한 정비"]}, "h_studio")
m("하지만 이제 그 장점만으로는 테슬라와 중국차를 막기 어렵습니다.",
  "headline", {"text": "그 장점만으로는 부족하다", "accent_word_index": 3}, "t_road2")
m("이제 소비자들은 차를 엔진과 옵션이 아니라, 가격과 소프트웨어로 비교합니다.",
  "compare", {"title": "달라진 비교 기준", "left_label": "예전", "left_value": "엔진·옵션",
              "right_label": "지금", "right_value": "가격·소프트웨어"}, "t_interior")
m("같은 돈이면 무엇을 더 주는가. 이 질문에 답하지 못하면 안방 1위 자리도 지키기 어렵습니다.",
  "type3d", {"kicker": "남은 질문", "text": "같은 돈이면 무엇을 더 주는가", "accent_word_index": 4})
m("현대차가 소비자의 마음을 다시 돌릴 수 있을까요. 앞으로 1년이 중요한 갈림길이 될 겁니다.",
  "type3d", {"kicker": "앞으로 1년", "text": "현대차의 갈림길", "accent_word_index": 1})
m("여러분이라면 지금 아반떼와 투싼, 그리고 모델Y 가운데 무엇을 고르시겠습니까.",
  "duo3d", {"title": "여러분의 선택은?", "left_label": "현대 아반떼 · 투싼", "left_value": "익숙한 선택",
            "right_label": "테슬라 모델Y", "right_value": "새로운 선택", "hot": "none"}, "h_studio", bg2="t_road2")
m("댓글로 여러분의 생각을 남겨 주세요. 구독과 좋아요도 부탁드립니다.",
  "kinetic", {"text": "구독과 좋아요"}, "t_end")


# ---------------------------------------------------------------- 출력
def nonspace(t):
    return len(t.replace(" ", ""))


def build():
    scenes = []
    cursor = {}
    clipdur = {k: v[2] for k, v in CLIPS.items()}
    for i, (text, media) in enumerate(S, start=1):
        est = round(nonspace(text) / 5.8, 2)
        sc = {"id": i, "narration": text, "dur_sec": est}
        if media[0] == "footage":
            sc["media"] = {"type": "footage", "clip": media[1], "query": media[1]}
        else:
            _, kind, v, bg, kw = media
            md = {"type": "motion", "kind": kind, "vars": v}
            if bg:
                st = cursor.get(bg, 0.0)
                if st + est > clipdur[bg] - 0.2:
                    st = 0.0
                md["bg"] = "footage/%s.mp4" % bg
                md["bg_start"] = round(st, 2)
                cursor[bg] = st + est
            if kw.get("bg2"):
                b2 = kw["bg2"]
                st2 = cursor.get(b2, 0.0)
                if st2 + est > clipdur[b2] - 0.2:
                    st2 = 0.0
                md["bg2"] = "footage/%s.mp4" % b2
                md["bg2_start"] = round(st2, 2)
                cursor[b2] = st2 + est
            sc["media"] = md
        scenes.append(sc)
    data = {"title": "현대차의 위기, 테슬라 모델Y가 한국 1위가 된 이유", "voice": "Charon",
            "format": {"width": 1920, "height": 1080, "fps": 30}, "motionRatio": 0.95,
            "subtitleMaxChars": 30, "no_bgm": True, "theme": "white_blue", "scenes": scenes}
    sp = OUT / "scenes.json"
    if sp.is_file():
        old = json.loads(sp.read_text(encoding="utf-8"))
        # 이미 만든 TTS 는 같은 문장일 때만 이어 쓴다
        prev = {s["id"]: s for s in old.get("scenes", [])}
        for s in scenes:
            p = prev.get(s["id"])
            if p and p.get("narration") == s["narration"] and p.get("audio"):
                s["audio"] = p["audio"]
    sp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    mp = {k: {"src": v[0], "start": v[1], "dur": v[2], **({"crop": v[3]} if v[3] else {})} for k, v in CLIPS.items()}
    (OUT / "map.json").write_text(json.dumps(mp, ensure_ascii=False, indent=2), encoding="utf-8")
    tot = sum(nonspace(t) for t, _ in S)
    allc = sum(len(t) for t, _ in S)
    mot = sum(nonspace(t) for t, md in S if md[0] == "motion")
    longs = [s for t, _ in S for s in t.replace("?", ".").split(". ") if len(s.strip(". ")) > 45]
    print("씬 %d / 공백제외 %d자 / 전체 %d자 / 예상 %.1f분 / 모션 %.0f%%" % (len(S), tot, allc, tot / 5.8 / 60, 100.0 * mot / tot))
    for s in longs:
        print("  [45자 초과] %d자: %s" % (len(s), s))


if __name__ == "__main__":
    build()
