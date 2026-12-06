"""Polls WaniKani and works out today's kanji."""
from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import WaniKaniAuthError, WaniKaniClient, WaniKaniError
from .const import DOMAIN, LOGGER, MAX_LEVEL, UPDATE_INTERVAL
from .kanji import (
    any_level_pick,
    available_now,
    describe_kanji,
    level_progress,
    my_level_index,
    pick_any_index,
)


class WaniKaniCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Data: user, lessons, reviews, level progress and the two kanji of the day."""

    def __init__(self, hass, entry: ConfigEntry, client: WaniKaniClient) -> None:
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client
        # Kanji lists per level, kept for the day: they almost never change.
        self._kanji_cache: dict[int, tuple[date, list[dict[str, Any]]]] = {}

    async def _kanji(self, level: int, today: date) -> list[dict[str, Any]]:
        cached = self._kanji_cache.get(level)
        if cached and cached[0] == today:
            return cached[1]
        items = await self.client.kanji(level)
        self._kanji_cache = {k: v for k, v in self._kanji_cache.items() if v[0] == today}
        self._kanji_cache[level] = (today, items)
        return items

    async def _async_update_data(self) -> dict[str, Any]:
        today = dt_util.now().date()
        try:
            user = await self.client.user()
            summary = await self.client.summary()
            level = int(user.get("level") or 1)
            max_level = int((user.get("subscription") or {}).get("max_level_granted") or MAX_LEVEL)

            mine_list = await self._kanji(level, today)
            assignments = await self.client.kanji_assignments(level)

            any_level, rotation = any_level_pick(today, max_level)
            any_list = await self._kanji(any_level, today)
        except WaniKaniAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except WaniKaniError as err:
            raise UpdateFailed(str(err)) from err

        by_subject = {a["data"].get("subject_id"): a for a in assignments}
        mine = None
        if mine_list:
            subject = mine_list[my_level_index(today, len(mine_list))]
            mine = describe_kanji(subject, by_subject.get(subject["id"], {}))
        anyk = None
        if any_list:
            anyk = describe_kanji(any_list[pick_any_index(rotation, len(any_list))])

        now = dt_util.utcnow()
        return {
            "username": user.get("username"),
            "profile_url": user.get("profile_url"),
            "level": level,
            "max_level": max_level,
            "lessons": available_now(summary.get("lessons"), now),
            "reviews": available_now(summary.get("reviews"), now),
            "next_reviews_at": summary.get("next_reviews_at"),
            "progress": level_progress(mine_list, assignments),
            "my_level_kanji": mine,
            "any_level_kanji": anyk,
        }
