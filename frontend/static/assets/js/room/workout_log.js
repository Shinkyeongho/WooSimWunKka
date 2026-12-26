/** 운동량 기록, 되돌리기, 초기화와 레벨 표시. */
import { $, setText } from "../core/dom.js";
import { postJson } from "../core/http.js";
import { page } from "../core/page.js";
import { refreshCustomizer, takeOffDraftSkin } from "./customizer.js";
import { MAX_LEVEL } from "./levels.js";
import { currentLevel, totalCalories, updateProgress } from "./progress.js";
import { forgetRoom } from "./saved_room.js";

const LEVEL_UP_EFFECT_MS = 900;

const number = value => value.toLocaleString("ko-KR");
const say = message => setText("#roomUnlockMessage", message);

export const showProgress = message => {
  const { level, title, exp, nextExp, remaining, percent } = currentLevel();
  const isMax = level === MAX_LEVEL;
  setText("#roomTotalCalories", `${number(totalCalories())} kcal TOTAL`);
  setText("#roomLevelBadge", `LV. ${level}`);
  setText("#roomLevelTitle", title);
  setText("#roomLevelExp", isMax ? `MAX LEVEL · +${number(exp)} MOVE EXP` : `${number(exp)} / ${number(nextExp)} MOVE EXP`);
  setText("#roomNextLevel", isMax ? "최대 레벨에 도달했어요" : `다음 레벨까지 ${number(remaining)} kcal`);
  setText("#roomLevelPercent", `${Math.floor(percent)}%`);
  $("#roomProgressBar").style.width = `${percent}%`;
  say(message || `새 방 소품은 모두 자유롭게 배치할 수 있어요 · ROOM LV.${level} 성장 중!`);
  refreshCustomizer();
};

const playLevelUp = () => {
  const card = $("#roomProgressCard");
  card.classList.remove("is-level-up");
  void card.offsetWidth; // 연달아 올라도 효과가 처음부터 다시 보이게 한다.
  card.classList.add("is-level-up");
  setTimeout(() => card.classList.remove("is-level-up"), LEVEL_UP_EFFECT_MS);
};

const levelMessage = (before, after, amount) => {
  if (after === before) return `LV.${after} EXP +${number(amount)}`;
  return after - before > 1 ? `ROOM LV.${before} → LV.${after} 점프!` : `ROOM LV.${after} LEVEL UP!`;
};

const record = async amount => {
  const before = currentLevel().level;
  updateProgress(await postJson("/workout-calories-data/", { calories: amount }, { failure: "운동량 저장에 실패했습니다." }));
  const after = currentLevel().level;
  showProgress(`${number(amount)} kcal 기록 완료 · ${levelMessage(before, after, amount)}`);
  if (after > before) playLevelUp();
};

const undo = async () => {
  if (!confirm("가장 최근 운동 기록을 되돌릴까요? 해당 칼로리만 차감됩니다.")) return;
  updateProgress(await postJson("/api/workout-calories/undo/", undefined, { failure: "최근 기록을 되돌리지 못했습니다." }));
  showProgress("최근 운동 기록을 되돌렸어요.");
};

const reset = async () => {
  if (!confirm("누적 칼로리와 운동 기록을 모두 지우고 LV.1로 초기화할까요?")) return;
  updateProgress(await postJson("/api/workout-calories/reset/", undefined, { failure: "레벨 초기화에 실패했습니다." }));
  forgetRoom();
  takeOffDraftSkin();
  showProgress("운동량을 초기화했어요 · LV.1부터 다시 시작합니다.");
};

/** 저장에 실패하면 이유를 진행 상황 자리에 보여준다. */
const tellFailure = action => action().catch(error => say(error.message));

const submit = input => {
  const amount = Math.round(Number(input.value));
  if (!Number.isSafeInteger(amount) || amount <= 0) {
    say("1 kcal 이상의 숫자를 입력해주세요. 상한은 없어요.");
    input.focus();
    return;
  }
  tellFailure(async () => {
    await record(amount);
    input.value = "";
  });
};

export const startWorkoutLog = () => {
  $("#workoutLogForm").addEventListener("submit", event => {
    event.preventDefault();
    if (page.room.canEdit) submit($("#workoutCaloriesInput"));
  });
  if (!page.room.canEdit) return;
  $("#undoWorkoutButton").addEventListener("click", () => tellFailure(undo));
  $("#resetProgressButton").addEventListener("click", () => tellFailure(reset));
};
