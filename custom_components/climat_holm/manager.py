"""Cœur de Climat HOLM : pièces, plannings, profils et pilotage des thermostats."""
from __future__ import annotations

import copy
import logging
import re
import uuid
from datetime import datetime, timedelta
from typing import Any, Callable

from homeassistant.components.climate import HVACMode
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE, STATE_UNKNOWN, UnitOfTemperature
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import TemperatureConverter

from .const import (
    DEFAULT_CONTEXT,
    DEFAULT_DAYTYPE_DAY,
    PLAN_DAYTYPES,
    PLAN_WEEK,
    SENSOR_INTERVAL,
    SENSOR_MAX_OFFSET,
    DAYS,
    DEFAULT_PROFILE,
    DEFAULT_SETTINGS,
    DEFAULT_WEEK,
    MODE_AUTO,
    PRESETS,
    MODE_MANUAL,
    MODE_OFF,
    SEASON_COOL,
    SEASON_HEAT,
    STORAGE_KEY,
    STORAGE_VERSION,
    TICK_SECONDS,
)

_LOGGER = logging.getLogger(__name__)

TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
# modes CVC qu'un créneau peut imposer (sinon : mode de la saison)
HVAC_CHOICES = ("heat", "cool", "heat_cool", "auto", "dry", "fan_only")
# options d'appareil : clé interne -> (attribut liste, service, champ, attribut courant)
OPTIONS = {
    "preset": ("preset_modes", "set_preset_mode", "preset_mode", "preset_mode"),
    "fan": ("fan_modes", "set_fan_mode", "fan_mode", "fan_mode"),
    "swing": ("swing_modes", "set_swing_mode", "swing_mode", "swing_mode"),
    "hswing": ("swing_horizontal_modes", "set_swing_horizontal_mode", "swing_horizontal_mode", "swing_horizontal_mode"),
}
NO_TEMP_HVAC = ("fan_only",)


def clean_opts(o: dict | None) -> dict:
    return {k: str(v) for k, v in (o or {}).items() if k in OPTIONS and v not in (None, "")}


# ---------------------------------------------------------------------------
#  Outils planning (fonctions pures, testables)
# ---------------------------------------------------------------------------
def _minutes(t: str) -> int:
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def clean_day(slots: list[dict]) -> list[dict]:
    """Normalise une journée : créneaux valides, triés, sans doublon d'heure."""
    out: dict[str, dict] = {}
    for s in slots or []:
        t = str(s.get("t") or s.get("time") or "").strip()
        if len(t) == 4 and t[1] == ":":
            t = "0" + t
        if not TIME_RE.match(t):
            continue
        if s.get("off"):
            out[t] = {"t": t, "off": True}
            continue
        hvac = s.get("hvac") if s.get("hvac") in HVAC_CHOICES else None
        slot: dict[str, Any] = {"t": t}
        try:
            slot["temp"] = round(float(s.get("temp")) * 2) / 2
        except (TypeError, ValueError):
            if hvac not in NO_TEMP_HVAC:
                continue
        if hvac:
            slot["hvac"] = hvac
        slot.update(clean_opts({k: s.get(k) for k in OPTIONS}))
        out[t] = slot
    return [out[k] for k in sorted(out, key=_minutes)]


def clean_week(days: dict) -> dict:
    return {d: clean_day((days or {}).get(d, [])) for d in DAYS}


def with_midnight(day: list[dict]) -> list[dict]:
    """Journée type (#5) : avant son premier créneau, la pièce est à l'arrêt (sauf créneau à 00:00).

    Une journée type ne dépend pas de la veille : on ne sait pas quelle journée type il faisait hier.
    """
    day = list(day or [])
    if not day or day[0]["t"] != "00:00":
        day = [{"t": "00:00", "off": True}, *day]
    return day


def slot_at(week: dict, now: datetime) -> tuple[dict | None, datetime | None]:
    """Créneau actif à `now` (en remontant aux jours précédents) et son début."""
    cur_min = now.hour * 60 + now.minute
    for back in range(0, 8):
        day = DAYS[(now.weekday() - back) % 7]
        slots = week.get(day) or []
        cands = [s for s in slots if back > 0 or _minutes(s["t"]) <= cur_min]
        if cands:
            s = cands[-1]
            base = (now - timedelta(days=back)).replace(hour=0, minute=0, second=0, microsecond=0)
            return s, base + timedelta(minutes=_minutes(s["t"]))
    return None, None


def next_slot(week: dict, now: datetime) -> tuple[dict | None, datetime | None]:
    """Prochain changement de créneau après `now`."""
    cur_min = now.hour * 60 + now.minute
    for fwd in range(0, 8):
        day = DAYS[(now.weekday() + fwd) % 7]
        for s in week.get(day) or []:
            m = _minutes(s["t"])
            if fwd == 0 and m <= cur_min:
                continue
            base = (now + timedelta(days=fwd)).replace(hour=0, minute=0, second=0, microsecond=0)
            return s, base + timedelta(minutes=m)
    return None, None


def slot_value(s: dict | None) -> float | None:
    """Température d'un créneau, ou None (arrêt, ou ventilation seule)."""
    if not s or s.get("off") or s.get("temp") is None:
        return None
    return float(s["temp"])


def slot_is_off(s: dict | None) -> bool:
    return not s or bool(s.get("off"))


# ---------------------------------------------------------------------------
class ClimatManager:
    """Stockage + moteur de pilotage."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store: Store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.data: dict[str, Any] = {}
        self.runtime: dict[str, dict] = {}  # par pièce : état calculé, fenêtres, dernier envoi
        self._listeners: list[Callable[[], None]] = []
        self._unsubs: list[Callable[[], None]] = []
        self._room_unsubs: list[Callable[[], None]] = []

    # ------------------------------------------------------------ stockage
    async def async_load(self) -> bool:
        """Charge les données ; retourne True si c'est la première fois."""
        raw = await self._store.async_load()
        first = raw is None
        raw = raw or {}
        self.data = {
            "settings": {**DEFAULT_SETTINGS, **copy.deepcopy(DEFAULT_CONTEXT), **(raw.get("settings") or {})},
            "profiles": raw.get("profiles") or [DEFAULT_PROFILE],
            "daytypes": raw.get("daytypes") or [],
            "global": {
                "running": False,
                "profile": None,
                "season": SEASON_HEAT,
                "away": False,
                "away_until": None,
                "all_off": False,
                **(raw.get("global") or {}),
            },
            "rooms": raw.get("rooms") or [],
        }
        g = self.data["global"]
        if g["profile"] not in self.data["profiles"]:
            g["profile"] = self.data["profiles"][0]
        for room in self.data["rooms"]:
            self._fix_room(room)
        return first

    def _fix_room(self, room: dict) -> dict:
        room.setdefault("id", uuid.uuid4().hex[:10])
        room.setdefault("name", "Pièce")
        room.setdefault("icon", "mdi:radiator")
        room.setdefault("climates", [])
        room.setdefault("temp_sensor", None)
        room.setdefault("sensor_regulate", False)
        room.setdefault("windows", [])
        room.setdefault("mode", MODE_AUTO)
        room.setdefault("manual_temp", self.data["settings"]["manual_temp"])
        room.setdefault("schedules", {})
        room.setdefault("override", None)
        room.setdefault("boost_until", None)
        room.setdefault("preset", None)
        room.setdefault("opts", {})
        if room.get("fan_mode") and "fan" not in room["opts"]:
            room["opts"]["fan"] = room["fan_mode"]
        room.pop("fan_mode", None)
        room["opts"] = clean_opts(room["opts"])
        room.setdefault("manual_hvac", None)
        room.setdefault("manual_opts", {})
        # #5 : planning par journées types, plannings séparés chauffage / clim, contexte propre, arrêt par consigne
        if room.get("plan") not in (PLAN_WEEK, PLAN_DAYTYPES):
            room["plan"] = PLAN_WEEK
        room["split_seasons"] = bool(room.get("split_seasons"))
        room.setdefault("context_entity", None)
        room.setdefault("context_map", {})
        room.setdefault("context_default", None)
        room.setdefault("off_temp", None)
        dts = self.data.get("daytypes") or []
        dt = room.setdefault("dt", {})
        for season in ("heat", "cool"):
            days = dt.get(season) if isinstance(dt.get(season), dict) else {}
            dt[season] = {n: clean_day(days.get(n) if n in days else (dt.get("heat", {}).get(n) if season == "cool" and isinstance(dt.get("heat"), dict) else None) or copy.deepcopy(DEFAULT_DAYTYPE_DAY)) for n in dts}
        room.setdefault("schedules_cool", {})
        for p in self.data["profiles"]:
            if p not in room["schedules"]:
                room["schedules"][p] = clean_week(copy.deepcopy(DEFAULT_WEEK))
        for p in list(room["schedules"]):
            if p not in self.data["profiles"]:
                del room["schedules"][p]
            else:
                room["schedules"][p] = clean_week(room["schedules"][p])
        sc = room["schedules_cool"]
        for p in list(sc):
            if p not in self.data["profiles"]:
                del sc[p]
            else:
                sc[p] = clean_week(sc[p])
        if room["split_seasons"]:
            for p in self.data["profiles"]:
                if p not in sc:
                    sc[p] = copy.deepcopy(room["schedules"][p])   # plannings clim : copie du chauffage au départ
        return room

    @callback
    def save(self) -> None:
        self._store.async_delay_save(lambda: self.data, 2)

    # ------------------------------------------------------------ accès
    def room(self, room_id: str) -> dict:
        for r in self.data["rooms"]:
            if r["id"] == room_id:
                return r
        raise KeyError(room_id)

    @property
    def settings(self) -> dict:
        return self.data["settings"]

    @property
    def glob(self) -> dict:
        return self.data["global"]

    def week(self, room: dict, season: str | None = None, daytype: str | None = None) -> dict:
        """Planning de la semaine qui s'applique à la pièce.

        Par journées types (#5) : la journée type du jour, la même pour chaque jour de la semaine.
        Plannings séparés chauffage / clim : ceux de la saison.
        """
        season = season or self.glob.get("season", SEASON_HEAT)
        cool = bool(room.get("split_seasons")) and season == SEASON_COOL
        if room.get("plan") == PLAN_DAYTYPES:
            name = daytype or self.daytype(room)
            day = with_midnight(((room.get("dt") or {}).get("cool" if cool else "heat") or {}).get(name) or []) if name else []
            return {d: day for d in DAYS}
        prof = self.glob["profile"]
        first = self.data["profiles"][0]
        if cool:
            sc = room.get("schedules_cool") or {}
            if sc.get(prof) or sc.get(first):
                return sc.get(prof) or sc.get(first)
        return room["schedules"].get(prof) or room["schedules"].get(first) or {}

    def enable_split(self, room: dict) -> None:
        """Plannings séparés chauffage / clim (#5) : au départ, les plannings clim sont une copie du chauffage."""
        room["dt"]["cool"] = copy.deepcopy(room["dt"].get("heat") or {})
        room["schedules_cool"] = copy.deepcopy(room["schedules"])
        room["split_seasons"] = True

    def context(self, room: dict) -> tuple[str | None, dict, str | None]:
        """Entité de contexte de la pièce (la sienne, sinon celle de la maison), sa table et sa journée par défaut."""
        if room.get("context_entity"):
            return room["context_entity"], room.get("context_map") or {}, room.get("context_default")
        s = self.settings
        return s.get("context_entity"), s.get("context_map") or {}, s.get("context_default")

    def daytype(self, room: dict) -> str | None:
        """Journée type du jour pour la pièce (#5), d'après l'état de son entité de contexte."""
        dts = self.data.get("daytypes") or []
        if not dts:
            return None
        ent, mp, dflt = self.context(room)
        st = self.hass.states.get(ent) if ent else None
        if st is not None and st.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            v = mp.get(st.state)
            if v is None:
                low = {str(k).strip().lower(): n for k, n in mp.items()}
                v = low.get(str(st.state).strip().lower())
            if v in dts:
                return v
            if st.state in dts:          # l'entité donne directement le nom d'une journée type
                return st.state
        return dflt if dflt in dts else dts[0]

    def season_from_entity(self) -> str | None:
        """Saison donnée par une entité externe (#5), ou None."""
        s = self.settings
        ent = s.get("season_entity")
        st = self.hass.states.get(ent) if ent else None
        if st is None or st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        mp = s.get("season_map") or {}
        v = mp.get(st.state)
        if v is None:
            low = {str(k).strip().lower(): n for k, n in mp.items()}
            v = low.get(str(st.state).strip().lower())
        if v is None and st.state in (SEASON_HEAT, SEASON_COOL):
            v = st.state
        return v if v in (SEASON_HEAT, SEASON_COOL) else None

    def _context_entities(self) -> set[str]:
        out = {self.settings.get("context_entity"), self.settings.get("season_entity")}
        out.update(r.get("context_entity") for r in self.data["rooms"])
        return {e for e in out if e}

    # ------------------------------------------------------------ écouteurs
    @callback
    def add_listener(self, fn: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(fn)

        def _remove() -> None:
            if fn in self._listeners:
                self._listeners.remove(fn)

        return _remove

    @callback
    def notify(self) -> None:
        for fn in list(self._listeners):
            try:
                fn()
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Erreur dans un écouteur Climat HOLM")

    # ------------------------------------------------------------ démarrage
    async def async_start(self) -> None:
        self._unsubs.append(async_track_time_interval(self.hass, self._tick, timedelta(seconds=TICK_SECONDS)))
        self._track_rooms()
        await self.async_evaluate(force=True)

    @callback
    def _track_rooms(self) -> None:
        for u in self._room_unsubs:
            u()
        self._room_unsubs = []
        watched: set[str] = set()
        for r in self.data["rooms"]:
            watched.update(r.get("windows") or [])
            watched.update(r.get("climates") or [])
            if r.get("temp_sensor"):
                watched.add(r["temp_sensor"])
        watched.update(self._context_entities())
        if watched:
            self._room_unsubs.append(async_track_state_change_event(self.hass, list(watched), self._on_state))

    async def async_stop(self) -> None:
        for u in self._unsubs + self._room_unsubs:
            u()
        self._unsubs, self._room_unsubs = [], []

    @callback
    def _on_state(self, event: Event) -> None:
        eid = event.data.get(ATTR_ENTITY_ID)
        is_window = any(eid in (r.get("windows") or []) for r in self.data["rooms"])
        if is_window or eid in self._context_entities():   # #5 : la journée type ou la saison change tout de suite
            self.hass.async_create_task(self.async_evaluate())
        else:
            self.notify()

    async def _tick(self, _now=None) -> None:
        await self.async_evaluate()

    # ------------------------------------------------------------ calcul
    def _window_open(self, room: dict, now: datetime) -> bool:
        rt = self.runtime.setdefault(room["id"], {})
        opened = [w for w in room.get("windows") or [] if (st := self.hass.states.get(w)) and st.state == "on"]
        if not opened:
            rt["window_since"] = None
            return False
        since = rt.get("window_since")
        if since is None:
            rt["window_since"] = since = now
        return (now - since).total_seconds() >= float(self.settings.get("window_delay", 60))

    def compute(self, room: dict, now: datetime | None = None) -> dict:
        """Consigne voulue pour une pièce (sans effet de bord hormis l'expiration des dérogations)."""
        now = now or dt_util.now()
        g, s = self.glob, self.settings
        season = g.get("season", SEASON_HEAT)
        week = self.week(room)
        cur, cur_start = slot_at(week, now)
        nxt, nxt_at = next_slot(week, now)
        out: dict[str, Any] = {
            "hvac": "off", "temp": None, "source": "schedule", "until": None,
            "slot_temp": slot_value(cur), "slot_start": cur_start.isoformat() if cur_start else None,
            "next_at": nxt_at.isoformat() if nxt_at else None, "next_temp": slot_value(nxt), "next_off": bool(nxt and nxt.get("off")),
            "next_hvac": (nxt or {}).get("hvac"), "slot_hvac": (cur or {}).get("hvac"),
            "window_open": False, "opts": {},
            "plan": room.get("plan", PLAN_WEEK), "season": season,
            "daytype": self.daytype(room) if room.get("plan") == PLAN_DAYTYPES else None,
        }
        room_opts = clean_opts(room.get("opts"))

        def on(temp: float | None, source: str, until: datetime | str | None = None,
               hvac: str | None = None, opts: dict | None = None, off: bool | None = None) -> dict:
            is_off = (temp is None) if off is None else off
            if is_off:
                out.update(hvac="off", temp=None, source=source, opts={})
            else:
                h = hvac or season
                out.update(hvac=h, temp=None if h in NO_TEMP_HVAC or temp is None else float(temp), source=source,
                           opts={**room_opts, **clean_opts(opts)})
            if until is not None:
                out["until"] = until.isoformat() if isinstance(until, datetime) else until
            return out

        cur_on = not slot_is_off(cur)
        cur_hvac = cur.get("hvac") if cur_on else None
        cur_opts = {k: cur[k] for k in OPTIONS if cur_on and cur.get(k)}

        # expiration des dérogations
        bu = room.get("boost_until")
        if bu and dt_util.parse_datetime(bu) and dt_util.parse_datetime(bu) <= now:
            room["boost_until"] = None
            self.save()
        ov = room.get("override")
        if ov and ov.get("until") and dt_util.parse_datetime(ov["until"]) and dt_util.parse_datetime(ov["until"]) <= now:
            room["override"] = None
            self.save()
        au = g.get("away_until")
        if g.get("away") and au and dt_util.parse_datetime(au) and dt_util.parse_datetime(au) <= now:
            g["away"], g["away_until"] = False, None
            self.save()

        if not g.get("running"):
            out["source"] = "paused"
            return out
        if g.get("all_off"):
            return on(None, "all_off")
        if self._window_open(room, now):
            out["window_open"] = True
            return on(None, "window")
        if room.get("mode") == MODE_OFF:
            return on(None, "room_off")
        if room.get("boost_until"):
            return on(float(s["boost_temp"]), "boost", room["boost_until"])
        if g.get("away"):
            if season == SEASON_COOL and s.get("cool_away_off", True):
                return on(None, "away", g.get("away_until"))
            return on(float(s["away_temp"]), "away", g.get("away_until"))
        if room.get("preset") in PRESETS:
            out["preset"] = room["preset"]
            return on(self.preset_temp(room["preset"], season), "preset")
        if room.get("mode") == MODE_MANUAL:
            return on(float(room.get("manual_temp") or s["manual_temp"]), "manual",
                      hvac=room.get("manual_hvac"), opts=room.get("manual_opts"), off=False)
        if room.get("override"):
            ov = room["override"]
            if ov.get("off"):
                return on(None, "override", ov.get("until"))
            return on(ov.get("temp"), "override", ov.get("until"), hvac=ov.get("hvac", cur_hvac),
                      opts=ov.get("opts", cur_opts), off=False)
        return on(slot_value(cur), "schedule", nxt_at, hvac=cur_hvac, opts=cur_opts, off=not cur_on)

    def preset_temp(self, preset: str, season: str | None = None) -> float | None:
        """Consigne d'un préréglage selon la saison (None = arrêt : hors-gel et absence en été)."""
        s = self.settings
        if (season or self.glob.get("season")) == SEASON_COOL:
            if preset == "comfort":
                return float(s["cool_comfort_temp"])
            if preset == "eco":
                return float(s["cool_eco_temp"])
            if preset == "away" and not s.get("cool_away_off", True):
                return float(s["cool_eco_temp"])
            return None
        return float(s[{"comfort": "comfort_temp", "eco": "eco_temp", "frost": "frost_temp", "away": "away_temp"}[preset]])

    # ------------------------------------------------------------ pilotage
    async def async_evaluate(self, force: bool = False) -> None:
        now = dt_util.now()
        # #5 : saison synchronisée sur une entité externe (centrale commune…)
        season = self.season_from_entity()
        if season and season != self.glob.get("season"):
            self.glob["season"] = season
            self.save()
        for room in list(self.data["rooms"]):
            want = self.compute(room, now)
            rt = self.runtime.setdefault(room["id"], {})
            rt["desired"] = want
            if want["source"] == "paused":
                rt["sig"] = None
                continue
            offs = self._sensor_offsets(room, want, now)
            sig = (want["hvac"], want["temp"], tuple(sorted((want.get("opts") or {}).items())), tuple(sorted(offs.items())))
            if not force and rt.get("sig") == sig:
                continue
            ok = await self._apply(room, want)
            if ok:
                rt["sig"] = sig
        self.notify()

    # ------------------------------------------------------------ unités (relecture HACS)
    # Tout est en °C à l'intérieur de Climat HOLM. Les thermostats de Home Assistant donnent et attendent leurs
    # températures dans l'unité du système (°C ou °F), une sonde dans sa propre unit_of_measurement :
    # on convertit à l'entrée et juste avant d'envoyer une consigne.
    @property
    def _sys_unit(self) -> str:
        return self.hass.config.units.temperature_unit

    @staticmethod
    def _conv(value, from_unit: str | None, to_unit: str) -> float | None:
        if value is None:
            return None
        try:
            v = float(value)
        except (TypeError, ValueError):
            return None
        if not from_unit or from_unit == to_unit or from_unit not in TemperatureConverter.VALID_UNITS:
            return v
        return TemperatureConverter.convert(v, from_unit, to_unit)

    def _dev_c(self, value) -> float | None:
        """Température lue sur un thermostat (unité du système) → °C."""
        return self._conv(value, self._sys_unit, UnitOfTemperature.CELSIUS)

    def _c_dev(self, value) -> float | None:
        """Consigne en °C → unité du système, pour climate.set_temperature."""
        return self._conv(value, UnitOfTemperature.CELSIUS, self._sys_unit)

    def _step_c(self, st) -> float:
        """Pas de consigne de l'appareil, exprimé en °C."""
        step = float(st.attributes.get("target_temp_step") or (1.0 if self._sys_unit == UnitOfTemperature.FAHRENHEIT else 0.5))
        return step / 1.8 if self._sys_unit == UnitOfTemperature.FAHRENHEIT else step

    def _sensor_temp(self, room: dict) -> float | None:
        ts = room.get("temp_sensor")
        st = self.hass.states.get(ts) if ts else None
        if st is None or st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        return self._conv(st.state, st.attributes.get("unit_of_measurement"), UnitOfTemperature.CELSIUS)

    def _sensor_offsets(self, room: dict, want: dict, now: datetime) -> dict:
        """Correction par appareil = température lue par l'appareil − température de la sonde (#2).

        Uniquement si « Ajuster la consigne d'après la sonde » est coché, que la pièce chauffe ou refroidit
        selon son programme (pas en mode Manuel), et que les deux températures sont connues. Bornée à
        ±SENSOR_MAX_OFFSET, arrondie au pas de l'appareil, et changée au plus toutes les SENSOR_INTERVAL secondes.
        """
        rt = self.runtime.setdefault(room["id"], {})
        store: dict = rt.setdefault("offsets", {})
        active = (room.get("sensor_regulate") and room.get("temp_sensor") and want.get("temp") is not None
                  and want.get("hvac") not in ("off", *NO_TEMP_HVAC) and want.get("source") != "manual")
        sensor = self._sensor_temp(room) if active else None
        out: dict[str, float] = {}
        for eid in room.get("climates") or []:
            st = self.hass.states.get(eid)
            dev = self._dev_c(st.attributes.get("current_temperature")) if st else None
            if sensor is None or dev is None:
                store.pop(eid, None)  # sonde ou appareil sans mesure : consigne normale
                continue
            step = self._step_c(st)
            cand = max(-SENSOR_MAX_OFFSET, min(SENSOR_MAX_OFFSET, float(dev) - sensor))
            cand = round(round(cand / step) * step, 2)
            prev = store.get(eid)
            if prev is None or (abs(cand - prev["v"]) >= step and (now - prev["at"]).total_seconds() >= SENSOR_INTERVAL):
                prev = store[eid] = {"v": cand, "at": now}
            v = prev["v"]
            # sécurité de sens (#3) : tant que la pièce n'a pas atteint la consigne, la correction ne doit jamais
            # freiner l'appareil (un split au mur lit souvent trop bas au démarrage) : pas de baisse en chauffe,
            # pas de hausse en clim.
            if want["hvac"] == "heat" and sensor < want["temp"]:
                v = max(v, 0.0)
            elif want["hvac"] == "cool" and sensor > want["temp"]:
                v = min(v, 0.0)
            if v:
                out[eid] = v
        rt["sensor"] = {"temp": sensor, "offset": round(sum(out.values()) / len(out), 1) if out else 0.0} if active and sensor is not None else None
        rt["applied"] = out   # corrections réellement envoyées (après la sécurité de sens)
        return out

    async def _apply(self, room: dict, want: dict) -> bool:
        ok = True
        offs = (self.runtime.get(room["id"], {}).get("applied") or {})
        for eid in room.get("climates") or []:
            st = self.hass.states.get(eid)
            if st is None or st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                ok = False
                continue
            modes = st.attributes.get("hvac_modes") or []
            hvac = want["hvac"]
            if hvac not in modes and hvac in ("heat_cool", "auto"):
                hvac = "auto" if "auto" in modes else "heat_cool" if "heat_cool" in modes else hvac
            call = self.hass.services.async_call
            try:
                # #5 : arrêt par consigne (centrale commune) : l'appareil garde son mode, on envoie la consigne d'arrêt
                off_temp = room.get("off_temp")
                if want["hvac"] == "off" and off_temp is not None and st.state != HVACMode.OFF and "temperature" in st.attributes:
                    cur_t = st.attributes.get("temperature")
                    off_dev = self._round_dev(st, self._c_dev(off_temp))   # consigne d'arrêt (°C) dans l'unité du système
                    if cur_t is None or abs(float(cur_t) - off_dev) > 0.01:
                        await call("climate", "set_temperature", {ATTR_ENTITY_ID: eid, "temperature": off_dev}, blocking=True)
                    continue
                if hvac == "off" or hvac not in modes:
                    if st.state != HVACMode.OFF:
                        await call("climate", "set_hvac_mode", {ATTR_ENTITY_ID: eid, "hvac_mode": HVACMode.OFF}, blocking=True)
                    continue
                if st.state != hvac:
                    await call("climate", "set_hvac_mode", {ATTR_ENTITY_ID: eid, "hvac_mode": hvac}, blocking=True)
                opts = want.get("opts") or {}
                # préréglage d'abord : certains appareils changent la consigne avec
                for key in ("preset",):
                    await self._apply_opt(eid, key, opts.get(key))
                base = want["temp"]
                if base is not None and offs.get(eid):
                    base = float(base) + float(offs[eid])   # sonde de la pièce (#2), sécurité de sens (#3)
                temp = self._clamp(st, base) if hvac not in NO_TEMP_HVAC else None
                fresh = self.hass.states.get(eid) or st
                cur_t = fresh.attributes.get("temperature")
                if temp is not None and "temperature" in fresh.attributes and (cur_t is None or abs(float(cur_t) - temp) > 0.01):
                    await call("climate", "set_temperature", {ATTR_ENTITY_ID: eid, "temperature": temp}, blocking=True)
                for key in ("fan", "swing", "hswing"):
                    await self._apply_opt(eid, key, opts.get(key))
            except Exception as err:  # noqa: BLE001
                ok = False
                _LOGGER.warning("Climat HOLM : impossible de piloter %s : %s", eid, err)
        return ok

    async def _apply_opt(self, eid: str, key: str, value: str | None) -> None:
        """Applique une option (ventilation, oscillation, préréglage) si l'appareil la connaît."""
        if not value:
            return
        st = self.hass.states.get(eid)
        if st is None:
            return
        lst_attr, service, field, cur_attr = OPTIONS[key]
        if value not in (st.attributes.get(lst_attr) or []) or st.attributes.get(cur_attr) == value:
            return
        await self.hass.services.async_call("climate", service, {ATTR_ENTITY_ID: eid, field: value}, blocking=True)

    def _round_dev(self, st, temp: float) -> float:
        """Arrondit une valeur (unité du système) au pas de l'appareil."""
        step = float(st.attributes.get("target_temp_step") or (1.0 if self._sys_unit == UnitOfTemperature.FAHRENHEIT else 0.5))
        return round(round(temp / step) * step, 2)

    def _clamp(self, st, temp: float | None) -> float | None:
        """Consigne en °C → valeur à envoyer à l'appareil : unité du système, bornée à min_temp / max_temp, au pas de l'appareil."""
        if temp is None:
            return None
        temp = self._c_dev(temp)
        lo = st.attributes.get("min_temp")
        hi = st.attributes.get("max_temp")
        if lo is not None:
            temp = max(float(lo), temp)
        if hi is not None:
            temp = min(float(hi), temp)
        return self._round_dev(st, temp)

    # ------------------------------------------------------------ infos pièce
    def room_state(self, room: dict) -> dict:
        rt = self.runtime.get(room["id"], {})
        want = rt.get("desired") or self.compute(room)
        temps, actions, units_on = [], [], 0
        for eid in room.get("climates") or []:
            st = self.hass.states.get(eid)
            if not st or st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                continue
            if st.state != "off":
                units_on += 1
            if (t := self._dev_c(st.attributes.get("current_temperature"))) is not None:
                temps.append(t)
            if st.attributes.get("hvac_action"):
                actions.append(st.attributes["hvac_action"])
        current = None
        hum = None
        ts = room.get("temp_sensor")
        if ts and (st := self.hass.states.get(ts)):
            current = self._conv(st.state, st.attributes.get("unit_of_measurement"), UnitOfTemperature.CELSIUS)
            if current is not None:
                current = round(current, 1)
        if current is None and temps:
            current = round(sum(temps) / len(temps), 1)
        action = "heating" if "heating" in actions else "cooling" if "cooling" in actions else ("idle" if units_on else "off")
        return {**want, "current": current, "humidity": hum, "action": action, "units_on": units_on,
                "sensor_adjust": rt.get("sensor")}

    # ------------------------------------------------------------ modifications
    async def async_changed(self, reapply: bool = True, retrack: bool = False) -> None:
        self.save()
        if retrack:
            self._track_rooms()
        if reapply:
            await self.async_evaluate()
        else:
            self.notify()

    def new_room(self, cfg: dict) -> dict:
        room = self._fix_room({k: v for k, v in cfg.items() if k != "id"})
        self.data["rooms"].append(room)
        return room

    def default_name(self, entity_id: str) -> str:
        st = self.hass.states.get(entity_id)
        name = (st and st.attributes.get("friendly_name")) or entity_id.split(".", 1)[1]
        return re.sub(r"^(Chauffage|Climatisation|Radiateur|Clim)\s+(du|de la|de l'|des|de|d')\s*", "", name, flags=re.I).strip().capitalize() or name

    # ------------------------------------------------------------ import Climate Scheduler
    async def async_import_climate_scheduler(self) -> int:
        """Crée une pièce par groupe Climate Scheduler, avec son planning actif."""
        if not self.hass.services.has_service("climate_scheduler", "get_groups"):
            return 0
        resp = await self.hass.services.async_call("climate_scheduler", "get_groups", {}, blocking=True, return_response=True)
        groups = (resp or {}).get("groups") or {}
        count = 0
        existing = {tuple(sorted(r["climates"])) for r in self.data["rooms"]}
        for gname, g in groups.items():
            ents = [e for e in g.get("entities") or [] if e.startswith("climate.")]
            if not ents or tuple(sorted(ents)) in existing:
                continue
            prof = (g.get("profiles") or {}).get(g.get("active_profile")) or {}
            mode = prof.get("schedule_mode") or g.get("schedule_mode") or "individual"
            sch = prof.get("schedules") or g.get("schedules") or {}

            def conv(lst):
                return clean_day([{
                    "t": s.get("time"), "off": s.get("hvac_mode") == "off", "temp": s.get("temp"),
                    "hvac": s.get("hvac_mode") if s.get("hvac_mode") not in (None, "off", "heat") else None,
                    "fan": s.get("fan_mode"), "swing": s.get("swing_mode"), "preset": s.get("preset_mode"),
                } for s in lst or []])

            week: dict[str, list] = {}
            for d in DAYS:
                if mode == "all_days":
                    src = sch.get("all_days")
                elif mode == "5/2":
                    src = sch.get("weekend") if d in ("sat", "sun") else sch.get("weekday")
                else:
                    src = sch.get(d)
                week[d] = conv(src)
            name = re.sub(r"^(Chauffage|Climatisation)\s+(du|de la|de l'|des|de|d')\s*", "", gname, flags=re.I).strip()
            name = name[:1].upper() + name[1:] if name else gname
            room = self.new_room({"name": name, "climates": ents})
            room["schedules"] = {p: copy.deepcopy(week) for p in self.data["profiles"]}
            count += 1
        return count
