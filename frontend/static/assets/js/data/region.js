/** 주소에서 추천 검색에 쓸 시도와 시군구를 꺼낸다. */

const words = address => String(address || "").trim().split(/\s+/).filter(Boolean);

const SHORT_NAMES = { 수원: ["경기도", "수원시"], 수원시: ["경기도", "수원시"] };

/** '서울특별시 관악구 봉천동'처럼 정식 이름이 있는 주소만 읽는다. 없으면 빈 값. */
export const officialRegion = address => {
  const parts = words(address);
  const provinceAt = parts.findIndex(part => /(특별시|광역시|자치시|자치도|도)$/.test(part));
  const districtAt = parts.findIndex((part, index) => index > provinceAt && /(시|군|구)$/.test(part));
  if (parts.length < 2 || provinceAt < 0 || districtAt < 0) return {};
  return { province: parts[provinceAt], district: parts[districtAt] };
};

/** 첫 낱말과 마지막 낱말을 시도와 시군구로 본다. '수원'처럼 짧은 이름은 정식 이름으로 바꾼다. */
export const roughRegion = address => {
  const parts = words(address);
  const [province, district] = SHORT_NAMES[parts.join(" ")] || SHORT_NAMES[parts.at(-1)] || [parts[0], parts.at(-1)];
  return { province: province || "", district: district || "" };
};
