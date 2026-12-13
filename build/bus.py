#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 중구 버스·지하철 — TAGO 대전광역시(도시코드 25) 노선 중 중구를 지나는 노선만 추린다.

- 노선 판정: 대전 중구 법정동 중심(카카오맵 조회) 반경 900m 안에 정류장이 하나라도 있는 노선
- 첫차·막차: TAGO 노선 기점 출발·종점 도착 시각
- 노선도용 routes.json도 중구 노선만 다시 만든다
"""
import json, math, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_ROUTES = '/workspace/work/1213/sites/daejeon/routes.json'
SRC_RAW = '/workspace/daejeon-work/bus_routes_raw.json'
DONGS = os.path.join(BASE, 'raw', 'junggu_dongs.json')
OUT = os.path.join(BASE, 'data', 'bus.json')
R = 0.9   # km

TERM_INFO = {
    "name": "서대전역(중구) · 대전복합터미널(동구)",
    "addr": "중구 계룡로 824(서대전역) · 동구 동서대로 1689(대전복합터미널)",
    "tel": "대전복합터미널 042-628-2800(안내) · 코레일 1544-7788",
    "date": "2026. 12. 13.",
}
TERM_ROUTES = [
    {"id": "dj-0", "dest": "서울(경부·강남)", "kind": "고속", "fare": "예매처 확인", "dur": "약 1시간 50분", "times": [], "note": "대전복합터미널 출발 · 코버스에서 시각 확인"},
    {"id": "dj-1", "dest": "서울(동서울)", "kind": "시외", "fare": "예매처 확인", "dur": "약 2시간", "times": [], "note": "대전복합터미널 출발 · 버스타고에서 시각 확인"},
    {"id": "dj-2", "dest": "부산(부산역)", "kind": "고속", "fare": "예매처 확인", "dur": "약 2시간 40분", "times": [], "note": "대전복합터미널 출발"},
    {"id": "dj-3", "dest": "광주(유스퀘어)", "kind": "고속", "fare": "예매처 확인", "dur": "약 1시간 50분", "times": [], "note": "대전복합터미널 출발"},
    {"id": "dj-4", "dest": "전주", "kind": "시외", "fare": "예매처 확인", "dur": "약 1시간 20분", "times": [], "note": "대전복합터미널 출발"},
    {"id": "dj-5", "dest": "청주", "kind": "시외", "fare": "예매처 확인", "dur": "약 1시간", "times": [], "note": "대전복합터미널 출발"},
    {"id": "dj-6", "dest": "천안", "kind": "시외", "fare": "예매처 확인", "dur": "약 1시간", "times": [], "note": "대전복합터미널 출발"},
]

SUBWAY = [
    ("대전 1호선", "중앙로역", "은행동 · 으능정이 문화의거리·성심당 인근"),
    ("대전 1호선", "중구청역", "선화동 · 중구청·중앙시장 방면"),
    ("대전 1호선", "서대전네거리역", "용두동 · 서대전역·KT&G 인근"),
    ("대전 1호선", "오룡역", "오류동 · 오룡네거리"),
]


def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))


def fmt(t):
    t = str(t or '').zfill(4)
    return (t[:2] + ':' + t[2:]) if len(t) == 4 and t.isdigit() else '—'


def base_no(x):
    import re
    return re.sub(r'\[.*', '', str(x)).strip()


def keyno(x):
    import re
    m = re.match(r'(\d+)', x['no'])
    return (int(m.group(1)) if m else 9999, x['no'])


def main():
    dongs = json.load(open(DONGS, encoding='utf-8'))
    anchors = [(v[0], v[1]) for v in dongs.values()]
    routes = json.load(open(SRC_ROUTES, encoding='utf-8'))['routes']
    raw = json.load(open(SRC_RAW, encoding='utf-8'))

    # 노선번호별 첫차·막차
    by_no = {}
    for r in raw:
        by_no.setdefault(base_no(r['routeno']), []).append(r)

    keep, city = [], []
    for r in routes:
        inside = False
        n_stops = 0
        for c in r.get('cs') or []:
            for s in c.get('stops') or []:
                n_stops += 1
                if not inside and any(hav((s[2], s[3]), a) <= R for a in anchors):
                    inside = True
        if not inside:
            continue
        keep.append(r)
        no = r['no']
        arr = by_no.get(no, [])
        firsts, lasts, dests, types = [], [], [], []
        for x in arr:
            d = f"{x.get('startnodenm')} → {x.get('endnodenm')}"
            if d not in dests:
                dests.append(d)
            if x.get('startvehicletime') not in (None, '', 0):
                firsts.append(str(x['startvehicletime']))
            if x.get('endvehicletime') not in (None, '', 0):
                lasts.append(str(x['endvehicletime']))
            types.append(x.get('routetp') or '')
        t = r.get('type') or (types[0] if types else '시내버스')
        city.append({
            'no': no,
            'dest': ' · '.join(dests[:2]) if dests else ' '.join(
                (c.get('f') or '') + ' → ' + (c.get('t') or '') for c in (r.get('cs') or [])[:1]),
            'first': fmt(min(firsts)) if firsts else '—',
            'last': fmt(max(lasts)) if lasts else '—',
            'times': [],
            'note': f"{t} · 정류장 {n_stops}곳",
        })
    city.sort(key=keyno)
    keep.sort(key=lambda z: keyno({'no': z['no']}))

    out = {
        'city': city,
        'terminal': TERM_INFO,
        'inter': TERM_ROUTES,
        'subway': [{'line': a, 'st': b, 'note': c} for a, b, c in SUBWAY],
    }
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump({'updated': '2026-12-13',
               'source': 'TAGO 국가대중교통정보센터 대전광역시(25) 경유정류소',
               'routes': keep},
              open(os.path.join(BASE, 'routes.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('routes kept', len(keep), 'of', len(routes), 'city rows', len(city))


if __name__ == '__main__':
    main()
