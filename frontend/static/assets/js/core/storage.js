/** 브라우저 저장소에 JSON으로 읽고 쓰기. */

export const copyOf = value => JSON.parse(JSON.stringify(value));

/** 저장값이 없거나 깨졌으면 기본값의 복사본을 돌려준다(기본값이 함께 바뀌지 않게). */
export const readJson = (key, fallback) => {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : copyOf(fallback);
  } catch (_) {
    return copyOf(fallback);
  }
};

/** 객체가 아닌 값이 저장돼 있으면 빈 객체로 본다. */
export const readObject = key => {
  const value = readJson(key, {});
  return value && typeof value === "object" ? value : {};
};

export const writeJson = (key, value) => localStorage.setItem(key, JSON.stringify(value));

/** 없어도 되는 편의용 값. 저장 공간이 막혀 있어도 화면은 계속 움직인다. */
export const rememberJson = (key, value) => {
  try { writeJson(key, value); } catch (_) { /* 저장하지 못하면 다음 방문 때 기본값을 쓴다 */ }
};
