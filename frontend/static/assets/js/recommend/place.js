/** 추천을 찾을 기준 장소: 입력한 지역 또는 브라우저가 알려준 현재 위치. */
import { $ } from "../core/dom.js";

const GEOLOCATION_OPTIONS = { enableHighAccuracy: false, timeout: 5000, maximumAge: 120000 };
const GEOLOCATION_ERRORS = {
  1: "위치 권한이 거부되었습니다. 브라우저 주소창의 위치 권한을 허용해주세요.",
  2: "현재 위치를 확인할 수 없습니다. 잠시 후 다시 시도해주세요.",
  3: "위치 확인 시간이 초과되었습니다. 다시 시도해주세요.",
};

const status = $("#currentLocationStatus");
const locateButton = $("#currentLocationButton");
const manual = { button: $("#manualRegionModeButton"), panels: [$("#manualRegionPanel"), $("#manualRegionHint")] };
const current = { button: $("#currentLocationModeButton"), panels: [$("#currentLocationPanel")] };
let useCurrentLocation = false;
let position = null;

/** 확인된 현재 위치. 지역으로 찾을 때는 null. */
export const currentLocation = () => position;
export const isLocationMissing = () => useCurrentLocation && !position;

const showStatus = (message, state) => {
  status.textContent = message;
  status.classList.toggle("is-success", state === "success");
  status.classList.toggle("is-error", state === "error");
};

const showMode = (mode, active) => {
  mode.panels.forEach(panel => panel.classList.toggle("is-hidden", !active));
  mode.button.classList.toggle("is-active", active);
  mode.button.setAttribute("aria-pressed", String(active));
};

const chooseMode = byLocation => {
  useCurrentLocation = byLocation;
  showMode(manual, !byLocation);
  showMode(current, byLocation);
  if (byLocation) return;
  position = null;
  showStatus("현재 위치를 확인하면 주변 시설을 검색할 수 있습니다.");
};

const askBrowser = () => new Promise((resolve, reject) => {
  if (!navigator.geolocation) {
    reject(new Error("이 브라우저에서는 위치 정보를 사용할 수 없습니다."));
    return;
  }
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => resolve({ latitude: coords.latitude, longitude: coords.longitude }),
    error => reject(new Error(GEOLOCATION_ERRORS[error.code] || "위치 정보를 확인하지 못했습니다.")),
    GEOLOCATION_OPTIONS,
  );
});

const locate = async () => {
  const icon = locateButton.querySelector("span");
  locateButton.disabled = true;
  icon.textContent = "…";
  showStatus("현재 위치를 확인하는 중입니다…");
  try {
    position = await askBrowser();
    showStatus("현재 위치를 확인했습니다. 운동을 선택한 뒤 추천 버튼을 눌러주세요.", "success");
  } catch (error) {
    position = null;
    showStatus(error.message, "error");
  }
  locateButton.disabled = false;
  icon.textContent = "⌖";
};

export const startPlace = () => {
  manual.button.addEventListener("click", () => chooseMode(false));
  current.button.addEventListener("click", () => chooseMode(true));
  locateButton.addEventListener("click", locate);
  [$("#provinceInput"), $("#districtInput")].forEach(input => input.addEventListener("input", () => {
    if (!position) return;
    position = null;
    showStatus("지역 입력 기준으로 검색합니다.");
  }));
};
