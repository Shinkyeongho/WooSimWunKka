/** 운동방의 "오늘은 ○○ 어때요?" 추천 한 곳. */
import { $, escapeHtml, setText } from "../core/dom.js";
import { requestJson } from "../core/http.js";
import { page } from "../core/page.js";
import { getProfile } from "../data/api.js";
import { SPORTS, sportLabel, transportLabel } from "../data/labels.js";
import { roughRegion } from "../data/region.js";

const MAX_REASONS = 3;
const COMMON_REASON = "시설 기본정보 확인"; // 모든 시설에 붙는 이유라서 보여주지 않는다.
const minutesSelect = $("#quickMinutes");
const profile = getProfile();
const region = page.room.ownerAddress || `${profile.province} ${profile.district}`.trim();

const distanceOf = facility => Number(facility.distance_km ?? Infinity);
const bestOf = facilities => [...facilities].sort((a, b) => b.score - a.score || distanceOf(a) - distanceOf(b))[0];

const show = ({ icon, sport, title, meta, tags }) => {
  setText("#spotlightIcon", icon);
  setText("#spotlightSport", sportLabel(sport));
  setText("#spotlightTitle", title);
  setText("#spotlightMeta", `${sportLabel(sport)} · ${meta}`);
  $("#spotlightTags").innerHTML = tags.map(tag => `<span>${escapeHtml(tag)}</span>`).join("");
};

const showFacility = facility => {
  const distance = facility.distance_km == null ? "" : `${facility.distance_km}km · `;
  show({
    icon: SPORTS[facility.sport]?.badge || "MOVE",
    sport: facility.sport,
    title: facility.name,
    meta: `${distance}${transportLabel(profile.transport)} ${facility.travel_time}분 · ${facility.indoor ? "실내" : "야외"}`,
    tags: facility.reasons.filter(reason => reason !== COMMON_REASON).slice(0, MAX_REASONS),
  });
};

/** 다른 지역의 예시 시설을 대신 보여주면 잘못된 추천이 되므로, 불러오지 못했다고 알린다. */
const showFailure = sport => show({
  icon: sport === "fitness" ? "GYM" : "MOVE",
  sport,
  title: `${region} 추천을 불러오지 못했어요`,
  meta: `${profile.transport} · 지역 일치 시설만 표시`,
  tags: ["다시 추천을 눌러 재시도하세요"],
});

export const loadQuickRecommendation = async () => {
  const requested = new URLSearchParams(location.search).get("available_minutes");
  if ([...minutesSelect.options].some(option => option.value === requested)) minutesSelect.value = requested;
  const sport = profile.preferred_sports[0];
  const params = new URLSearchParams({
    ...roughRegion(region),
    sports: sport,
    available_minutes: Number(requested || minutesSelect.value),
    max_travel_minutes: profile.max_travel_minutes,
    transport: profile.transport,
  });
  try {
    const { recommendations } = await requestJson(`/nearby-facilities-data/?${params}`);
    if (recommendations.length) showFacility(bestOf(recommendations));
    else showFailure(sport);
  } catch (_) {
    showFailure(sport);
  }
};

const reload = () => {
  const params = new URLSearchParams({
    available_minutes: minutesSelect.value,
    max_travel_minutes: profile.max_travel_minutes,
    refresh: Date.now(),
  });
  location.href = `${page.homeUrl}?${params}`;
};

export const startQuickRecommendation = () => {
  $("#quickRecommendButton").addEventListener("click", reload);
  minutesSelect.addEventListener("change", reload);
};
