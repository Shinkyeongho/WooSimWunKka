/** 대화 말풍선 그리기. */
import { $, escapeHtml } from "../core/dom.js";

const MAX_CARDS = 2;
const list = $("#usimChatMessages");

/** AI 답변은 먼저 태그를 막고, 굵은 글씨와 줄바꿈만 살린다. */
const formatReply = text => escapeHtml(text)
  .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
  .replace(/\n/g, "<br>");

const element = (tag, className, text) => {
  const created = document.createElement(tag);
  if (className) created.className = className;
  if (text !== undefined) created.textContent = text;
  return created;
};

const recommendationCard = item => {
  const card = element("div", "usim-chat-rec");
  const top = element("div", "usim-chat-rec-top");
  top.append(element("b", "", item.name || "추천 시설"), element("span", "", item.score ? `${item.score}점` : "추천"));
  const travel = item.travel_time === "확인 필요" ? "이동시간 확인 필요" : `이동 약 ${item.travel_time}분`;
  const reason = item.reasons?.length ? ` · ${item.reasons[0]}` : "";
  card.append(top, element("small", "", `${travel}${reason}`));
  return card;
};

const addRow = (role, bubble) => {
  const row = element("div", `usim-chat-row ${role}`);
  row.append(bubble);
  list.append(row);
  requestAnimationFrame(() => { list.scrollTop = list.scrollHeight; });
  return row;
};

export const addMessage = (role, text, recommendations = []) => {
  const bubble = element("div", "usim-chat-bubble");
  if (role === "assistant") bubble.innerHTML = formatReply(text);
  else bubble.textContent = text;
  if (recommendations.length) {
    const cards = element("div", "usim-chat-rec-list");
    cards.append(...recommendations.slice(0, MAX_CARDS).map(recommendationCard));
    bubble.append(cards);
  }
  addRow(role, bubble);
};

/** 답을 기다리는 동안 보이는 점 세 개. 답이 오면 돌려받은 줄을 지운다. */
export const addTyping = () => {
  const bubble = element("div", "usim-chat-bubble");
  bubble.innerHTML = '<span class="usim-chat-typing"><i></i><i></i><i></i></span>';
  const row = addRow("assistant", bubble);
  row.dataset.typing = "1";
  return row;
};

export const clearMessages = () => list.replaceChildren();
