/** 서버와 주고받는 공통 방법. CSRF 토큰, JSON 변환, 오류 문구를 여기서만 다룬다. */

export class ApiError extends Error {
  constructor(message, status, payload) {
    super(message);
    this.status = status;
    this.payload = payload;
  }
}

const csrfToken = () => document.querySelector('meta[name="csrf-token"]')?.content || "";

/**
 * 응답을 JSON으로 돌려준다. 서버가 거절하면 서버의 오류 문구(없으면 failure)를 담은 ApiError를 낸다.
 * tolerant: 응답이 JSON이 아니어도 빈 값으로 보고 계속한다.
 */
export const requestJson = async (url, { method = "GET", body, failure = "요청을 처리하지 못했어요.", tolerant = false } = {}) => {
  const headers = { Accept: "application/json" };
  if (method === "POST") Object.assign(headers, { "Content-Type": "application/json", "X-CSRFToken": csrfToken() });
  const response = await fetch(url, { method, headers, body: body && JSON.stringify(body) });
  const payload = tolerant ? await response.json().catch(() => ({})) : await response.json();
  if (!response.ok) throw new ApiError(payload.error || failure, response.status, payload);
  return payload;
};

export const postJson = (url, body, options = {}) => requestJson(url, { ...options, method: "POST", body });
