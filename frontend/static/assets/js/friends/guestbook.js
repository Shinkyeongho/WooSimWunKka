/** 친구들과 나누는 한마디. */
import { $, escapeHtml } from "../core/dom.js";
import { postJson, requestJson } from "../core/http.js";
import { page } from "../core/page.js";
import { tell } from "./feedback.js";

const row = note => `
      <div class="guestbook-row"><b>${escapeHtml(note.author)}</b><span>${escapeHtml(note.text)}</span><time>${escapeHtml(note.time)}</time></div>
    `;

export const showNotes = notes => {
  $("#guestbookList").innerHTML = notes.map(row).join("")
    || `<p class="friend-empty-copy">친구들과 나눈 운동 한마디가 여기에 보여요.</p>`;
};

export const fetchNotes = async () => (await requestJson("/api/friend-notes/")).notes;

const post = async (input, button) => {
  const text = input.value.trim();
  if (!text) return;
  button.disabled = true;
  try {
    await postJson("/api/friend-notes/create/", { text });
    input.value = "";
    showNotes(await fetchNotes());
  } catch (error) {
    tell(error.message);
  }
  button.disabled = false;
};

export const startGuestbook = () => {
  $("#guestbookForm").addEventListener("submit", event => {
    event.preventDefault();
    if (!page.isGuest) post($("#guestbookInput"), event.currentTarget.querySelector("button"));
  });
};
