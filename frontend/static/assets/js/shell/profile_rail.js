/** 모든 화면 왼쪽에 있는 내 프로필과 캐릭터 그림. */
import { $, $$, setText } from "../core/dom.js";
import { page } from "../core/page.js";
import { getProfile } from "../data/api.js";
import { moodOf, sportLabel, transportLabel } from "../data/labels.js";
import { avatarSource } from "./avatar.js";

const PROFILE_IMAGE_ID = "profileAvatarImage";

/** 그림을 불러오지 못하면 한 번만 다른 그림으로 바꾼다. */
const showImage = (image, source, spare) => {
  image.src = source;
  image.addEventListener("error", () => { image.src = spare; }, { once: true });
};

const showAvatars = profile => {
  $$("img[data-female-src][data-male-src]").forEach(image => {
    const source = avatarSource(image, profile.avatar_gender);
    if (image.id === PROFILE_IMAGE_ID) {
      showImage(image, profile.image_url || profile.profile_image || profile.image || source, source);
    } else {
      showImage(image, source, image.dataset.defaultSrc || source);
    }
  });
};

export const showProfileRail = () => {
  const profile = getProfile();
  const mood = moodOf(profile.mood);
  const savedRegion = `${profile.province.replace("특별시", "").replace("광역시", "")} ${profile.district}`;

  showAvatars(profile);
  setText("#profileNickname", page.member.nickname || profile.nickname);
  setText("#profileMessage", profile.message);
  setText("#profileRegion", page.member.address || savedRegion);
  setText("#profileSports", profile.preferred_sports.map(sportLabel).join(" · "));
  setText("#profileMove", `${transportLabel(profile.transport)} · ${profile.max_travel_minutes}분`);
  setText("#profileMood", `${mood.code} · ${mood.label}`);
  $("#profileMood").title = profile.mood_note;
};
