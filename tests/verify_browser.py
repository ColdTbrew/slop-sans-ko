"""Run a real Chromium font load, interaction, screenshot, and normalization audit."""
import functools
import io
import json
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from common import BASE_FONT, integer_score, preprocess, write_json
from train_scorer import load_records, split_records
from fontTools.ttLib import TTFont


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def red_pixels(png):
    rgb = np.asarray(Image.open(io.BytesIO(png)).convert('RGB')).astype(int)
    return int(((rgb[:, :, 0] > 160) & (rgb[:, :, 1] < 125) & (rgb[:, :, 2] < 140)
                & (rgb[:, :, 0] > rgb[:, :, 1] * 1.6)).sum())


def verify():
    screenshots = ROOT / 'screenshots'
    screenshots.mkdir(exist_ok=True)
    handler = functools.partial(Handler, directory=str(ROOT / 'dist'))
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/index.html'
    errors, results = [], {}
    model = json.loads((ROOT / 'data/scorer_model.json').read_text())
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={'width': 1440, 'height': 1200}, device_scale_factor=2)
            page = context.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
            response = page.goto(url)
            assert response.status == 200
            page.wait_for_function('window.demoReady === true')
            assert page.evaluate('document.fonts.check(\'18px "Slop Sans KR"\')')
            for key, filename in [('ai', 'demo_ai_ko.png'), ('human', 'demo_human_ko.png'), ('mixed', 'demo_mixed.png')]:
                page.locator(f'[data-preset="{key}"]').click()
                page.wait_for_timeout(350)
                result = page.evaluate('window.lastMeasurement')
                result['displayed_score'] = float(page.locator('#score').inner_text())
                result['red_pixels'] = red_pixels(page.locator('#editor').screenshot())
                assert result['units'] == integer_score(result['text'], model['weights']), (key, result)
                results[key] = result
                page.screenshot(path=str(screenshots / filename), full_page=True)
            assert results['ai']['displayed_score'] > results['human']['displayed_score'], results
            assert results['ai']['red_pixels'] > 100
            assert results['mixed']['red_pixels'] > 100
            assert results['human']['red_pixels'] == 0
            page.locator('#underline-toggle').uncheck()
            assert red_pixels(page.locator('#editor').screenshot()) == 0
            page.locator('#underline-toggle').check()
            assert red_pixels(page.locator('#editor').screenshot()) > 100
            # Check all whitespace classes, unsupported emoji, digits, and codepoint truncation.
            with TTFont(BASE_FONT) as base:
                cmap = base.getBestCmap()
            samples = ['\t  안녕\n세상 123\r\n', '\u001c\u0085Hello\u00a0world\u3000 42 😀',
                       '가' * 600, '', '  😀  글 ９9', 'gypqj AV To Wa.']
            for sample in samples:
                js = page.evaluate('(t)=>window.slopDemo.preprocess(t)', sample)
                assert js == preprocess(sample, cmap), (repr(sample), repr(js))
            # Exact browser scoring across script boundaries, on held-out documents.
            records = load_records()
            _, valid = split_records(records)
            passages = [records[i]['text'] for i in valid]
            prepared = [preprocess(text, cmap) for text in passages]
            deltas = page.evaluate('(texts)=>texts.map(t=>window.slopDemo.measure(t))', prepared)
            for i, (text, delta) in enumerate(zip(prepared, deltas)):
                assert delta == integer_score(text, model['weights']), (i, delta, text[:80])
            # Real-time editing must update the measurement, not only preset handlers.
            page.locator('#editor').fill('결론적으로, 궁극적으로 새로운 패러다임을 제시합니다.')
            page.wait_for_timeout(200)
            assert '새로운 패러다임' in page.evaluate('window.lastMeasurement.text')
            # Size slider changes the editor type size and its readout.
            page.set_viewport_size({'width': 1440, 'height': 900})
            page.locator('#size').fill('44')
            assert page.evaluate('getComputedStyle(document.querySelector("#editor")).fontSize') == '44px'
            assert page.locator('#size-value').inner_text().lower() == '44 px'
            page.locator('#size').fill('30')
            assert page.evaluate('getComputedStyle(document.querySelector("#editor")).fontSize') == '30px'
            # At 1440x900 the footer and download links are fully inside the viewport.
            page.locator('[data-preset="ai"]').click()
            page.wait_for_timeout(200)
            assert page.evaluate('document.documentElement.scrollHeight <= innerHeight')
            for selector in ('footer', '.downloads'):
                box = page.locator(selector).bounding_box()
                assert box['y'] >= 0 and box['y'] + box['height'] <= 900, (selector, box)
            for link in page.locator('a[download]').all():
                assert page.request.get(link.evaluate('a=>a.href')).status == 200
            # A responsive pass catches horizontal overflow and keeps the controls usable.
            page.set_viewport_size({'width': 390, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.locator('[data-preset="human"]').click()
            assert page.locator('#score').is_visible()
            page.set_viewport_size({'width': 1440, 'height': 900})
            page.evaluate('document.body.classList.add("closeup-mode")')
            page.locator('#closeup').screenshot(path=str(screenshots / 'closeup_underlines.png'))
            assert red_pixels((screenshots / 'closeup_underlines.png').read_bytes()) > 200
            # JS-disabled page still loads the font and produces red COLR underlines.
            no_js = browser.new_context(java_script_enabled=False, device_scale_factor=2)
            static = no_js.new_page()
            static.goto(url, wait_until='networkidle')
            assert red_pixels(static.locator('#editor').screenshot()) > 100
            no_js.close()
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    write_json(screenshots / 'browser_results.json', dict(presets=results, errors=errors, checks={
        'font_loaded': True, 'ai_above_human': True, 'human_zero_red_pixels': True,
        'toggle': True, 'size_slider': True, 'footer_visible_1440x900': True, 'live_edit': True, 'mobile_no_overflow': True,
        'python_js_preprocessing_equal': True, 'exact_browser_score_passages': len(prepared) + 3, 'javascript_disabled_underlines': True}))
    print('Chromium verification passed; scores:', {k: r['displayed_score'] for k, r in results.items()})
    print('Saved all four screenshots to', screenshots)


if __name__ == '__main__':
    verify()
