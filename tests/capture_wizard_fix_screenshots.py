#!/usr/bin/env python3
"""Screenshots for wizard layout + action hint (390px, mocked API)."""
from __future__ import annotations

import json
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from capture_tz_screenshots import (
    INIT_SCRIPT,
    MOCK_STATE,
    TELEGRAM_MOCK_JS,
    USAGE_OK,
    api_path_in_url,
    goto_journal_wizard,
    install_api_routes,
    install_telegram_mock,
    server,
    set_range,
    wait_quota_text,
)

ROOT = Path(__file__).resolve().parents[1]
ART = Path("/opt/cursor/artifacts")
ART.mkdir(parents=True, exist_ok=True)
VIEWPORT = {"width": 390, "height": 844}

HINT_SCRIPT = INIT_SCRIPT.replace(
    """  if (path.includes('/v1/assistant/hint')) {
    return Promise.resolve({ok: false, status: 429, json: () => Promise.resolve(window.__aiUsage)});
  }""",
    """  if (path.includes('/v1/assistant/hint')) {
    let payload = {};
    try { payload = JSON.parse((opts && opts.body) || '{}'); } catch (e) {}
    const balanced = [
      'Сейчас отчёт отстаёт, но раньше я сдавал вовремя — могу успеть сейчас.',
      'Один ответ клиента ещё не определяет мой доход.',
      'Задержка болезненна, но я уже решал похожие ситуации.'
    ];
    const action = [
      'Сверить план отчёта на 15 минут.',
      'Написать клиенту короткое уточняющее сообщение.',
      'Выписать три факта за и три против мысли.'
    ];
    const suggestions = payload.field === 'action' ? action : balanced;
    const next = Math.max(0, Number(window.__aiUsage.remaining || 14) - 1);
  window.__aiUsage = Object.assign({}, window.__aiUsage, {remaining: next});
    return Promise.resolve({ok: true, status: 200, json: () => Promise.resolve(Object.assign({ok: true, suggestions}, window.__aiUsage))});
  }""",
)


def main():
    from playwright.sync_api import sync_playwright

    srv = server()
    time.sleep(0.2)
    shots = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport=VIEWPORT, device_scale_factor=2)
        page = ctx.new_page()
        page.add_init_script(HINT_SCRIPT)
        install_api_routes(page, USAGE_OK)
        install_telegram_mock(page)

        def snap(name):
            path = ART / f"{name}.png"
            page.screenshot(path=str(path), full_page=True)
            shots.append(path)

        page.goto("http://127.0.0.1:18877/index.html", wait_until="networkidle")
        page.evaluate(
            "(st) => localStorage.setItem('put-k-sebe-v1', JSON.stringify(st))",
            MOCK_STATE,
        )
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(1200)

        goto_journal_wizard(page)
        page.wait_for_timeout(400)
        snap("tz-fix-wizard-step1")

        page.locator('[data-field="situation"]').fill(
            "Отправил предложение клиенту, но он не ответил"
        )
        page.locator('[data-field="thought"]').fill(
            "Я никогда не смогу нормально зарабатывать"
        )
        set_range(page, "before", 85)
        page.get_by_role("button", name="Далее →").click()
        page.wait_for_timeout(500)
        page.locator('[data-emotion-group="Тревога и страх"]').click()
        page.wait_for_timeout(200)
        page.locator('[data-emotion="Тревога"]').click()
        page.wait_for_timeout(350)
        snap("tz-fix-wizard-step2")

        page.get_by_role("button", name="Далее →").click()
        page.wait_for_timeout(600)
        wait_quota_text(page, r"Осталось подсказок: \d+")
        snap("tz-fix-wizard-step3-buttons")

        page.locator('[data-field="balanced"]').fill(
            "Сейчас отчёт отстаёт, но раньше я сдавал вовремя."
        )
        page.locator('[data-assistant-hint="action"]').click()
        page.get_by_text("Нажми, чтобы вставить").wait_for(timeout=8000)
        page.wait_for_timeout(300)
        snap("tz-fix-wizard-step3-action-sheet")

        browser.close()

    srv.shutdown()
    print(json.dumps([str(x) for x in shots], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()