/** "이 운동으로 결정": 고른 시설을 저장하고 카카오맵을 새 탭에 연다. */
import { postJson } from "../core/http.js";
import { currentLocation } from "./place.js";

const mapUrl = row => {
  const name = row.name || "운동 시설";
  const point = [Number(row.latitude), Number(row.longitude)];
  if (!point.every(Number.isFinite)) return `https://map.kakao.com/?q=${encodeURIComponent(row.address || name)}`;
  const place = [encodeURIComponent(name), ...point].join(",");
  const from = currentLocation();
  if (from) return `https://map.kakao.com/link/from/현재 위치,${from.latitude},${from.longitude}/to/${place}`;
  return `https://map.kakao.com/link/map/${place}`;
};

export const chooseFacility = async (row, button) => {
  button.disabled = true;
  button.textContent = "저장 중…";
  // 클릭 직후 빈 탭을 열어야 저장이 끝난 뒤에도 팝업 차단에 걸리지 않는다.
  // noopener를 쓰면 일부 브라우저가 창을 돌려주지 않아 주소를 바꿀 수 없으므로 쓰지 않는다.
  const map = window.open("about:blank", "_blank");
  const isMapOpen = () => map && !map.closed;
  try {
    await postJson("/api/selected-recommendation/", row, { failure: "운동 장소 저장에 실패했습니다." });
    button.textContent = "선택 완료";
    if (isMapOpen()) map.location.href = mapUrl(row);
    else alert("지도를 열 수 없습니다. 브라우저의 팝업 차단을 해제한 뒤 다시 시도해주세요.");
  } catch (error) {
    if (isMapOpen()) map.close();
    button.disabled = false;
    button.textContent = "이 운동으로 결정";
    alert(error.message);
  }
};
