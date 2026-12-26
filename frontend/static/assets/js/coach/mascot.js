/** AI 코치 우심이의 그림과 자세. 성장한 용 그림을 받으면 자세 그림 대신 그것을 쓴다. */
import { $ } from "../core/dom.js";
import { getProfile } from "../data/api.js";

const POSES = ["idle", "wave", "run", "tie"];
const mascot = $("#usimChatMascot");
let turns = 0;

const capital = word => word.charAt(0).toUpperCase() + word.slice(1);

export const setPose = pose => {
  const { dragonSrc, ...sources } = mascot.dataset;
  mascot.src = dragonSrc || sources[`${getProfile().avatar_gender}${capital(pose)}Src`];
  $("#usimChatDock").dataset.pose = pose;
};

/** 말이 오갈 때마다 자세를 바꾼다. */
export const changePose = role => {
  turns += 1;
  if (role === "user") setPose(turns % 2 ? "run" : "idle");
  else setPose(POSES[turns % POSES.length]);
};

export const restartPoses = () => { turns = 0; };
