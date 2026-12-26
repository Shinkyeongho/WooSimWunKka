/** 프로필 수정 화면. */
import { $, $$, setText } from "../core/dom.js";
import { page } from "../core/page.js";
import { getProfile, saveProfile } from "../data/api.js";
import { moodOf } from "../data/labels.js";
import { avatarSource } from "../shell/avatar.js";

const GENDER = 'input[name="avatarGender"]';
const MOOD = '#moodPicker input[name="profileMood"]';
const SPORT = "#profileSportChecks input";
/** 입력칸과 프로필 항목의 짝. 화면을 채울 때와 저장할 때 함께 쓴다. */
const FIELDS = {
  "#nicknameInput": "nickname",
  "#messageInput": "message",
  "#moodNoteInput": "mood_note",
  "#profileProvince": "province",
  "#profileDistrict": "district",
  "#profileNeighborhood": "neighborhood",
  "#profileTransport": "transport",
  "#profileTravelMinutes": "max_travel_minutes",
};
const profile = getProfile();
const hasOwnPicture = Boolean(profile.image_url || profile.profile_image || profile.image);

const showGender = gender => {
  $$("img[data-female-src][data-male-src]").forEach(image => {
    if (image.id !== "profileAvatarImage" || !hasOwnPicture) image.src = avatarSource(image, gender);
  });
};

const showMood = key => {
  const mood = moodOf(key);
  setText("#moodPreviewCode", mood.code);
  setText("#moodPreviewLabel", mood.label);
};

/** 저장된 값을 골라 두고, 바꿀 때마다 미리 보여준다. */
const startChoices = (selector, value, preview) => {
  $$(selector).forEach(input => {
    input.checked = input.value === value;
    input.addEventListener("change", () => preview(input.value));
  });
  preview(value);
};

const fillForm = () => {
  Object.entries(FIELDS).forEach(([selector, key]) => { $(selector).value = profile[key]; });
  $("#friendCodeText").textContent = profile.friend_code;
  startChoices(GENDER, profile.avatar_gender, showGender);
  startChoices(MOOD, profile.mood, showMood);
  $$(SPORT).forEach(input => { input.checked = profile.preferred_sports.includes(input.value); });
};

const formValues = () => ({
  ...Object.fromEntries(Object.entries(FIELDS).map(([selector, key]) => [key, $(selector).value.trim()])),
  avatar_gender: $(`${GENDER}:checked`).value,
  mood: $(`${MOOD}:checked`).value,
  preferred_sports: $$(`${SPORT}:checked`).map(input => input.value),
});

const lockForm = () => {
  $$("#profileForm input, #profileForm select, #profileForm button").forEach(control => { control.disabled = true; });
  setText("#profileSaveMessage", "게스트 모드에서는 프로필을 보기만 할 수 있어요.");
};

const save = () => {
  const values = formValues();
  if (!values.preferred_sports.length) {
    alert("좋아하는 운동을 하나 이상 선택해주세요.");
    return;
  }
  const saved = saveProfile({ ...profile, ...values });
  setText("#profileSaveMessage", `${saved.nickname}님의 추천 기본값을 저장했어요. HOME에 바로 반영됩니다.`);
  $("#profileSaveMessage").classList.add("is-success");
  setTimeout(() => { location.href = page.homeUrl; }, 700);
};

fillForm();
if (page.isGuest) lockForm();
$("#profileForm").addEventListener("submit", event => {
  event.preventDefault();
  if (!page.isGuest) save();
});
