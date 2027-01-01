"""Installations en °F (relecture HACS) : °C à l'intérieur, unité du système vers les thermostats."""
from homeassistant.const import UnitOfTemperature
from homeassistant.util.unit_system import METRIC_SYSTEM, US_CUSTOMARY_SYSTEM
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.climat_holm.manager import ClimatManager


async def _mgr(hass, **room):
    mgr = ClimatManager(hass)
    await mgr.async_load()
    mgr.glob["running"] = True
    r = mgr.new_room({"name": "Salon", "climates": ["climate.split"], **room})
    r["mode"] = "manual"
    r["manual_temp"] = 21.0
    return mgr, r


async def test_setpoint_sent_in_fahrenheit(hass):
    hass.config.units = US_CUSTOMARY_SYSTEM
    mgr, room = await _mgr(hass)
    calls = async_mock_service(hass, "climate", "set_temperature")
    async_mock_service(hass, "climate", "set_hvac_mode")
    # thermostat US : plage 45-95 °F, pas de 1 °F, consigne actuelle 68 °F
    hass.states.async_set("climate.split", "heat", {"hvac_modes": ["off", "heat", "cool"], "temperature": 68, "current_temperature": 66,
                                                    "min_temp": 45, "max_temp": 95, "target_temp_step": 1})
    want = mgr.compute(room)
    assert want["temp"] == 21.0                       # interne : °C
    assert await mgr._apply(room, want)
    assert calls[-1].data["temperature"] == 70.0      # 21 °C → 69,8 °F → 70 °F (pas de 1)


async def test_no_resend_when_equal_in_fahrenheit(hass):
    hass.config.units = US_CUSTOMARY_SYSTEM
    mgr, room = await _mgr(hass)
    calls = async_mock_service(hass, "climate", "set_temperature")
    hass.states.async_set("climate.split", "heat", {"hvac_modes": ["off", "heat"], "temperature": 70, "min_temp": 45, "max_temp": 95, "target_temp_step": 1})
    assert await mgr._apply(room, mgr.compute(room))
    assert calls == []                                # déjà à 70 °F : rien à envoyer


async def test_room_temperature_read_in_celsius(hass):
    hass.config.units = US_CUSTOMARY_SYSTEM
    mgr, room = await _mgr(hass)
    hass.states.async_set("climate.split", "heat", {"current_temperature": 70})
    assert mgr.room_state(room)["current"] == 21.1    # 70 °F, et non 70 °C
    # sonde dans sa propre unité
    room["temp_sensor"] = "sensor.salon"
    hass.states.async_set("sensor.salon", "68", {"unit_of_measurement": UnitOfTemperature.FAHRENHEIT})
    assert mgr.room_state(room)["current"] == 20.0
    hass.states.async_set("sensor.salon", "19.5", {"unit_of_measurement": UnitOfTemperature.CELSIUS})
    assert mgr.room_state(room)["current"] == 19.5


async def test_off_setpoint_and_metric_unchanged(hass):
    hass.config.units = US_CUSTOMARY_SYSTEM
    mgr, room = await _mgr(hass, off_temp=16)
    calls = async_mock_service(hass, "climate", "set_temperature")
    room["mode"] = "off"
    hass.states.async_set("climate.split", "cool", {"hvac_modes": ["off", "cool"], "temperature": 75, "target_temp_step": 1})
    assert await mgr._apply(room, mgr.compute(room))
    assert calls[-1].data["temperature"] == 61.0      # consigne d'arrêt 16 °C → 60,8 °F → 61 °F
    # système métrique : comportement inchangé
    hass.config.units = METRIC_SYSTEM
    room["mode"] = "manual"
    hass.states.async_set("climate.split", "heat", {"hvac_modes": ["off", "heat"], "temperature": 18, "min_temp": 7, "max_temp": 30, "target_temp_step": 0.5})
    assert await mgr._apply(room, mgr.compute(room))
    assert calls[-1].data["temperature"] == 21.0
