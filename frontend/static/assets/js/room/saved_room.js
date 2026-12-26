/** 저장한 방: 꾸미기 상태(색, 캐릭터, 보이는 소품)와 소품 위치. 브라우저와 서버에 함께 저장한다. */
import { postJson, requestJson } from "../core/http.js";
import { page } from "../core/page.js";
import { copyOf, readObject, writeJson } from "../core/storage.js";
import { DEFAULT_VISIBLE } from "./items.js";
import { DEFAULT_SKIN, isSkin } from "./skins.js";

const { ownerId, isVisitor, canEdit } = page.room;
const STATE_KEY = `usimunkka.v1.room.state.${ownerId}.v93`;
const LAYOUT_KEY = `usimunkka.v1.room.layout.${ownerId}.v93`;
const ROOM_URL = "/api/room-state/";
const TONES = ["cream", "sage", "blue"];

const normalize = state => ({
  tone: TONES.includes(state.tone) ? state.tone : TONES[0],
  characterSkin: isSkin(state.characterSkin) ? state.characterSkin : DEFAULT_SKIN,
  visible: { ...DEFAULT_VISIBLE, ...state.visible },
});

let state = normalize(readObject(STATE_KEY));

/** 저장된 상태의 복사본. 꾸미는 중에 바꿔도 저장 전까지 원래 값이 남는다. */
export const savedRoom = () => copyOf(state);
export const savedLayout = () => readObject(LAYOUT_KEY);

const sendToServer = () => {
  if (!canEdit) return;
  // 서버에 저장하지 못해도 이 브라우저에는 남아 있다.
  postJson(ROOM_URL, { state, layout: savedLayout() }).catch(() => {});
};

export const saveRoom = room => {
  state = copyOf(room);
  writeJson(STATE_KEY, state);
  sendToServer();
};

export const saveLayout = layout => {
  writeJson(LAYOUT_KEY, layout);
  sendToServer();
};

export const forgetLayout = () => localStorage.removeItem(LAYOUT_KEY);

/** 레벨을 초기화하면 스킨도 기본 캐릭터로 돌아간다. */
export const forgetRoom = () => {
  state.characterSkin = DEFAULT_SKIN;
  localStorage.removeItem(STATE_KEY);
};

/** 서버에 저장된 방을 불러온다. 서버에 아직 없으면 이 브라우저의 방을 올린다. */
export const loadRoom = async () => {
  try {
    const saved = await requestJson(isVisitor ? `${ROOM_URL}${encodeURIComponent(ownerId)}/` : ROOM_URL);
    const hasState = Object.keys(saved.state).length > 0;
    const hasLayout = Object.keys(saved.layout).length > 0;
    if (hasState) state = normalize(saved.state);
    if (hasLayout) writeJson(LAYOUT_KEY, saved.layout);
    if (!hasState || !hasLayout) sendToServer();
  } catch (_) { /* 불러오지 못하면 이 브라우저에 저장된 방을 보여준다 */ }
};
