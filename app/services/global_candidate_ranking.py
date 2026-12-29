"""Global ranking and conservative manual/automatic deduplication."""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit
from typing import Any


def normalize_url(value: str | None) -> str | None:
    if not value:
        return None
    parts = urlsplit(value.strip())
    if not parts.netloc:
        return value.strip().rstrip("/").lower()
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), "", ""))


def _norm(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


@dataclass(frozen=True)
class Match:
    classification: str
    score: int
    reasons: tuple[str, ...]


def compare_candidates(manual: dict[str, Any], automatic: dict[str, Any]) -> Match:
    reasons: list[str] = []
    if normalize_url(manual.get("original_url")) and normalize_url(manual.get("original_url")) == normalize_url(automatic.get("url")):
        return Match("EXACT_MATCH", 100, ("url",))
    for key in ("vin", "registration", "license_plate", "external_id"):
        if _norm(manual.get(key)) and _norm(manual.get(key)) == _norm(automatic.get(key)):
            return Match("EXACT_MATCH", 100, (key,))
    fields = ("brand", "model", "version", "year", "mileage")
    score = 0
    for field in fields:
        if _norm(manual.get(field)) and _norm(manual.get(field)) == _norm(automatic.get(field)):
            score += 1
            reasons.append(field)
    if score >= 4:
        return Match("PROBABLE_MATCH", score * 20, tuple(reasons))
    return Match("NO_MATCH", score * 20, tuple(reasons))


def rank_candidates(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(items, key=lambda item: (float(item.get("risk_adjusted_profit") or 0), float(item.get("net_profit") or 0), float(item.get("roi") or 0)), reverse=True)
