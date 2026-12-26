/** 저장한 값이나 서버 응답이 없을 때 보여주는 예시. 실제 회원의 기록이 아니다. */

export const SAMPLE_PROFILE = {
  id: 7,
  nickname: "우심이",
  message: "오늘도 일단 움직이자.",
  avatar_gender: "male",
  friend_code: "USIM-7K29",
  province: "서울특별시",
  district: "관악구",
  neighborhood: "봉천동",
  preferred_sports: ["running", "fitness"],
  transport: "walk",
  max_travel_minutes: 20,
  level: 7,
  streak_days: 4,
  pet_exp_percent: 72,
  mood: "ready",
  mood_note: "오늘은 가볍게 움직이고 싶어요.",
};

export const SAMPLE_TALKS = [
  { author: "민수", text: "오늘 러닝 완료 🔥", time: "08:12" },
  { author: "지훈", text: "난 저녁에 헬스 갈 예정", time: "08:41" },
  { author: "하늘", text: "오늘도 일단 움직여보자!", time: "09:03" },
];

export const SAMPLE_DIARY = [
  { date: "09.16", sport: "running", calories: 420, place: "관악구", score: 420, pet_exp: 42 },
  { date: "09.14", sport: "fitness", calories: 350, place: "관악구", score: 350, pet_exp: 35 },
  { date: "09.12", sport: "cycling", calories: 610, place: "한강", score: 610, pet_exp: 61 },
];

export const FRIEND_DIRECTORY = [
  { friend_code: "USIM-M520", nickname: "민수", region: "강남구", sport: "running", preferred_sports: ["running", "fitness"], calories: 520, color: "#ffd75f", status: "오늘 러닝 완료", message: "퇴근 후 한 바퀴 같이 달려요.", mood: "energy", pose: "thumb" },
  { friend_code: "USIM-J380", nickname: "지훈", region: "마포구", sport: "fitness", preferred_sports: ["fitness", "crossfit"], calories: 380, color: "#74caff", status: "저녁 헬스 예정", message: "무리하지 말고 꾸준하게!", mood: "calm", pose: "tie" },
  { friend_code: "USIM-HANE", nickname: "하늘", region: "송파구", sport: "cycling", preferred_sports: ["cycling", "running"], calories: 0, color: "#d2b0ff", status: "오늘은 아직 운동 전", message: "날씨 좋으면 자전거 타러 가요.", mood: "ready", pose: "main" },
  { friend_code: "USIM-SEON", nickname: "서연", region: "동작구", sport: "running", preferred_sports: ["running", "cycling"], calories: 240, color: "#f0a58b", status: "오늘 저녁 러닝 예정", message: "가볍게라도 같이 움직여요.", mood: "happy", pose: "wave" },
];

export const SAMPLE_FRIENDS = FRIEND_DIRECTORY.slice(0, 3);
