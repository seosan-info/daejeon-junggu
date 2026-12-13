#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 중구 축제·공연 — 대전시 행사안내(대전 시 사이트 수집분) + 인접 시·군 사이트 공개 일정.

- 2026-12-13 ~ 2027-02-28 안에 끝나는 일정만(3개월 제한). 그 뒤 종료되는 상설·장기 전시는 뺀다.
- 대전 중구청에서 차로 2시간 이내(대전 안은 모두 포함, 인접 시·군은 OSRM 실측)만.
"""
import json, os, re, time, urllib.parse, urllib.request, math

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, 'data', 'events.json')
SITES = '/workspace/work/1213/sites'
DAEJEON_EVENTS = '/workspace/daejeon-work/events_daejeon.json'
ORIGIN = (36.32578123, 127.42133992)     # 대전 중구청
UAS = 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'
TODAY, LIMIT = '2026-12-13', '2027-02-28'
NEAR = ['sejong', 'gongju', 'nonsan-buyeo', 'cheonan', 'asan', 'cheongju', 'chungju',
        'geumsan', 'okcheon', 'yesan', 'naepo', 'boryeong', 'jeonju', 'iksan', 'gunsan']


def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))


def kakao(q):
    url = 'https://search.map.kakao.com/mapsearch/map.daum?q=' + urllib.parse.quote(q)
    for _ in range(2):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UAS})
            return json.loads(urllib.request.urlopen(req, timeout=15).read().decode('utf-8', 'replace')).get('place') or []
        except Exception:
            time.sleep(1)
    return []


RE_FULL = re.compile(r'(20\d{2})\s*[.\-/]\s*(\d{1,2})\s*[.\-/]\s*(\d{1,2})')
RE_MD = re.compile(r'(?<!\d)(\d{1,2})\s*[.\-/]\s*(\d{1,2})(?!\d)')


def _dates(p):
    """기간 문자열에서 날짜를 순서대로 뽑는다. '2026.12.18(금)~12.19(토)'처럼 뒤쪽에 해가 없으면 앞 해를 물려받는다."""
    p = (p or '').strip()
    out, year, prev_m = [], None, None
    for seg in re.split(r'[~～]', p):
        f = RE_FULL.search(seg)
        if f:
            y, m, d = int(f.group(1)), int(f.group(2)), int(f.group(3))
            if 1 <= m <= 12 and 1 <= d <= 31:
                year = y
                out.append(f"{y:04d}-{m:02d}-{d:02d}")
                prev_m = m
            continue
        m2 = RE_MD.search(seg)
        if m2:
            m, d = int(m2.group(1)), int(m2.group(2))
            if not (1 <= m <= 12 and 1 <= d <= 31):
                continue
            y = year if year else (2026 if m == 12 else 2027 if m in (1, 2) else 2026)
            if year and prev_m and m + 6 < prev_m:      # 12월 → 1월처럼 해가 넘어가는 경우
                y = year + 1
            out.append(f"{y:04d}-{m:02d}-{d:02d}")
            prev_m = m
    return out


def parse_period_end(p):
    """'2026-10-30(금)~12-20(일)' / '2026.12.19(토)' / '상설 운영 · 02.15까지' → 끝 날짜 ISO."""
    ds = _dates(p)
    return ds[-1] if ds else ''


def parse_period_start(p):
    ds = _dates(p)
    return ds[0] if ds else ''


def months_of(a, b):
    span = ['2026-12', '2027-01', '2027-02']
    if not b:
        return []
    if not a or a > b:
        a = b          # 시작일이 없는 자료(상설·'…까지')는 끝나는 달로 귀속
    y0, m0 = int(a[:4]), int(a[5:7])
    y1, m1 = int(b[:4]), int(b[5:7])
    cur, end, out = y0 * 12 + m0 - 1, y1 * 12 + m1 - 1, []
    while cur <= end:
        k = f'{cur // 12}-{cur % 12 + 1:02d}'
        if k in span:
            out.append(k)
        cur += 1
    return out


FEST = {'festival', 'fest', 'market'}
EXH = {'exhibition', 'exh'}


def cat_of(kind):
    """원자료 종류 → 탭 소분류(축제·행사 / 공연 / 전시)."""
    k = (kind or '').lower()
    if k in FEST:
        return 'festival', '축제·행사'
    if k in EXH:
        return 'perf', '전시'
    return 'perf', '공연'


def norm(s):
    return re.sub(r'[\s()\[\]\-·.,\[\]《》<>:：]', '', s or '').lower()


def drive_osrm(pts):
    """중구청 → 각 좌표 OSRM 실측(분)."""
    res = [None] * len(pts)
    B = 89
    for s in range(0, len(pts), B):
        chunk = [ORIGIN] + pts[s:s + B]
        path = ';'.join(f'{lo:.6f},{la:.6f}' for la, lo in chunk)
        url = f'https://router.project-osrm.org/table/v1/driving/{path}?sources=0&annotations=duration'
        for attempt in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'junggu-build/1.0'}),
                                            timeout=60) as r:
                    js = json.loads(r.read().decode())
                for i, du in enumerate(js['durations'][0][1:]):
                    idx = s + i
                    if 0 <= idx < len(res):
                        res[idx] = None if du is None else max(1, round(du / 60 * 1.03))
                break
            except Exception as e:
                print('osrm retry', s, e, flush=True)
                time.sleep(2)
        time.sleep(0.3)
    return res


def main():
    raw = []

    # ── 1) 대전시 행사안내 수집분
    dj = json.load(open(DAEJEON_EVENTS, encoding='utf-8'))
    venues = {}
    for x in dj:
        a, b = x.get('a') or '', x.get('b') or ''
        if not b or b < TODAY or b > LIMIT:
            continue
        raw.append({'src': 'daejeon', 'x': x, 'a': a, 'b': b})
        venues.setdefault(x.get('venue') or '', None)
    print('daejeon kept', len(raw), 'venues', len(venues), flush=True)
    for v in list(venues):
        if not v:
            continue
        got = kakao('대전 ' + v)
        if got:
            venues[v] = (float(got[0]['lat']), float(got[0]['lon']))
        time.sleep(0.15)
    # 대전시청/시립미술관 등 동 이름만 있는 곳은 대전 시내 좌표로 보정
    for v, c in venues.items():
        if not c:
            venues[v] = ORIGIN
    print('venue coords', sum(1 for v in venues.values() if v), flush=True)

    # ── 2) 인접 시·군 사이트 공개 일정
    near = []
    for name in NEAR:
        p = os.path.join(SITES, name, 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        try:
            i = s.index('const DATA = ')
            j = s.index('\n', i)
            d = json.loads(s[i + 13:j].rstrip(' ;'))
        except Exception as e:
            print('skip', name, e)
            continue
        for x in d.get('events') or []:
            b = parse_period_end(x.get('period'))
            a = parse_period_start(x.get('period'))
            if not b or b < TODAY or b > LIMIT:
                continue
            try:
                lat, lng = float(x['lat']), float(x['lng'])
            except Exception:
                continue
            near.append({'src': name, 'x': x, 'a': a, 'b': b, 'lat': lat, 'lng': lng})
    print('near candidates', len(near), flush=True)

    # 중복(같은 이름·장소) 제거 — 대전·인접 사이트가 같은 일정을 담는 경우
    seen = set()
    for r in raw:
        seen.add((norm(r['x'].get('name')), norm(r['x'].get('venue'))))
    near2 = []
    for r in near:
        k = (norm(r['x'].get('name')), norm(r['x'].get('venue')))
        if k in seen:
            continue
        seen.add(k)
        near2.append(r)

    # 직선 130km 1차 컷 → OSRM
    near3 = [r for r in near2 if hav(ORIGIN, (r['lat'], r['lng'])) <= 130]
    print('near within 130km', len(near3), flush=True)
    mins = drive_osrm([(r['lat'], r['lng']) for r in near3])
    near4 = []
    for r, m in zip(near3, mins):
        if m is None:
            continue
        r['mins'] = m
        if m <= 120:
            near4.append(r)
    print('near within 2h', len(near4), flush=True)

    out = []
    for r in raw:
        x = r['x']
        v = x.get('venue') or ''
        lat, lng = venues.get(v) or ORIGIN
        if hav(ORIGIN, (lat, lng)) > 1:
            m = drive_osrm([(lat, lng)])[0] or 1
        else:
            m = 1
        if m > 120:
            continue
        _k, _tl = cat_of(x.get('kind'))
        out.append({
            'tlabel': _tl, 'kind': _k,
            'name': x.get('name'), 'region': '대전', 'venue': v,
            'address': x.get('address') or '', 'period': x.get('period'),
            'time': x.get('time') or '', 'age': x.get('age') or '전체 관람가',
            'fee': x.get('fee') or '요금 확인 필요', 'desc': x.get('desc') or '',
            'link': x.get('link') or '', 'status': x.get('status') or '',
            'months': months_of(r['a'], r['b']), 'exh': bool(x.get('exh')),
            'a': r['a'], 'b': r['b'], 'lat': lat, 'lng': lng,
            'drive_min': m, 'drive_from': '대전 중구청',
        })
    for r in near4:
        x = r['x']
        _k, _tl = cat_of(x.get('kind'))
        out.append({
            'tlabel': _tl, 'kind': _k,
            'name': x.get('name'), 'region': x.get('region') or '',
            'venue': x.get('venue') or '', 'address': x.get('address') or '',
            'period': x.get('period'), 'time': x.get('time') or '',
            'age': x.get('age') or '전체 관람가', 'fee': x.get('fee') or '요금 확인 필요',
            'desc': x.get('desc') or '', 'link': x.get('link') or '',
            'status': x.get('status') or '', 'months': months_of(r['a'], r['b']),
            'exh': bool(x.get('exh')), 'a': r['a'], 'b': r['b'],
            'lat': r['lat'], 'lng': r['lng'], 'drive_min': r['mins'], 'drive_from': '대전 중구청',
        })

    # 마감 가까운 순
    out.sort(key=lambda z: (z['b'], z['a'], z['name']))
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    print('total', len(out), Counter(z['kind'] for z in out),
          'months', Counter(m for z in out for m in z['months']))
    print('daejeon', sum(1 for z in out if z['region'] == '대전'), 'near', sum(1 for z in out if z['region'] != '대전'))


if __name__ == '__main__':
    main()
