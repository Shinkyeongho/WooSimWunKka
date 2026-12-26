/** 회원가입 화면: 닉네임 중복 확인과 비밀번호 일치 확인. */
import { $ } from "../core/dom.js";

const nickname = $("#nickname");
const password = $("#password");
const passwordConfirm = $("#passwordConfirm");
let nicknameChecked = false;

const say = (selector, text, state = "") => {
  const message = $(selector);
  message.textContent = text;
  message.className = `field-message${state && ` is-${state}`}`;
};
const sayNickname = (text, state) => say("#nicknameMessage", text, state);

const checkNickname = async () => {
  const value = nickname.value.trim();
  if (!value) {
    sayNickname("닉네임을 입력해주세요.", "error");
    return;
  }
  const response = await fetch(`/api/check-member-nickname/?nickname=${encodeURIComponent(value)}`);
  nicknameChecked = (await response.json()).available;
  if (nicknameChecked) sayNickname("사용 가능한 닉네임입니다.", "ok");
  else sayNickname("이미 사용 중인 닉네임입니다.", "error");
};

const checkPasswords = () => {
  const same = passwordConfirm.value && password.value === passwordConfirm.value;
  if (same) say("#passwordMessage", "비밀번호가 일치합니다.", "ok");
  else say("#passwordMessage", "비밀번호를 다시 확인해주세요.", "error");
};

$("#checkNicknameButton").addEventListener("click", checkNickname);
nickname.addEventListener("input", () => {
  nicknameChecked = false;
  sayNickname("닉네임 중복 확인이 필요합니다.");
});
password.addEventListener("input", checkPasswords);
passwordConfirm.addEventListener("input", checkPasswords);
$("#signupForm").addEventListener("submit", event => {
  if (nicknameChecked) return;
  event.preventDefault();
  sayNickname("닉네임 중복 확인을 먼저 해주세요.", "error");
});
