/** 레벨에 따라 자라는 우심이 그림과, 프로필 화면에서 디자인을 고르는 창. */
import { $, $$, setText } from "../core/dom.js";
import { ApiError, postJson, requestJson } from "../core/http.js";

const CHARACTER_URL = "/api/dragon-character/";
const modal = $("#dragonPickerModal"); // 프로필 화면에만 있다

const showMascots = character => {
  [$("#usimChatMascot"), $("#usimChatPanelMascot")].forEach(image => {
    image.src = character.image_url;
    image.dataset.dragonSrc = character.image_url;
    image.alt = `우심이 ${character.stage_label}`;
  });
  setText("#usimChatLevel", `Lv.${character.level} · ${character.stage_label}`);
  setText("#usimChatStage", `Lv.${character.level} · ${character.stage_label}`);
};

const stageCard = (stage, current) => `
      <div class="dragon-stage-card ${current ? "is-current" : ""}">
        <img src="${stage.image_url}" alt="${stage.label}">
        <span>Lv.${stage.min_level} · ${stage.label}</span>
      </div>`;

const lockedReason = (option, selectable) => {
  if (!option.locked) return "선택 가능 · 무료";
  if (!selectable) return `Lv.${option.required_level}부터 선택`;
  return `잠금 · ${option.price ? `${option.price.toLocaleString()}원` : "무료"}`;
};

const designCard = (option, selectable) => `
      <button type="button" class="dragon-design-card ${option.selected ? "is-selected" : ""} ${option.locked ? "is-locked" : ""}" data-dragon-design="${option.key}" ${option.locked ? "disabled" : ""}>
        <span class="dragon-design-media"><img src="${option.image_url}" alt="${option.label}"></span>
        <strong>${option.label}</strong><small>${lockedReason(option, selectable)}</small>
      </button>`;

const showPicker = character => {
  const selectable = character.selection_available;
  $("#dragonStageStrip").innerHTML = character.stage_images
    .map(stage => stageCard(stage, stage.key === character.image_key)).join("");
  $("#dragonDesignGrid").innerHTML = character.options.map(option => designCard(option, selectable)).join("");
  setText("#dragonPickerHelp", selectable
    ? "최종 우심이 디자인을 모두 무료로 선택할 수 있어요."
    : `현재 Lv.${character.level} · Lv.${character.options[0].required_level}부터 최종 우심이 디자인을 선택할 수 있어요.`);
};

const show = character => {
  showMascots(character);
  if (modal) showPicker(character);
};

const setOpen = open => {
  modal.hidden = !open;
  document.body.classList.toggle("dragon-picker-open", open);
  $("#dragonPickerOpen").setAttribute("aria-expanded", String(open));
};

const save = async design => {
  setText("#dragonPickerMessage", "우심이 정보를 저장하고 있어요...");
  try {
    show(await postJson(CHARACTER_URL, { design }, { tolerant: true, failure: "현재는 선택할 수 없는 우심이예요." }));
    setText("#dragonPickerMessage", "우심이를 변경했어요.");
    setTimeout(() => setOpen(false), 450);
  } catch (error) {
    setText("#dragonPickerMessage", error instanceof ApiError
      ? error.message
      : "저장에 실패했어요. 기존 우심이는 그대로 유지됩니다.");
  }
};

const wirePicker = () => {
  $("#dragonPickerOpen").addEventListener("click", () => setOpen(true));
  $$("[data-dragon-close]").forEach(button => button.addEventListener("click", () => setOpen(false)));
  $("#dragonDesignGrid").addEventListener("click", event => {
    const button = event.target.closest("[data-dragon-design]");
    if (button) save(button.dataset.dragonDesign);
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !modal.hidden) setOpen(false);
  });
};

export const startDragon = () => {
  if (modal) wirePicker();
  // 불러오지 못하면 기본 캐릭터 그림을 그대로 둔다.
  requestJson(CHARACTER_URL).then(show).catch(() => {});
};
