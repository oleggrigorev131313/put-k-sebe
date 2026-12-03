"""Shared assistant hint / situation-analysis quota (starter + free daily + premium daily)."""

FREE_LIFETIME_LIMIT = 15
FREE_DAILY_LIMIT = 2
PREMIUM_DAILY_LIMIT = 10
CHARGE_FEATURES = frozenset({"analyze_entry", "assistant_hint"})


def _starter_remaining(lifetime_used: int) -> int:
    return max(0, FREE_LIFETIME_LIMIT - min(int(lifetime_used), FREE_LIFETIME_LIMIT))


def quota_payload(
    premium_active,
    paid_premium,
    lifetime_used,
    daily_used,
    summary_done=False,
):
    lifetime_used = min(max(0, int(lifetime_used)), FREE_LIFETIME_LIMIT)
    daily_used = max(0, int(daily_used))
    if premium_active and paid_premium:
        remaining = max(0, PREMIUM_DAILY_LIMIT - daily_used)
        return {
            "premium_active": True,
            "paid_premium": True,
            "lifetime_limit": FREE_LIFETIME_LIMIT,
            "lifetime_used": lifetime_used,
            "daily_limit": PREMIUM_DAILY_LIMIT,
            "daily_used": daily_used,
            "free_daily_limit": FREE_DAILY_LIMIT,
            "free_daily_used": 0,
            "remaining": remaining,
            "limit": PREMIUM_DAILY_LIMIT,
            "used": daily_used,
            "summary_done": summary_done,
            "exhausted": remaining <= 0,
            "mode": "daily",
        }

    starter = _starter_remaining(lifetime_used)
    if starter > 0:
        return {
            "premium_active": bool(premium_active),
            "paid_premium": False,
            "lifetime_limit": FREE_LIFETIME_LIMIT,
            "lifetime_used": lifetime_used,
            "daily_limit": FREE_DAILY_LIMIT,
            "daily_used": daily_used,
            "free_daily_limit": FREE_DAILY_LIMIT,
            "free_daily_used": 0,
            "remaining": starter,
            "limit": FREE_LIFETIME_LIMIT,
            "used": lifetime_used,
            "summary_done": summary_done,
            "exhausted": False,
            "mode": "lifetime",
        }

    free_daily_used = min(daily_used, FREE_DAILY_LIMIT)
    remaining = max(0, FREE_DAILY_LIMIT - free_daily_used)
    return {
        "premium_active": bool(premium_active),
        "paid_premium": False,
        "lifetime_limit": FREE_LIFETIME_LIMIT,
        "lifetime_used": lifetime_used,
        "daily_limit": FREE_DAILY_LIMIT,
        "daily_used": free_daily_used,
        "free_daily_limit": FREE_DAILY_LIMIT,
        "free_daily_used": free_daily_used,
        "remaining": remaining,
        "limit": FREE_DAILY_LIMIT,
        "used": free_daily_used,
        "summary_done": summary_done,
        "exhausted": remaining <= 0,
        "mode": "free_daily",
    }


def can_charge_free_user(lifetime_used: int, daily_used: int) -> bool:
    """Whether a free user may consume one more hint."""
    if _starter_remaining(lifetime_used) > 0:
        return True
    return min(max(0, int(daily_used)), FREE_DAILY_LIMIT) < FREE_DAILY_LIMIT