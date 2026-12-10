# Somnus for Home Assistant

Control a Somnus sleep pad from Home Assistant over your home network: turn it
on and off, set the water temperature, and see when the water is low or the pad
reports an error. It talks to the pad's own Local API. No cloud account is used.

> **Not affiliated with, endorsed by, or supported by Somnus.** This is an
> independent community project.
>
> **Hobby project.** There is no setup support. Bug reports are welcome through
> [GitHub issues](https://github.com/matthewclaude/ha-somnus/issues).

## Before you start

1. **Turn on Local API in the Somnus app.** The integration cannot reach the
   pad without it.
2. Find the pad's IP address (in your router's device list, for example). A
   DHCP reservation in your router keeps it from changing.
3. Check whether the Somnus app has the pad set to **One Bed** or **Dual
   Sides**. You will need to choose the same thing in Home Assistant, because
   the pad does not report it.

## Install with HACS

1. In Home Assistant open **HACS**, then the three-dot menu, then **Custom
   repositories**.
2. Add `https://github.com/matthewclaude/ha-somnus` with type **Integration**.
3. Find **Somnus** in HACS and download it.
4. Restart Home Assistant.

## Add the integration

1. Go to **Settings → Devices & services → Add integration** and pick
   **Somnus**.
2. Enter the pad's IP address (or hostname) and port. The port is 8080 unless
   you changed it.
3. Choose **One Bed** or **Dual Sides** to match the Somnus app.

If you see "Can't connect", check the address and that the pad is on and on the
same network. If you see "not a Somnus pad's Local API", something answered at
that address but it was not the pad: check the address, and that Local API is
on in the Somnus app.

To change the address later, open the integration and choose **Reconfigure**.
To switch between One Bed and Dual Sides, choose **Configure**.

## What you get

One device, **Somnus**, with:

| Entity | One Bed | Dual Sides |
|---|---|---|
| Climate (on/off, target and current water temperature) | `climate.somnus` | `climate.somnus_side_1`, `climate.somnus_side_2` |
| Water low (binary sensor, problem) | one | one per side |
| Pad error (binary sensor, problem) | one | one |

- **On/off** uses the climate modes **Heat/Cool** (on) and **Off**. The pad heats
  or cools the water toward one target, so there is no separate heat or cool
  mode.
- **Target temperature**: 12 to 42 °C in 1 °C steps. If Home Assistant is set to
  Fahrenheit, the range is the Somnus app's 54 to 108 °F in 1 °F steps, and
  Home Assistant converts to Celsius for the pad (54 °F is sent as 12.2 °C,
  108 °F as 42.2 °C).
- **Current temperature** is empty until the pad has its first reading after
  power-up.
- The pad is polled every 30 seconds, and again right after each command. If
  the pad is unreachable, its entities show as unavailable until it is back.

### One Bed vs Dual Sides

The pad's Local API has two sides, `side0` and `side1`, but cannot tell Home
Assistant whether the pad is in One Bed or Dual Sides mode.

- **One Bed**: one climate entity, which controls the whole pad. Home Assistant
  only ever sends commands for `side0`, as the API documentation requires; the
  pad copies them to the other side.
- **Dual Sides**: two climate entities. **Side 1** is the API's `side0` and
  **Side 2** is `side1`. Which of those is your left or right has not been
  confirmed on a real dual-zone pad, so rename them once you know.

Choosing Dual Sides on a pad that is set to One Bed can turn on or change both
sides at once. Keep the setting the same as in the Somnus app.

## Diagnostics

**Download diagnostics** on the device page gives the pad's last state and the
integration's settings, with the pad's address removed. Attach it to bug
reports.

## License

MIT. See [LICENSE](LICENSE).
