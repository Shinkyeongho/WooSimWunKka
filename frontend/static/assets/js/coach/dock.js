/** 우심이를 끌어서 옮기고 그 자리를 기억한다. */
import { $ } from "../core/dom.js";
import { readObject, rememberJson } from "../core/storage.js";

const POSITION_KEY = "usim_chat_dock_position_v1";
const MARGIN = 4;
const MIN_DRAG_DISTANCE = 5;
const dock = $("#usimChatDock");
const launcher = $("#usimChatLauncher");
let drag = null;
let justDragged = false;

export const isDockMoved = () => dock.dataset.moved === "1";

const insideWindow = (value, windowSize, dockSize) => Math.min(Math.max(MARGIN, value), Math.max(MARGIN, windowSize - dockSize - MARGIN));

const placeDock = (left, top) => {
  const position = {
    left: insideWindow(left, window.innerWidth, dock.offsetWidth),
    top: insideWindow(top, window.innerHeight, dock.offsetHeight),
  };
  dock.style.left = `${Math.round(position.left)}px`;
  dock.style.top = `${Math.round(position.top)}px`;
  dock.style.right = "auto";
  dock.style.bottom = "auto";
  dock.dataset.moved = "1";
  return position;
};

const moveDock = (left, top) => rememberJson(POSITION_KEY, placeDock(left, top));

/** 창 크기가 바뀌어도 화면 밖으로 나가지 않게 한다. */
export const keepDockVisible = () => {
  if (!isDockMoved()) return;
  const rect = dock.getBoundingClientRect();
  moveDock(rect.left, rect.top);
};

/** 끌고 난 직후의 클릭은 대화창을 여는 클릭이 아니다. 한 번만 true를 돌려준다. */
export const wasJustDragged = () => {
  const dragged = justDragged;
  justDragged = false;
  return dragged;
};

export const startDock = onMove => {
  const saved = readObject(POSITION_KEY);
  if (Number.isFinite(saved.left) && Number.isFinite(saved.top)) placeDock(saved.left, saved.top);

  launcher.addEventListener("pointerdown", event => {
    if (event.button !== 0) return;
    const { left, top } = dock.getBoundingClientRect();
    drag = { pointerId: event.pointerId, startX: event.clientX, startY: event.clientY, left, top, moved: false };
    dock.classList.add("is-dragging");
    launcher.setPointerCapture(event.pointerId);
    event.preventDefault();
  });
  launcher.addEventListener("pointermove", event => {
    if (event.pointerId !== drag?.pointerId) return;
    const dx = event.clientX - drag.startX;
    const dy = event.clientY - drag.startY;
    if (!drag.moved && Math.hypot(dx, dy) < MIN_DRAG_DISTANCE) return;
    drag.moved = true;
    moveDock(drag.left + dx, drag.top + dy);
    onMove();
    event.preventDefault();
  });
  const endDrag = event => {
    if (event.pointerId !== drag?.pointerId) return;
    justDragged = drag.moved;
    launcher.releasePointerCapture(event.pointerId);
    dock.classList.remove("is-dragging");
    drag = null;
  };
  launcher.addEventListener("pointerup", endDrag);
  launcher.addEventListener("pointercancel", endDrag);
};
