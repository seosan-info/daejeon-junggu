#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""카카오맵 공개 검색으로 대전 중구 상가(마트·운동·놀이터·키즈) 수집."""
import json, os, re, sys, time, urllib.parse, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'raw')
UA = 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'

QUERIES = {
    'mart_big': ['대전 중구 대형마트', '대전 중구 이마트', '대전 중구 롯데마트', '대전 중구 코스트코',
                 '대전 중구 홈플러스', '대전 중구 하나로마트', '대전 중구 농협 하나로마트', '대전 중구 메가마트'],
    'mart_small': ['대전 중구 슈퍼마켓', '대전 중구 식자재마트', '대전 중구 청과', '대전 중구 정육점',
                   '대전 중구 반찬가게'],
    'mart_cvs': ['대전 중구 편의점', '대전 중구 GS25', '대전 중구 CU편의점', '대전 중구 세븐일레븐', '대전 중구 이마트24'],
    'mart_life': ['대전 중구 다이소', '대전 중구 생활용품'],
    'mart_market': ['대전 중구 전통시장', '대전 중구 재래시장'],
    'fit_public': ['대전 중구 수영장', '대전 중구 체육센터', '대전 중구 국민체육센터', '대전 중구 구민체육센터',
                   '대전 중구 테니스장', '대전 중구 축구장', '대전 중구 배드민턴'],
    'fit_gym': ['대전 중구 헬스장', '대전 중구 피트니스', '대전 중구 PT'],
    'fit_yoga': ['대전 중구 요가', '대전 중구 필라테스'],
    'fit_golf': ['대전 중구 골프연습장', '대전 중구 스크린골프', '대전 중구 실내골프'],
    'fit_martial': ['대전 중구 태권도', '대전 중구 합기도', '대전 중구 주짓수', '대전 중구 복싱'],
    'park_play': ['대전 중구 어린이공원', '대전 중구 근린공원', '대전 중구 놀이터', '대전 중구 공원'],
    'park_kids': ['대전 중구 키즈카페', '대전 중구 실내놀이터', '대전 중구 어린이놀이터'],
}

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
    return re.sub(r'[\s()\[\]\-·.,]', '', s or '').lower()

def main():
    groups = sys.argv[1].split(',') if len(sys.argv) > 1 else list(QUERIES)
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 230
    cache_path = os.path.join(RAW, 'kakao_places.json')
    cache = json.load(open(cache_path, encoding='utf-8')) if os.path.exists(cache_path) else {}
    done_path = os.path.join(RAW, 'harvest_done.json')
    done = json.load(open(done_path, encoding='utf-8')) if os.path.exists(done_path) else []
    t0 = time.time()
    for g in groups:
        for q in QUERIES[g]:
            key = g + '|' + q
            if key in done:
                continue
            if time.time() - t0 > budget:
                print('budget', g, q, flush=True)
                json.dump(cache, open(cache_path, 'w', encoding='utf-8'), ensure_ascii=False)
                json.dump(done, open(done_path, 'w', encoding='utf-8'), ensure_ascii=False)
                return
            got = 0
            for page in range(1, 8):
                places = search(q, page)
                if not places:
                    break
                stop = True
                for p in places:
                    addr = (p.get('address') or '') + ' ' + (p.get('new_address') or '')
                    if ('대전' not in addr) or ('중구' not in addr):
                        continue
                    stop = False
                    pid = p.get('confirmid')
                    if pid and (pid not in cache or not cache[pid].get('lon')):
                        cache[pid] = {k: p.get(k) for k in
                                      ('confirmid', 'name', 'address', 'new_address', 'tel', 'lat', 'lon',
                                       'cate_name_depth1', 'cate_name_depth2', 'cate_name_depth3',
                                       'last_cate_name', 'brandName', 'homepage', 'addinfo_parking',
                                       'addinfo_nursery', 'meta_keywords_disp')}
                        cache[pid]['g'] = g
                        got += 1
                if stop:
                    break
                time.sleep(0.15)
            done.append(key)
            print(g, q, got, flush=True)
            json.dump(cache, open(cache_path, 'w', encoding='utf-8'), ensure_ascii=False)
            json.dump(done, open(done_path, 'w', encoding='utf-8'), ensure_ascii=False)
    print('total cached', len(cache))

if __name__ == '__main__':
    main()
