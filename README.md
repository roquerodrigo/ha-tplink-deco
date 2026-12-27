# TP-Link Deco

<!-- ha-marketplace:exclude-start -->
[![CI](https://github.com/roquerodrigo/ha-tplink-deco/actions/workflows/ci.yml/badge.svg)](https://github.com/roquerodrigo/ha-tplink-deco/actions/workflows/ci.yml)
[![GitHub release](https://img.shields.io/github/v/release/roquerodrigo/ha-tplink-deco)](https://github.com/roquerodrigo/ha-tplink-deco/releases/latest)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-db61a2?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/roquerodrigo)

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=roquerodrigo&repository=ha-tplink-deco&category=integration)
<!-- ha-marketplace:exclude-end -->

See who is connected to your TP-Link Deco mesh, how much each device is
downloading and whether every Deco still reaches the internet. Home Assistant
talks to the main Deco on your local network, using the same login as the
Deco's web admin page, so nothing goes through TP-Link's cloud.

![Card listing the devices on the mesh with their address and speed](images/dashboard.png)

## Features

- Know when a phone joins or leaves the network, and use it to trigger
  automations when someone gets home.
- Follow the download and upload speed of each device, and of the whole
  network, along with the Wi-Fi band and network it uses.
- See when a Deco loses its internet connection, and keep an eye on the CPU
  and memory of the main Deco.
- Add a card to your dashboard that lists every device on the mesh, with no
  extra setup.
- On the devices page, each device appears under the main Deco.
- With your TP-Link ID, change the settings the Deco app manages: LEDs, eco
  mode, Wi-Fi schedule, beamforming, OFDMA, QoS, HomeShield, UPnP and more.
  Scan the network and move the mesh to better channels, and install firmware
  updates.

## Requirements

- Home Assistant 2026.12.3 or newer.
- A TP-Link Deco mesh network that Home Assistant can reach.
- The IP address of the main Deco and the user name and password of its web
  admin page.

<!-- ha-marketplace:exclude-start -->
## Installation

### Home Assistant Marketplace (recommended)

1. Select the **Open your Home Assistant instance** button above, or go to
   **Settings → Marketplace**, select **Add from link** in the upper right
   corner, enter `roquerodrigo/ha-tplink-deco` and select **Add**.
2. Select **Install**.
3. Restart Home Assistant.

The Marketplace comes with Home Assistant 2026.11 and later. On older
versions, add this repository to HACS as a custom repository of type
**Integration** and install it from there.

### Manual

1. Download `tplink_deco.zip` from the
   [latest release](https://github.com/roquerodrigo/ha-tplink-deco/releases/latest).
2. Extract it into `config/custom_components/tplink_deco/`.
3. Restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration

Go to **Settings → Devices & services → Add integration**, search for
**TP-Link Deco** and fill in the form.

| Field             | What to enter                                              | Default |
|-------------------|------------------------------------------------------------|---------|
| Router IP Address | The address of the main Deco                               |         |
| Username          | The user name of the Deco's web admin page                 |         |
| Password          | The password of the Deco's web admin page                  |         |
| Update interval   | Seconds between updates, from 10 to 600                    | 20      |
| Request timeout   | Seconds to wait for each answer from the Deco, 5 to 120    | 30      |
| Link clients to other integrations' devices | Register each connected device with its MAC address | Off |
| TP-Link ID e-mail | Optional. The account that owns the mesh in the Deco app   |         |
| TP-Link ID password | Optional. That account's password                        |         |

A mesh with dozens of devices takes longer to answer. If updates start to
time out, raise both values.

Each connected device is nested under the main Deco on the devices page. If
another integration also controls it, a WiZ bulb or a Shelly plug for example,
turn on **Link clients to other integrations' devices**. The client then
carries its MAC address and Home Assistant shows the two devices as linked on
each other's page. Clients are then listed on their own, connected through the
main Deco, instead of nested under it. Names, areas, labels and entities you
already had are kept either way.

Recent Deco firmware offers most of the app's settings only to the app, not
to the web admin page. Fill in the TP-Link ID to get them (see
[App settings](#app-settings)); leave it empty to keep the integration to
what the web admin page offers.

To change any of these later, open the integration and select
**Reconfigure**. Leave the password empty to keep the current one. Use it also
when the main Deco gets another address. If you change the password on the
Deco, Home Assistant asks you for the new one.

## Entities

### Each connected device

| Entity          | Type           | Shows                                       |
|-----------------|----------------|---------------------------------------------|
| Device name     | Device tracker | Home or Away                                |
| Connected       | Binary sensor  | Whether it is connected right now           |
| Download Speed  | Sensor         | Download speed in kbit/s                    |
| Upload Speed    | Sensor         | Upload speed in kbit/s                      |
| Connection Type | Sensor         | 2.4 GHz, 5 GHz, 6 GHz or Wired              |
| Interface       | Sensor         | Main, IoT or Multi-Link Operation network   |
| IP Address      | Sensor         | Diagnostic                                  |
| MAC Address     | Sensor         | Diagnostic                                  |

The device tracker is disabled by default, as Home Assistant does for every
router-based tracker. Enable it on the devices whose presence you want to
follow.

### Each Deco

| Entity      | Type          | Shows                               |
|-------------|---------------|-------------------------------------|
| Internet    | Binary sensor | Whether this Deco reaches the internet |
| IP Address  | Sensor        | Diagnostic                          |
| MAC Address | Sensor        | Diagnostic                          |

### Main Deco

| Entity               | Type   | Shows                              |
|----------------------|--------|------------------------------------|
| CPU Usage            | Sensor | Percentage                         |
| Memory Usage         | Sensor | Percentage                         |
| Online Clients       | Sensor | Number of connected devices        |
| Total Download Speed | Sensor | Download speed of the whole network |
| Total Upload Speed   | Sensor | Upload speed of the whole network  |

Devices that connect for the first time appear on their own, without a
restart.

### App settings

With a TP-Link ID configured, the main Deco also gets these entities. Each
one appears only if your model offers the setting.

| Entity | Type | Does |
|---|---|---|
| LEDs, LED night mode | Switch | Turn the LEDs on or off, or dim them at night |
| Eco mode, Wi-Fi schedule | Switch | Lower the transmit power, or turn Wi-Fi off on the schedule set in the app |
| Beamforming, OFDMA, Client isolation | Switch | Radio options |
| Automatic firmware updates, Scheduled reboot | Switch | Maintenance on the schedule set in the app |
| Antivirus, Web protection, IoT protection, Intrusion prevention | Switch | HomeShield security |
| UPnP, SIP ALG, Smart DHCP | Switch | Router-mode options |
| IoT network, IoT network 2.4 GHz, IoT network 5 GHz | Switch | Turn the separate network for smart-home devices on or off, or choose its bands. Devices join it by connecting to its Wi-Fi name; the router cannot move them |
| QoS mode | Select | Which kind of traffic gets priority |
| Antenna coverage | Select | Automatic, same floor or across floors |
| Scan network quality | Button | Check the channels for interference |
| Optimize channels | Button | Move the mesh to the channels the scan recommends |
| Channel quality | Sensor | Optimal, Can be improved, … |
| 2.4/5 GHz channel, 2.4/5 GHz channel width | Sensor | Diagnostic |

Each Deco, and each connected device, also gets these with a TP-Link ID:

| Entity | On | Type | Does |
|---|---|---|---|
| Reboot | Each Deco | Button | Reboots that Deco only (the main one takes the mesh down while it restarts) |
| Start WPS | Each Deco | Button | Lets a device join through WPS on that Deco for two minutes |
| Firmware | Each Deco | Update | Shows the firmware pending for that Deco's model; installing upgrades every Deco that needs it, as the app does |
| Connected clients | Each Deco | Sensor | How many devices use that Deco |
| Deco | Each device | Sensor | Which Deco the device is connected through, with its band and the Deco's MAC as attributes |
| Signal | Each device | Sensor | Wi-Fi signal at its Deco, in dBm (diagnostic) |
| Preferred Deco | Each device | Select | Pins the device to one Deco, or *Automatic* to let the mesh choose |
| Mesh roaming | Each device | Switch | Lets the device move between Decos, or keeps it on the one it joined |

With a TP-Link ID, renaming a connected device in Home Assistant also renames
it on the router, so the Deco app shows the same name. Clearing the name in
Home Assistant leaves the router's name as it is.

A typical automation presses **Scan network quality** at night and, when
**Channel quality** turns to *Can be improved*, presses **Optimize
channels**. Wi-Fi devices may drop for a few seconds while the channels
change.

## Dashboard card

Search for **TP-Link Deco** in the card picker of any dashboard. The card
lists the devices on the mesh with their state, address and current speed,
and you can set it up in the visual editor. In YAML:

```yaml
type: custom:tplink-deco-card
```

| Option           | Accepts                                    | Default     |
|------------------|--------------------------------------------|-------------|
| `devices`        | A list of device IDs                       | All devices |
| `secondary_info` | `ip`, `mac`, `connection` or `none`        | `ip`        |
| `sort`           | `name`, `download`, `upload` or `connection` | `name`    |
| `columns`        | 1 to 6                                     | `2`         |
| `show_offline`   | `true` or `false`                          | `true`      |

The card is available in English and Portuguese (Brazil).

## How it works

Home Assistant asks the main Deco for the connected devices, the mesh and its
load at every update interval. Everything stays on your local network.

A device that disappears for a moment keeps its last state for up to 10
minutes. A phone that puts its Wi-Fi to sleep does not show as Away because of
it. Speeds are averaged over the last updates, so a short burst does not
dominate the graph.

With a TP-Link ID, Home Assistant also reads the app settings every five
minutes over the protocol the Deco app uses (TMP, on TCP port 20001). It
opens a short session for each read or change and closes it, so it does not
keep the Deco app out.

CPU Usage and Memory Usage take a few seconds longer than the other entities
to show a value after Home Assistant starts, because the Deco needs about
three seconds to measure them.

## Troubleshooting

**A device I deleted came back.** You can only delete a device while it is
offline, and it comes back the next time it connects. Devices that are online
and the Decos themselves cannot be deleted.

**CPU Usage and Memory Usage are unavailable.** The Deco is not reporting them,
which may depend on the model. Everything else keeps working.

**The router answers with an error when I add it.** Check the user name and the
password. The Deco may answer this way when one of them is wrong.

**Updates time out.** Raise the update interval and the request timeout with
**Reconfigure**.

**The app settings do not appear.** Check the TP-Link ID with
**Reconfigure**. It must be the account that owns the mesh, not a manager.
The Deco locks the account for a while after several wrong passwords.

**Something else is wrong.** Download the diagnostics from the integration's
menu and attach them to an
[issue](https://github.com/roquerodrigo/ha-tplink-deco/issues). The password,
the addresses and the names of your devices are removed from the file.

## Known limitations

The Deco allows one login per account at a time. Signing in to the web admin
page with the same account logs Home Assistant out. Home Assistant signs in
again on its next update, which logs you out of the web admin page.

## Support

This integration is built and maintained on personal time, on hardware bought
for the purpose. If it is useful to you, consider
[sponsoring the work](https://github.com/sponsors/roquerodrigo). It keeps the
devices, the testing and the releases coming.

<!-- ha-marketplace:exclude-start -->
## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup and
workflow, and [CODE_STYLE.md](CODE_STYLE.md) for the code conventions.

## License

[MIT](LICENSE)
<!-- ha-marketplace:exclude-end -->
