"""Constants for WaniKani."""
from __future__ import annotations

import logging
from datetime import timedelta

DOMAIN = "wanikani"
LOGGER = logging.getLogger(__package__)

VERSION = "1.0.0"
CARD_URL = "/wanikani/wanikani-kanji-card.js"

API_BASE = "https://api.wanikani.com/v2"
API_REVISION = "20170710"

CONF_API_TOKEN = "api_token"

# Lessons and reviews change through the day; the kanji picks change at midnight.
UPDATE_INTERVAL = timedelta(minutes=15)

SERVICE_REFRESH = "refresh"

# WaniKani has 60 levels. Free accounts only get the first 3, so "any level"
# stays within subscription.max_level_granted.
MAX_LEVEL = 60
