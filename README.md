# WaniKani

A Home Assistant integration and dashboard card for [WaniKani](https://www.wanikani.com). It shows your level, lessons and reviews, and two kanji of the day: one from your current level and one from any level.

[![Open your Home Assistant instance and add this repository.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DanteWinters&repository=WaniKani-Home-Assistant&category=integration)
[![Open your Home Assistant instance and start setting up WaniKani.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=wanikani)

This is a community project. It is not made by or affiliated with WaniKani or Tofugu.

## The card

The **WaniKani Kanji** card shows the kanji of the day on a practice square, with its meaning and its on'yomi and kun'yomi readings. Two tabs switch between **My level** (shown first) and **Any level**.

<img src="images/card.png" alt="The WaniKani Kanji card. Top: the My level tab with 兄 (Older Brother), level 5, Guru I. Bottom: the Any level tab with 闘 (Fight), level 37. Both show 8 lessons, 34 reviews and 23 of 42 kanji to level up." width="640">

- **My level:** the pill under the kanji shows your level and your SRS stage for that kanji, for example `Your level 12 · Guru I`.
- **Any level:** the pill shows the level the kanji is from.
- **Open on WaniKani:** click the kanji to open its page on WaniKani.
- **Footer:** your lessons, your reviews, and how many kanji you still need to pass to level up.

The integration loads the card for you; you don't add it as a dashboard resource. Add it from the card picker (search for "WaniKani"), or in YAML:

```yaml
type: custom:wanikani-kanji-card
```

| Option | Default | |
|---|---|---|
| `entity` | `sensor.wanikani_my_level_kanji` | The kanji from your level. |
| `any_entity` | `sensor.wanikani_any_level_kanji` | The kanji from any level. |
| `default_tab` | `mine` | The tab shown first: `mine` or `any`. |
| `background` | `glass` | `glass` (frosted, for dashboards with a background image), `theme` (your theme's card) or `none`. |
| `show_stats` | `true` | Show the lessons, reviews and level-progress footer. |
| `show_mnemonic` | `false` | Show WaniKani's meaning mnemonic under the readings. |
| `load_fonts` | `true` | Load the kanji font (Zen Old Mincho) and the number fonts from Google Fonts. Turn this off to use your own fonts. |

All options can also be changed in the card's visual editor.

## Sensors

| Entity | State | Attributes |
|---|---|---|
| `sensor.wanikani_level` | Your level | `username`, `max_level`, `profile_url` |
| `sensor.wanikani_level_progress` | % of this level's kanji you have passed | `kanji_passed`, `kanji_total`, `kanji_needed` (WaniKani levels you up at 90 %) |
| `sensor.wanikani_lessons` | Lessons available now | |
| `sensor.wanikani_reviews` | Reviews available now | |
| `sensor.wanikani_next_reviews` | When the next reviews unlock | |
| `sensor.wanikani_my_level_kanji` | Today's kanji from your level | `meaning`, `meanings`, `onyomi`, `kunyomi`, `nanori`, `primary_reading`, `level`, `srs_stage`, `meaning_mnemonic`, `reading_mnemonic`, `url` |
| `sensor.wanikani_any_level_kanji` | Today's kanji from any level | The same, without `srs_stage` |

The kanji change just after midnight. The integration goes through every kanji of your level, one per day. The any-level kanji comes from a different level each day, limited to the levels your subscription unlocks.

Lessons and reviews update every 15 minutes. To update everything now, use the **WaniKani: Refresh** action (`wanikani.refresh`).

<!-- ha-marketplace:exclude-start -->
## Installation

### Marketplace or HACS

1. Add this repository as a custom repository (type **Integration**): `https://github.com/DanteWinters/WaniKani-Home-Assistant`.
2. Install **WaniKani**, then restart Home Assistant.

### Manual

Copy `custom_components/wanikani` into the `custom_components` folder of your Home Assistant config, then restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Setup

1. On wanikani.com, go to **Settings → API Tokens** and create a token. The default read-only permissions are enough.
2. In Home Assistant, go to **Settings → Devices & services → Add integration → WaniKani**, and paste the token.

If WaniKani stops accepting the token, Home Assistant asks you for a new one.

## Requirements

- Home Assistant 2024.12 or newer.
- A WaniKani account. Free accounts work, but only levels 1–3.

## Moving from REST sensors

If you used `rest:` sensors for a daily kanji, the any-level kanji here uses the same formula, so it normally shows the same kanji on the same day (the integration skips kanji WaniKani has retired). You can remove the REST sensors once the integration is set up.
