/** 로그인한 뒤의 모든 화면에서 처음에 실행한다. */
import { startCoach } from "../coach/chat.js";
import { startDragon } from "../coach/dragon.js";
import { startMusicPlayer } from "./music_player.js";
import { showProfileRail } from "./profile_rail.js";

showProfileRail();
startMusicPlayer();
startCoach();
startDragon();
