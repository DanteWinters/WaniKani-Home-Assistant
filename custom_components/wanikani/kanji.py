"""Turning WaniKani API objects into what the sensors and card show. No Home Assistant imports, so it is easy to test."""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

SRS_STAGES = {
    0: "Lesson",
    1: "Apprentice I",
    2: "Apprentice II",
    3: "Apprentice III",
    4: "Apprentice IV",
    5: "Guru I",
    6: "Guru II",
    7: "Master",
    8: "Enlightened",
    9: "Burned",
}

_TAG = re.compile(r"<[^>]+>")


def strip_tags(text: str | None) -> str:
    """Mnemonics use tags like <radical>…</radical>; keep only the text."""
    return _TAG.sub("", text or "").strip()


def my_level_index(day: date, count: int) -> int:
    """A different kanji of your level each day, cycling through all of them."""
    return day.toordinal() % count if count else 0


def any_level_pick(day: date, max_level: int) -> tuple[int, int]:
    """(level, rotation) for the any-level kanji. The level changes every day;
    the rotation moves on once every level has had a turn. Same formula as the
    original REST sensors, so the pick does not change when you switch over."""
    ordinal = day.toordinal()
    return ordinal % max_level + 1, ordinal // max_level


def pick_any_index(rotation: int, count: int) -> int:
    return rotation % count if count else 0


def srs_stage(assignment: dict[str, Any] | None) -> str:
    if not assignment:
        return "Locked"
    data = assignment.get("data") or {}
    if data.get("started_at") is None:
        return "Lesson"
    return SRS_STAGES.get(data.get("srs_stage", 0), "Lesson")


def describe_kanji(subject: dict[str, Any], assignment: dict[str, Any] | None = None) -> dict[str, Any]:
    """The fields the sensor exposes as attributes."""
    data = subject.get("data") or {}
    meanings = [m["meaning"] for m in data.get("meanings") or [] if m.get("accepted_answer", True)]
    primary = next((m["meaning"] for m in data.get("meanings") or [] if m.get("primary")), meanings[0] if meanings else "")
    readings = data.get("readings") or []

    def by_type(kind: str) -> list[str]:
        return [r["reading"] for r in readings if r.get("type") == kind]

    return {
        "character": data.get("characters") or "",
        "meaning": primary,
        "meanings": meanings,
        "onyomi": by_type("onyomi"),
        "kunyomi": by_type("kunyomi"),
        "nanori": by_type("nanori"),
        "primary_reading": next((r["reading"] for r in readings if r.get("primary")), ""),
        "level": data.get("level"),
        "srs_stage": srs_stage(assignment) if assignment is not None else None,
        "meaning_mnemonic": strip_tags(data.get("meaning_mnemonic")),
        "reading_mnemonic": strip_tags(data.get("reading_mnemonic")),
        "url": data.get("document_url") or "",
        "subject_id": subject.get("id"),
    }


def available_now(buckets: list[dict[str, Any]] | None, now: datetime) -> int:
    """Count subjects in summary buckets whose available_at has passed."""
    total = 0
    for bucket in buckets or []:
        at = bucket.get("available_at")
        if at and datetime.fromisoformat(at.replace("Z", "+00:00")) <= now:
            total += len(bucket.get("subject_ids") or [])
    return total


def level_progress(kanji: list[dict[str, Any]], assignments: list[dict[str, Any]]) -> dict[str, int]:
    """How many kanji of the level are passed (Guru or above at least once).
    WaniKani levels you up at 90 %."""
    ids = {s["id"] for s in kanji}
    passed = sum(
        1 for a in assignments if a["data"].get("subject_id") in ids and a["data"].get("passed_at")
    )
    total = len(ids)
    needed = -(-total * 9 // 10)  # ceil(90 %)
    return {"passed": passed, "total": total, "needed": needed}
