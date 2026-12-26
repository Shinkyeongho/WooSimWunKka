/** 추천 결과 카드와 쪽 넘기기. */
import { $, escapeHtml } from "../core/dom.js";
import { SPORTS } from "../data/labels.js";
import { chooseFacility } from "./choose.js";
import { operationNotice, showDetail } from "./detail.js";

const PAGE_SIZE = 3;
const box = $("#recommendResults");
let found = { rows: [], notice: "", metrics: {} };
let pageNumber = 0;

export const showMessage = (icon, title, detail) => {
  box.innerHTML = `<div class="empty-result-v4"><span>${icon}</span><b>${escapeHtml(title)}</b><small>${escapeHtml(detail)}</small></div>`;
};

/** 모르는 종목이면 시설 종류를 이름 대신 쓴다. */
const sportName = row => SPORTS[String(row.sport || "fitness").toLowerCase()]?.label || row.facility_type || "운동";

const card = (row, index) => `<article class="result-card">
        <span class="result-rank">${String(index + 1).padStart(2, "0")}</span>
        <span class="result-eyebrow">${escapeHtml(sportName(row))} PICK</span>
        <h3>${escapeHtml(row.name)}</h3>
        <p class="result-meta">${escapeHtml(row.province)} ${escapeHtml(row.district)} · ${row.indoor ? "실내" : "야외"} · 이동 ${escapeHtml(row.travel_time)}</p>
        <div class="result-score"><strong>${escapeHtml(row.score)}</strong><span>실행 적합도 / 100</span></div>
        <div class="reason-list">${(row.reasons || []).map(reason => `<span>${escapeHtml(reason)}</span>`).join("")}</div>
        ${operationNotice(row)}
        <p class="result-meta">예상 운동 가능시간 ${escapeHtml(row.available_exercise_minutes)}분</p>
        <div class="result-actions"><button type="button" data-detail-index="${index}">상세 보기</button><button type="button" class="primary-mini" data-select-index="${index}">이 운동으로 결정</button></div>
      </article>`;

const pager = pageCount => `<div class="recommend-pager"><button type="button" class="recommend-page-button" data-page-direction="prev" ${pageNumber === 0 ? "disabled" : ""} aria-label="이전 추천 결과">‹</button><button type="button" class="recommend-page-button" data-page-direction="next" ${pageNumber >= pageCount - 1 ? "disabled" : ""} aria-label="다음 추천 결과">›</button></div>`;

const showPage = () => {
  const { rows, notice } = found;
  const start = pageNumber * PAGE_SIZE;
  box.innerHTML = [
    notice ? `<p class="recommend-result-notice">${escapeHtml(notice)}</p>` : "",
    ...rows.slice(start, start + PAGE_SIZE).map((row, offset) => card(row, start + offset)),
    rows.length > PAGE_SIZE ? pager(Math.ceil(rows.length / PAGE_SIZE)) : "",
  ].join("");
};

export const showResults = ({ recommendations, notice, environment }) => {
  found = { rows: recommendations, notice, metrics: environment?.metrics || {} };
  pageNumber = 0;
  if (recommendations.length) showPage();
  else showMessage("!", "해당 지역에서 조건에 맞는 시설을 찾지 못했어요.", notice || "지역과 운동 종목을 확인해주세요.");
};

export const startResults = () => {
  box.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    const { detailIndex, selectIndex, pageDirection } = button.dataset;
    if (detailIndex) showDetail(found.rows[detailIndex], found.metrics);
    if (selectIndex) chooseFacility(found.rows[selectIndex], button);
    if (pageDirection) {
      pageNumber += pageDirection === "next" ? 1 : -1;
      showPage();
    }
  });
};
