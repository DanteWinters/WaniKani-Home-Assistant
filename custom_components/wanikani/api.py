"""Small async client for the WaniKani v2 API."""
from __future__ import annotations

from typing import Any

import aiohttp

from .const import API_BASE, API_REVISION


class WaniKaniError(Exception):
    """The API could not be reached or returned an error."""


class WaniKaniAuthError(WaniKaniError):
    """The API token was rejected."""


class WaniKaniClient:
    def __init__(self, session: aiohttp.ClientSession, token: str, base: str = API_BASE) -> None:
        self._session = session
        self._base = base.rstrip("/")
        self._headers = {
            "Authorization": f"Bearer {token.strip()}",
            "Wanikani-Revision": API_REVISION,
        }

    async def _get(self, path_or_url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = path_or_url if path_or_url.startswith("http") else f"{self._base}/{path_or_url.lstrip('/')}"
        try:
            async with self._session.get(
                url, headers=self._headers, params=params, timeout=aiohttp.ClientTimeout(total=30)
            ) as resp:
                if resp.status in (401, 403):
                    raise WaniKaniAuthError("WaniKani rejected the API token")
                if resp.status == 429:
                    raise WaniKaniError("WaniKani rate limit reached, will retry")
                if resp.status >= 400:
                    raise WaniKaniError(f"WaniKani returned HTTP {resp.status} for {url}")
                return await resp.json()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise WaniKaniError(f"Could not reach WaniKani: {err}") from err

    async def _get_all(self, path: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Follow pages.next_url and return every item of a collection."""
        page = await self._get(path, params)
        items = list(page.get("data") or [])
        next_url = (page.get("pages") or {}).get("next_url")
        while next_url:
            page = await self._get(next_url)
            items.extend(page.get("data") or [])
            next_url = (page.get("pages") or {}).get("next_url")
        return items

    async def user(self) -> dict[str, Any]:
        return (await self._get("user"))["data"]

    async def summary(self) -> dict[str, Any]:
        return (await self._get("summary"))["data"]

    async def kanji(self, level: int) -> list[dict[str, Any]]:
        """All kanji subjects of one level, in the API's own order (by id), like the old REST sensors."""
        items = await self._get_all("subjects", {"types": "kanji", "levels": level, "hidden": "false"})
        return sorted(items, key=lambda s: s["id"])

    async def kanji_assignments(self, level: int) -> list[dict[str, Any]]:
        """Your progress on the kanji of one level."""
        return await self._get_all("assignments", {"subject_types": "kanji", "levels": level})
