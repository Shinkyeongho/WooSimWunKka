/** 친구 코드로 프로필을 찾아 보고, 친구 요청을 보낸다. */
import { $, escapeHtml } from "../core/dom.js";
import { postJson, requestJson } from "../core/http.js";
import { page } from "../core/page.js";
import { moodOf, sportLabel } from "../data/labels.js";
import { isFriend, showFriends } from "./cards.js";
import { tell, tellAbout } from "./feedback.js";

const frame = $("#friendLookupFrame");
const codeInput = $("#friendCodeInput");
const lookupButton = $("#friendLookupButton");
const addButton = $("#friendAddButton");
let found = null;

const setAddButton = (label, disabled) => {
  addButton.disabled = disabled;
  addButton.querySelector("span").textContent = label;
};

const forgetFound = () => {
  found = null;
  setAddButton("ADD CREW", true);
};

const showEmpty = message => {
  forgetFound();
  frame.className = "friend-profile-frame is-empty";
  frame.innerHTML = `<div class="friend-frame-empty"><span aria-hidden="true">⌕</span><strong>친구 프로필 미리보기</strong><p>${escapeHtml(message)}</p></div>`;
};

const poseImage = pose => frame.dataset[`avatar${pose.charAt(0).toUpperCase()}${pose.slice(1)}`] || frame.dataset.avatarMain;

const profileFrame = (friend, alreadyFriend) => {
  const mood = moodOf(friend.mood);
  const sports = friend.preferred_sports.map(sportLabel).join(" · ");
  return `
      <div class="friend-frame-mat">
        <div class="friend-frame-photo"><img src="${escapeHtml(poseImage(friend.pose))}" alt="${escapeHtml(friend.nickname)} 프로필 캐릭터"></div>
        <div class="friend-frame-copy">
          <div class="friend-frame-heading"><div><small>FRIEND PROFILE</small><h3>${escapeHtml(friend.nickname)}</h3></div><span>${mood.code} · ${mood.label}</span></div>
          <p class="friend-frame-message">“${escapeHtml(friend.message)}”</p>
          <dl><div><dt>CODE</dt><dd>${escapeHtml(friend.friend_code)}</dd></div><div><dt>HOME</dt><dd>${escapeHtml(friend.region)}</dd></div><div><dt>SPORT</dt><dd>${escapeHtml(sports)}</dd></div><div><dt>NOW</dt><dd>${escapeHtml(friend.status)}</dd></div></dl>
          <div class="friend-frame-bottom"><span>${friend.calories ? `누적 ${Number(friend.calories)} kcal` : "오늘 운동 기록 전"}</span><b>${alreadyFriend ? "MY CREW" : "READY TO ADD"}</b></div>
        </div>
      </div>`;
};

const showProfile = friend => {
  const alreadyFriend = isFriend(friend);
  found = friend;
  frame.className = "friend-profile-frame has-profile";
  frame.innerHTML = profileFrame(friend, alreadyFriend);
  setAddButton(alreadyFriend ? "이미 친구" : "ADD CREW", page.isGuest || alreadyFriend);
  tellAbout(friend.nickname, alreadyFriend
    ? "님은 이미 운동 친구예요."
    : "님의 프로필을 찾았어요. 추가하려면 ADD CREW를 눌러주세요.");
};

const lookup = async () => {
  const code = codeInput.value.trim();
  if (!code) {
    tell("친구 코드 또는 아이디를 입력해주세요.");
    showEmpty("친구 코드 또는 아이디를 입력한 뒤 조회 버튼을 눌러주세요.");
    return;
  }
  lookupButton.disabled = true;
  try {
    showProfile((await requestJson(`/api/friends/lookup/?code=${encodeURIComponent(code)}`)).friend);
  } catch (error) {
    tell(error.message);
    showEmpty(error.status === 404 ? "등록되지 않은 친구 코드 또는 아이디예요. 다시 확인해주세요." : error.message);
  }
  lookupButton.disabled = false;
};

const sendRequest = async friend => {
  addButton.disabled = true;
  try {
    await postJson("/api/friends/add/", { friend_code: friend.friend_code });
    showProfile(friend);
    addButton.disabled = true;
    tellAbout(friend.nickname, "님에게 친구 요청을 보냈어요. 상대가 승인하면 친구 목록에 보여요.");
  } catch (error) {
    if (error.payload?.friends) showFriends(error.payload.friends);
    showProfile(friend);
    tell(error.message);
  }
};

export const startAddFriend = () => {
  showEmpty("코드를 조회하면 친구의 프로필이 이 액자 안에 나타나요.");
  lookupButton.addEventListener("click", lookup);
  codeInput.addEventListener("input", forgetFound);
  codeInput.addEventListener("keydown", event => {
    if (event.key !== "Enter") return;
    event.preventDefault();
    lookup();
  });
  $("#friendAddForm").addEventListener("submit", async event => {
    event.preventDefault();
    if (page.isGuest) return;
    if (!found) await lookup();
    if (found) sendRequest(found);
  });
};
