#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""서초구 사이트 로컬 자체검증 — Playwright (384px·390px) + 정적 페이지."""
import json, os, re, threading, http.server, socketserver, functools, time

ROOT = '/workspace/work/daejeon-junggu'
PORT = 8813
WIDTHS = (384, 390)
PAGES = ['/guide/', '/guide/dong/', '/guide/dong/eunhaeng-dong/', '/guide/dong/daeheung-dong/',
         '/guide/dong/seonhwa-dong/', '/guide/dong/taepyeong-dong/', '/guide/dong/munhwa-dong/',
         '/guide/hospital/', '/guide/mart/', '/guide/sports/', '/guide/kids/', '/guide/trip/',
         '/guide/event/', '/guide/deal/', '/guide/bus/', '/routes.json']
ASSETS = ['/sitemap.xml', '/robots.txt', '/manifest.json', '/sw.js', '/data-clinic.js',
          '/banner.jpg', '/og.jpg', '/icon-192.png', '/icon-512.png', '/.nojekyll']

def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.4)

def main():
    serve()
    R = {'widths': {}, 'tabs': {}, 'tabcards': {}, 'errors': [], 'pages': {},
         'undef': 0, 'nan': 0, 'tel010': 0, 'seosan': 0, 'gwacheon': 0, 'geo': {}, 'overflow': []}
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w in WIDTHS:
            ctx = b.new_context(viewport={'width': w, 'height': 860}, is_mobile=True, has_touch=True, locale='ko-KR')
            pg = ctx.new_page()
            console, perr = [], []
            pg.on('console', lambda m: console.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: perr.append(str(e)))
            r = pg.goto(f'http://127.0.0.1:{PORT}/', wait_until='load', timeout=90000)
            pg.wait_for_timeout(1800)
            R['widths'][str(w)] = (pg.evaluate('document.documentElement.scrollWidth'),
                                   pg.evaluate('window.innerWidth'))
            tabs = pg.eval_on_selector_all('#tabs [role=tab]', 'els=>els.map(e=>e.textContent.trim())')
            R['tabs'][str(w)] = len(tabs)
            detail = {}
            ntab = pg.eval_on_selector_all('#tabs [role=tab]', 'e=>e.length')
            for ti in range(ntab):
                loc = pg.locator('#tabs [role=tab]').nth(ti)
                label = loc.inner_text().strip().split('\n')[0]
                loc.click()
                pg.wait_for_timeout(450)
                cards = pg.eval_on_selector_all('#list .card, #list .dcard, #list .tcard, #list .hd-card', 'e=>e.length')
                sw = pg.evaluate('document.documentElement.scrollWidth')
                iw = pg.evaluate('window.innerWidth')
                if sw > iw + 1:
                    R['overflow'].append((w, label, sw, iw))
                detail[label] = cards
            R['tabcards'][str(w)] = detail
            body = pg.inner_text('body')
            R['undef'] += len(re.findall(r'\bundefined\b', body))
            R['nan'] += len(re.findall(r'\bNaN\b', body))
            R['tel010'] += len(re.findall(r'010-\d{4}-\d{4}', body))
            R['seosan'] += body.count('서산')
            R['gwacheon'] += body.count('과천')
            R['errors'].append({'width': w, 'console': console[:8], 'pageerror': perr[:8]})
            # 동 필터: townrow 첫 동네 버튼 → 카드 수 변화 확인
            tb = pg.eval_on_selector_all('#townrow button', 'els=>els.map(e=>e.textContent.trim())')
            R.setdefault('towns', {})[str(w)] = tb[:30]
            if len(tb) > 1:
                # 병의원 탭에서 동네 필터 적용
                pg.locator('#tabs [role=tab]').nth(0).click()
                pg.wait_for_timeout(400)
                before = pg.eval_on_selector_all('#list .card', 'e=>e.length')
                pg.locator('#townrow button').nth(1).click()
                pg.wait_for_timeout(400)
                after = pg.eval_on_selector_all('#list .card', 'e=>e.length')
                pressed = pg.eval_on_selector_all('#townrow button', 'els=>els[1].getAttribute("aria-pressed")')
                R.setdefault('townfilter', {})[str(w)] = {'dong': tb[1], 'before': before, 'after': after, 'pressed': pressed}
                pg.locator('#townrow button').nth(1).click()
                pg.wait_for_timeout(300)
            # 위치 버튼: 카드의 가까운순 칩(=#geobtn.click) → 차단 안내 + 팝업
            chip = pg.query_selector('.distbtn')
            if chip:
                chip.click()
            else:
                pg.evaluate("document.getElementById('geobtn').click()")
            pg.wait_for_timeout(1800)
            R['geo'][str(w)] = {
                'modal': pg.is_visible('#locmodal'),
                'msg': pg.evaluate("(document.getElementById('geomsg')||{}).textContent||''"),
                'btn': pg.evaluate("!!document.getElementById('geobtn')"),
            }
            for path in PAGES:
                resp = pg.goto(f'http://127.0.0.1:{PORT}{path}', wait_until='load')
                R['pages'][path] = resp.status if resp else None
            import urllib.request
            for path in ASSETS:
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{PORT}{path}', timeout=30) as rr:
                        R['pages'][path] = rr.status
                except Exception as e:
                    R['pages'][path] = 'ERR:' + str(e)[:40]
            ctx.close()
        b.close()
    print(json.dumps(R, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
