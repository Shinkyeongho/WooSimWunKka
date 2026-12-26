/** 운동방 아래의 친구 한마디. */
import { $, escapeHtml } from "../core/dom.js";
import { postJson, requestJson } from "../core/http.js";
import { page } from "../core/page.js";
import { getTalks } from "../data/api.js";

const MAX_TALKS = 3;

const showTalks = talks => {
  $("#homeTalkList").innerHTML = talks.slice(0, MAX_TALKS).map(talk => `
      <div class="talk-row"><b>${escapeHtml(talk.author)}</b><span>${escapeHtml(talk.text)}</span><time>${escapeHtml(talk.time)}</time></div>
    `).join("");
};

export const loadTalks = async () => {
  if (page.room.isVisitor) return showTalks(getTalks());
  const notes = await requestJson("/api/friend-notes/").then(payload => payload.notes).catch(getTalks);
  return showTalks(notes);
};

export const startTalks = () => {
  $("#homeTalkForm").addEventListener("submit", event => {
    event.preventDefault();
    const input = $("#homeTalkInput");
    const text = input.value.trim();
    if (!page.room.canEdit || !text) return;
    postJson("/api/friend-notes/create/", { text })
      .then(() => { input.value = ""; loadTalks(); })
      .catch(() => {}); // 저장하지 못하면 쓴 글을 입력칸에 그대로 둔다.
  });
};
