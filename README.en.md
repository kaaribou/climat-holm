# 🌡️ Climat HOLM

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
![Version](https://img.shields.io/github/v/release/kaaribou/climat-holm)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2025.6%2B-03a9f4)

[🇫🇷 Français](README.md) · 🇬🇧 English

**Heating and air conditioning for the whole home, scheduled room by room, in one clear, animated card.**

Climat HOLM is a **Home Assistant** integration that drives your heaters, heat pumps, air conditioners and towel rails (any `climate` entity) from a **schedule per room**. It comes with **its own Lovelace card**: you see the whole home at a glance, change a time by dragging a handle, start a boost with a tap.

> ✨ **Zero YAML.** Add the integration, create your rooms from the card, and set everything with your finger: times, temperatures, modes, fan, profiles.

### At a glance

- 👀 **See at a glance**: one tile per room with the current temperature, the setpoint, what's happening (“20.5° · then 17.5° at 22:30”), the day's timeline and an animation while heating or cooling.
- ✍️ **Edit easily**: a 0–24 h timeline per day; drag the handles (5-min steps), set start and end to the quarter hour, tap a range to set its temperature, copy a day to other days or other rooms.
- ❄️ **Heating and A/C**: a Heating / A/C season switch, and each slot can force its **mode** (heat, cool, heat/cool, dry, fan only).
- 🌀 **Device options**: fan (auto, quiet, speeds), vertical and horizontal swing, preset (eco, comfort, boost…), per room or per slot. The card only offers what your devices can do.
- ⚡ **Quick actions**: Boost, Next slot, Back to schedule, Auto / Manual / Off mode, and for the whole home: Away and Stop everything.
- 🗂️ **Profiles**: Normal, Working from home, Holidays… a full schedule per profile, switched with a tap.
- 🪟 **Windows**: a room stops automatically when a window stays open (adjustable delay).
- 🌡️ **Sensor of your choice**: a room's temperature can come from a more reliable sensor than the heater's.
- 🤖 **Ready for your automations**: a thermostat per room, switches, selects and actions (services).
- 🔁 **Import from Climate Scheduler**: your existing schedules are taken over in one click.
- 🌍 **8 languages**: English, French, German, Spanish, Italian, Dutch, Portuguese and Polish (integration and card).

| Overview | A room | A day |
|---|---|---|
| ![Overview](docs/images/accueil.png) | ![A room](docs/images/piece.png) | ![A day](docs/images/journee.png) |

| A/C season | A slot's mode and options |
|---|---|
| ![A/C season](docs/images/clim.png) | ![A slot's options](docs/images/options.png) |

*Screenshots in French — the card follows the language of your Home Assistant profile.*

### 🆕 What's new in 1.6.1

- 🌡️ **Fahrenheit installations** (HACS review): Climat HOLM keeps its schedules and presets in °C, and now converts the setpoints sent to devices, and their limits, to your Home Assistant unit (°C or °F). Temperatures read from devices and from the room sensor (in its own unit) are brought back to °C, including in the day chart. Nothing changes on a °C installation.
- 🧹 Deleting a room also deletes its device in Home Assistant (an empty device was left behind).

### What's new in 1.6.0

- 🗓️ **Day types driven by Home Assistant** ([#5](https://github.com/kaaribou/climat-holm/issues/5), idea by kurtenweb): Work day, Before a day off, Day off… A Home Assistant entity picks today's day type, for the whole house or room by room (guest mode, presence…). See [Day types](#day-types).
- ❄️ **Separate heating / cooling schedules** and a **season that follows an entity** (a shared central unit…). See [Heating and cooling](#heating-and-cooling-separate-schedules).
- 🔌 **Off by setpoint** for systems with a shared central unit: a room turns off with 0 °C instead of the Off mode. See [Off by setpoint](#off-by-setpoint-shared-central-unit).
- Restart Home Assistant after updating.

| A room's day types | A day type |
|---|---|
| ![Day types](docs/images/journees-types-en.png) | ![A day type](docs/images/journee-type-en.png) |

### What's new in 1.5.0

- 🧩 **Split the card** ([#4](https://github.com/kaaribou/climat-holm/issues/4), idea by plveronese-stack): one card for the header (mode, away, stop all, profiles) and one card per room, to place anywhere in your dashboards, next to a shutter or a radiator. New **Parts shown** option (`show`); with a single room, the tile becomes the card. Without settings, the card stays exactly as before. See [Split the card](#split-the-card).

### What's new in 1.4.0

- 🎚️ **Comfort, Eco, Frost protection and Away presets** ([#3](https://github.com/kaaribou/climat-holm/issues/3), idea by Mimic33): in each room, and on its `climate.holm_<room>` thermostat, even if the real device has no presets. No need for a virtual thermostat just for that. Temperatures in the settings, for heating and cooling. See [Presets](#presets).
- 🌡️ **The sensor correction no longer holds back start-up** ([#3](https://github.com/kaaribou/climat-holm/issues/3)): until the room reaches its setpoint, the setpoint sent is never lowered when heating (nor raised when cooling). A wall-mounted A/C that reads too low when it starts therefore heats at full power. See [Adjust the setpoint from the sensor](#adjust-the-setpoint-from-the-sensor).
- 🧭 New `climat_holm.set_preset` action, for one room or the whole home.

### What's new in 1.3.0

- 🌡️ **Setpoint adjusted from the sensor** ([#2](https://github.com/kaaribou/climat-holm/issues/2), idea by olivr2s): an A/C unit or a radiator often measures the room temperature badly. Tick **Adjust the devices' setpoint from the sensor** in a room's settings: Climat HOLM corrects the setpoint sent by the gap between the device's thermometer and the sensor. See [Adjust the setpoint from the sensor](#adjust-the-setpoint-from-the-sensor).
- 📈 **Today's schedule**: below the rooms, a chart shows each room's setpoint from 0:00 to 24:00, with the current time, details on hover and, optionally, the actual temperature. A click on a room in the legend hides it, a double-click shows only that one. See [Today's schedule](#todays-schedule).

### What's new in 1.2.0

- 🌍 **8 languages**: the integration (setup, options, entities, actions) is translated into English, French, German, Spanish, Italian, Dutch, Portuguese and Polish, following the language of Home Assistant. The **HOLM Climat** card too, editor included; its `language` option lets you force a language.
- 🇬🇧 English README.

---

## Contents

- [Installation](#installation)
- [Getting started](#getting-started)
- [The card](#the-card)
- [Who decides the setpoint?](#who-decides-the-setpoint)
- [Entities created](#entities-created)
- [Actions (services)](#actions-services)
- [Settings](#settings)
- [FAQ / troubleshooting](#faq--troubleshooting)

---

## Installation

### With HACS (recommended)

1. HACS → ⋮ menu → **Custom repositories**.
2. Add `https://github.com/kaaribou/climat-holm`, category **Integration**.
3. Search for **Climat HOLM** → **Download**.
4. **Restart Home Assistant.**

### Manually

1. Copy the `custom_components/climat_holm` folder into Home Assistant's `config/custom_components/` folder.
2. Restart Home Assistant.

> [!NOTE]
> The card **comes with the integration**: no need to install it separately or to add a resource, it is registered automatically.

---

## Getting started

1. **Settings → Devices & services → Add integration → Climat HOLM.**
2. Optionally choose your devices (one room is created per device) and, if you use Climate Scheduler, tick **Import my schedules**. You can also import them later: card → ⚙️ **Settings** → **Import from Climate Scheduler**. Only Climate Scheduler is imported; with another tool (Scheduler, automations…), recreate your slots in the card.
3. Leave **“Turn scheduling on right away”** unticked if you want to check everything first: while scheduling is paused, Climat HOLM **controls no device**.
4. Add the **Climat HOLM** card to a dashboard from the card picker:

```yaml
type: custom:holm-climat-card
```

5. Create or adjust your rooms and schedules in the card, then turn scheduling on with the switch at the top right.

> [!IMPORTANT]
> One scheduler at a time: if another tool (Climate Scheduler, automations, the device's built-in schedule…) already drives the same devices, turn it off so they don't contradict each other.

---

## The card

### Overview

- Header: season, scheduling state, **Settings** button and **Scheduling** switch.
- **Heating / A/C**: changes the season, hence the mode used by default by all slots.
- **Away**: every room goes to the away temperature (and the A/C stops, if you wish).
- **Stop everything**: general stop, without touching the schedules.
- **Profiles**: tap a profile to activate it; **+** creates a profile (copy of the active one), ✏️ renames or deletes it.
- One tile per room; a tap opens the room. If the setpoint is adjusted from the sensor, the tile says so (“Sensor 21.0° · correction +1.5°”).
- Below the tiles, the **Today's schedule** chart (see below).

### Today's schedule

The chart shows at a glance today's schedule of every room, in the active profile. It starts collapsed: tap its title to open or close it (the choice is remembered by the browser).

- **One line per room**, in its colour: the scheduled setpoint from 0:00 to 24:00. A **gap** in the line means off. A room set to **Off** has no line; a room in **Manual** shows its manual setpoint all day. When several rooms share the same setpoint, their lines are offset by a few pixels so they all stay visible.
- **The vertical orange line**: the current time.
- **On hover** (or touch), a bubble gives the time and each room's setpoint, and its measured temperature.
- **The legend**: a click on a room hides or shows it, a double-click shows only that one; **Show all** brings them all back. Rooms that are Off or in Manual are flagged.
- **Actual temperature**: adds, dotted, the temperature measured today in each room, to check it follows its schedule. Off at first, so the chart stays readable; clearer with one or two rooms shown.
- Overrides (+/-, next slot), boosts and absences are not drawn: the chart shows the schedule.
- The card's `day_chart` option opens it from the start (`open`) or hides it (`hide`).

### A room

- Temperature gauge, **setpoint +/-**: the new setpoint lasts until the next slot, then the schedule resumes.
- **Auto** (schedule), **Manual** (fixed setpoint, with its own mode and options) or **Off**.
- **Presets**: Comfort, Eco, Frost protection, Away (see below).
- **Boost** (adjustable duration), **Next slot**, **Back to schedule**.
- The week as timelines; tap a day to edit it. The cog opens the room settings: name, icon, devices, sensor (and setpoint adjustment from the sensor), windows, device default options.
- Below the timelines, the sensor used and, if the adjustment is on, the current correction.

### Presets

Below Auto / Manual / Off, a row of buttons applies a preset to the room, even if the real device offers none:

| Button | Heating | Cooling |
|---|---|---|
| 🛋️ **Comfort** | Comfort temperature (19.5 °C by default) | Cooling comfort (24 °C) |
| 🍃 **Eco** | Eco temperature (17 °C) | Cooling eco (26 °C) |
| ❄️ **Frost protection** | Frost protection temperature (7 °C) | Off |
| 🚪 **Away** | Away temperature (16 °C) | Off (or cooling eco if “Turn the A/C off while away” is unticked) |

- The preset **replaces the schedule** until you cancel it: tap the lit button again, or **Back to schedule**. Changing the mode (Auto / Manual / Off) or the setpoint also cancels it.
- The room's status line and its tile show it (“Eco · 17.0°”).
- Temperatures are set in **Settings** (⚙️ → *Presets*), once for all rooms.
- The `climate.holm_<room>` thermostat offers the same presets (plus Boost): you can pick them from a thermostat card, by voice or in an automation, and the `climat_holm.set_preset` action applies them to one room or to all.
- Priority: open window, off, boost and global away come before the preset; the preset comes before Manual mode, temporary setpoints and the schedule.

### Adjust the setpoint from the sensor

An A/C unit measures the temperature near its indoor unit (often high on the wall), a radiator near its heating element: their thermometer is often 1 or 2 °C off the room's real temperature. With a **temperature sensor** in the room and the **Adjust the devices' setpoint from the sensor** option, Climat HOLM corrects that gap:

> setpoint sent to the device = scheduled setpoint + (temperature read by the device − sensor temperature)

**Example**: scheduled 21 °C, the A/C reads 22.5 °C but the sensor 21 °C. The A/C receives 22.5 °C and so stops when the room really is at 21 °C. For a radiator reading 18.5 °C when the room is at 19.5 °C, the setpoint is lowered by 1 °C.

**Never holding back start-up** (1.4.0): a wall-mounted A/C often reads too low when it starts (its thermometer is near the cold wall). The formula would then lower the setpoint and the A/C would start sluggishly. Now, **until the room reaches its setpoint, the setpoint sent is never lowered when heating, nor raised when cooling**. The correction then only makes the device work harder, or stop at the right time once the room is warm enough.

> Example: scheduled 19 °C, the A/C reads 13.5 °C and the sensor 16 °C. Before, the A/C received 16.5 °C; now it receives 19 °C. Once the room goes above 19 °C, the correction works as usual again.

To stay simple and keep the device from changing all the time:
- the correction is limited to **±3 °C** and rounded to the device's step (often 0.5 °C);
- it changes **at most every 10 minutes**, and only if it moves by at least one step;
- it only applies to the **schedule** (slots, temporary setpoints, boost, away), not in **Manual** mode, nor when the room is off;
- if the sensor or the device stops reporting a temperature, the device gets the **normal setpoint**.

The card always shows the wanted setpoint (21 °C in the example); the correction shows on the tile and in the room. This is not full regulation (anticipation, PID…): for that, see [Versatile Thermostat](https://github.com/jmcollin78/versatile_thermostat).

### A day

- **Drag the handles** to change the times (5-min steps), or set **Start** and **End** with − / + (to the quarter hour).
- Move from one slot to another with the ‹ › arrows of the panel (or ← → on the keyboard), handy for small slots. Tapping a handle also selects its slot.
- **Tap a range** to set its start and end time, its temperature or off, its **mode** and **options**: preset, fan, vertical and horizontal swing. “Default” uses the room's setting.
- **Add a slot** splits the chosen range (or the longest one) in two.
- **Copy this day to** other days (Mon → Fri, Weekend, All) and **Also apply the week to** other rooms.
- **Save**: nothing is sent until you save.

Each range shows its mode, setpoint and options (e.g. “Fan · Speed 1 · Swing”). On the timelines, the colour follows the temperature (blue → amber → red when heating) and the mode: blue for A/C, cyan for dry, green for fan, hatching for off.

### Day types

Instead of a schedule per day of the week, a room can follow **day types** that Home Assistant picks for you: Work day, Before a day off, Day off, Before a work day… A Friday is no longer necessarily the eve of a weekend: a Sunday followed by a bank-holiday Monday automatically gets **Day off**. Climat HOLM applies the setpoints; Home Assistant keeps all the calendar, leave and bank-holiday logic.

**1. Create the day types**: ⚙️ **General settings** → **Day types** section → **+**. Tap a day type to **rename** or **delete** it; a new day type is a copy of the selected one.

**2. Say which one applies**: on the same page, **Day types** part of the form:

| Setting | Purpose |
|---|---|
| **Entity giving the day type** | An entity whose state names the day, e.g. `sensor.day_profile`, an `input_select`… |
| **States → “Work day”**, **States → “Day off”**… | For each day type, the entity states that pick it (list suggested from the entity, or free input). A state equal to a day type's name picks it too. |
| **Day type if the entity is unavailable** | Day type used when the entity is unavailable or in an unexpected state. |

**3. Switch the room to day types**: room settings → **Schedule and day types** → **Schedule type**: *By day types (from an entity)*.

![A room's day types](docs/images/journees-types-en.png)

| Element | What it means |
|---|---|
| **Heating · Before a day off** (under the setpoint, and on the tile) | The season and the day type applied today. |
| **Day types · Heating** | The room's day types, each with its 0 h–24 h timeline. |
| **today** (highlighted row) | Today's day type; the white line marks the current time. |
| **Heating / Cooling** (above the list) | With separate schedules: the season whose day types you are viewing, without changing the active season. |

Tap a day type to open it in the editor, even if it isn't today's:

![Day type editor](docs/images/journee-type-en.png)

- the tabs at the top switch between day types;
- the timeline, handles and slot panel work as for a weekday;
- **before the first slot, the room is off**: a day type doesn't depend on the day before. To heat from midnight, add a slot at 00:00;
- **Copy this day type to** the other day types, **Also apply the day types to** other rooms using day types.

On the overview, each tile shows its day type:

![Tiles with the day type](docs/images/journees-tuiles-en.png)

**A different entity for one room**: room settings → **Context for this room only**: its entity (empty = the house one), its table and its default day type. For example the guest room follows `input_boolean.guest_mode` (*on* → “Guests”, *off* → “Off”), the garage follows your presence, while the rest of the house follows `sensor.day_profile`.

Example: the main bedroom from issue #5.

| Day type | Slots |
|---|---|
| Work day | 06:00 → 19 °C · 18:00 → 21 °C · 20:00 → Off |
| Before a day off | 06:00 → 19 °C · 18:00 → 21 °C · 21:00 → Off |
| Day off | 08:00 → 21 °C · 21:00 → Off |
| Before a work day | 08:00 → 21 °C · 20:00 → Off |

Profiles (Normal, Holidays…) only apply to rooms scheduled by day of the week; overrides, boost, presets, away and windows apply to every room, as before.

### Heating and cooling: separate schedules

Room settings → **Separate heating / cooling schedules**: the room keeps two sets of schedules (by day of the week or by day types), and the active season's one applies. When you tick the option, the cooling schedules start as a copy of the heating ones. In the room, the **Heating / Cooling** choice above the schedule lets you view and edit the other season without activating it.

**Season from an entity**: ⚙️ **General settings** → **Season from an entity**. Pick the entity (e.g. your central unit's mode) and the states meaning **Heating** or **Cooling**; empty, the `heat` and `cool` states of a `climate` entity are recognised as they are. Every room switches season with it, and the card's Heating / Cooling selector is greyed out (its tooltip names the followed entity).

### Off by setpoint (shared central unit)

On some ducted systems (Aldes T.One…), the central unit sets the mode for the whole house and a room turns off with a 0 °C setpoint. Room settings → **Turn off with a setpoint of**: when off (“Off” slot, open window, Turn everything off…), Climat HOLM leaves the device in its mode and sends it this setpoint instead of the Off mode. Empty: Off mode, as before.

### Split the card

By default, the card shows everything: the header, the rooms, today's schedule and the "Add a room" button. To fit it into an existing dashboard, you can split it into several cards ([#4](https://github.com/kaaribou/climat-holm/issues/4)):

![Split card: the header, then one card per room next to its radiator](docs/images/decoupee.png)

*At the top, a card showing only the header; below, one card per room (Bureau, Chambre), each next to its radiator's tile.*

- **Parts shown** (`show`): tick the parts the card should show.
  - `header`: the header, with Heating / Cooling mode, Away, Stop all, profiles and the settings wheel;
  - `rooms`: the room tiles;
  - `chart`: the **Today's schedule** chart;
  - `add`: the **Add a room** button.

  Nothing ticked = everything, as before.
- **Rooms shown** (`rooms`): the rooms of this card. With a single room and nothing else, **the tile becomes the card** (no frame within a frame), and the card takes half the width in sections views.
- Tapping a room opens its detail **in this card** (setpoint, Auto / Manual / Off, presets, schedule), with a narrow layout if the card is small; "‹" goes back to the tile.
- All cards stay in sync: they read the same integration settings, nothing is duplicated.

```yaml
# header only
- type: custom:holm-climat-card
  show: [header]
# one card per room (pick it in the editor: its ID is written here)
- type: custom:holm-climat-card
  show: [rooms]
  rooms: [6f47ee4040]
```

### Card options

| Option | Description | Default |
|---|---|---|
| `language` | Card language: `fr`, `en`, `de`, `es`, `it`, `nl`, `pt`, `pl` | the profile's |
| `title` | Header title | Heating / Air conditioning |
| `show` | Parts shown: `header`, `rooms`, `chart`, `add` (see [Split the card](#split-the-card)) | all |
| `rooms` | Limit the card to some rooms | all |
| `theme` | `auto`, `dark`, `light` or `theme` (your theme's colours) | `auto` |
| `day_chart` | **Today's schedule** chart: `collapsed` (opens with a click), `open` or `hide` | `collapsed` |
| `day_chart_real` | Show the actual temperature in that chart from the start | `false` |

---

## Who decides the setpoint?

For each room, the first rule that applies wins:

| Priority | Situation | Result |
|---|---|---|
| 1 | Scheduling paused | Climat HOLM touches nothing |
| 2 | **Stop everything** | Off |
| 3 | Window open for longer than the delay | Off |
| 4 | Room set to **Off** | Off |
| 5 | **Boost** running | Boost temperature |
| 6 | **Away** | Away temperature (or A/C off) |
| 7 | Room in **Manual** | Manual mode setpoint, mode and options |
| 8 | Temporary setpoint (+/-, next slot) | Until the next slot |
| 9 | **Schedule**: today's day type (rooms using day types) or the active profile, of the season if schedules are separate | Current slot |

Climat HOLM only sends a command when something changes, and respects each device's limits (min / max temperatures, step, available modes and options).

---

## Entities created

| Entity | Role |
|---|---|
| `climate.holm_<room>` | Room thermostat: Auto / season / Off, setpoint, Comfort, Eco, Frost protection, Away and Boost presets. Attributes: source, override end, next change, open window, profile, season, day type (`daytype`) |
| `switch.climat_holm_programmation` | Turns all scheduling on / pauses it |
| `switch.climat_holm_absence` | Away mode |
| `switch.climat_holm_tout_arreter` | General stop |
| `select.climat_holm_profil` | Active profile |
| `select.climat_holm_saison` | Heating / Air conditioning |

*Entity IDs depend on the language Home Assistant had when the integration was added (French names shown here).*

## Actions (services)

| Action | Description |
|---|---|
| `climat_holm.boost` | Boost one or more rooms (`minutes`, 0 to stop) |
| `climat_holm.next_slot` | Skips to the next slot |
| `climat_holm.cancel_override` | Back to the schedule |
| `climat_holm.set_preset` | Applies a preset (`comfort`, `eco`, `frost`, `away`, or `none` to go back to the schedule) to one or more rooms, or to all of them if none is given |
| `climat_holm.set_profile` | Changes profile |
| `climat_holm.set_away` | Turns away mode on / off (with an optional end date) |

Example: the whole home in Eco.

```yaml
action: climat_holm.set_preset
data:
  preset: eco
```

Example: switch to the Holidays profile when leaving.

```yaml
action: climat_holm.set_profile
data:
  profile: Vacances
```

---

## Settings

From the card (⚙️) or **Settings → Devices & services → Climat HOLM → Configure**:

| Setting | Default |
|---|---|
| Boost temperature and duration | 21 °C · 60 min |
| Away temperature | 16 °C |
| Manual mode setpoint | 19.5 °C |
| Delay before stopping if a window is open | 60 s |
| Turn the A/C off while away | yes |
| Comfort · Eco · Frost protection presets (heating) | 19.5 · 17 · 7 °C |
| Comfort · Eco presets (cooling) | 24 · 26 °C |
| Day types, context entity, table and default day type (card, ⚙️) | none |
| Season from an entity (card, ⚙️) | no |

---

## FAQ / troubleshooting

| Problem | Solution |
|---|---|
| Nothing happens | Check that **scheduling** is on (switch at the top of the card). |
| A device doesn't follow the schedule | Another tool may also be driving it (device schedule, automation, other integration). |
| An option doesn't show | The card only shows the modes and options the device reports to Home Assistant. |
| A heater stops in A/C season | Normal: a device that can't cool is stopped in A/C season, unless the slot forces a mode it knows (Heat). |
| The room doesn't reach the right temperature although the device thinks it has | Add a sensor to the room and tick **Adjust the devices' setpoint from the sensor**. |
| My A/C starts sluggishly with the sensor correction | Fixed in 1.4.0: the setpoint is no longer lowered until the room reaches its temperature. |
| Import my Climate Scheduler schedules after installing | Card → ⚙️ **Settings** → **Import from Climate Scheduler** button (at the bottom). It only shows if the Climate Scheduler integration is installed. Other tools (Scheduler, automations…) are not imported: recreate the slots in the card, it's quick. |
| The sensor correction doesn't move | Normal for 10 minutes after a change, and while the gap moves by less than one device step. It is inactive in Manual mode and when off. |
| The new card version doesn't show | Clear the cache (Ctrl + F5, or “Reload resources” in the mobile app). |

---

## Say thanks?

Like the integration? You can buy me a beer 🍺

[![Buy me a beer](https://img.shields.io/badge/Buy_me_a_beer-PayPal-0070ba?logo=paypal&logoColor=white)](https://paypal.me/kaaribou)

---

## License

Code: **MIT** license — © kaaribou. See the [CHANGELOG](CHANGELOG.md) (in French).

Part of **HOLM — Home Orchestration & Living Management**: smart management and orchestration of the home.

Other projects: [Volets HOLM](https://github.com/kaaribou/volets-holm) · [Carburant HOLM](https://github.com/kaaribou/carburant-holm) · [Commandes à la maison HOLM](https://github.com/kaaribou/commandes-holm) · [HOLM LaMetric](https://github.com/kaaribou/lametric-holm) · [HOLM My Menu](https://github.com/kaaribou/holm-mymenu) · [HOLM Lektrico](https://github.com/kaaribou/lektrico-holm) · [HOLM GitHub](https://github.com/kaaribou/github-holm) · [HOLM Cars](https://github.com/kaaribou/holm-cars) · [HOLM HP/HC](https://github.com/kaaribou/holm-tarif) · [HOLM Navbar Card](https://github.com/kaaribou/holm-navbar-card) · [HOLM Climate Card](https://github.com/kaaribou/climate-card-holm) · [HOLM Music Card](https://github.com/kaaribou/holm-music-card) · [HOLM Sentinel Card](https://github.com/kaaribou/holm-sentinel-card) · [HOLM Security Card](https://github.com/kaaribou/holm-security-card) · [HOLM Recordings Card](https://github.com/kaaribou/holm-recordings-card) · [HOLM Covers Card](https://github.com/kaaribou/holm-covers-card) · [HOLM Runtime Card](https://github.com/kaaribou/holm-runtime-card) · [HOLM Power Flow Card](https://github.com/kaaribou/holm-power-flow-card) · [HOLM Energy Cards](https://github.com/kaaribou/holm-energy-cards) · [HOLM Radiator Card](https://github.com/kaaribou/holm-radiator-card) · [HOLM Floor Card](https://github.com/kaaribou/holm-floor-card) · [HOLM Ecojoko Card](https://github.com/kaaribou/holm-ecojoko-card) · [HOLM Smoke Card](https://github.com/kaaribou/holm-smoke-card) · [HOLM Family Card](https://github.com/kaaribou/holm-family-card) · [HOLM Live Power Card](https://github.com/kaaribou/holm-live-power-card) · [HOLM Solar Optimizer Card](https://github.com/kaaribou/holm-solar-optimizer-card) · [HOLM Govee Light Card](https://github.com/kaaribou/holm-govee-light-card) · [HOLM Leapmotor Card](https://github.com/kaaribou/holm-leapmotor-card). · [HOLM Bins](https://github.com/kaaribou/holm-bins) · [HOLM FX](https://github.com/kaaribou/holm-fx-card) · [HOLM Theme Editor](https://github.com/kaaribou/holm-theme)
