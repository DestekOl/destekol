"""Badge rules are data (api.config.catalog.BADGES); this file only knows rule *types*."""
from __future__ import annotations

from typing import Callable

from api.config.catalog import BADGES
from api.core.context import Ctx
from api.repositories import requests as requests_repo
from api.repositories import trust as repo
from api.repositories import users as users_repo
from api.schemas.accounts import is_verified
from api.services.notifications import notify


def _given_total(ctx: Ctx, user: dict, rule: dict) -> bool:
    return requests_repo.given_total(ctx.conn, user["id"]) >= rule["min"]


def _given_category(ctx: Ctx, user: dict, rule: dict) -> bool:
    return requests_repo.given_total(ctx.conn, user["id"], rule["category"]) >= rule["min"]


def _rating(ctx: Ctx, user: dict, rule: dict) -> bool:
    summary = users_repo.rating_summary(ctx.conn, user["id"])
    return summary["count"] >= rule["min_count"] and summary["average"] >= rule["min_avg"]


# Open/Closed: a new rule type is one function + one entry here; existing rules are untouched.
RULES: dict[str, Callable[[Ctx, dict, dict], bool]] = {
    "given_total": _given_total,
    "given_category": _given_category,
    "rating": _rating,
    "identity": lambda ctx, user, rule: is_verified(user, "identity"),
    "edu": lambda ctx, user, rule: is_verified(user, "edu"),
}


def evaluate(ctx: Ctx, user_id: int) -> None:
    """Awards every newly earned badge. Runs inside the caller's transaction."""
    user = users_repo.get(ctx.conn, user_id)
    if user["role"] == "ADMIN":
        return
    owned = {row["code"] for row in repo.badges(ctx.conn, user_id)}
    for code, badge in BADGES.items():
        rule = badge["rule"]
        if code not in owned and RULES[rule["type"]](ctx, user, rule):
            repo.add_badge(ctx.conn, user_id, code)
            notify(ctx, user_id, "badge.awarded", ("profile", user_id), badge=badge["label"])
