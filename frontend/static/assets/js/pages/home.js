/** 운동방 화면. 내 방과 놀러 간 친구의 방이 함께 쓴다. */
import { setText } from "../core/dom.js";
import { page } from "../core/page.js";
import { getProfile } from "../data/api.js";
import { sportLabel, transportLabel } from "../data/labels.js";
import { restorePositions, startArranging } from "../room/arrange.js";
import { resetDraft, startCustomizer } from "../room/customizer.js";
import { loadProgress } from "../room/progress.js";
import { loadQuickRecommendation, startQuickRecommendation } from "../room/quick_recommendation.js";
import { loadRoom, savedRoom } from "../room/saved_room.js";
import { showRoom } from "../room/scene.js";
import { loadTalks, startTalks } from "../room/talks.js";
import { showProgress, startWorkoutLog } from "../room/workout_log.js";

const showOwner = () => {
  const profile = getProfile();
  setText("#homeNickname", page.room.ownerNickname || profile.nickname);
  setText("#homeRegion", page.room.ownerAddress || `${profile.province} ${profile.district}`);
  setText("#homePreference", `${profile.preferred_sports.map(sportLabel).join(" · ")} · ${transportLabel(profile.transport)} ${profile.max_travel_minutes}분 기준`);
};

const showSavedRoom = async () => {
  await loadRoom();
  resetDraft();
  showRoom(savedRoom());
  restorePositions();
  showProgress();
};

showOwner();
startCustomizer();
startArranging();
startWorkoutLog();
startTalks();
startQuickRecommendation();
await showSavedRoom();
loadTalks();
// 운동 기록을 불러오지 못하면 처음 값을 그대로 둔다.
if (!page.room.isVisitor) loadProgress().then(() => showProgress()).catch(() => {});
loadQuickRecommendation();
