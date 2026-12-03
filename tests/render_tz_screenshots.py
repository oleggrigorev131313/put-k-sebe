#!/usr/bin/env python3
"""Capture key TZ UI strings as lightweight HTML artifacts (mocked data)."""
from pathlib import Path

ART = Path("/opt/cursor/artifacts")
ART.mkdir(parents=True, exist_ok=True)

PAGES = {
    "01-welcome-splash.html": """
<h1>Разбери тревожную мысль за 3 минуты</h1>
<p>Запиши, что крутится в голове, — и посмотри на это спокойнее.</p>
<p><strong>Было:</strong> «Я всё испорчу» (90%) → <strong>Стало:</strong> «Я волнуюсь, но раньше справлялся» (40%)</p>
<ul><li>3 шага</li><li>Подсказки ассистента</li><li>Видно, как меняется мышление</li></ul>
""",
    "02-wizard-step1.html": "<p>Шаг 1 из 3 · Что случилось?</p><p>Осталось подсказок: 14</p>",
    "03-wizard-step2.html": "<p>Шаг 2 из 3 · Что ты чувствуешь?</p>",
    "04-wizard-step3.html": "<p>Шаг 3 из 3 · Новый взгляд</p><p>✨ Предложить формулировку (1 подсказка)</p>",
    "05-entry-result.html": "<h1>Запись сохранена 🌿</h1><p>Было → стало · 80% → 45%</p><p>🔥 3 дня подряд</p>",
    "06-home-streak.html": "<p>🔥 3 дня подряд</p>",
    "07-progress-badges.html": "<p>Лучшая серия: 5</p><p>Бейджи: Первая запись · 3 дня подряд</p>",
    "08-paywall-hints.html": "<h2>Подсказки на сегодня закончились</h2><p>Завтра будет 2 новые.</p>",
}

style = "body{font-family:Onest,sans-serif;background:#f3eee6;padding:24px;max-width:420px;margin:0 auto;color:#1b2422}"

for name, body in PAGES.items():
    (ART / name).write_text(
        f"<!doctype html><meta charset=utf-8><style>{style}</style>{body}",
        encoding="utf-8",
    )

print("wrote", len(PAGES), "artifacts to", ART)