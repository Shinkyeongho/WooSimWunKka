/** 내 친구 목록 카드. 카드를 누르면 친구의 운동방으로 간다. */
import { $, $$, escapeHtml } from "../core/dom.js";
import { requestJson } from "../core/http.js";

const list = $("#friendCards");
let friends = [];

export const isFriend = member => friends.some(friend => friend.id === member.id || friend.friend_code === member.friend_code);

const card = friend => `
      <article class="friend-card">
        <div class="friend-card-head">
          <span class="friend-mini-avatar" style="background:${escapeHtml(friend.color || "#e7dfd1")}">${escapeHtml(String(friend.nickname || "?").slice(0, 1))}</span>
          <div><h3>${escapeHtml(friend.nickname)}</h3><small>${escapeHtml(friend.region || "지역 미설정")}</small></div>
        </div>
        <p>${escapeHtml(friend.status || "운동 기다리는 중")}</p>
        <strong>${friend.calories ? `누적 ${Number(friend.calories)} kcal 🔥` : "운동 기다리는 중"}</strong>
      </article>
    `;

export const showFriends = rows => {
  friends = rows;
  $("#friendCount").textContent = `친구 ${friends.length}명`;
  list.innerHTML = friends.map(card).join("")
    || `<p class="friend-empty-copy">아직 친구가 없어요. 친구 코드로 첫 친구를 추가해보세요.</p>`;
  $$("#friendCards .friend-card").forEach((element, index) => {
    element.tabIndex = 0;
    element.setAttribute("role", "link");
    element.setAttribute("aria-label", `${friends[index].nickname}의 운동방 방문`);
  });
};

export const fetchFriends = async () => (await requestJson("/api/friends/")).friends;

const visit = element => {
  const friend = friends[[...list.children].indexOf(element)];
  // 서버에서 불러오지 못했을 때 보이는 예시 친구에게는 방이 없다.
  if (friend.id) window.location.assign(`/friends/visitor/${encodeURIComponent(friend.id)}/`);
};

export const startCards = () => {
  list.addEventListener("click", event => {
    const element = event.target.closest(".friend-card");
    if (element) visit(element);
  });
  list.addEventListener("keydown", event => {
    const element = event.target.closest(".friend-card");
    if (!element || (event.key !== "Enter" && event.key !== " ")) return;
    event.preventDefault();
    visit(element);
  });
};
