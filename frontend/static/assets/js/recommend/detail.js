/** 추천 시설의 점수 근거, 날씨, 안전정보를 보여주는 상세 창. */
import { $, escapeHtml } from "../core/dom.js";

const UNKNOWN = "확인 필요";
const SCORE_LABELS = {
  base: "기본 점수",
  distance: "거리 점수",
  weather: "날씨·운동환경 보정",
  air_quality: "대기질 보정",
  operation: "운영·휴무 정보 보정",
};
const TOTAL_KEYS = ["final", "before_operation"]; // 항목이 아니라 합계라서 목록에 넣지 않는다.
const METRICS = [
  ["기온", "temperature_c", "℃"],
  ["습도", "humidity_percent", "%"],
  ["강수", "rain_1h_mm", "mm"],
  ["풍속", "wind_speed_mps", "m/s"],
  ["PM10", "pm10", ""],
  ["PM2.5", "pm25", ""],
];

const DIALOG = `<dialog id="recommendDetailDialog" class="recommend-detail-dialog"><div class="recommend-detail-content"><button type="button" class="recommend-detail-close" data-close-detail aria-label="상세 보기 닫기">×</button><div id="recommendDetailBody"></div></div></dialog>`;

const detailDialog = () => {
  if ($("#recommendDetailDialog")) return $("#recommendDetailDialog");
  document.body.insertAdjacentHTML("beforeend", DIALOG);
  const dialog = $("#recommendDetailDialog");
  dialog.addEventListener("click", event => {
    if (event.target === dialog || event.target.closest("[data-close-detail]")) dialog.close();
  });
  return dialog;
};

const pointText = (key, value) => {
  const points = Number(value);
  if (!Number.isFinite(points)) return UNKNOWN;
  return `${points > 0 && key !== "base" ? "+" : ""}${points}점`;
};

const breakdownItem = ([key, value]) =>
  `<li><span>${escapeHtml(SCORE_LABELS[key] || key)}</span><b>${escapeHtml(pointText(key, value))}</b></li>`;

export const operationNotice = row =>
  row.operation_notice ? `<p class="result-operation-notice">운영정보: ${escapeHtml(row.operation_notice)}</p>` : "";

export const showDetail = (row, metrics) => {
  const dialog = detailDialog();
  const breakdown = Object.entries(row.score_breakdown || {}).filter(([key]) => !TOTAL_KEYS.includes(key));
  $("#recommendDetailBody").innerHTML = [
    `<span class="tiny-label accent">RECOMMEND DETAIL</span><h2>${escapeHtml(row.name)}</h2>`,
    `<p class="recommend-detail-address">${escapeHtml(row.address || "주소 확인 필요")}</p>`,
    `<div class="recommend-detail-score"><strong>${escapeHtml(row.score)}</strong><span>/ 100 최종 추천 점수</span></div>`,
    `<h3>점수 산출 근거</h3><ul class="score-breakdown-list">${breakdown.map(breakdownItem).join("")}</ul>`,
    `<p class="recommend-detail-formula">최종 점수: ${escapeHtml(row.score)}점</p>`,
    `<h3>환경 데이터</h3><div class="recommend-detail-metrics">`,
    ...METRICS.map(([label, key, unit]) => `<span>${label} ${escapeHtml(metrics[key] ?? UNKNOWN)}${unit}</span>`),
    `</div><h3>안전정보</h3><div class="recommend-safety-grid">`,
    `<div><b>AED</b><span>${escapeHtml(row.safety?.aed?.label || "확인 가능한 AED 데이터 없음")}</span></div>`,
    `<div><b>안전점검</b><span>${escapeHtml(row.safety?.inspection?.label || "확인 가능한 안전점검 데이터 없음")}</span></div></div>`,
    operationNotice(row),
    `<p class="recommend-detail-note">${(row.reasons || []).map(escapeHtml).join(" · ")}</p>`,
  ].join("");
  dialog.showModal();
};
