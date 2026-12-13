#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 중구 생활정보 사이트 빌드 — 최신 공통 템플릿(index.template.html) + 중구 데이터 → index.html / data-clinic.js."""
import json, os, re, html, urllib.parse
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(BASE, 'index.template.html')
DATA = os.path.join(BASE, 'data')
J = lambda p: json.load(open(os.path.join(DATA, p), encoding='utf-8'))

KIDS_CAP = {'1h': 508, '2h': 520, '3h': 300}

CURATE = {
    '성심당 본점(은행동)': ('전체', '매장 구매', '08:00~22:00(매장별 상이)'),
    '성심당': ('전체', '매장 구매', '08:00~22:00(매장별 상이)'),
    '보문산': ('전체', '무료', '상시 개방'),
    '보문산공원': ('전체', '무료', '상시 개방'),
    '한밭수목원': ('전체', '무료', '09:00~18:00(동절기)'),
    '대전오월드': ('전체', '어른 32,000원 · 청소년 26,000원 · 어린이 22,000원', '09:30~18:00(동절기)'),
    '국립중앙과학관': ('전체', '성인 2,000원 · 어린이 1,000원(일부 무료)', '09:30~17:30 · 월 휴관'),
    '대전시립미술관': ('전체', '무료(기획전 별도)', '10:00~18:00 · 월 휴관'),
    '대전근현대사전시관': ('전체', '무료', '09:00~18:00 · 월 휴관'),
    '테미마을박물관': ('전체', '무료', '10:00~18:00 · 월 휴관'),
    '으능정이 문화의거리': ('전체', '무료', '상시 이용'),
    '으능정이스카이로드': ('전체', '무료', '저녁 점등(계절별 상이)'),
    '대전중앙시장': ('전체', '무료', '09:00~21:00(점포별 상이)'),
    '계룡산': ('전체', '무료(시설별 별도)', '상시 개방'),
    '동학사': ('전체', '무료(주차 유료)', '상시 개방'),
    '대청호': ('전체', '무료', '상시 개방'),
    '유성온천공원': ('전체', '무료', '상시 개방'),
}

ALLOW = ('대전', '세종', '충남', '충북', '전북', '전남', '경기', '강원', '경북', '대구', '전주', '익산', '군산',
         '공주', '논산', '계룡', '금산', '부여', '서천', '보령', '청양', '홍성', '예산', '아산', '천안',
         '서산', '당진', '태안', '청주', '충주', '제천', '보은', '옥천', '영동', '증평', '진천', '괴산', '음성', '단양',
         '완주', '진안', '무주', '장수', '임실', '순창', '정읍', '김제', '남원', '고창', '부안')


def kids():
    src = [k for k in J('kids_raw.json') if any(t in (k.get('region') or '') for t in ALLOW)]
    out = []
    for band in ('1h', '2h', '3h'):
        rows = [k for k in src if k['band'] == band]
        local = [k for k in rows if '대전' in (k.get('region') or '')]
        rest = [k for k in rows if k not in local]
        keep = local + rest[:max(0, KIDS_CAP[band] - len(local))]
        out += keep
    for k in out:
        c = CURATE.get(k['n'])
        if c:
            k['age'], k['fee'], k['hours'] = c
        elif any(w in (k.get('kind') or '') for w in ('공원', '자연', '산', '숲', '호수', '저수지')):
            k['age'] = k.get('age') or '전체'
            k['fee'] = '무료(시설별 별도)'
            k['hours'] = '상시 개방'
        elif 'kids' in (k.get('kt') or '') or '놀이' in (k.get('kind') or '') or '키즈' in (k.get('n') or ''):
            k['age'] = '이용 연령 확인 필요'
            k['fee'] = '요금 확인 필요'
            k['hours'] = '운영시간 확인 필요'
        else:
            k['age'] = k.get('age') or '전체'
            k['fee'] = k.get('fee') or '요금 확인 필요'
            k['hours'] = k.get('hours') or '운영시간 확인 필요'
        k['tags'] = ' '.join([k['n'], k.get('region') or '', k.get('kind') or '',
                              k.get('age') or '', k.get('fee') or '', '나들이 아이 키즈 아이 나들이 대전 중구'])
    return out


def bus_consts(b):
    return (
        'const TERM_INFO = ' + json.dumps(b['terminal'], ensure_ascii=False, separators=(',', ':')) + ';\n'
        'const TERM_ROUTES = ' + json.dumps(b['inter'], ensure_ascii=False, separators=(',', ':')) + ';\n'
        'const BUS = ' + json.dumps({'city': b['city']}, ensure_ascii=False, separators=(',', ':')) + ';\n'
    )


def subway_html(b):
    rows = ''.join(
        f"<tr><td>{s['line']}</td><td>{s['st']}</td><td>{s.get('note') or '—'}</td></tr>"
        for s in b['subway'])
    return (
        '<div class="termnote"><b>대전 도시철도 1호선 — 중구 역</b>'
        '<p>중구에 있는 지하철역과 가까운 곳입니다. 첫차·막차 시각과 출입구 안내는 역별로 다르므로 '
        '대전교통공사 안내에서 확인하세요.</p>'
        '<div style="overflow-x:auto;margin-top:8px"><table style="border-collapse:collapse;width:100%;font-size:13px">'
        '<thead><tr><th style="text-align:left;padding:5px 8px;border-bottom:1px solid #e3e7e1">노선</th>'
        '<th style="text-align:left;padding:5px 8px;border-bottom:1px solid #e3e7e1">역</th>'
        '<th style="text-align:left;padding:5px 8px;border-bottom:1px solid #e3e7e1">가까운 곳</th></tr></thead>'
        f'<tbody>{rows}</tbody></table></div></div>')


def main():
    tpl = open(TPL, encoding='utf-8').read()
    clinics = J('places.json')
    shops = J('shops.json')
    kids_src = kids()
    events = J('events.json')
    deals = J('deals.json')
    bus = J('bus.json')

    # 개인 휴대전화(010-)는 싣지 않는다 — 상가·할인 지점 포함
    _mob = re.compile(r'01[016789]')
    for _p in shops:
        if _mob.search((_p.get('tel') or '').replace('-', '')):
            _p['tel'] = ''
    for _b in deals['brands']:
        for _s in _b['stores']:
            if _mob.search((_s.get('tel') or '').replace('-', '')):
                _s['tel'] = ''

    # 병의원·약국 지도 버튼 — 카카오맵 place id 매칭은 아직 없어 이름 검색 링크로 둔다
    for _p in clinics:
        _p['kakao'] = 'https://map.kakao.com/?q=' + urllib.parse.quote(
            f"{_p['n']} {_p.get('jibun') or ''} 대전 중구".strip())

    places = shops
    months = []
    for e in events:
        for m in e.get('months', []):
            if m not in months:
                months.append(m)
    months.sort()
    meta = {
        'n_all': len(places) + len(clinics) + len(kids_src) + len(events),
        'n_place': len(places) + len(clinics),
        'n_kid': len(kids_src), 'n_park': 0, 'n_event': len(events),
        'n_deal': sum(len(b['stores']) for b in deals['brands']),
        'months': months, 'updated': '2026-12-13', 'events_updated': '2026-12-13',
        'kids_updated': '2026-12-13',
    }
    data = {'places': places, 'kids': kids_src, 'parks': [], 'events': events,
            'deals': deals, 'bus': {'city': bus['city']}, 'meta': meta}

    # ── 문자열 치환 (구체 → 일반 순서)
    def rep(s):
        pairs = [
            ('https://seosan-info.github.io/gwacheon/', 'https://seosan-info.github.io/daejeon-junggu/'),
            ('seosan-info.github.io/gwacheon', 'seosan-info.github.io/daejeon-junggu'),
            ('gwacheon', 'daejeon-junggu'), ('GWACHEON_CLINIC', 'JUNGGU_CLINIC'),
            ('/gyeonggi/?me=1', '/daejeon/?me=1'), ('https://seosan-info.github.io/gyeonggi/',
                                                    'https://seosan-info.github.io/daejeon/'),
            ('경기 통합생활정보', '대전 통합생활정보'),
            ('과천공용버스터미널', '대전복합터미널'), ('과천터미널', '대전복합터미널'),
            ('과천시청', '대전 중구청'), ('과천시', '대전 중구'), ('과천역', '중구청역'),
            ('과천중앙공원', '보문산공원'), ('문원동', '문화동'),
            ('과천', '대전 중구'),
            ('경기도·경기버스정보', '국토교통부 TAGO 대전광역시'),
            ('경기버스정보', 'TAGO 대전 버스정보'),
            ('경기', '대전'),
        ]
        for a, b in pairs:
            s = s.replace(a, b)
        return s

    tpl = rep(tpl)

    # 제목·설명·키워드
    n_place = meta['n_place']
    title = f"대전 중구 생활정보 | 병의원·약국·마트·놀이터 {n_place:,}곳 · 축제·공연 {len(events)}건 · 버스노선"
    desc = (f"대전 중구 생활 정보를 한 장에. 병의원·약국 {len(clinics):,}곳, 마트·편의 {sum(1 for p in places if p['g'].startswith('mart')):,}, "
            f"운동·체육 {sum(1 for p in places if p['g'].startswith('fit')):,}, 놀이터·키즈카페 {sum(1 for p in places if p['g'].startswith('park')):,}곳, "
            f"대전 중구청에서 차로 3시간 안 아이 나들이 {len(kids_src):,}곳, 축제·공연·전시 {len(events)}건, "
            f"12월 할인·이벤트 {len(deals['brands'])}개 브랜드({meta['n_deal']}개 지점), 대전 시내버스 {len(bus['city'])}개 노선과 도시철도 1호선 중구 역까지 "
            f"2026년 12월 13일 기준 공개 자료와 지도 교차확인으로 정리했습니다.")
    kw = ("대전 중구, 대전 중구 생활정보, 은행동, 선화동, 대흥동, 목동, 중촌동, 태평동, 유천동, 문화동, 산성동, "
          "성심당, 보문산, 대전오월드, 국립중앙과학관, 대전시립미술관, 중앙시장, 으능정이 문화의거리, "
          "대전 중구 병원, 야간병원, 소아과, 달빛어린이병원, 아이랑 갈만한곳, 키즈카페, 마트 휴무일, 축제, 대전 버스, 지하철")
    tpl = re.sub(r'<title>[^<]*</title>', '<title>' + html.escape(title) + '</title>', tpl, count=1)
    tpl = re.sub(r'<meta name="description" content="[^"]*">',
                 '<meta name="description" content="' + html.escape(desc, quote=True) + '">', tpl, count=1)
    tpl = re.sub(r'<meta name="keywords" content="[^"]*">',
                 '<meta name="keywords" content="' + html.escape(kw, quote=True) + '">', tpl, count=1)

    # og·twitter 문구
    tpl = tpl.replace('대전 중구 — 버스·야간병원·아이랑 갈만한곳·축제·할인 한눈에',
                      '대전 중구 — 버스·야간병원·아이랑 갈만한곳·축제·할인 한눈에')
    tpl = re.sub(r'(<meta property="og:description" content=")[^"]*(")',
                 lambda m: m.group(1) + html.escape(desc, quote=True) + m.group(2), tpl)
    tpl = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")',
                 lambda m: m.group(1) + html.escape(desc, quote=True) + m.group(2), tpl)
    tpl = re.sub(r'(<meta property="og:image:alt" content=")[^"]*(")',
                 lambda m: m.group(1) + '대전 중구 보문산과 도심, 성심당 거리를 그린 수채화풍 일러스트 — 대전 중구 생활정보' + m.group(2), tpl)

    # 동 선택 버튼 — 데이터 건수 많은 동네부터(왼쪽)
    cnt = Counter()
    for p in places:
        cnt[p.get('town') or p.get('jibun') or ''] += 1
    for p in clinics:
        cnt[p.get('town') or p.get('jibun') or ''] += 1
    dongs = [d for d, _ in cnt.most_common() if d and d.endswith('동')]
    town = '\n'.join(f'      <button type="button" data-town="{d}" aria-pressed="false">{d}</button>' for d in dongs)
    tpl = re.sub(r'<div class="townrow" id="townrow" role="group" aria-label="동 선택">.*?</div>',
                 '<div class="townrow" id="townrow" role="group" aria-label="동 선택">\n' + town + '\n    </div>',
                 tpl, flags=re.S)

    # 구·동 필터: 둥근 필 + 가로 1줄 스크롤 (2026-12-13 표준)
    TOWN_CSS = """/* ── 구·읍·면·동 필터: 가로 1줄 스크롤 · 둥근 필 (2026-12-13) ────────── */
.townrow{display:flex;flex-wrap:nowrap;align-items:center;gap:6px;margin:10px 0 2px;padding:2px 0 4px;
  overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:none;-ms-overflow-style:none;
  scroll-snap-type:x proximity}
.townrow::-webkit-scrollbar{display:none}
.townrow button{appearance:none;-webkit-appearance:none;flex:0 0 auto;white-space:nowrap;scroll-snap-align:start;
  border:1px solid var(--line);border-radius:999px;background:#fff;color:var(--ink2);
  font:inherit;font-size:12.8px;font-weight:700;letter-spacing:-.02em;line-height:1.15;padding:7px 13px;cursor:pointer;
  box-shadow:0 1px 1px rgba(22,33,28,.03);transition:background .16s,border-color .16s,color .16s,box-shadow .16s}
@media(hover:hover){.townrow button:hover{border-color:#ccd5cd;background:#fcfcf9}}
.townrow button[aria-pressed="true"]{background:var(--green);border-color:var(--green);color:#fff;
  box-shadow:0 6px 16px rgba(31,107,82,.24)}
.townrow button:focus-visible{outline:2px solid var(--green);outline-offset:2px}
@media(max-width:420px){.townrow button{font-size:12.2px;padding:7px 11px}}
"""
    tpl = tpl.replace('</head>', '<style>' + TOWN_CSS + '</style>\n</head>', 1)

    # 버스 상수 교체
    tpl = re.sub(r'const TERM_INFO = .*?\nconst TERM_ROUTES = .*?\n(?:const TERM_NOTE = .*?\n)?const BUS = \{.*?\};\nconst B_NOTE_CITY = .*?\nconst B_SRC_CITY = .*?\n',
                 lambda m: bus_consts(bus) +
                 'const TERM_NOTE = ' + json.dumps(subway_html(bus), ensure_ascii=False) + ';\n'
                 'const B_NOTE_CITY = "국토교통부 TAGO 대전광역시(도시코드 25) 노선 중 대전 중구 법정동 중심 반경 900m 안에 정류장이 있는 ' + str(len(bus['city'])) + '개 노선입니다. 첫차·막차는 기점 출발·종점 도착 시각이며, 실제 정류장 도착 시각은 실시간 도착 정보에서 확인하세요.";\n'
                 'const B_SRC_CITY = "국토교통부 TAGO 버스운행정보(도시코드 25) · 대전광역시 · 2026-12-13";\n',
                 tpl, flags=re.S)
    tpl = tpl.replace("const TERM_NOTE = '';\n", '', 1)

    # 실시간 버스(TAGO) — 대전광역시 코드 25, 중구 거점 정류장
    tpl = re.sub(r'const NS_DEF = \{ lat: [0-9.]+, lng: [0-9.]+ \};.*?const NS_CITY = "[^"]*";.*?const NS_DEF_LABEL = \'[^\']*\';',
                 "const NS_DEF = { lat: 36.32578123, lng: 127.42133992 };   /* 대전 중구청 */\nconst NS_CITY = \"25\";       /* 대전광역시 TAGO cityCode */\nconst NS_DEF_LABEL = '대전 중구청';",
                 tpl, flags=re.S)
    tpl = re.sub(r'const NS_STOPS = \[.*?\];', 'const NS_STOPS = [];', tpl, flags=re.S)
    tpl = re.sub(r'const NS_HUBS = \[.*?\n\];',
                 """const NS_HUBS = [
  { t:'서대전역', ns:["서대전역", "서대전역입구", "서대전역네거리"] },
  { t:'중구청·중앙로', ns:["중구청", "중구청역", "중앙로역"] },
  { t:'대전복합터미널', ns:["복합터미널", "대전복합터미널", "복합터미널건너"] },
  { t:'보문산공원', ns:["보문산공원", "보문산", "보문산입구"] },
  { t:'서대전네거리역', ns:["서대전네거리역", "서대전네거리"] },
  { t:'대사동·충무체육관', ns:["충무체육관", "대사동", "부사동"] }
];""", tpl, flags=re.S)

    # 데이터 주입
    tpl = tpl.replace('const DATA = __DATA__;',
                      'const DATA = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';')

    # 제보 폼 지역 파라미터
    tpl = tpl.replace('entry.1841348271=%EB%8C%80%EC%A0%84%20%EC%A4%91%EA%B5%AC',
                      'entry.1841348271=' + urllib.parse.quote('대전 중구'))

    os.makedirs(BASE, exist_ok=True)
    open(os.path.join(BASE, 'index.html'), 'w', encoding='utf-8').write(tpl)
    open(os.path.join(BASE, 'data-clinic.js'), 'w', encoding='utf-8').write(
        '/* 대전 중구 병의원·약국 %d곳 — 건강보험심사평가원 공개자료(2026.9.) 기준. */\n' % len(clinics) +
        'window.JUNGGU_CLINIC = ' + json.dumps(clinics, ensure_ascii=False, separators=(',', ':')) + ';\n')

    print('places(shops)', len(places), 'clinics', len(clinics), 'kids', len(kids_src),
          'events', len(events), 'deals', len(deals['brands']), 'bus', len(bus['city']))
    print('dongs', len(dongs), dongs[:8])
    for k in ['__DATA__', '과천', 'gwacheon', 'GWACHEON', '경기', '서초', '충남 유성']:
        print('leftover', k, tpl.count(k))


if __name__ == '__main__':
    main()
