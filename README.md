# 대전 중구 생활정보 — `daejeon-junggu`

대전광역시 중구(법정동 22곳) 생활정보를 한 장에 모은 정적 사이트입니다.
`seosan-info` 공통 구조(9개 탭 · 2026-12-13 표준: 노란 띠배너 `dealdock` + `HD_APP` 앱 모드, 가로 리스트형 `실시간핫딜`, 구·동 필터 둥근 필 1줄 스크롤)를 따릅니다.

- 주소(개통 예정): `https://seosan-info.github.io/daejeon-junggu/`
- 상단 허브: `/daejeon/?me=1` (대전 통합생활정보)
- 맨 위 띠배너: `https://seosan-info.github.io/hotdeal/` (`data-hotdeal-topbar="1"`, 앱 모드에서만 `hotdeal/?app=1`)

## 탭과 수록량 (2026-12-13 로컬 빌드 기준)

| 탭 | 수량 | 출처 |
|---|---|---|
| 🏥 병의원·약국 | 513곳 (의원 362·약국 151 / 🌙야간진료 20 · 🗓일·공휴일 21) | 건강보험심사평가원 공개자료 2026.9(병원·약국·세부정보·진료과목) |
| 🛒 마트·편의 | 499곳 (편의점 225 · 동네마트·식자재 218 · 생활용품 27 · 대형마트·슈퍼 17 · 전통시장 12) | 카카오맵 공개 검색 2026-12-13 |
| 💪 운동·체육 | 247곳 (헬스·PT 86 · 태권도·무예 60 · 골프 45 · 요가·필라테스 37 · 공공체육 19) | 카카오맵 |
| 🛝 놀이터·키즈 | 62곳 (근린공원·놀이터 47 · 키즈카페·실내놀이터 15) | 카카오맵 |
| 🚗 아이 나들이 | 1,296곳 (1h 508 · 2h 520 · 3h 268) | 충청·전북 기존 지역 사이트 수집 풀 + 대전 중구청 출발 OSRM 실제 도로 소요시간 ×1.03 |
| 🎉 축제·공연 | 409건 (축제·행사 105 · 공연 272 · 전시 32) | 대전시 행사안내(2026-12-12 수집분) + 세종·공주·천안·아산·청주·충주·전주·익산·군산 등 공개 일정 |
| 🎁 내주변할인 | 26개 브랜드 · 155개 지점 | 12월 공용 할인 이벤트(대전 통합본) + 카카오맵 중구 지점 |
| 🚌 버스노선표 | 대전 시내버스 80개 노선(중구 경유) + 도시철도 1호선 중구 4역 + 시외·고속 7개 노선 | TAGO 대전광역시(도시코드 25) · 카카오맵 |
| 🔥 실시간핫딜 | 12카드 | `hotdeal/deals.json` 실시간 연동 |

## 파일

- `index.html` — 빌드 산출물(데이터 내장, 약 2.6MB)
- `data-clinic.js` — 병의원·약국 분리 데이터(`window.JUNGGU_CLINIC`)
- `routes.json` — 중구를 지나는 노선만 담은 노선도 자료
- `guide/` — 탭별·동별 정적 SEO 페이지(동 19곳), `sitemap.xml` 29 URL
- `banner.jpg` · `og.jpg` — 대전 도심 일러스트(대전 통합 사이트 자산 재사용)
- `sw.js` · `manifest.json` · 아이콘 — 홈 화면 추가용
- `tools/gen_guide.py` — `index.html`의 `DATA`를 읽어 `guide/`와 `sitemap.xml`을 다시 만든다
- `build/` — 수집·빌드·검증 스크립트(`clinics.py`·`harvest.py`·`shops.py`·`kids.py`·`events.py`·`deals.py`·`bus.py`·`build.py`·`verify.py`·`audit.py`·`syntax_check.py`)

## 빌드

```bash
python3 build/clinics.py            # 심평원 CSV → data/places.json (원자료는 HIRA_RAW 경로)
python3 build/harvest.py all 240    # 카카오맵 상가 수집(raw/kakao_places.json 캐시)
python3 build/shops.py              # → data/shops.json
python3 build/kids.py               # OSRM 밴드 계산 → data/kids_raw.json
python3 build/events.py             # → data/events.json
python3 build/deals.py              # → data/deals.json
python3 build/bus.py                # → data/bus.json · routes.json
python3 build/build.py              # 템플릿 + 데이터 → index.html / data-clinic.js
python3 tools/gen_guide.py          # → guide/ · sitemap.xml
LD_LIBRARY_PATH=/workspace/work/libs/usr/lib/x86_64-linux-gnu:/workspace/work/libs2:/workspace/work/libs/lib/x86_64-linux-gnu \
  python3 build/verify.py           # Playwright 384·390px
python3 build/syntax_check.py       # 인라인 JS·data-clinic.js 문법
```

## 원칙

- 개인 휴대전화(010-)·개인 이메일·API 키는 넣지 않는다(빌드 단계에서 제거).
- 나들이 탭에는 `무료주차` 필터·태그·문구를 넣지 않는다. 요금·시간이 확인되지 않은 곳은 `요금 확인 필요`·`운영시간 확인 필요`로 남긴다.
- 축제·공연은 2026-12-13 ~ 2027-02-28에 끝나는 일정만 싣는다(2027-03-01 이후 종료 제외).
- 동별 페이지는 수록 3곳 이상인 법정동만 만들고, 정생·금·무수·구완·목달·침산·어남동은 `/guide/dong/` 통합 현황에 묶는다.
- 상단 할인정보 링크는 쿠팡 파트너스 활동의 일환으로 수수료를 받을 수 있다.
- **2026-12-19 `seosan-info/daejeon-junggu` 저장소로 배포했습니다**(`https://seosan-info.github.io/daejeon-junggu/`).

## 2MB 경량화 (2026-12-19)

- `index.html` 인라인 `DATA`(약 1.7~2.2MB)를 `data/*.json` 7개(`places`·`kids`·`parks`·`events`·`deals`·`bus`·`meta`)로 나눠 외부화했습니다. 메인 스크립트는 async IIFE 로 감싸 시작 시 `loadSiteData()` 로 병렬 fetch 합니다(대전 통합 허브 2026-12-14 변환과 같은 구조).
- `index.html` 2.1~2.6MB → 386~400KB. 배포 트리에서 2MB 초과 파일 0건.
- 빌드 원본 `data/*.json`(kids_raw·shops·kakao_extra 등)은 `build/datasrc/`로 옮겼고, `build/`·`raw/`·`verify-shots/`·`hira/`·`index.template.html` 은 `.gitignore` 로 추적에서 제외했습니다.
- 같은 날 06:00 정기 갱신 규칙대로 만료 할인·종료 축제를 정리하고(기준일 2026-12-19) `tools/gen_guide.py` 로 guide/·sitemap.xml 을 다시 만들었습니다. `tools/gen_guide.py` 는 `data/*.json` 을 읽도록 패치했습니다.
