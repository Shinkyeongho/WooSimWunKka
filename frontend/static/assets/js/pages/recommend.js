/** 운동 추천 화면: 조건을 골라 시설을 찾는다. */
import { $ } from "../core/dom.js";
import { requestJson } from "../core/http.js";
import { page } from "../core/page.js";
import { getProfile } from "../data/api.js";
import { officialRegion } from "../data/region.js";
import { currentLocation, isLocationMissing, startPlace } from "../recommend/place.js";
import { showMessage, showResults, startResults } from "../recommend/results.js";

/** 저장한 프로필로 조건을 미리 채운다. 지역은 회원 주소가 먼저다. */
const fillForm = () => {
  const profile = getProfile();
  const region = officialRegion(page.member.address);
  $("#provinceInput").value = region.province || profile.province;
  $("#districtInput").value = region.district || profile.district;
  $("#transportSelect").value = profile.transport;
  $("#travelMinutesSelect").value = profile.max_travel_minutes;
  const preferred = $(`input[name='sport'][value='${profile.preferred_sports[0]}']`);
  (preferred || $("input[name='sport']")).checked = true;
};

const searchParams = form => new URLSearchParams({
  province: form.get("province"),
  district: form.get("district"),
  sports: form.get("sport"),
  available_minutes: form.get("available_minutes"),
  transport: form.get("transport"),
  max_travel_minutes: form.get("max_travel_minutes"),
  ...currentLocation(),
});

const search = async form => {
  const basis = currentLocation() ? "현재 위치 주변" : `${form.get("district")} 지역`;
  showMessage("…", `${basis}의 시설을 찾고 있어요.`, "선택한 운동과 날씨·대기질 데이터를 종합하는 중입니다.");
  try {
    showResults(await requestJson(`/nearby-facilities-data/?${searchParams(form)}`, { failure: "추천 조회에 실패했습니다." }));
  } catch (error) {
    showMessage("!", "추천 데이터를 불러오지 못했어요.", error.message);
  }
};

fillForm();
startPlace();
startResults();
$("#recommendForm").addEventListener("submit", event => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  if (!form.get("sport")) alert("오늘 하고 싶은 운동을 하나 선택해주세요.");
  else if (isLocationMissing()) alert("먼저 현재 위치 확인 버튼을 눌러주세요.");
  else search(form);
});
