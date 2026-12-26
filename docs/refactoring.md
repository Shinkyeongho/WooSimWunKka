# 리팩토링 기록

TEAM MOTIVE의 팀 프로젝트 우심운까(`89c155f`)를 신경호가 다시 정리한 기록입니다. 원래 코드는 팀이 만들었고, 역할은 [README의 팀 소개](../README.md#1-팀-소개)에 있습니다. 신경호가 맡았던 부분은 류지예와 함께한 프론트엔드이고, 이 정리에서는 서버와 데이터 파이프라인까지 저장소 전체의 구조를 다뤘습니다.

먼저 화면, API 응답, 저장되는 값은 그대로 두고 구조만 바꿨습니다. 그다음 확인하다 찾은 문제 9가지를 [따로 고쳤습니다](#확인하다-찾아-고친-문제). 코드 작성과 시험 실행에는 Claude를 사용했습니다.

| 영역 | 항목 | 이전 (`89c155f`) | 이후 (`1a852ee`) |
| --- | --- | --- | --- |
| 서버 (Python) | 파일 | 21개, 대부분 `frontend/` 바로 아래 | 75개, 역할별 폴더 11개 |
| | 가장 긴 함수 | 224줄 (`make_recommendations`) | 43줄 |
| | 50줄이 넘는 함수 | 10개 | 없음 |
| | 줄 수 | 3,671줄 | 3,943줄 |
| 화면 (JavaScript) | 파일 | 10개가 한 폴더에 있음 | 45개, 역할별 폴더 8개 |
| | 가장 긴 파일 | 744줄 (`home.js`) | 149줄 |
| | 줄 수 | 2,233줄 | 2,176줄 |
| 시험 | 자동 시험 | 15개 (6개 통과) | 73개 (모두 통과, `c30432b`) |

시험은 문제 9가지를 고친 뒤의 숫자입니다. 서버의 숫자에는 시험과 마이그레이션 파일을 넣지 않았습니다. 화면 줄 수가 준 것은 실행되지 않던 코드를 뺐기 때문입니다.

## 정리한 기준

1. 여러 곳에 적힌 값은 한 곳에 이름을 붙여 둔다.
2. 같은 일을 하는 코드는 함수 하나로 모은다.
3. 폴더는 역할로 나누고, 부르는 방향을 한쪽으로 맞춘다.
4. 자주 바뀔 규칙은 표로 빼서, 규칙이 늘어도 계산하는 코드는 고치지 않게 한다.

## 서버

```text
frontend/
├── common/          # .env, DB 조회, 좌표, JSON 응답
├── accounts/        # 회원·게스트 확인, 회원가입, 로그인
├── recommendation/  # 추천: 시설, 환경, 점수, 안전정보, 운영 확인
├── chatbot/         # AI 코치: 질문 분류, 운동처방, OpenAI 호출
├── room/            # 레벨, 운동 기록, 방 상태, 우심이 성장
├── friends/         # 친구 코드, 친구 요청, 한마디
├── pages/           # 로그인한 뒤의 화면
├── public_data/     # 공공데이터·카카오 API, 공개 웹페이지 읽기
├── enrichment/      # 시설 빈 값 보완
├── demo/, legacy/   # 개발용 데모와 예전 추천 화면
├── collector.py     # 수집 명령
└── urls.py, models.py, admin.py
```

`common`과 `public_data`는 앱의 다른 폴더를 부르지 않습니다. 파일끼리 돌아가며 부르는 곳도 없습니다. [`tests/test_layers.py`](../frontend/tests/test_layers.py)가 두 가지를 검사합니다.

- **추천 함수 나누기**: `make_recommendations` 하나(224줄)에 조회, 거리, 점수, 카카오 검색, 정렬이 모두 있었습니다. 지금은 [`recommendation/service.py`](../frontend/recommendation/service.py)가 순서만 정하고, 단계마다 파일이 따로 있습니다.
- **점수 규칙 표**: 비, 기온, 습도, 바람, 미세먼지 규칙이 조건문으로 이어져 있었습니다. [`recommendation/scoring.py`](../frontend/recommendation/scoring.py)의 `ENVIRONMENT_RULES` 표에서 한 줄이 규칙 하나입니다. 조건, 점수, 화면에 보일 이유를 함께 적습니다.
- **종목 표**: 시설 이름으로 종목을 정하는 낱말을 [`recommendation/sports.py`](../frontend/recommendation/sports.py)에 모았습니다. 종목을 더할 때는 이 표에 한 줄을 적습니다.
- **시설 테이블 표**: 테이블마다 따로 있던 거리 조회 SQL을 하나로 합치고, 다른 점(열 이름, 좌표 형식)만 [`recommendation/facilities.py`](../frontend/recommendation/facilities.py)의 `FacilityTable`에 적었습니다. AI 코치가 읽는 운동처방 테이블도 [`chatbot/prescriptions.py`](../frontend/chatbot/prescriptions.py)에서 같은 방법으로 고릅니다.
- **접근 확인**: 회원과 게스트를 확인하는 코드를 [`accounts/access.py`](../frontend/accounts/access.py)의 `member_required`, `guest_blocked`로 모았습니다. 각 API에는 누가 쓸 수 있는지만 붙입니다.
- **스킨 표**: 캐릭터 스킨 14개의 이름과 해금 레벨이 화면, 스크립트, 서버에 따로 적혀 있었습니다. [`room/skins.py`](../frontend/room/skins.py) 표 하나를 셋이 함께 씁니다.
- **공통 코드**: `.env`를 읽는 같은 코드 세 벌을 `common/env.py`로 모았습니다.

파이프라인(`pipeline/`)은 실행 순서, 품질 검사(`quality.py`), DB 적재(`facility_table.py`)로 나눴습니다.

## 화면

```text
frontend/static/assets/js/
├── core/       # 화면 요소, 서버 요청, 브라우저 저장소
├── data/       # 화면이 쓰는 데이터의 출입구, 이름표, 예시 값
├── shell/      # 모든 화면에 있는 프로필, 배경음악
├── coach/      # AI 코치 우심이
├── room/       # 운동방: 레벨, 스킨, 소품, 기록
├── recommend/  # 추천: 기준 장소, 결과 카드, 상세 창
├── friends/    # 친구 추가, 요청, 한마디
└── pages/      # 화면마다 시작 파일 하나
```

- **모듈로 바꾸기**: 화면마다 큰 스크립트 하나가 있었고, 함께 쓰는 함수는 전역 변수(`window.USIMUNKKA`)로 주고받았습니다. 필요한 것을 `import`로 부르는 파일로 나눴습니다. 빌드 도구는 여전히 쓰지 않습니다.
- **서버 요청**: 인증 토큰과 오류 문구를 다루는 코드가 파일 5개에 따로 있었습니다. [`core/http.js`](../frontend/static/assets/js/core/http.js) 하나로 모았습니다.
- **데이터 출입구**: 화면이 데이터의 위치를 모른 채 함수만 부르게 한 `api.js`의 구조는 [`data/api.js`](../frontend/static/assets/js/data/api.js)로 이어 가고, 종목 이름표와 예시 값만 따로 뗐습니다.
- **운동방**: `home.js`(744줄)를 레벨 계산, 스킨, 소품 옮기기, 꾸미기 창, 운동 기록으로 나눴습니다.

## 같은 동작인지 확인한 방법

코드를 고치기 전에 원본(`89c155f`)의 동작을 먼저 기록하고, 정리한 코드에 같은 순서를 실행해 비교했습니다. 원본끼리도 두 번 실행해 기록이 같은지 먼저 확인했습니다.

| 영역 | 비교한 것 | 결과 |
| --- | --- | --- |
| 서버 | 회원가입, 로그인, 추천, 친구, 운동방, AI 코치, 수집 명령 등 1,151단계의 응답, 저장된 행, DB 조회, 외부 API로 보낸 요청 | 응답, 저장된 행, 외부 요청이 같음 |
| 화면 | 브라우저로 10가지 순서(179단계)를 눌러 본 글자, HTML, 화면 캡처, 보낸 요청 | 시각 표시를 빼고 화면과 요청 내용이 같음 |
| 레벨 계산 | 서버(Python)와 화면(JavaScript)이 같은 칼로리에 같은 레벨을 내는지 | 같음 (자동 시험에 포함) |

서버는 PostgreSQL 16과 PostGIS를 시험용으로 띄워 실행했습니다. 비교에서 나온 차이는 동작에 영향이 없는 아래 네 가지입니다.

- 화면이 부르는 스크립트 파일 이름
- 화면이 서버에 보내는 요청 머리글(`Accept`, `Content-Type`)을 한 모양으로 맞춤. 서버는 이 값을 읽지 않습니다.
- 친구 운동방을 그릴 때 DB를 조회하는 순서. 조회하는 내용은 같습니다.
- 오류가 났을 때 화면에 보이지 않는 기록 속 줄 번호와 주소 목록 순서

**시험이 실수를 찾는지**: 코드에 일부러 실수 10가지(비 올 때 점수, 게스트 차단, 레벨 곡선, 친구 확인, 정렬 순서 등)를 넣었고 새 자동 시험이 모두 찾았습니다.

### 자동 시험

코드를 올릴 때마다 [GitHub Actions](../.github/workflows/tests.yml)가 시험을 실행합니다. 직접 실행하려면 PostGIS가 있는 PostgreSQL과 Node.js가 필요합니다.

```bash
pip install -r requirements.txt -r requirements-test.txt
playwright install chromium
DATABASE_URL=postgres://사용자:비밀번호@127.0.0.1:5432/데이터베이스 \
  python manage.py test frontend
```

시험은 73개입니다. 처음부터 있던 15개, 서버와 화면 계산을 보는 51개, 브라우저로 화면을 눌러 보는 7개입니다. Playwright가 없으면 브라우저 시험은 건너뜁니다.

### 확인하지 못한 것

- 팀의 Supabase 데이터베이스와 배포된 서비스에는 연결하지 않았습니다. 시설, 날씨, 회원은 시험용으로 만든 값입니다.
- 기상청, 에어코리아, 카카오, OpenAI의 응답도 지어낸 값입니다. 실제 키로 부르지 않았습니다.
- 브라우저는 Chromium만 사용했습니다.

## 확인하다 찾아 고친 문제

모두 원본(`89c155f`)에도 있던 문제입니다. 구조 변경과 섞지 않으려고 정리를 끝낸 뒤 문제마다 커밋을 나눠 고쳤습니다. 이 아홉 곳은 화면이나 응답이 원본과 다릅니다.

| 어디 | 문제 | 고친 뒤 | 커밋 |
| --- | --- | --- | --- |
| 운동방 한마디 | 친구가 적은 태그가 글자로 보이지 않음 | 친구 화면처럼 적은 글자 그대로 보임 | `54a9372` |
| 최신 휴무 확인 | DB에서 찾은 시설은 홈페이지 주소가 확인 단계로 넘어가지 않음 | 주소가 있으면 읽어서 휴무를 확인 | `93ea2c4` |
| 운동방 안내 문구 | "가구와 캐릭터를 마우스로 드래그해서…" 자리에 `EQUIPPED`가 보임 | 안내 문구가 보임. 바탕과 색이 비슷해 읽기 어렵던 방 제목의 글자색도 진하게 함 | `76a2ae4` |
| 방 꾸미기 취소 | 취소한 색과 소품이 운동을 기록할 때 다시 나타남 | 저장된 모습으로 되돌아감 | `5907daa` |
| 배치 초기화 | 새로 고치면 옮겨 둔 자리로 돌아감 | 처음 자리를 서버에도 저장 | `77e77b6` |
| 친구 요청 | 거절된 이유가 바로 다른 문구로 덮임 | 이유가 남아 있음 | `cfaa7c0` |
| 시각 | 한마디와 친구 요청의 시각이 9시간 이르게 보이고, 오늘 방문자 수가 오전 9시에 바뀜 | 한국 시각으로 보이고 자정에 바뀜. 기상청에도 한국 시각으로 물음 | `4a704a4` |
| 개발용 데모 | 데모 추천(`/demo-api/recommendations/`)이 오류로 끝나고, 그 시험 15개 중 9개가 실패 | 지금의 나이대(`10대`)와 시군구 입력에 맞춤 | `5b27c30` |
| AI 코치 대화창 | 넓은 창에서 연 뒤 한 번에 좁히면 넓을 때의 크기가 남음(폭 2560에서 500으로 줄이면 왼쪽 57px이 잘림) | 좁은 화면에서는 CSS에 적힌 크기로 돌아감 | `c30432b` |

**확인한 방법**: 문제마다 시험을 먼저 만들었습니다. 커밋마다 고치기 전 코드에서는 그 시험이 실패하고, 고친 코드에서는 모두 통과합니다. 고친 뒤 위의 서버와 화면 비교를 다시 실행했고, 남은 차이는 이 표의 내용뿐입니다.

### 휴무 확인이 되는 범위

- 카카오맵의 장소 페이지는 읽지 않습니다. 카카오가 [자동 수집을 허용하지 않는다고 안내](https://devtalk.kakao.com/t/api/151772)하기 때문입니다. 카카오 검색으로 찾은 시설과 `enrich_facilities` 명령도 같습니다.
- 정제 시설 테이블(`m3_processed.facility`)에는 홈페이지 열이 없습니다. 그래서 이 테이블에서 찾은 시설은 "확인 필요"로 남습니다. 홈페이지 주소를 모아 넣으면 확인이 됩니다.
- 추천 응답의 시설마다 홈페이지 주소(`homepage`)가 더해졌습니다.
- 응답이 없는 홈페이지는 `robots.txt`와 페이지를 각각 3초까지만 기다립니다. 전에는 페이지를 20초까지 기다렸습니다. 시험용 서버로 재면 10곳이 모두 응답하지 않을 때 6초가 더 걸리고, 홈페이지가 없으면 더 걸리지 않습니다.

### 남은 문제

예전 추천 화면(`/local/`, `/recommend/home/`, `/recommend/custom/`)은 HTML 파일이 없어 오류로 끝납니다. 지금 화면에서는 이 주소로 가지 않습니다.

## 뺀 것

어느 화면에서도 부르지 않던 파일입니다. `89c155f`에서 볼 수 있습니다.

| 파일 | 대신하는 것 |
| --- | --- |
| `templates/pages/`의 `base`, `home`, `diary`, `friends`, `profile`, `recommend`, `auth` | `templates/frontend/`의 같은 화면 |
| `templates/frontend/friend_visitor.html` | `home.html`이 친구 방도 그림 |
| `frontend/live_recommendations.js` | `static/assets/js/pages/recommend.js` |

## 그대로 둔 것

- **추천 점수와 순위**: 점수, 조건, 문구는 팀이 정한 값 그대로입니다.
- **데이터베이스 테이블**: 모델과 마이그레이션은 바꾸지 않았습니다.
- **CSS와 설정**: 위의 문제를 고치려고 `character_theme.css`의 방 제목 글자색과 `config/settings.py`의 시간대만 바꿨습니다.
- **로그인 화면 두 곳의 스크립트**: 그 화면에서만 쓰는 짧은 코드라 HTML 안에 뒀습니다.
- **앱 이름 `frontend`**: 서버 코드도 들어 있어 이름과 맞지 않지만, 테이블 이름과 마이그레이션이 이 이름에 묶여 있어 바꾸지 않았습니다.

## 옛 파일과 새 위치

### 서버 (`frontend/`)

| 이전 파일 | 지금 위치 |
| --- | --- |
| `auth_views.py` | `accounts/access.py`, `accounts/views.py`, `pages/`, `room/`, `friends/` |
| `auth_forms.py` | `accounts/forms.py` |
| `recommendation_service.py` | `recommendation/` |
| `live_recommendations.py` | `recommendation/views.py`, `recommendation/selection.py` |
| `chatbot_service.py`, `chatbot_views.py` | `chatbot/` |
| `progression.py`, `dragon.py` | `room/`에 같은 이름 |
| `collector.py` | `collector.py`(명령), `public_data/` |
| `management/commands/enrich_facilities.py` | 같은 파일(명령), `enrichment/` |
| `profile_demo.py`, `demo_catalog.py`, `forms.py` | `demo/` |
| `views.py` | `legacy/views.py` |
| `test_profile_region.py` | `tests/test_profile_region.py` |
| `pipeline/run_pipeline.py` | `run_pipeline.py`(명령), `quality.py`, `facility_table.py` |

실행 방법(`manage.py runserver`, `python frontend/collector.py`, `manage.py enrich_facilities`, `python pipeline/run_pipeline.py`)과 환경 변수는 그대로입니다.

### 화면 (`frontend/static/assets/js/`)

| 이전 파일 | 지금 위치 |
| --- | --- |
| `api.js` | `data/api.js`, `data/labels.js`, `data/samples.js` |
| `app.js` | `shell/profile_rail.js`, `shell/avatar.js`, `shell/music_player.js` |
| `chatbot.js` | `coach/chat.js`, `coach/messages.js`, `coach/panel_layout.js`, `coach/dock.js`, `coach/teaser.js`, `coach/mascot.js` |
| `dragon_character.js` | `coach/dragon.js` |
| `home.js` | `pages/home.js`, `room/` |
| `recommend.js` | `pages/recommend.js`, `recommend/`, `data/region.js` |
| `friends.js` | `pages/friends.js`, `friends/` |
| `profile.js`, `diary.js`, `signup.js` | `pages/`에 같은 이름 |
