#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""대전 중구 내주변할인 — 12월 공용 이벤트(대전 통합본) + 카카오맵 중구 지점."""
import json, os, re, time, urllib.parse, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, 'data', 'deals.json')
SRC = '/workspace/daejeon-work/deals_daejeon.json'
UA = 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'
AREA = '대전 중구'


def search(q, page=1):
    url = 'https://search.map.kakao.com/mapsearch/map.daum?q=' + urllib.parse.quote(q) + f'&page={page}'
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode('utf-8', 'replace')).get('place') or []
        except Exception:
            time.sleep(1 + attempt)
    return []


def norm(s):
    return re.sub(r'[\s()\[\]\-·.,+]', '', s or '').lower()


def main():
    src = json.load(open(SRC, encoding='utf-8'))
    brands = src['brands']
    out = []
    for b in brands:
        bn = b['name']
        key = norm(bn)
        stores, seen = [], set()
        for page in range(1, 4):
            for p in search(bn + ' ' + AREA, page):
                addr = (p.get('address') or '') + ' ' + (p.get('new_address') or '')
                if '중구' not in addr or '대전' not in addr:
                    continue
                nm = p.get('name') or ''
                bname = p.get('brandName') or ''
                if key not in norm(nm) and key not in norm(bname):
                    continue
                if bn == '이마트' and ('이마트24' in nm or '노브랜드' in nm or '에브리데이' in nm):
                    continue
                pid = p.get('confirmid')
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                stores.append({
                    'n': nm,
                    'addr': (p.get('new_address') or p.get('address') or '').replace('대전광역시', '대전'),
                    'full': (p.get('address') or p.get('new_address') or '').replace('대전광역시', '대전'),
                    'hours': '매장 문의',
                    'tel': p.get('tel') or '',
                    'lat': p.get('lat'), 'lng': p.get('lon'),
                    'kakao': f"https://place.map.kakao.com/{pid}",
                    'naver': 'https://map.naver.com/p/search/' + urllib.parse.quote(f"{nm} 대전 중구"),
                })
            time.sleep(0.15)
        if not stores:
            print('no stores', bn, flush=True)
            continue
        evs = b.get('events') or []
        first = evs[0]['t'] if evs else ''
        item = {
            'id': b['id'], 'name': bn, 'cat': b['cat'], 'catLabel': b['catLabel'], 'icon': b.get('icon'),
            'desc': f"대전 중구 {bn} {len(stores)}곳. " + (first[:60] + (' 외 %d건.' % (len(evs) - 1) if len(evs) > 1 else '.') if first else '진행 중인 공식 이벤트는 없습니다.'),
            'events': evs, 'stores': stores, 'live': bool(evs),
            'hs': b.get('hs'), 'ht': b.get('ht'),
        }
        out.append(item)
        print(bn, len(stores), flush=True)
    out.sort(key=lambda x: (-len(x['stores'])))
    json.dump({'brands': out, 'updated': '2026-12-13'}, open(OUT, 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('brands', len(out), 'stores', sum(len(x['stores']) for x in out))


if __name__ == '__main__':
    main()
