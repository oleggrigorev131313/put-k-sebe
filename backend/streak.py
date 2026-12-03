"""Streak and badge helpers (pure, no I/O)."""

from __future__ import annotations

BADGE_IDS = (
    "first_entry",
    "streak_3",
    "streak_7",
    "entries_10",
    "first_practice",
    "belief_drop_30",
)

BADGE_LABELS = {
    "first_entry": "Первая запись",
    "streak_3": "3 дня подряд",
    "streak_7": "7 дней подряд",
    "entries_10": "10 записей",
    "first_practice": "Первая выполненная практика",
    "belief_drop_30": "Мысль ослабла на 30%+",
}


def normalize_streak_meta(meta):
    meta = dict(meta or {})
    streak = meta.get("streak") if isinstance(meta.get("streak"), dict) else {}
    badges = meta.get("badges") if isinstance(meta.get("badges"), list) else []
    clean_badges = []
    for b in badges:
        if b in BADGE_IDS and b not in clean_badges:
            clean_badges.append(b)
    return {
        "current_streak": max(0, int(streak.get("current_streak") or 0)),
        "best_streak": max(0, int(streak.get("best_streak") or 0)),
        "last_active_date": str(streak.get("last_active_date") or ""),
        "badges": clean_badges,
    }


def _day_before(day_key: str) -> str:
    from datetime import date, timedelta

    try:
        y, m, d = (int(x) for x in day_key.split("-"))
        prev = date(y, m, d) - timedelta(days=1)
        return prev.isoformat()
    except (TypeError, ValueError):
        return ""


def update_streak_for_activity(streak_meta, activity_day: str):
    """activity_day: YYYY-MM-DD in user's local calendar."""
    meta = normalize_streak_meta(streak_meta)
    if not activity_day:
        return meta, []
    last = meta["last_active_date"]
    current = meta["current_streak"]
    if last == activity_day:
        return meta, []
    if last and _day_before(activity_day) == last:
        current += 1
    else:
        current = 1
    meta["current_streak"] = current
    meta["best_streak"] = max(meta["best_streak"], current)
    meta["last_active_date"] = activity_day
    new_badges = []
    if current >= 3 and "streak_3" not in meta["badges"]:
        meta["badges"].append("streak_3")
        new_badges.append("streak_3")
    if current >= 7 and "streak_7" not in meta["badges"]:
        meta["badges"].append("streak_7")
        new_badges.append("streak_7")
    return meta, new_badges


def badges_for_entry_saved(meta, *, entry_count: int, before, after):
    meta = normalize_streak_meta(meta)
    new = []
    if entry_count >= 1 and "first_entry" not in meta["badges"]:
        meta["badges"].append("first_entry")
        new.append("first_entry")
    if entry_count >= 10 and "entries_10" not in meta["badges"]:
        meta["badges"].append("entries_10")
        new.append("entries_10")
    try:
        b = float(before)
        a = float(after)
        if b - a >= 30 and "belief_drop_30" not in meta["badges"]:
            meta["badges"].append("belief_drop_30")
            new.append("belief_drop_30")
    except (TypeError, ValueError):
        pass
    return meta, new


def badge_for_practice_completed(meta):
    meta = normalize_streak_meta(meta)
    if "first_practice" in meta["badges"]:
        return meta, []
    meta["badges"].append("first_practice")
    return meta, ["first_practice"]