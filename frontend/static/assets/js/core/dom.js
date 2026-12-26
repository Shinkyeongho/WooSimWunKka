/** 화면 요소를 찾고 글자를 넣는 공통 함수. */

export const $ = selector => document.querySelector(selector);
export const $$ = selector => [...document.querySelectorAll(selector)];

export const setText = (selector, text) => {
  const element = $(selector);
  if (element) element.textContent = text;
};

const ENTITIES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" };

/** 다른 사람이 쓴 글을 innerHTML에 넣을 때 태그로 읽히지 않게 바꾼다. */
export const escapeHtml = value => String(value ?? "").replace(/[&<>'"]/g, letter => ENTITIES[letter]);
