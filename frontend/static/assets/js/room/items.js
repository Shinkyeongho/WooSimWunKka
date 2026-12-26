/** 방에 놓을 수 있는 소품과, 처음에 보이는지 여부. */

const BASIC_FURNITURE = ["window", "poster", "bed", "shelf", "desk", "rug", "plant", "lamp", "character"];
const SPORT_PROPS = ["bottle", "towel", "dumbbell", "gymbag", "shoes", "medal"];
const SPECIAL_ITEMS = ["specialShelf", "specialTurntable", "specialAmp", "specialSofa", "specialRug", "specialLamp"];
const NEW_FURNITURE = [
  "finalLamp", "finalAmp", "finalBookshelf", "finalCabinet", "finalScroll",
  "finalSideTable", "finalSofa", "finalRecord", "finalRug",
];

const all = (keys, visible) => Object.fromEntries(keys.map(key => [key, visible]));

export const DEFAULT_VISIBLE = {
  ...all(BASIC_FURNITURE, true),
  ...all(SPORT_PROPS, false),
  ...all(SPECIAL_ITEMS, false),
  ...all(NEW_FURNITURE, true),
};
