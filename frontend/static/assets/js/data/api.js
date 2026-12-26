/**
 * 화면이 쓰는 프로필·기록 데이터의 출입구.
 *
 * 화면 코드는 데이터가 어디에 있는지 모른 채 아래 함수만 부른다. 지금은 브라우저 저장소에서 읽고,
 * 서버 API로 바꿀 때는 이 파일의 함수 안쪽만 바꾸면 된다.
 */
import { page } from "../core/page.js";
import { readJson, writeJson } from "../core/storage.js";
import { MOODS } from "./labels.js";
import { FRIEND_DIRECTORY, SAMPLE_DIARY, SAMPLE_FRIENDS, SAMPLE_PROFILE, SAMPLE_TALKS } from "./samples.js";

// 회원과 게스트가 같은 브라우저를 써도 저장 데이터가 섞이지 않도록 키 이름공간을 나눈다.
// 보안 경계가 아니라 데이터 섞임 방지 장치이고, 실제 권한 구분은 서버 세션이 한다.
const NAMESPACE = page.isGuest ? "usimunkka.guest" : "usimunkka.v1";
const KEYS = {
  profile: `${NAMESPACE}.profile`,
  talks: `${NAMESPACE}.talks`,
  diary: `${NAMESPACE}.diary`,
  friends: `${NAMESPACE}.friends`,
};
const GENDERS = ["female", "male"];

/** 예전 이름(hyrox)으로 저장된 종목을 지금 이름으로 바꾼다. */
const currentSport = sport => sport === "hyrox" ? "crossfit" : sport;
const currentSports = value => Array.isArray(value) && value.length ? value.map(currentSport) : null;
const isMood = value => Object.hasOwn(MOODS, value);

const normalizeProfile = value => ({
  ...SAMPLE_PROFILE,
  ...value,
  preferred_sports: currentSports(value?.preferred_sports) || SAMPLE_PROFILE.preferred_sports,
  max_travel_minutes: Number(value?.max_travel_minutes || SAMPLE_PROFILE.max_travel_minutes),
  avatar_gender: GENDERS.includes(value?.avatar_gender) ? value.avatar_gender : SAMPLE_PROFILE.avatar_gender,
  mood: isMood(value?.mood) ? value.mood : SAMPLE_PROFILE.mood,
  mood_note: String(value?.mood_note || SAMPLE_PROFILE.mood_note).slice(0, 40),
});

const friendCode = value => String(value || "").trim().toUpperCase();

/** 저장된 친구 정보에 빠진 값이 있으면 같은 코드나 이름의 예시로 채운다. */
const normalizeFriend = value => {
  const base = FRIEND_DIRECTORY.find(row => friendCode(row.friend_code) === friendCode(value?.friend_code))
    || FRIEND_DIRECTORY.find(row => row.nickname === value?.nickname)
    || {};
  return {
    ...base,
    ...(value || {}),
    friend_code: friendCode(value?.friend_code || base.friend_code),
    preferred_sports: currentSports(value?.preferred_sports)
      || base.preferred_sports
      || [currentSport(value?.sport || base.sport || "running")],
    mood: isMood(value?.mood) ? value.mood : (base.mood || "ready"),
    pose: value?.pose || base.pose || "main",
  };
};

export const getProfile = () => normalizeProfile(readJson(KEYS.profile, SAMPLE_PROFILE));

export const saveProfile = profile => {
  const saved = normalizeProfile(profile);
  writeJson(KEYS.profile, saved);
  return saved;
};

export const getTalks = () => readJson(KEYS.talks, SAMPLE_TALKS);
export const getDiary = () => readJson(KEYS.diary, SAMPLE_DIARY);
export const getFriends = () => readJson(KEYS.friends, SAMPLE_FRIENDS).map(normalizeFriend);
