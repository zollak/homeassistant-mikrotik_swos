# MikroTik SwOS integration for Home Assistant

[![HACS Default](https://img.shields.io/badge/HACS-Default-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/default)
[![GitHub Release](https://img.shields.io/github/v/release/zollak/homeassistant-mikrotik_swos?style=for-the-badge)](https://github.com/zollak/homeassistant-mikrotik_swos/releases)
[![GitHub Downloads](https://img.shields.io/github/downloads/zollak/homeassistant-mikrotik_swos/total?style=for-the-badge)](https://github.com/zollak/homeassistant-mikrotik_swos/releases)
[![GitHub Issues](https://img.shields.io/github/issues/zollak/homeassistant-mikrotik_swos?style=for-the-badge)](https://github.com/zollak/homeassistant-mikrotik_swos/issues)
[![HACS Validation](https://img.shields.io/github/actions/workflow/status/zollak/homeassistant-mikrotik_swos/validate.yaml?style=for-the-badge&label=HACS)](https://github.com/zollak/homeassistant-mikrotik_swos/actions/workflows/validate.yaml)

Home Assistant custom integration for **MikroTik CSS/CRS switches** running **SwOS** firmware.

Provides system monitoring, SFP+ diagnostics, per-port traffic statistics, per-port error counters, and PoE monitoring.

## Supported hardware

| Model | Tested | PoE |
|---|---|---|
| CSS326-24G-2S+ | Yes | No |
| CSS106-1G-4P-1S | Yes (community, #3) | Yes |
| CRS328-24P-4S+RM | No | Yes |
| CRS112-8P-4S-IN | No | Yes |
| Other CSS/CRS with SwOS 2.x | No | Varies |

## Features

- **System monitoring**:
  - Board temperature (°C)
  - Uptime (shown as a relative timestamp, e.g. "3 days ago")
  - Device info: model, serial number, firmware version, MAC, IP
- **SFP+ diagnostics** (per slot):
  - Temperature (°C)
  - Supply voltage (V)
  - TX/RX optical power (dBm)
  - Bias current (mA)
  - Module info as attributes (vendor, part number, serial, type)
- **Per-port traffic statistics** (optional, 26 ports):
  - RX/TX bytes (64-bit counters)
  - RX/TX packets
- **Per-port error counters** (optional, 26 ports):
  - RX FCS errors
  - RX alignment errors
  - RX runts (undersized frames)
  - RX oversized frames
  - TX collisions
- **PoE monitoring** (auto-detected on PoE-capable switches):
  - PSU1/PSU2: voltage (V), current (mA), power (W)
  - Total power consumption (W)
  - Per-port: power (W), current (mA), voltage (V), state
  - PoE states: powered_on, disabled, waiting_for_load, overload, short_circuit, etc.
- **Port control** (optional): a switch entity per port to **enable/disable** the port
  (writes the SwOS link configuration). Off by default; enable the "Port control" group.
- **Firmware update check** (optional, on by default): an update entity shows when MikroTik
  publishes a newer SwOS for the model, with the changelog. Read-only, no install button.
- Config flow UI with connection validation
- Re-authentication flow (password change without removing the integration)
- HTTP Digest authentication (SwOS native)
- Automatic polling (default: 30 seconds)

## Installation

### HACS (recommended)

This integration is in the **HACS default store**, so no custom repository is needed:

1. Open **HACS** in Home Assistant
2. Search for **"MikroTik SwOS"**
3. **Download** it, then **restart** Home Assistant

[![Open HACS repository in Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=zollak&repository=homeassistant-mikrotik_swos&category=integration)

### HACS custom repository (alternative)

If it does not appear in your HACS yet, add it as a custom repository:

1. Open HACS → three dots menu (top right) → **Custom repositories**
2. Add `https://github.com/zollak/homeassistant-mikrotik_swos` with category **Integration**
3. Search for **"MikroTik SwOS"**, download it, and restart Home Assistant

### Manual install (without HACS)

For Home Assistant setups without HACS (e.g. some container-based installs):

1. Copy the `custom_components/mikrotik_swos/` folder from this repository into your Home Assistant `config/custom_components/` directory
2. Restart Home Assistant

## Configuration

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=mikrotik_swos)

Or manually: **Settings > Devices & Services > Add Integration** and search for "MikroTik SwOS".

The setup is a short multi-step flow:

**Step 1 — Connection**

| Field | Default | Description |
|---|---|---|
| Host | — | Switch hostname or IP address (e.g. `10.10.10.4` or `sw1`) |
| Username | `admin` | SwOS admin username |
| Password | empty | Admin password (leave empty if the switch has none) |
| Port | `80` | HTTP port |
| Verify SSL | `false` | SSL certificate verification (only for HTTPS) |

**Step 2 — Sensor groups**

Board temperature and uptime are always included. Toggle the optional groups:

| Group | Default | Description |
|---|---|---|
| SFP+ diagnostics | on | Temperature, voltage, TX/RX power, TX bias per SFP+ slot (Diagnostic category) |
| PoE monitoring | on | PSU + per-port PoE sensors (only created if the switch has PoE) |
| Per-port traffic statistics | off | RX/TX bytes and packets per selected port |
| Per-port error counters | off | FCS / alignment / runts / oversized / collision counters per selected port |
| Port control | off | A **switch** per port to enable/disable it (writes the SwOS link config) |
| Check for firmware updates | on | An **update** entity: newest SwOS for this model from `upgrade.mikrotik.com`, checked once a day (the only internet request the integration makes) |

**Step 3 — Ports** (shown only if traffic statistics or error counters are enabled)

Multi-select of which ports get traffic/error sensors. **All ports are selected by
default** — deselect the ones you do not need (no need to tick 26 boxes).

**Changing it later:** open **Settings > Devices & Services > MikroTik SwOS > Configure**
to re-run the groups and ports steps any time. Disabling a group or deselecting ports
removes those entities on reload (they are not left behind as "unavailable").

> **Note:** stats create 4 sensors per selected port, errors 5 per selected port. Enable
> only what you need. PoE sensors are auto-detected and only created on PoE switches.

> ⚠️ **Port control:** the per-port switches let you disable a port, which **cuts all
> traffic on it**. Disabling an uplink/management port can lock you out of the switch
> (and of Home Assistant if HA reaches the switch through it). Consider limiting the port
> selection to non-critical ports so no switch is created for uplink/management ports.
> Switch state is read back on each poll (≤ scan interval, default 30 s).

## Sensors

### System

| Sensor | Unit | Device class |
|---|---|---|
| Board Temperature | °C | `temperature` |
| Voltage | V | `voltage` |
| Uptime | s | `duration` |

The device info panel shows model, serial number, and firmware version.

### SFP+ (per slot, ports 25-26 on CSS326)

| Sensor | Unit | Device class |
|---|---|---|
| SFP Temperature | °C | `temperature` |
| SFP Voltage | V | `voltage` |
| SFP TX Power | dBm | — |
| SFP RX Power | dBm | — |
| SFP Bias Current | mA | — |

Sensors are only available when an SFP module is physically inserted in the slot.

The temperature sensor includes extra attributes: vendor, part number, serial, revision, and module type.

### Per-port traffic statistics (optional)

| Sensor | Unit | State class |
|---|---|---|
| RX Bytes | B | `total_increasing` |
| TX Bytes | B | `total_increasing` |
| RX Packets | — | `total_increasing` |
| TX Packets | — | `total_increasing` |

### Per-port error counters (optional)

| Sensor | Unit | State class |
|---|---|---|
| RX FCS Errors | — | `total_increasing` |
| RX Alignment Errors | — | `total_increasing` |
| RX Runts | — | `total_increasing` |
| RX Oversized | — | `total_increasing` |
| TX Collisions | — | `total_increasing` |

### PoE (auto-detected, PoE switches only)

**System-level:**

| Sensor | Unit | Device class |
|---|---|---|
| PSU1 Voltage | V | `voltage` |
| PSU1 Current | mA | `current` |
| PSU1 Power | W | `power` |
| PSU2 Voltage | V | `voltage` |
| PSU2 Current | mA | `current` |
| PSU2 Power | W | `power` |
| Power Consumption | W | `power` |

**Per-port:**

| Sensor | Unit | Device class |
|---|---|---|
| PoE Power | W | `power` |
| PoE Current | mA | `current` |
| PoE Voltage | V | `voltage` |
| PoE State | — | `enum` |

PoE state values: `disabled`, `waiting_for_load`, `powered_on`, `overload`, `short_circuit`, `voltage_too_low`, `current_too_low`, `power_cycle`, `voltage_too_high`, `controller_error`.

## How it works

The integration communicates with the SwOS web interface using HTTP Digest authentication. It fetches live data from:
- `/sys.b` — system info (hostname, model, serial, firmware, uptime, board temperature, PSU metrics)
- `/sfp.b` — SFP+ diagnostics (DDM values, module identification)
- `/link.b` — port names and link status
- `/stats.b` — per-port traffic statistics and error counters
- `/poe.b` — per-port PoE status and power metrics (PoE switches only)

No SSH, SNMP, or RouterOS API is used — SwOS does not support them.

The firmware update check (optional) does not touch the switch. SwOS itself never checks for
updates: its Upgrade tab is JavaScript that runs in your browser and asks MikroTik's upgrade
server. The integration makes the same request once a day from Home Assistant:
`https://upgrade.mikrotik.com/swos/<model>.LATEST` (model slug as the web UI builds it, e.g.
`css326`), falling back to `/swos2/<model>/LATEST`, and the changelog from
`/swos/<version>/CHANGELOG`. It never downloads or installs firmware.

## Example use cases

### Alert on high SFP temperature

```yaml
automation:
  - alias: "SFP overheating alert"
    trigger:
      - platform: numeric_state
        entity_id: sensor.sw1_sfp26_temperature
        above: 95
    action:
      - service: notify.mobile_app
        data:
          title: "SFP Overheating"
          message: "SFP port 26 temperature is {{ states('sensor.sw1_sfp26_temperature') }}°C"
```

### Alert on FCS errors

```yaml
automation:
  - alias: "Port FCS error spike"
    trigger:
      - platform: state
        entity_id: sensor.sw1_port18_rx_fcs_errors
    condition:
      - condition: template
        value_template: "{{ trigger.to_state.state | int > trigger.from_state.state | int }}"
    action:
      - service: notify.mobile_app
        data:
          title: "FCS Errors Detected"
          message: "Port 18 FCS error count: {{ states('sensor.sw1_port18_rx_fcs_errors') }}"
```

### PoE power budget alert

```yaml
automation:
  - alias: "PoE power budget warning"
    trigger:
      - platform: numeric_state
        entity_id: sensor.sw1_power_consumption
        above: 200
    action:
      - service: notify.mobile_app
        data:
          title: "PoE Power Warning"
          message: "Total PoE power consumption: {{ states('sensor.sw1_power_consumption') }}W"
```

### Dashboard card

```yaml
type: entities
title: SW1 Overview
entities:
  - entity: sensor.sw1_board_temperature
  - entity: sensor.sw1_uptime
  - entity: sensor.sw1_sfp26_temperature
  - entity: sensor.sw1_sfp26_voltage
  - entity: sensor.sw1_sfp26_tx_power
  - entity: sensor.sw1_sfp26_rx_power
```

## Logging

Enable debug logging for troubleshooting:

```yaml
logger:
  logs:
    custom_components.mikrotik_swos: debug
```

## License

MIT License. See [LICENSE](LICENSE).
