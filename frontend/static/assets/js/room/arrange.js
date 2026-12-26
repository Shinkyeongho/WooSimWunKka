/** 소품을 끌거나 방향키로 옮긴다. 위치는 방 크기에 대한 비율(%)로 저장한다. */
import { $ } from "../core/dom.js";
import { page } from "../core/page.js";
import { forgetLayout, saveLayout, savedLayout } from "./saved_room.js";
import { isHidden, roomItems } from "./scene.js";

const ARROWS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
const STEP = 1;
const SHIFT_STEP = 3;
const scene = $("#roomScene");
let drag = null;

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const defaultPosition = ({ dataset }) => ({ x: Number(dataset.defaultX), y: Number(dataset.defaultY) });
const positionOf = ({ dataset }) => ({ x: Number(dataset.x ?? dataset.defaultX), y: Number(dataset.y ?? dataset.defaultY) });

const place = (item, { x, y }) => {
  const { minX = 5, maxX = 95, minY, maxY } = item.dataset;
  item.dataset.x = clamp(x, Number(minX), Number(maxX));
  item.dataset.y = clamp(y, Number(minY), Number(maxY));
  item.style.left = `${item.dataset.x}%`;
  item.style.top = `${item.dataset.y}%`;
};

const savePositions = () => saveLayout(Object.fromEntries(roomItems.map(item => [item.dataset.roomItem, positionOf(item)])));

const percentInScene = (x, y) => {
  const rect = scene.getBoundingClientRect();
  return { x: ((x - rect.left) / rect.width) * 100, y: ((y - rect.top) / rect.height) * 100 };
};

const startDrag = (item, event) => {
  if (isHidden(item) || event.button !== 0) return;
  const rect = item.getBoundingClientRect();
  const pointer = percentInScene(event.clientX, event.clientY);
  const center = percentInScene(rect.left + rect.width / 2, rect.top + rect.height / 2);
  drag = { item, offsetX: pointer.x - center.x, offsetY: pointer.y - center.y };
  item.classList.add("is-dragging");
  item.setPointerCapture(event.pointerId);
  event.preventDefault();
};

const moveDrag = (item, event) => {
  if (drag?.item !== item) return;
  const pointer = percentInScene(event.clientX, event.clientY);
  place(item, { x: pointer.x - drag.offsetX, y: pointer.y - drag.offsetY });
};

const endDrag = (item, event) => {
  if (drag?.item !== item) return;
  item.classList.remove("is-dragging");
  item.releasePointerCapture(event.pointerId);
  drag = null;
  savePositions();
};

const moveByKey = (item, event) => {
  const direction = ARROWS[event.key];
  if (isHidden(item) || !direction) return;
  event.preventDefault();
  const step = event.shiftKey ? SHIFT_STEP : STEP;
  const { x, y } = positionOf(item);
  place(item, { x: x + direction[0] * step, y: y + direction[1] * step });
  savePositions();
};

export const restorePositions = () => {
  const layout = savedLayout();
  roomItems.forEach(item => {
    const saved = layout[item.dataset.roomItem];
    const standard = defaultPosition(item);
    place(item, { x: saved?.x ?? standard.x, y: saved?.y ?? standard.y });
  });
};

export const startArranging = () => {
  if (!page.room.canEdit) return;
  roomItems.forEach(item => {
    item.addEventListener("pointerdown", event => startDrag(item, event));
    item.addEventListener("pointermove", event => moveDrag(item, event));
    item.addEventListener("pointerup", event => endDrag(item, event));
    item.addEventListener("pointercancel", event => endDrag(item, event));
    item.addEventListener("keydown", event => moveByKey(item, event));
  });
  $("#resetRoomLayout").addEventListener("click", () => {
    roomItems.forEach(item => place(item, defaultPosition(item)));
    forgetLayout();
  });
};
