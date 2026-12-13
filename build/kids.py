#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 중구 아이 나들이 — 충청·전북 기존 지역 사이트의 수집 풀을 모아 중구청 기준으로 다시 계산.

1) 대전·세종·충남·충북·전북 사이트의 kids 풀을 읽어 이름·좌표로 중복 제거
2) 대전 중구청(36.32578123, 127.42133992) 출발 OSRM 실제 도로 소요시간
3) 1h(≤60분)·2h(≤120분)·3h(≤180분) 밴드, 3시간 초과 제외
"""
import json, math, os, re, time, urllib.parse, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = '/workspace/work/1213/sites'
POOLS = ['daejeon', 'sejong', 'gongju', 'nonsan-buyeo', 'cheonan', 'asan', 'yesan', 'naepo',
         'boryeong', 'seocheon', 'taean', 'geumsan', 'okcheon', 'cheongju', 'chungju', 'jecheon',
         'jeonju', 'iksan', 'gunsan', 'wanju', 'jeongeup', 'gimje', 'jinan-muju']
ORIGIN = (36.32578123, 127.42133992)   # 대전 중구청


def load(name):
    p = os.path.join(SITES, name, 'index.html')
    s = open(p, encoding='utf-8', errors='ignore').read()
    i = s.index('const DATA = ')
    j = s.index('\n', i)
    return json.loads(s[i + 13:j].rstrip(' ;'))


def norm(s):
    return re.sub(r'[\s()\[\]\-·.,]', '', s or '').lower()


def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))


BAD_RE = re.compile(r'(과천|서초|부천|안양|수원|인천|서울|청주|천안)[^.]{0,14}(시청|구청|에서)?\s*(차로\s*\d+\s*분|에서\s*차로)')

# 시·군·구 이름만 있는 라벨은 지역명을 붙여 읽기 좋게 만든다
BARE_GU = {'중구': '대전 중구', '동구': '대전 동구', '서구': '대전 서구',
           '유성구': '대전 유성구', '대덕구': '대전 대덕구'}

KIND_LABEL = {
    'nature': '공원·수목원', 'water': '물놀이·강·바다', 'museum': '박물관·전시',
    'theme': '테마파크·체험', 'zoo': '동물원·목장', 'kids': '키즈카페·실내놀이터',
    'etc': '나들이',
}


def clean_region(x):
    r = (x.get('region') or x.get('gu') or '').strip().replace('대전 광역시', '대전').replace('대전광역시', '대전')
    if r in BARE_GU:
        return BARE_GU[r]
    if r.startswith('대전'):
        return '대전 ' + r.replace('대전', '').strip() if r.strip() != '대전' else '대전'
    return r or '인근 지역'


def clean_desc(x, mins, km):
    d = (x.get('desc') or '').strip()
    # 다른 지역 기준으로 쓴 문장(…시청/군청/구청에서 차로 N분 …)은 걷어낸다
    parts = re.split(r'(?<=[.。])\s+', d)
    parts = [q for q in parts if not re.search(r'(시청|군청|구청).{0,8}(차로|에서)|차로\s*약?\s*\d+\s*분|\d+(\.\d+)?\s*km', q)]
    d = ' '.join(parts).strip()
    if len(d) < 8:
        d = f"{clean_region(x)}에 있는 {KIND_LABEL.get(x.get('kt'), '나들이')}입니다."
    return f"{d} 대전 중구청에서 차로 약 {mins}분({km}km)."


def main():
    seen, items = {}, []
    for name in POOLS:
        try:
            d = load(name)
        except Exception as e:
            print('skip', name, e)
            continue
        for x in d.get('kids') or []:
            try:
                lat, lng = float(x['lat']), float(x['lng'])
            except Exception:
                continue
            if not (33 < lat < 39 and 124 < lng < 132):
                continue
            n = (x.get('n') or '').strip()
            if not n:
                continue
            k = norm(n)
            if k in seen:
                old = seen[k]
                if (bool(x.get('fee')) + bool(x.get('hours')) + bool(x.get('age'))) > \
                   (bool(old.get('fee')) + bool(old.get('hours')) + bool(old.get('age'))):
                    items[items.index(old)] = x
                    seen[k] = x
                continue
            seen[k] = x
            items.append(x)
    print('unique', len(items), flush=True)

    cand = [x for x in items if hav(ORIGIN, (float(x['lat']), float(x['lng']))) <= 175]
    print('within 175km', len(cand), flush=True)

    pts = [(float(x['lat']), float(x['lng'])) for x in cand]
    dur = [None] * len(cand)
    B = 89                      # 배치마다 첫 좌표는 항상 기준점(중구청)
    for s in range(0, len(pts), B):
        chunk = [ORIGIN] + pts[s:s + B]
        path = ';'.join(f'{lo:.6f},{la:.6f}' for la, lo in chunk)
        url = f'https://router.project-osrm.org/table/v1/driving/{path}?sources=0&annotations=duration,distance'
        got = False
        for attempt in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'junggu-build/1.0'}),
                                            timeout=60) as r:
                    js = json.loads(r.read().decode())
                durs = js['durations'][0][1:]
                dist = js['distances'][0][1:]
                for i, (du, di) in enumerate(zip(durs, dist)):
                    idx = s + i
                    if 0 <= idx < len(dur):
                        dur[idx] = None if du is None else (du, di)
                got = True
                break
            except Exception as e:
                print('osrm retry', s, e, flush=True)
                time.sleep(2 + attempt)
        print('batch', s, 'ok' if got else 'fail', flush=True)
        time.sleep(0.3)
    ok = [(x, d) for x, d in zip(cand, dur) if d and d[0] is not None]
    print('routed', len(ok), flush=True)

    out = []
    for x, (sec, m) in ok:
        mins = max(1, round(sec / 60 * 1.03))
        km = round(m / 1000, 1)
        band = '1h' if mins <= 60 else ('2h' if mins <= 120 else ('3h' if mins <= 180 else None))
        if not band:
            continue
        fee = (x.get('fee') or '').strip()
        hours = (x.get('hours') or '').strip()
        age = (x.get('age') or '').strip()
        item = {
            'n': x['n'].strip(), 'region': clean_region(x), 'min': mins, 'km': km, 'band': band,
            'g': band,
            'age': age if age and age != '확인 안내' else '전체',
            'fee': fee if fee and '확인' not in fee else '요금 확인 필요',
            'hours': hours if hours and '확인' not in hours else '운영시간 확인 필요',
            'addr': x.get('addr') or '', 'lat': float(x['lat']), 'lng': float(x['lng']),
            'indoor': bool(x.get('indoor')), 'kind': x.get('kind') or '나들이',
            'kt': x.get('kt') or 'etc',
            'cat': 'kids',
            'desc': clean_desc(x, mins, km),
            'drive_from': '대전 중구청',
            'note': f"거리·시간: 대전 중구청 출발 OSRM 도로경로 ×1.03 보정 = {mins}분 · {km}km (2026-12-13 기준)",
            'naver': x.get('naver') or '',
            'kakao': x.get('kakao') or '',
            'src': '카카오맵·구글 지도 확인',
        }
        if not item['naver']:
            item['naver'] = 'https://map.naver.com/p/search/' + urllib.parse.quote(item['n'])
        out.append(item)
    order = {'1h': 0, '2h': 1, '3h': 2}
    out.sort(key=lambda z: (order[z['band']], z['min'], z['n']))
    json.dump(out, open(os.path.join(BASE, 'data', 'kids_raw.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    from collections import Counter
    print('kept', len(out), Counter(z['band'] for z in out))
    print('junggu-local', sum(1 for z in out if '중구' in (z['region'] or '')))


if __name__ == '__main__':
    main()
