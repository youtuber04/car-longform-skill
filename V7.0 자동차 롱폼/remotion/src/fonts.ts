// Google Fonts (한글). 렌더 시 자동 로드되며 Remotion 이 로딩을 기다린다.
// subsets 를 korean+latin 으로 제한해 요청 수를 줄인다(렌더 속도↑).
// 오프라인 렌더가 필요하면 README 의 '로컬 폰트' 메모 참고.
import {loadFont as loadBlackHanSans} from "@remotion/google-fonts/BlackHanSans";
import {loadFont as loadGothicA1} from "@remotion/google-fonts/GothicA1";

// 헤드라인/숫자용(아주 굵은 디스플레이, 400 하나뿐)
export const headlineFont = loadBlackHanSans("normal", {
  subsets: ["korean", "latin"],
  weights: ["400"],
  ignoreTooManyRequestsWarning: true,
}).fontFamily;

// 본문/자막/카드 텍스트용(여러 굵기)
export const bodyFont = loadGothicA1("normal", {
  subsets: ["korean", "latin"],
  weights: ["400", "700", "900"],
  ignoreTooManyRequestsWarning: true,
}).fontFamily;
