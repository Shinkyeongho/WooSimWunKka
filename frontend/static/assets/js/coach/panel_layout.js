/** 대화창을 놓을 자리. 우심이를 옮겼으면 우심이 옆, 아니면 메인 화면과 스크롤바 사이에 둔다. */
import { $ } from "../core/dom.js";
import { isDockMoved } from "./dock.js";

const NARROW_WINDOW = 900;
const PAGE_GAP = 3;
const SCROLLBAR_GAP = 1;
const CHARACTER_GAP = 16;
const MIN_PANEL_WIDTH = 230;
// 좁은 화면은 CSS의 우측 고정 배치를 쓴다. 넓은 화면에서 계산해 둔 크기도 함께 지운다.
const CSS_PLACE = { left: "", right: "", top: "", bottom: "", width: "", maxWidth: "", height: "" };

const panel = $("#usimChatPanel");
const launcher = $("#usimChatLauncher");
const shell = $(".character-theme-shell.mini-shell");

const placeBesideDock = () => {
  const rect = launcher.getBoundingClientRect();
  const width = Math.min(286, Math.max(240, window.innerWidth - 12));
  const height = Math.min(400, Math.max(300, window.innerHeight * 0.5));
  const left = Math.min(Math.max(6, rect.left + rect.width - width), window.innerWidth - width - 6);
  let top = rect.top - height - 12;
  if (top < 8) top = Math.min(window.innerHeight - height - 8, rect.bottom + 12);
  top = Math.max(8, top);
  Object.assign(panel.style, {
    left: `${Math.round(left)}px`,
    right: "auto",
    top: `${Math.round(top)}px`,
    bottom: "auto",
    width: `${Math.round(width)}px`,
    height: `${Math.round(Math.max(240, Math.min(height, window.innerHeight - top - 8)))}px`,
  });
};

/**
 * 왼쪽은 메인 화면 틀의 오른쪽 + 3px, 오른쪽은 세로 스크롤바의 왼쪽 - 1px에 맞추고 그 사이를 모두 쓴다.
 * 남는 폭이 너무 좁을 때만 정해진 폭으로 오른쪽에 붙인다.
 */
const placeBesideShell = () => {
  const viewportRight = Math.round((document.documentElement.clientWidth || window.innerWidth) - SCROLLBAR_GAP);
  const left = Math.round(shell.getBoundingClientRect().right + PAGE_GAP);
  const width = Math.max(0, viewportRight - left);
  Object.assign(panel.style, width >= MIN_PANEL_WIDTH
    ? { left: `${left}px`, right: "auto", width: `${width}px`, maxWidth: "none" }
    : { left: "auto", right: "8px", width: "278px", maxWidth: "calc(100vw - 16px)" });

  // 캐릭터 머리를 가리지 않으면서 위쪽 공간을 쓴다.
  const wanted = Math.min(410, Math.max(372, Math.round(window.innerHeight * 0.50)));
  const bottom = Math.round(launcher.getBoundingClientRect().top - CHARACTER_GAP);
  const top = Math.max(12, Math.round(bottom - wanted));
  Object.assign(panel.style, { height: `${Math.max(300, bottom - top)}px`, top: `${top}px`, bottom: "auto" });
};

export const placePanel = () => {
  if (panel.hidden) return;
  if (isDockMoved()) placeBesideDock();
  else if (window.innerWidth <= NARROW_WINDOW) Object.assign(panel.style, CSS_PLACE);
  else placeBesideShell();
};
