/** 대화창이 닫혀 있을 때 우심이 옆에 잠깐 보이는 말풍선. */
import { $ } from "../core/dom.js";

const MAX_LENGTH = 54;
const teaser = $("#usimChatPrompt");
let timer = null;

const shorten = value => {
  const text = String(value || "").replace(/\s+/g, " ").trim();
  return text.length > MAX_LENGTH ? `${text.slice(0, MAX_LENGTH - 1)}…` : text;
};

export const hideTeaser = () => {
  clearTimeout(timer);
  teaser.classList.remove("is-visible");
};

export const showTeaser = (text, duration) => {
  teaser.querySelector(".usim-chat-bubble-copy").textContent = shorten(text) || "오늘 운동, 나한테 물어볼래?";
  teaser.classList.add("is-visible");
  clearTimeout(timer);
  timer = setTimeout(hideTeaser, duration);
};
