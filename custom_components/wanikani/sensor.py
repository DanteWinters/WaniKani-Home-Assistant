"""WaniKani sensors."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import WaniKaniConfigEntry
from .const import DOMAIN
from .coordinator import WaniKaniCoordinator


def _progress_pct(d: dict[str, Any]) -> float | None:
    p = d.get("progress") or {}
    return round(p["passed"] / p["total"] * 100) if p.get("total") else None


def _timestamp(d: dict[str, Any]):
    value = d.get("next_reviews_at")
    return dt_util.parse_datetime(value) if value else None


def _kanji_attrs(key: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    return lambda d: dict(d.get(key) or {})


@dataclass(frozen=True, kw_only=True)
class WaniKaniSensorDescription(SensorEntityDescription):
    value: Callable[[dict[str, Any]], Any]
    attrs: Callable[[dict[str, Any]], dict[str, Any]] | None = None


SENSORS: tuple[WaniKaniSensorDescription, ...] = (
    WaniKaniSensorDescription(
        key="level",
        translation_key="level",
        icon="mdi:stairs-up",
        value=lambda d: d.get("level"),
        attrs=lambda d: {
            "username": d.get("username"),
            "max_level": d.get("max_level"),
            "profile_url": d.get("profile_url"),
        },
    ),
    WaniKaniSensorDescription(
        key="level_progress",
        translation_key="level_progress",
        icon="mdi:progress-check",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value=_progress_pct,
        attrs=lambda d: {
            "kanji_passed": (d.get("progress") or {}).get("passed"),
            "kanji_total": (d.get("progress") or {}).get("total"),
            "kanji_needed": (d.get("progress") or {}).get("needed"),
        },
    ),
    WaniKaniSensorDescription(
        key="lessons",
        translation_key="lessons",
        icon="mdi:book-open-variant",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda d: d.get("lessons"),
    ),
    WaniKaniSensorDescription(
        key="reviews",
        translation_key="reviews",
        icon="mdi:cards-outline",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda d: d.get("reviews"),
    ),
    WaniKaniSensorDescription(
        key="next_reviews",
        translation_key="next_reviews",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=_timestamp,
    ),
    WaniKaniSensorDescription(
        key="my_level_kanji",
        translation_key="my_level_kanji",
        icon="mdi:ideogram-cjk",
        value=lambda d: (d.get("my_level_kanji") or {}).get("character"),
        attrs=_kanji_attrs("my_level_kanji"),
    ),
    WaniKaniSensorDescription(
        key="any_level_kanji",
        translation_key="any_level_kanji",
        icon="mdi:ideogram-cjk-variant",
        value=lambda d: (d.get("any_level_kanji") or {}).get("character"),
        attrs=_kanji_attrs("any_level_kanji"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WaniKaniConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(WaniKaniSensor(entry.runtime_data, entry, desc) for desc in SENSORS)


class WaniKaniSensor(CoordinatorEntity[WaniKaniCoordinator], SensorEntity):
    entity_description: WaniKaniSensorDescription
    _attr_has_entity_name = True
    # Mnemonics and reading lists only matter for the card, not for history.
    _unrecorded_attributes = frozenset({
        "meanings", "onyomi", "kunyomi", "nanori", "meaning_mnemonic", "reading_mnemonic", "url", "subject_id",
    })

    def __init__(self, coordinator: WaniKaniCoordinator, entry: WaniKaniConfigEntry, desc: WaniKaniSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = desc
        self._attr_unique_id = f"{entry.unique_id}_{desc.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name="WaniKani",
            manufacturer="Tofugu",
            model=f"WaniKani ({entry.title})",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.wanikani.com/dashboard",
        )

    @property
    def native_value(self) -> Any:
        return self.entity_description.value(self.coordinator.data or {})

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs is None:
            return None
        return self.entity_description.attrs(self.coordinator.data or {})
