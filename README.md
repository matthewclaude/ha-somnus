# Somnus for Home Assistant

Control a Somnus Lab Sleep Pad from Home Assistant over your home network: turn
it on and off, set the water temperature, and see when the water is low or the
pad reports an error. It talks to the pad's own Local API. No cloud account is
used.

> **Not affiliated with, endorsed by, or supported by Somnus Lab.** This is an
> independent community project.
>
> **Hobby project.** There is no setup support. Bug reports are welcome through
> [GitHub issues](https://github.com/matthewclaude/ha-somnus/issues).

## Before you start

1. **Turn on Local API in the Somnus app.** Open the pad's device settings in
   the Somnus app, tap the menu in the top-right corner, and choose
   **Advanced**. On the **Advanced Settings** screen choose **Local API**
   (marked Beta), then switch on **Enable Local API**. The integration cannot
   reach the pad without it.
2. On that same **Local API** screen, note the **Device Local IP Address** and
   the **Port** (8080 unless you changed it). You will enter both in Home
   Assistant. A DHCP reservation in your router keeps the address from
   changing.
3. Check whether the Somnus app has the pad set to **One Bed** or **Dual
   Sides**. You will need to choose the same thing in Home Assistant, because
   the pad does not report it.

## Install from the Marketplace

Home Assistant 2026.11 and later has HACS built in as the **Marketplace**. On
older versions, install HACS first and follow the HACS steps.

### Marketplace — Home Assistant 2026.11 and later

1. Go to **Settings → Marketplace** and choose **Add from link**.
2. Paste `https://github.com/matthewclaude/ha-somnus` and choose **Add**.
3. Find **Somnus** in the Marketplace and install it.
4. Restart Home Assistant.

### HACS — Home Assistant 2026.10 and earlier

1. In Home Assistant open **HACS**, then the three-dot menu, then **Custom
   repositories**.
2. Add `https://github.com/matthewclaude/ha-somnus` with type **Integration**.
3. Find **Somnus** in HACS and download it.
4. Restart Home Assistant.

## Add the integration

1. Go to **Settings → Devices & services → Add integration** and pick
   **Somnus**.
2. Enter the **Device Local IP Address** and **Port** from the Local API
   screen in the Somnus app. If you changed the Port in the app, enter the same
   port here.
3. Choose **One Bed** or **Dual Sides** to match the Somnus app.

If you see "Can't connect", open the Local API screen in the Somnus app and
check that **Enable Local API** is on and that the **Device Local IP Address**
and **Port** match what you entered. Also check that the pad is on and on the
same network. If you see "not a Somnus pad's Local API", something answered at
that address but it was not the pad: check on the same screen that **Enable
Local API** is on and that the **Device Local IP Address** matches the address
you entered.

To change the address later, open the integration and choose **Reconfigure**.
If you change the Port in the Somnus app after setup, use **Reconfigure** to
enter the new port in Home Assistant too.
To switch between One Bed and Dual Sides, choose **Configure**.

## What you get

One device, **Somnus**, with:

| Entity | One Bed | Dual Sides |
|---|---|---|
| Climate (on/off, target and current water temperature) | `climate.somnus` | `climate.somnus_side_a`, `climate.somnus_side_b` |
| Water temperature (sensor, °C) | `sensor.somnus_water_temperature` | `sensor.somnus_side_a_water_temperature`, `sensor.somnus_side_b_water_temperature` |
| Target temperature (sensor, °C) | `sensor.somnus_target_temperature` | `sensor.somnus_side_a_target_temperature`, `sensor.somnus_side_b_target_temperature` |
| Water low (binary sensor, problem) | one | one per side |
| Pad error (binary sensor, problem) | one | one |

Entity IDs above are what a new install gets. Installs from before 0.1.2 keep
the entity IDs they already have (see [Side A and Side B](#one-bed-vs-dual-sides)).

- **On/off** uses the climate modes **Heat/Cool** (on) and **Off**. The pad heats
  or cools the water toward one target, so there is no separate heat or cool
  mode.
- **Target temperature**: 12 to 42 °C in 1 °C steps. If Home Assistant is set to
  Fahrenheit, the range is the Somnus app's 54 to 108 °F in 1 °F steps, and
  Home Assistant converts to Celsius for the pad (54 °F is sent as 12.2 °C,
  108 °F as 42.2 °C).
- **Current temperature** is empty until the pad has its first reading after
  power-up.
- **Temperature sensors**: the water temperature and the target temperature
  also come as separate sensors, so Home Assistant keeps proper history graphs
  and long-term statistics for them. They follow Home Assistant's unit setting
  (shown in °F if Home Assistant is set to Fahrenheit). The water temperature
  sensor shows *unknown* until the pad's first reading after power-up.
- The pad is polled every 30 seconds, and again right after each command. If
  the pad is unreachable, its entities show as unavailable until it is back.

### One Bed vs Dual Sides

The pad's Local API has two sides, `side0` and `side1`, but cannot tell Home
Assistant whether the pad is in One Bed or Dual Sides mode.

- **One Bed**: one climate entity, which controls the whole pad. Home Assistant
  only ever sends commands for `side0`, as the API documentation requires; the
  pad copies them to the other side.
- **Dual Sides**: two of each per-side entity, named **Side A** and **Side
  B** as in the Somnus app. **Side A** is assumed to be the API's `side0` and
  **Side B** `side1`; this has not yet been confirmed on a real dual-zone pad.
  If yours turn out the other way round, please open an issue, and rename the
  entities in Home Assistant in the meantime.

Before 0.1.2 the two sides were called **Side 1** and **Side 2**. Only the
display names changed: existing entities keep their entity IDs (for example
`climate.somnus_side_1`) and their history. New installs get IDs such as
`climate.somnus_side_a`.

Choosing Dual Sides on a pad that is set to One Bed can turn on or change both
sides at once. Keep the setting the same as in the Somnus app.

## Automation examples

The integration adds no actions of its own. Use Home Assistant's standard
climate actions (`climate.turn_on`, `climate.turn_off`,
`climate.set_hvac_mode` and `climate.set_temperature`) on the climate entity.

The examples use the One Bed entity IDs. With Dual Sides, use
`climate.somnus_side_a` or `climate.somnus_side_b`, and
`binary_sensor.somnus_side_a_water_low` or
`binary_sensor.somnus_side_b_water_low`. To use one, create a new automation
(**Settings → Automations & scenes → Create automation**), open the three-dot
menu, choose **Edit in YAML**, and paste it in.

### Get the bed ready at bedtime

Sets the target temperature and turns the pad on in one step.

```yaml
alias: Somnus — get the bed ready at bedtime
triggers:
  - trigger: time
    at: "21:30:00"
actions:
  - action: climate.set_temperature
    target:
      entity_id: climate.somnus
    data:
      hvac_mode: heat_cool
      temperature: 27
```

Temperatures are in the unit Home Assistant is set to. 27 is °C; with Home
Assistant in Fahrenheit, use a °F value such as 80.

### Turn the pad off in the morning

```yaml
alias: Somnus — turn off in the morning
triggers:
  - trigger: time
    at: "07:00:00"
actions:
  - action: climate.turn_off
    target:
      entity_id: climate.somnus
```

### Tell me when the water is low

Waits five minutes so a single odd reading doesn't send a message. Replace
`notify.notify` with your phone's notify action, such as
`notify.mobile_app_your_phone`.

```yaml
alias: Somnus — water low
triggers:
  - trigger: state
    entity_id: binary_sensor.somnus_water_low
    to: "on"
    for:
      minutes: 5
actions:
  - action: notify.notify
    data:
      title: Somnus
      message: The Somnus pad reports that its water is low.
```

### Tell me when the pad reports an error

```yaml
alias: Somnus — pad error
triggers:
  - trigger: state
    entity_id: binary_sensor.somnus_pad_error
    to: "on"
actions:
  - action: notify.notify
    data:
      title: Somnus
      message: The Somnus pad reports an error. Check the Somnus app for details.
```

## Repairs notice

If Home Assistant cannot reach the pad for more than an hour without a break,
**Settings → Repairs** shows "Can't reach the Somnus pad". It asks you to check
in the Somnus app (top-right menu → **Advanced** → **Local API**) that **Enable
Local API** is on and that the **Device Local IP Address** matches the address
Home Assistant uses. The notice goes away by itself on the first successful
poll. Shorter outages, such as a Wi-Fi blip or the pad restarting, never raise
it; the entities just show as unavailable until the pad is back.

## Diagnostics

**Download diagnostics** on the device page gives the pad's last state and the
integration's settings, with the pad's address removed. Attach it to bug
reports.

## Known limits

Most of these come from the pad's Local API (version 0.1.0, marked Beta by
Somnus Lab), not from Home Assistant.

- **Bed mode isn't reported.** The pad can't tell Home Assistant whether it is
  set to One Bed or Dual Sides, so you choose it during setup and need to keep
  it matching the Somnus app.
- **Side A and Side B are unconfirmed.** Side A is assumed to be the API's
  `side0`. This has not been checked on a dual-zone pad yet.
- **On, off and a target only.** The API doesn't say whether the pad is
  heating, cooling or idle, so the climate entity shows no current action.
  Turbo and the Somnus app's schedules aren't in the API either, so Home
  Assistant can't start Turbo or see or change a schedule. Changes a schedule
  makes show up at the next poll.
- **Water is low or not low.** There is no level reading. **Pad error** is a
  single on/off with no error code; the Somnus app has the details.
- **No discovery.** You enter the pad's address by hand, and the pad reports no
  serial number, so Home Assistant knows it only by that address. If the
  address changes, use **Reconfigure**. A DHCP reservation in your router
  avoids this.
- **Up to 30 seconds' delay.** Changes made in the Somnus app or on the pad
  show up at the next poll.
- **No password on the Local API.** It uses plain HTTP with no sign-in, so any
  device on your home network can control the pad while **Enable Local API**
  is on. That is how the pad's API works; the integration can't add a
  password.
- **Home Assistant 2025.1 or later** is needed.
- **The Local API is Beta.** A firmware update from Somnus Lab could change
  it. If the integration stops working after a pad update, please open an
  issue.

## Remove the integration

1. Go to **Settings → Devices & services** and open **Somnus**. Open the
   three-dot menu next to the pad and choose **Delete**. This removes the
   device, its entities and any "Can't reach the Somnus pad" notice.
2. To remove the code as well, open the Marketplace (or HACS on Home Assistant
   2026.10 and earlier), find **Somnus**, open its three-dot menu and choose
   **Uninstall** (**Remove** in HACS). Then restart Home Assistant.

Removing the integration changes nothing on the pad: it keeps running at its
last setting. Automations, scripts and dashboard cards that used its entities
show them as unavailable until you change or remove them. If nothing else uses
the Local API, you can switch off **Enable Local API** in the Somnus app.

## License

MIT. See [LICENSE](LICENSE).

*Made for Sunday.*
