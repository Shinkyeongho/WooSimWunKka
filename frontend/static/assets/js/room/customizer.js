/** 내 방 꾸미기 창. 고르는 동안은 임시 상태(draft)만 바꾸고, 저장하면 방에 남긴다. */
import { $, $$, setText } from "../core/dom.js";
import { page } from "../core/page.js";
import { savedRoom, saveRoom } from "./saved_room.js";
import { showRoom } from "./scene.js";
import { DEFAULT_SKIN, isSkinUnlocked } from "./skins.js";

const backdrop = $("#customizerBackdrop");
const toneElements = $$("[data-tone]"); // 색 버튼 세 개와, 지금 색을 가진 방(#sportsRoom)
const itemButtons = $$("[data-toggle-item], [data-special-item]");
const skinElements = () => $$("[data-character-skin]"); // 스킨 버튼과, 지금 스킨을 가진 방
let draft = savedRoom();

const itemOf = button => button.dataset.toggleItem || button.dataset.specialItem;
const isShown = key => draft.visible[key] !== false;

const showSkin = button => {
  const key = button.dataset.characterSkin;
  const unlocked = isSkinUnlocked(key);
  const equipped = draft.characterSkin === key;
  const level = `LV. ${button.dataset.unlockLevel}`;
  button.classList.toggle("is-locked", !unlocked);
  button.classList.toggle("is-selected", unlocked && equipped);
  button.setAttribute("aria-disabled", String(!unlocked));
  if (!unlocked) button.querySelector("small").textContent = `${level} LOCKED`;
  else button.querySelector("small").textContent = equipped ? "EQUIPPED" : level;
};

const showItemButton = button => {
  const shown = isShown(itemOf(button));
  button.classList.toggle("is-selected", shown);
  button.setAttribute("aria-disabled", "false");
  const status = button.querySelector("small");
  if (status) status.textContent = button.dataset.specialItem ? (shown ? "ON" : "OFF") : "UNLOCKED";
};

/** 임시 상태를 버튼과 방에 보여준다. */
export const refreshCustomizer = () => {
  toneElements.forEach(element => element.classList.toggle("is-selected", element.dataset.tone === draft.tone));
  itemButtons.forEach(showItemButton);
  skinElements().forEach(showSkin);
  showRoom(draft);
};

export const resetDraft = () => { draft = savedRoom(); };
export const takeOffDraftSkin = () => { draft.characterSkin = DEFAULT_SKIN; };

const setOpen = open => {
  backdrop.hidden = !open;
  document.body.style.overflow = open ? "hidden" : "";
};

const open = () => {
  resetDraft();
  refreshCustomizer();
  setOpen(true);
};

const cancel = () => {
  showRoom(savedRoom());
  setOpen(false);
};

const save = () => {
  saveRoom(draft);
  showRoom(draft);
  setText("#customizerSaveMessage", "저장했어요. 내 방에 바로 반영됐어요.");
  setTimeout(() => setOpen(false), 450);
};

const wireChoices = () => {
  toneElements.forEach(element => element.addEventListener("click", () => {
    draft.tone = element.dataset.tone;
    refreshCustomizer();
  }));
  itemButtons.forEach(button => button.addEventListener("click", () => {
    draft.visible[itemOf(button)] = !isShown(itemOf(button));
    refreshCustomizer();
  }));
  skinElements().forEach(button => button.addEventListener("click", () => {
    if (!isSkinUnlocked(button.dataset.characterSkin)) {
      setText("#customizerSaveMessage", `ROOM LV.${button.dataset.unlockLevel}에서 열리는 캐릭터예요.`);
      return;
    }
    draft.characterSkin = button.dataset.characterSkin;
    refreshCustomizer();
  }));
};

export const startCustomizer = () => {
  if (!page.room.canEdit) return;
  wireChoices();
  $("#openCustomizer").addEventListener("click", open);
  $("#closeCustomizer").addEventListener("click", cancel);
  $("#saveCustomizer").addEventListener("click", save);
  backdrop.addEventListener("click", event => {
    if (event.target === backdrop) cancel();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !backdrop.hidden) cancel();
  });
};
