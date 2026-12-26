/** 운동 일기 화면. 서버 기록이 아니라 브라우저에 저장된 일기(없으면 예시)를 보여준다. */
import { setText, $ } from "../core/dom.js";
import { getDiary, getProfile } from "../data/api.js";
import { SPORTS, sportLabel } from "../data/labels.js";

const entry = row => `
    <article class="diary-entry">
      <div class="diary-date">${row.date}</div>
      <div class="diary-main"><h3>${SPORTS[row.sport]?.icon || "★"} ${sportLabel(row.sport)} · ${row.calories} kcal</h3><p>${row.place} · 사용자가 입력한 운동기기/앱 칼로리 기준</p></div>
      <div class="diary-score"><strong>+${row.score} SCORE</strong><small>+${row.pet_exp} MOVE EXP</small></div>
    </article>
  `;

const rows = getDiary();
const totalCalories = rows.reduce((sum, row) => sum + Number(row.calories || 0), 0);

setText("#weekWorkoutCount", rows.length);
setText("#weekCalories", totalCalories.toLocaleString());
setText("#diaryStreak", getProfile().streak_days);
$("#diaryList").innerHTML = rows.map(entry).join("");
