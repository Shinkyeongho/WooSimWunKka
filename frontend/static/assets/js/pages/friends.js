/** 친구 화면: 친구 추가, 친구 목록, 받은 요청, 한마디. */
import { $ } from "../core/dom.js";
import { page } from "../core/page.js";
import { getFriends, getProfile, getTalks } from "../data/api.js";
import { startAddFriend } from "../friends/add_friend.js";
import { fetchFriends, showFriends, startCards } from "../friends/cards.js";
import { tell } from "../friends/feedback.js";
import { fetchNotes, showNotes, startGuestbook } from "../friends/guestbook.js";
import { fetchRequests, showRequests, startRequests } from "../friends/requests.js";

const load = async () => {
  try {
    const [friends, notes, requests] = await Promise.all([fetchFriends(), fetchNotes(), fetchRequests()]);
    showFriends(friends);
    showNotes(notes);
    showRequests(requests);
  } catch (error) {
    showFriends(getFriends());
    showNotes(getTalks());
    tell("친구 데이터를 불러오지 못했어요. 잠시 후 다시 시도해주세요.");
    console.error("friend page API error", error);
  }
};

$("#myFriendCode").textContent = page.member.friendCode || getProfile().friend_code;
startCards();
startRequests();
startGuestbook();
startAddFriend();
load();
