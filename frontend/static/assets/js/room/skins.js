/** 캐릭터 스킨. 종류와 해금 레벨은 서버의 room/skins.py 표가 그린 꾸미기 창 버튼에서 읽는다. */
import { $, $$ } from "../core/dom.js";
import { getProfile } from "../data/api.js";
import { avatarSource } from "../shell/avatar.js";
import { currentLevel } from "./progress.js";

export const DEFAULT_SKIN = "default";

const SKINS = Object.fromEntries($$("[data-character-skin]").map(button => [
  button.dataset.characterSkin,
  { level: Number(button.dataset.unlockLevel), src: button.querySelector("img").getAttribute("src") },
]));

export const isSkin = key => Object.hasOwn(SKINS, key);
export const isSkinUnlocked = key => currentLevel().level >= SKINS[key].level;

/** 레벨이 모자라면 기본 캐릭터를 입힌다. 실제로 입힌 스킨을 돌려준다. */
export const wearSkin = key => {
  const image = $("#roomCharacterImage");
  const worn = isSkinUnlocked(key) ? key : DEFAULT_SKIN;
  image.src = worn === DEFAULT_SKIN ? avatarSource(image, getProfile().avatar_gender) : SKINS[worn].src;
  image.dataset.skin = worn;
  return worn;
};
