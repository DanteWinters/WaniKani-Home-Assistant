"""Runs the API client and kanji helpers against a fake WaniKani server.

    python3 -m pytest tests          (or: python3 tests/test_api.py)

Needs aiohttp, which every Home Assistant install has.
"""
from __future__ import annotations

import asyncio
import importlib.util
import sys
import types
from datetime import date, datetime, timezone
from pathlib import Path

from aiohttp import ClientSession, web

# Load api.py, const.py and kanji.py without importing Home Assistant.
PKG = Path(__file__).resolve().parents[1] / "custom_components" / "wanikani"
pkg = types.ModuleType("wanikani")
pkg.__path__ = [str(PKG)]
sys.modules["wanikani"] = pkg
for name in ("const", "kanji", "api"):
    spec = importlib.util.spec_from_file_location(f"wanikani.{name}", PKG / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"wanikani.{name}"] = mod
    spec.loader.exec_module(mod)

from wanikani.api import WaniKaniAuthError, WaniKaniClient  # noqa: E402
from wanikani.kanji import (  # noqa: E402
    any_level_pick,
    available_now,
    describe_kanji,
    level_progress,
    my_level_index,
    pick_any_index,
)

TOKEN = "good-token"


def subject(sid: int, char: str, level: int, pos: int) -> dict:
    return {
        "id": sid,
        "object": "kanji",
        "data": {
            "characters": char,
            "level": level,
            "lesson_position": pos,
            "document_url": f"https://www.wanikani.com/kanji/{char}",
            "meanings": [
                {"meaning": "Forest", "primary": True, "accepted_answer": True},
                {"meaning": "Woods", "primary": False, "accepted_answer": True},
            ],
            "readings": [
                {"type": "onyomi", "primary": True, "reading": "しん"},
                {"type": "kunyomi", "primary": False, "reading": "もり"},
            ],
            "meaning_mnemonic": "Three <radical>trees</radical> make a <kanji>forest</kanji>.",
        },
    }


def make_app() -> web.Application:
    app = web.Application()

    def auth(request):
        if request.headers.get("Authorization") != f"Bearer {TOKEN}":
            raise web.HTTPUnauthorized()
        assert request.headers.get("Wanikani-Revision") == "20170710"

    async def user(request):
        auth(request)
        return web.json_response({"data": {"id": "u-1", "username": "dante", "level": 12,
                                           "subscription": {"max_level_granted": 60}}})

    async def summary(request):
        auth(request)
        return web.json_response({"data": {
            "lessons": [{"available_at": "2020-01-01T00:00:00Z", "subject_ids": [1, 2, 3]}],
            "reviews": [
                {"available_at": "2020-01-01T00:00:00Z", "subject_ids": [4, 5]},
                {"available_at": "2999-01-01T00:00:00Z", "subject_ids": [6]},
            ],
            "next_reviews_at": "2999-01-01T00:00:00Z",
        }})

    async def subjects(request):
        auth(request)
        level = int(request.query["levels"])
        page = int(request.query.get("page", "1"))
        # Two pages, to check that pagination is followed.
        if page == 1:
            data = [subject(level * 100 + 2, "林", level, 2), subject(level * 100 + 1, "森", level, 1)]
            next_url = str(request.url.update_query({"page": "2"}))
        else:
            data = [subject(level * 100 + 3, "木", level, 3)]
            next_url = None
        return web.json_response({"data": data, "pages": {"next_url": next_url}})

    async def assignments(request):
        auth(request)
        return web.json_response({"data": [
            {"data": {"subject_id": 1201, "srs_stage": 5, "started_at": "x", "passed_at": "x"}},
            {"data": {"subject_id": 1202, "srs_stage": 2, "started_at": "x", "passed_at": None}},
        ], "pages": {"next_url": None}})

    app.router.add_get("/v2/user", user)
    app.router.add_get("/v2/summary", summary)
    app.router.add_get("/v2/subjects", subjects)
    app.router.add_get("/v2/assignments", assignments)
    return app


async def run() -> None:
    runner = web.AppRunner(make_app())
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    base = f"http://127.0.0.1:{port}/v2"
    try:
        async with ClientSession() as session:
            client = WaniKaniClient(session, TOKEN, base)
            user = await client.user()
            assert user["level"] == 12

            kanji = await client.kanji(12)
            assert [k["data"]["characters"] for k in kanji] == ["森", "林", "木"], "pages followed and sorted by id"

            assignments = await client.kanji_assignments(12)
            by_id = {a["data"]["subject_id"]: a for a in assignments}
            k = describe_kanji(kanji[0], by_id.get(kanji[0]["id"], {}))
            assert k["character"] == "森" and k["meaning"] == "Forest"
            assert k["meanings"] == ["Forest", "Woods"]
            assert k["onyomi"] == ["しん"] and k["kunyomi"] == ["もり"]
            assert k["srs_stage"] == "Guru I"
            assert k["meaning_mnemonic"] == "Three trees make a forest."
            assert describe_kanji(kanji[2], by_id.get(kanji[2]["id"], {}))["srs_stage"] == "Locked"
            assert describe_kanji(kanji[2])["srs_stage"] is None

            prog = level_progress(kanji, assignments)
            assert prog == {"passed": 1, "total": 3, "needed": 3}, prog

            summary = await client.summary()
            now = datetime(2026, 12, 6, tzinfo=timezone.utc)
            assert available_now(summary["lessons"], now) == 3
            assert available_now(summary["reviews"], now) == 2

            try:
                await WaniKaniClient(session, "bad", base).user()
            except WaniKaniAuthError:
                pass
            else:
                raise AssertionError("bad token accepted")
    finally:
        await runner.cleanup()


def test_api() -> None:
    asyncio.run(run())


def test_picks_match_old_rest_sensors() -> None:
    day = date(2026, 12, 6)
    o = day.toordinal()
    assert any_level_pick(day, 60) == (o % 60 + 1, o // 60)
    assert pick_any_index(o // 60, 37) == (o // 60) % 37
    assert my_level_index(day, 33) == o % 33
    assert my_level_index(day, 0) == 0
    # The pick changes every day.
    assert my_level_index(date(2026, 12, 7), 33) != my_level_index(day, 33)


if __name__ == "__main__":
    test_api()
    test_picks_match_old_rest_sensors()
    print("all tests passed")
