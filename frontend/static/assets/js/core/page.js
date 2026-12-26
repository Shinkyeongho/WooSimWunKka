/** 서버가 <body>의 data-* 속성으로 알려준 현재 사용자와 방 정보. */

const data = document.body.dataset;
const text = value => value?.trim() || "";

const member = {
  id: text(data.memberId),
  nickname: text(data.memberNickname),
  address: text(data.memberAddress),
  friendCode: data.memberFriendCode || "",
};
const isGuest = data.isGuest === "1";
const isVisitor = data.roomVisitor === "1";

export const page = {
  member,
  isGuest,
  homeUrl: data.homeUrl || "/main/",
  /** 지금 보고 있는 방. 내 방이거나, 놀러 간 친구의 방이다. */
  room: {
    ownerId: text(data.roomOwnerId) || member.id,
    ownerNickname: text(data.roomOwnerNickname) || member.nickname,
    ownerAddress: text(data.roomOwnerAddress) || member.address,
    ownerCalories: Number(data.roomOwnerCalories || 0),
    isVisitor,
    canEdit: !isVisitor && !isGuest,
  },
};
