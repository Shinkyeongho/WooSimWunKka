/** AI 코치 대화창: 열고 닫기, 질문 보내기, 새로 시작하기. */
import { $, $$ } from "../core/dom.js";
import { ApiError, postJson } from "../core/http.js";
import { page } from "../core/page.js";
import { getProfile } from "../data/api.js";
import { keepDockVisible, startDock, wasJustDragged } from "./dock.js";
import { changePose, restartPoses, setPose } from "./mascot.js";
import { addMessage, addTyping, clearMessages } from "./messages.js";
import { placePanel } from "./panel_layout.js";
import { hideTeaser, showTeaser } from "./teaser.js";

const MAX_MESSAGE_LENGTH = 600;
const MAX_INPUT_HEIGHT = 82;
const REJECTED = "지금 연결이 조금 불안해. 잠시 후 다시 말 걸어줘!";
const DISCONNECTED = "서버 연결을 확인해줘. 연결되면 바로 다시 얘기하자!";

const panel = $("#usimChatPanel");
const launcher = $("#usimChatLauncher");
const input = $("#usimChatInput");
const sendButton = $("#usimChatSend");
let busy = false;
let greeted = false;

const say = (role, text, recommendations) => {
  addMessage(role, text, recommendations);
  changePose(role);
  if (role === "assistant" && panel.hidden) showTeaser(text, 5000);
};

const greet = () => {
  if (greeted) return;
  greeted = true;
  const hello = page.member.nickname ? `${page.member.nickname}님, 안녕!` : "안녕! 나는 우심이야.";
  say("assistant", `${hello} 오늘 운동이나 운동 방법이 궁금하면 편하게 물어봐.`);
};

const setOpen = open => {
  panel.hidden = !open;
  document.body.classList.toggle("usim-chat-open", open);
  launcher.setAttribute("aria-expanded", String(open));
};

const openPanel = () => {
  hideTeaser();
  setOpen(true);
  requestAnimationFrame(placePanel);
  greet();
  setTimeout(() => input.focus(), 50);
};

const closePanel = () => {
  setOpen(false);
  showTeaser("필요하면 다시 말 걸어줘!", 3200);
  launcher.focus();
};

const ask = async message => {
  const typing = addTyping();
  setPose("tie");
  try {
    const answer = await postJson("/api/chatbot/", { message, profile: getProfile() }, { tolerant: true, failure: REJECTED });
    typing.remove();
    say("assistant", answer.reply || "답변을 만들지 못했어.", answer.recommendations);
  } catch (error) {
    typing.remove();
    say("assistant", error instanceof ApiError ? error.message : DISCONNECTED);
  }
};

const send = async raw => {
  const text = String(raw || "").trim();
  if (!text || busy) return;
  if (text.length > MAX_MESSAGE_LENGTH) {
    say("assistant", `메시지는 ${MAX_MESSAGE_LENGTH}자 이하로 보내줘!`);
    return;
  }
  busy = true;
  input.value = "";
  input.style.height = "auto";
  sendButton.disabled = true;
  say("user", text);
  await ask(text);
  busy = false;
  sendButton.disabled = false;
  input.focus();
};

const restart = async () => {
  if (busy) return;
  // 서버의 대화 기록을 지우지 못해도 화면은 새로 시작한다.
  await postJson("/api/chatbot/clear/").catch(() => {});
  clearMessages();
  restartPoses();
  greeted = false;
  greet();
};

const wireLauncher = () => {
  launcher.addEventListener("click", () => {
    if (wasJustDragged()) return;
    if (panel.hidden) openPanel();
    else closePanel();
  });
  $("#usimChatPrompt").addEventListener("click", openPanel);
  $("#usimChatPrompt").addEventListener("keydown", event => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    openPanel();
  });
  $("#usimChatPromptClose").addEventListener("click", event => {
    event.stopPropagation();
    hideTeaser();
  });
  $("#usimChatClose").addEventListener("click", closePanel);
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !panel.hidden) closePanel();
  });
};

const wireForm = () => {
  const form = $("#usimChatForm");
  form.addEventListener("submit", event => {
    event.preventDefault();
    send(input.value);
  });
  input.addEventListener("keydown", event => {
    if (event.key !== "Enter" || event.shiftKey) return;
    event.preventDefault();
    form.requestSubmit();
  });
  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = `${Math.min(MAX_INPUT_HEIGHT, input.scrollHeight)}px`;
  });
  $$(".usim-chat-chip").forEach(chip => chip.addEventListener("click", () => send(chip.dataset.message)));
  $("#usimChatClear").addEventListener("click", restart);
};

export const startCoach = () => {
  startDock(placePanel);
  wireLauncher();
  wireForm();
  window.addEventListener("resize", () => {
    keepDockVisible();
    placePanel();
  });
  setPose("wave");
  setTimeout(() => showTeaser("오늘 운동, 나한테 물어볼래?", 5200), 650);
};
