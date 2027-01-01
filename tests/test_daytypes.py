"""Journées types pilotées par une entité (#5), plannings chauffage / clim séparés, saison suivant une entité, arrêt par consigne."""
from datetime import datetime

from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.climat_holm.const import SEASON_COOL, SEASON_HEAT
from custom_components.climat_holm.manager import ClimatManager

DAYS4 = {
    "Travail": [{"t": "06:00", "temp": 19}, {"t": "18:00", "temp": 21}, {"t": "20:00", "off": True}],
    "Veille de repos": [{"t": "06:00", "temp": 19}, {"t": "18:00", "temp": 21}, {"t": "21:00", "off": True}],
    "Repos": [{"t": "08:00", "temp": 21}, {"t": "21:00", "off": True}],
    "Veille de travail": [{"t": "08:00", "temp": 21}, {"t": "20:00", "off": True}],
}


def at(h, m=0):
    return dt_util.now().replace(hour=h, minute=m, second=0, microsecond=0)


async def _mgr(hass):
    mgr = ClimatManager(hass)
    await mgr.async_load()
    mgr.glob["running"] = True
    mgr.data["daytypes"] = list(DAYS4)
    mgr.settings.update(context_entity="sensor.profil_journee", context_default="Travail",
                        context_map={"travail": "Travail", "veille_repos": "Veille de repos", "repos": "Repos", "veille_travail": "Veille de travail"})
    room = mgr.new_room({"name": "Parents", "climates": ["climate.parents"], "plan": "daytypes"})
    room["dt"]["heat"] = {k: list(v) for k, v in DAYS4.items()}
    return mgr, room


async def test_daytype_follows_entity(hass):
    mgr, room = await _mgr(hass)
    hass.states.async_set("sensor.profil_journee", "veille_repos")
    assert mgr.daytype(room) == "Veille de repos"
    w = mgr.compute(room, at(20, 30))
    assert (w["daytype"], w["temp"], w["hvac"]) == ("Veille de repos", 21.0, "heat")
    assert w["next_off"] and w["next_at"].startswith(at(21).isoformat()[:16])
    hass.states.async_set("sensor.profil_journee", "repos")
    w = mgr.compute(room, at(7, 0))
    assert (w["daytype"], w["hvac"]) == ("Repos", "off")      # avant 8 h : arrêt (pas de reprise de la veille)
    assert mgr.compute(room, at(9))["temp"] == 21.0
    assert mgr.compute(room, at(0, 5))["hvac"] == "off"       # pas de créneau à 00:00 : arrêt


async def test_daytype_default_and_room_override(hass):
    mgr, room = await _mgr(hass)
    hass.states.async_set("sensor.profil_journee", "unavailable")
    assert mgr.daytype(room) == "Travail"                      # journée par défaut
    hass.states.async_set("sensor.profil_journee", "Inconnu")
    assert mgr.daytype(room) == "Travail"
    hass.states.async_set("sensor.profil_journee", "REPOS")
    assert mgr.daytype(room) == "Repos"                        # casse ignorée
    # chambre d'amis : son propre contexte (mode Invité)
    mgr.data["daytypes"].append("Invité")
    mgr._fix_room(room)
    room["context_entity"] = "input_boolean.invite"
    room["context_map"] = {"on": "Invité", "off": "Repos"}
    room["context_default"] = "Repos"
    hass.states.async_set("input_boolean.invite", "on")
    assert mgr.daytype(room) == "Invité"
    hass.states.async_set("input_boolean.invite", "off")
    assert mgr.daytype(room) == "Repos"


async def test_split_seasons_and_season_entity(hass):
    mgr, room = await _mgr(hass)
    hass.states.async_set("sensor.profil_journee", "travail")
    mgr.enable_split(room)
    assert room["dt"]["cool"]["Travail"] == room["dt"]["heat"]["Travail"]   # copie au départ
    room["dt"]["cool"]["Travail"] = [{"t": "14:00", "temp": 25}, {"t": "22:00", "off": True}]
    mgr.settings.update(season_entity="climate.centrale", season_map={"heat": "heat", "cool": "cool"})
    hass.states.async_set("climate.centrale", "cool")
    await mgr.async_evaluate()
    assert mgr.glob["season"] == SEASON_COOL
    w = mgr.compute(room, at(15))
    assert (w["hvac"], w["temp"]) == ("cool", 25.0)
    hass.states.async_set("climate.centrale", "heat")
    await mgr.async_evaluate()
    assert mgr.glob["season"] == SEASON_HEAT
    assert mgr.compute(room, at(15))["temp"] == 19.0


async def test_week_plan_split_seasons(hass):
    mgr, room = await _mgr(hass)
    room["plan"] = "week"
    mgr.enable_split(room)
    prof = mgr.glob["profile"]
    assert room["schedules_cool"][prof] == room["schedules"][prof]
    room["schedules_cool"][prof] = {d: [{"t": "00:00", "temp": 26}] for d in room["schedules"][prof]}
    mgr.glob["season"] = SEASON_COOL
    assert mgr.compute(room, at(12))["temp"] == 26.0
    mgr.glob["season"] = SEASON_HEAT
    assert mgr.compute(room, at(12))["temp"] != 26.0


async def test_off_by_setpoint(hass):
    mgr, room = await _mgr(hass)
    hass.states.async_set("sensor.profil_journee", "travail")
    room["off_temp"] = 0
    mock = async_mock_service(hass, "climate", "set_temperature")
    mock_mode = async_mock_service(hass, "climate", "set_hvac_mode")
    hass.states.async_set("climate.parents", "heat", {"hvac_modes": ["off", "heat", "cool"], "temperature": 21, "min_temp": 0, "max_temp": 31})
    want = mgr.compute(room, at(23))
    assert want["hvac"] == "off"
    await mgr._apply(room, want)
    assert [c.data for c in mock] == [{"entity_id": "climate.parents", "temperature": 0.0}] and not mock_mode   # pas de mode Arrêt
    mock.clear()
    hass.states.async_set("climate.parents", "heat", {"hvac_modes": ["off", "heat", "cool"], "temperature": 0, "min_temp": 0, "max_temp": 31})
    want = mgr.compute(room, at(19))
    await mgr._apply(room, want)
    assert [c.data for c in mock] == [{"entity_id": "climate.parents", "temperature": 21.0}] and not mock_mode
