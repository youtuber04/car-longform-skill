import {Config} from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
// 로컬 렌더 전용. 절대 remotion lambda / cloud 사용 금지.
