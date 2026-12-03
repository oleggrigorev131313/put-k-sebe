#!/usr/bin/env python3
"""Capture TZ UI screenshots at ~390px with mocked API (local static server)."""
from __future__ import annotations

import json
import re
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
ART = Path("/opt/cursor/artifacts")
ART.mkdir(parents=True, exist_ok=True)
VIEWPORT = {"width": 390, "height": 844}

MOCK_STATE = {
    "entries": [
        {
            "id": "demo-prev",
            "date": "2026-12-02T10:00:00.000Z",
            "situation": "Вчерашняя запись",
            "thought": "Тестовая мысль",
            "balanced": "Более сбалансированный взгляд",
            "before": 80,
            "after": 50,
            "emotions": ["Тревога"],
            "emotion": "Тревога",
            "intensity": 6,
        }
    ],
    "patterns": [],
    "completed": [],
    "practiceHistory": [],
    "personalPractices": [],
    "onboarding": None,
    "chat": [],
    "dailySummaryMeta": None,
    "meta": {
        "entered": True,
        "streak": {
            "current_streak": 3,
            "best_streak": 7,
            "last_active_date": "2026-12-02",
        },
        "badges": ["first_entry", "streak_3", "entries_10"],
    },
}

USAGE_OK = {
    "remaining": 14,
    "mode": "lifetime",
    "lifetime_limit": 15,
    "lifetime_used": 1,
    "exhausted": False,
    "_fromServer": True,
    "paid_premium": False,
}

USAGE_EXHAUSTED = {
    "remaining": 0,
    "mode": "free_daily",
    "free_daily_limit": 2,
    "free_daily_used": 2,
    "exhausted": True,
    "lifetime_limit": 15,
    "lifetime_used": 15,
    "_fromServer": True,
    "paid_premium": False,
}

TELEGRAM_MOCK_JS = """
window.Telegram = {WebApp: {
  ready(){}, expand(){}, disableVerticalSwipes(){}, setHeaderColor(){}, setBackgroundColor(){},
  initData: 'mock', initDataUnsafe: {user: {first_name: 'Oleg'}}
}};
"""

INIT_SCRIPT = (
    "window.__aiUsage = "
    + json.dumps(USAGE_OK, ensure_ascii=False)
    + ";\n"
    + TELEGRAM_MOCK_JS
    + """
function apiPathFromUrl(u) {
  try {
    const url = new URL(u);
    const p = url.searchParams.get('_p');
    if (p) return decodeURIComponent(p);
  } catch (e) {}
  return String(u);
}
const _fetch = window.fetch.bind(window);
window.fetch = function(url, opts) {
  const path = apiPathFromUrl(url);
  if (path.includes('/v1/consents')) {
    return Promise.resolve({ok: true, json: () => Promise.resolve({
      consents: {ai_processing: true, ai_history_storage: true, updated_at: '2026-12-01'}
    })});
  }
  if (path.includes('/v1/state')) {
    const st = localStorage.getItem('put-k-sebe-v1');
    return Promise.resolve({ok: true, json: () => Promise.resolve({
      found: !!st, state: st ? JSON.parse(st) : {}
    })});
  }
  if (path.includes('/v1/ai/usage')) {
    return Promise.resolve({ok: true, json: () => Promise.resolve(window.__aiUsage)});
  }
  if (path.includes('/v1/premium')) {
    return Promise.resolve({ok: true, json: () => Promise.resolve({active: false, trial_used: false})});
  }
  if (path.includes('/v1/journal/funnel') || path.includes('/v1/events') || path.includes('/v1/profile')) {
    return Promise.resolve({ok: true, json: () => Promise.resolve({ok: true})});
  }
  if (path.includes('/v1/assistant/hint')) {
    return Promise.resolve({ok: false, status: 429, json: () => Promise.resolve(window.__aiUsage)});
  }
  return _fetch(url, opts);
};
"""
)


def install_telegram_mock(page):
    page.route(
        "**/telegram-web-app.js",
        lambda route: route.fulfill(
            status=200,
            content_type="application/javascript",
            body=TELEGRAM_MOCK_JS,
        ),
    )


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, *_):
        return


def server():
    srv = ThreadingHTTPServer(("127.0.0.1", 18877), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def api_path_in_url(url: str, fragment: str) -> bool:
    if fragment in url:
        return True
    try:
        q = urlparse(url).query
        for part in q.split("&"):
            if part.startswith("_p="):
                decoded = unquote(part.split("=", 1)[1])
                if fragment in decoded:
                    return True
    except Exception:
        pass
    return False


def install_api_routes(page, usage: dict):
    state_body = json.dumps({"found": True, "state": MOCK_STATE}, ensure_ascii=False)
    usage_body = json.dumps(usage, ensure_ascii=False)

    def route_handler(route):
        url = route.request.url
        if api_path_in_url(url, "/v1/ai/usage"):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=usage_body,
            )
            return
        if api_path_in_url(url, "/v1/consents"):
            route.fulfill(
                status=200,
                content_type="application/json",
                body='{"consents":{"ai_processing":true,"ai_history_storage":true,"updated_at":"2026-12-01"}}',
            )
            return
        if api_path_in_url(url, "/v1/state"):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=state_body,
            )
            return
        if api_path_in_url(url, "/v1/premium"):
            route.fulfill(
                status=200,
                content_type="application/json",
                body='{"active":false,"trial_used":false}',
            )
            return
        if api_path_in_url(url, "/v1/") and route.request.method != "GET":
            route.fulfill(
                status=200,
                content_type="application/json",
                body='{"ok":true}',
            )
            return
        route.continue_()

    page.route("**/*", route_handler)


def set_range(page, key: str, value: int):
    page.evaluate(
        """([key, value]) => {
      const el = document.querySelector('[data-range="' + key + '"]');
      if (!el) return;
      el.value = value;
      el.dispatchEvent(new Event('input', {bubbles: true}));
    }""",
        [key, value],
    )


def wait_quota_text(page, pattern: str, timeout_ms: int = 15000):
    page.wait_for_function(
        """(pat) => {
      const pill = document.querySelector('.wizard-quota-pill');
      return pill && new RegExp(pat).test(pill.textContent || '');
    }""",
        arg=pattern,
        timeout=timeout_ms,
    )


def goto_journal_wizard(page):
    page.goto("http://127.0.0.1:18877/index.html", wait_until="networkidle")
    page.wait_for_timeout(1200)
    tab = page.locator('.tabbar button[data-page="journal"]')
    if tab.count():
        tab.click()
        page.wait_for_timeout(400)
    new_btn = page.get_by_role("button", name="+ Новая запись")
    if new_btn.count():
        new_btn.click()
        page.wait_for_timeout(400)
    else:
        page.get_by_role("button", name="Записать мысль").click()
        page.wait_for_timeout(400)


def main():
    from playwright.sync_api import sync_playwright

    srv = server()
    time.sleep(0.2)
    shots = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport=VIEWPORT, device_scale_factor=2)
        page = ctx.new_page()
        page.add_init_script(INIT_SCRIPT)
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
        page.wait_for_timeout(1500)

        def fill_step1_2():
            page.locator('[data-field="situation"]').fill(
                "Отправил предложение клиенту, но он не ответил"
            )
            page.locator('[data-field="thought"]').fill(
                "Я никогда не смогу нормально зарабатывать"
            )
            set_range(page, "before", 85)
            page.get_by_role("button", name="Далее →").click()
            page.wait_for_timeout(450)
            page.locator('[data-emotion-group="Тревога и страх"]').click()
            page.wait_for_timeout(250)
            page.locator('[data-emotion="Тревога"]').click()
            page.wait_for_timeout(300)

        goto_journal_wizard(page)
        fill_step1_2()
        snap("tz-wizard-step2")

        page.get_by_role("button", name="Далее →").click()
        page.wait_for_timeout(600)
        wait_quota_text(page, r"Осталось подсказок: \d+")
        page.locator("details.facts-collapse summary").click()
        page.wait_for_timeout(300)
        snap("tz-wizard-step3-hints-quota")

        page.locator('[data-field="balanced"]').fill(
            "Сейчас отчёт отстаёт, но раньше я сдавал вовремя — значит, могу успеть и сейчас."
        )
        set_range(page, "after", 40)
        page.locator('[data-field="action"]').fill("Сверить план на 15 минут")
        page.get_by_role("button", name="Сохранить").click()
        page.wait_for_timeout(900)
        page.get_by_text("Мысль стала слабее", exact=False).wait_for(timeout=8000)
        snap("tz-entry-result")

        page.get_by_role("button", name="На главную").click()
        page.wait_for_timeout(700)
        page.get_by_text(re.compile(r"🔥 \d+")).wait_for(timeout=8000)
        snap("tz-home-streak-header")

        page.locator('.tabbar button[data-page="progress"]').click()
        page.wait_for_timeout(700)
        snap("tz-progress-badges")

        page.add_init_script(
            "window.__aiUsage = "
            + json.dumps(USAGE_EXHAUSTED, ensure_ascii=False)
            + ";"
        )
        install_api_routes(page, USAGE_EXHAUSTED)
        install_telegram_mock(page)
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(1500)
        goto_journal_wizard(page)
        fill_step1_2()
        page.get_by_role("button", name="Далее →").click()
        page.wait_for_timeout(600)
        page.locator("details.facts-collapse summary").click()
        page.wait_for_timeout(400)
        wait_quota_text(page, "Подсказки обновятся завтра")
        snap("tz-quota-tomorrow-pill")

        page.locator(".assistant-hint-btn").first.click()
        page.get_by_role("heading", name="Подсказки на сегодня закончились").wait_for(
            timeout=8000
        )
        page.wait_for_timeout(250)
        snap("tz-paywall-over-step3")

        page.get_by_role("button", name="Перейти на Premium").click()
        page.wait_for_timeout(700)
        page.get_by_text("10 подсказок ассистента в день").wait_for(timeout=8000)
        snap("tz-premium-hints-line")

        browser.close()

    srv.shutdown()
    print(json.dumps([str(x) for x in shots], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()