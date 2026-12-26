/** 누적 칼로리를 ROOM 레벨로 바꾸는 성장 곡선. 서버의 room/progression.py와 같은 값이어야 한다. */

export const MAX_LEVEL = 100;
const MAX_CALORIES = 600000;
const FIRST_COST = 100;
const EXPONENT = 1.6;
const TITLES = ["STARTER", "MOVER", "PACE MAKER", "ATHLETE", "ROOM MAKER", "MOVE MASTER"];

const sum = values => values.reduce((total, value) => total + value, 0);

/** 레벨마다 필요한 칼로리. 모두 더하면 정확히 MAX_CALORIES가 되게 마지막 레벨에서 맞춘다. */
const levelCosts = () => {
  const raw = Array.from({ length: MAX_LEVEL - 1 }, (_, index) => FIRST_COST * (index + 1) ** EXPONENT);
  const base = FIRST_COST * raw.length;
  const scale = (MAX_CALORIES - base) / (sum(raw) - base);
  const costs = raw.map(cost => Math.round(FIRST_COST + (cost - FIRST_COST) * scale));
  costs[costs.length - 1] += MAX_CALORIES - sum(costs);
  return costs;
};

const COSTS = levelCosts();
/** STARTS[n]은 레벨 n+1이 시작되는 누적 칼로리. */
const STARTS = COSTS.reduce((starts, cost) => [...starts, starts.at(-1) + cost], [0]);

export const levelInfo = total => {
  const level = STARTS.findLastIndex(start => total >= start) + 1;
  if (level === MAX_LEVEL) {
    return { level, exp: total - MAX_CALORIES, nextExp: 0, remaining: 0, percent: 100, title: TITLES.at(-1) };
  }
  const nextExp = COSTS[level - 1];
  const exp = total - STARTS[level - 1];
  return {
    level,
    exp,
    nextExp,
    remaining: nextExp - exp,
    percent: (exp / nextExp) * 100,
    title: TITLES[level - 1] || TITLES.at(-1),
  };
};
