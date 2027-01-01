"""Constantes de l'intégration Climat HOLM."""
from __future__ import annotations

from typing import Final

DOMAIN: Final = "climat_holm"
NAME: Final = "Climat HOLM"
VERSION: Final = "1.6.0"

CARD_FILENAME: Final = "holm-climat-card.js"
CARD_URL_PATH: Final = "/climat_holm/holm-climat-card.js"

STORAGE_KEY: Final = f"{DOMAIN}.data"
STORAGE_VERSION: Final = 1

DAYS: Final = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_LABELS: Final = {"mon": "Lundi", "tue": "Mardi", "wed": "Mercredi", "thu": "Jeudi", "fri": "Vendredi", "sat": "Samedi", "sun": "Dimanche"}

MODE_AUTO: Final = "auto"
MODE_MANUAL: Final = "manual"
MODE_OFF: Final = "off"

SEASON_HEAT: Final = "heat"
SEASON_COOL: Final = "cool"

DEFAULT_SETTINGS: Final = {
    "boost_temp": 21.0,
    "boost_minutes": 60,
    "away_temp": 16.0,
    "cool_away_off": True,
    "window_delay": 60,
    "manual_temp": 19.5,
    "comfort_temp": 19.5,
    "eco_temp": 17.0,
    "frost_temp": 7.0,
    "cool_comfort_temp": 24.0,
    "cool_eco_temp": 26.0,
}

# Journées types (#5) : l'entité de contexte de la maison et la saison synchronisée sur une entité
DEFAULT_CONTEXT: Final = {
    "context_entity": None,     # entité qui donne la journée type (ex. sensor.profil_journee)
    "context_map": {},          # état de l'entité -> journée type
    "context_default": None,    # journée type si l'entité est indisponible ou l'état inconnu
    "season_entity": None,      # entité qui donne la saison (ex. climate.centrale)
    "season_map": {},           # état de l'entité -> "heat" / "cool"
}
PLAN_WEEK: Final = "week"
PLAN_DAYTYPES: Final = "daytypes"
# journée proposée pour une nouvelle journée type
DEFAULT_DAYTYPE_DAY: Final = [{"t": "06:30", "temp": 19.5}, {"t": "22:30", "off": True}]

# Préréglages des thermostats de pièce (#3), utilisables même si l'appareil n'en a pas
PRESETS: Final = ["comfort", "eco", "frost", "away"]

DEFAULT_PROFILE: Final = "Normal"

# Planning proposé pour une nouvelle pièce (chauffage)
DEFAULT_WEEK: Final = {
    **{d: [{"t": "06:30", "temp": 19.5}, {"t": "08:15", "off": True}, {"t": "17:00", "temp": 19.5}, {"t": "22:15", "off": True}] for d in ["mon", "tue", "wed", "thu", "fri"]},
    **{d: [{"t": "08:30", "temp": 19.5}, {"t": "22:30", "off": True}] for d in ["sat", "sun"]},
}

TICK_SECONDS: Final = 30

# Ajustement de la consigne d'après la sonde de la pièce (#2) : simple compensation de l'écart
# entre la température lue par l'appareil et celle de la sonde, bornée et recalculée sans précipitation.
SENSOR_MAX_OFFSET: Final = 3.0      # °C, correction maximale dans un sens ou dans l'autre
SENSOR_INTERVAL: Final = 600        # s, délai minimal entre deux changements de correction
