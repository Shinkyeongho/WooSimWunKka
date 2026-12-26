/** 지금 보고 있는 방 주인의 누적 운동량. */
import { requestJson } from "../core/http.js";
import { page } from "../core/page.js";
import { levelInfo } from "./levels.js";

// 친구 방의 운동량은 서버가 화면에 적어 주고, 내 방은 loadProgress로 불러오기 전까지 0이다.
let total = page.room.isVisitor ? page.room.ownerCalories : 0;

export const totalCalories = () => total;
export const currentLevel = () => levelInfo(total);

/** 서버가 돌려준 운동 기록으로 바꾼다. */
export const updateProgress = payload => { total = payload.total_calories; };

export const loadProgress = async () => updateProgress(await requestJson("/account-state-data/"));
