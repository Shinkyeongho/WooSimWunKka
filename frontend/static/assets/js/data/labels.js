/** 종목·이동수단·기분을 화면에 보여줄 이름. */

export const SPORTS = {
  running: { label: "러닝", icon: "🏃", badge: "RUN" },
  cycling: { label: "자전거", icon: "🚲", badge: "RIDE" },
  crossfit: { label: "크로스핏", icon: "CF", badge: "CF" },
  fitness: { label: "헬스", icon: "🏋️", badge: "GYM" },
};

export const TRANSPORTS = {
  walk: "도보",
  transit: "대중교통",
};

export const MOODS = {
  ready: { label: "가볍게 시작", code: "READY" },
  energy: { label: "의욕 충전", code: "FULL POWER" },
  happy: { label: "기분 좋음", code: "GOOD DAY" },
  calm: { label: "여유로움", code: "EASY PACE" },
  tired: { label: "조금 피곤", code: "LOW BATTERY" },
};

export const sportLabel = sport => SPORTS[sport]?.label || sport;
export const transportLabel = transport => TRANSPORTS[transport] || transport;
export const moodOf = mood => MOODS[mood] || MOODS.ready;
