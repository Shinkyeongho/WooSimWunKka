/** 받은 친구 요청을 보고 승인하거나 거절한다. */
import { $, escapeHtml } from "../core/dom.js";
import { postJson, requestJson } from "../core/http.js";
import { page } from "../core/page.js";
import { fetchFriends, showFriends } from "./cards.js";
import { tell } from "./feedback.js";

const modal = $("#friendRequestModal");
const list = $("#friendRequestList");
const openButton = $("#friendRequestsButton");

const row = request => `
      <div class="friend-request-row">
        <div class="friend-request-copy"><strong>${escapeHtml(request.nickname)}</strong><small>${escapeHtml(request.region || "지역 미설정")} · ${escapeHtml(request.created_at || "")}</small></div>
        <div class="friend-request-actions"><button class="accept" data-request-action="accept" data-request-id="${request.id}">승인</button><button class="decline" data-request-action="decline" data-request-id="${request.id}">거절</button></div>
      </div>
    `;

export const showRequests = requests => {
  $("#friendRequestCount").textContent = String(requests.length);
  openButton.hidden = requests.length === 0;
  list.innerHTML = requests.map(row).join("") || `<div class="friend-request-empty">새로운 친구 요청이 없어요.</div>`;
};

export const fetchRequests = async () => (await requestJson("/api/friend-requests/")).requests;

const reloadRequests = async () => showRequests(await fetchRequests().catch(() => []));

const answer = async button => {
  const { requestId, requestAction } = button.dataset;
  button.disabled = true;
  try {
    await postJson("/api/friend-requests/respond/", { request_id: requestId, action: requestAction });
    showFriends(await fetchFriends());
    await reloadRequests();
  } catch (error) {
    tell(error.message);
    button.disabled = false;
  }
};

export const startRequests = () => {
  const close = () => { modal.hidden = true; };
  $("#closeFriendRequestModal").addEventListener("click", close);
  modal.addEventListener("click", event => { if (event.target === modal) close(); });
  if (page.isGuest) return;
  openButton.addEventListener("click", async () => {
    await reloadRequests();
    modal.hidden = false;
  });
  list.addEventListener("click", event => {
    const button = event.target.closest("[data-request-action]");
    if (button) answer(button);
  });
};
