/** 방 화면에 색, 캐릭터, 소품을 보여준다. */
import { $, $$ } from "../core/dom.js";
import { wearSkin } from "./skins.js";

export const roomItems = $$("[data-room-item]");

export const isHidden = item => item.classList.contains("is-room-hidden");

export const showRoom = ({ tone, characterSkin, visible }) => {
  const room = $("#sportsRoom");
  room.dataset.tone = tone;
  room.dataset.characterSkin = wearSkin(characterSkin);
  roomItems.forEach(item => {
    const key = item.dataset.roomItem;
    // 캐릭터는 방의 기본 구성 요소라서, 예전 계정에 숨김으로 저장돼 있어도 항상 보여준다.
    item.classList.toggle("is-room-hidden", key !== "character" && visible[key] === false);
  });
};
