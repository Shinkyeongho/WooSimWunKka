/** 배경음악. 고른 곡과 재생 위치를 기억해 다른 화면으로 옮겨도 이어서 들린다. */
import { $ } from "../core/dom.js";
import { readObject, rememberJson } from "../core/storage.js";

const TRACKS = [
  { title: "Track 1111", artist: "USIM ROOM TAPE", src: "/static/assets/audio/1111.mp3" },
  { title: "Track 2222", artist: "USIM MOVE MIX", src: "/static/assets/audio/2222.mp3" },
  { title: "Track 333", artist: "USIM ROOM TAPE", src: "/static/assets/audio/333.mp3" },
  { title: "Track 4444", artist: "USIM ROOM TAPE", src: "/static/assets/audio/4444.mp3" },
];
const STORAGE_KEY = "usimunkka-bgm-state";

const clock = seconds => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

export const startMusicPlayer = () => {
  const saved = readObject(STORAGE_KEY);
  const toggle = $("#musicToggle");
  const audio = new Audio();
  audio.preload = "auto";
  let index = Number.isInteger(saved.trackIndex) && TRACKS[saved.trackIndex] ? saved.trackIndex : 0;
  let playing = saved.playing !== false;

  const save = () => rememberJson(STORAGE_KEY, { trackIndex: index, currentTime: audio.currentTime || 0, playing });

  const render = () => {
    const total = Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 1;
    const seconds = Math.max(0, Math.min(total, audio.currentTime || 0));
    $("#musicTrackTitle").textContent = TRACKS[index].title;
    $("#musicTrackArtist").textContent = TRACKS[index].artist;
    $("#musicTime").textContent = clock(seconds);
    $("#musicProgress").style.width = `${Math.max(6, Math.min(96, (seconds / total) * 100))}%`;
    $("#miniMusicPlayer").classList.toggle("is-playing", playing);
    toggle.querySelector("span").textContent = playing ? "Ⅱ" : "▶";
    toggle.setAttribute("aria-label", playing ? "일시정지" : "재생");
  };

  const update = () => { render(); save(); };

  const load = startAt => {
    audio.src = TRACKS[index].src;
    audio.load();
    const autoplay = playing;
    audio.addEventListener("loadedmetadata", () => {
      audio.currentTime = Math.min(Math.max(0, Number(startAt) || 0), Math.max(0, audio.duration - 0.2));
      render();
      // 브라우저가 자동 재생을 막으면 멈춘 상태로 바꾼다.
      if (autoplay) audio.play().catch(() => { playing = false; update(); });
    }, { once: true });
    render();
  };

  const change = step => {
    index = (index + step + TRACKS.length) % TRACKS.length;
    playing = true;
    load(0);
    save();
  };

  toggle.addEventListener("click", () => {
    playing = !playing;
    if (playing) audio.play().catch(() => { playing = false; }).finally(update);
    else audio.pause();
    update();
  });
  $("#musicPrev").addEventListener("click", () => change(-1));
  $("#musicNext").addEventListener("click", () => change(1));
  audio.addEventListener("timeupdate", render);
  audio.addEventListener("pause", save);
  audio.addEventListener("ended", () => change(1));
  window.addEventListener("pagehide", save);
  load(saved.currentTime || 0);
};
