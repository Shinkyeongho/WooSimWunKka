/** 친구 추가 칸 아래에 보이는 안내 문구. */
import { $, escapeHtml } from "../core/dom.js";

const feedback = $("#friendAddFeedback");

export const tell = message => { feedback.textContent = message; };
export const tellAbout = (nickname, message) => { feedback.innerHTML = `<b>${escapeHtml(nickname)}</b>${message}`; };
