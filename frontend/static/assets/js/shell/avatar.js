/** 프로필에서 고른 성별에 맞는 캐릭터 그림. 두 그림의 주소는 <img>의 data-* 속성에 있다. */

export const avatarSource = (image, gender) => gender === "female" ? image.dataset.femaleSrc : image.dataset.maleSrc;
