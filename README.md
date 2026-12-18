# Eletechsup Modbus for Home Assistant

A Home Assistant integration for Eletechsup Modbus RTU analog acquisition
modules, built on Home Assistant's shared Modbus connection manager.

| Model | Inputs | Reading |
|---|---|---|
| R4IVB02 | 2 × 0–20 mA (4–20 mA loops) | 0.01 mA |
| R4CVA02 | 2 × 0–10 V | 0.01 V |

Both share one register map. The modules do not report their model, so setup
asks for it.

## Why the shared connection matters

A serial RS-485 bus can only have one master. Since the 2026 Modbus
modernization, Home Assistant's `modbus` integration owns the connections:
this integration hands it the link settings and a unit ID and gets back a
unit. Every integration that does the same (energy meters, relay boards,
inverters) shares one connection per port or gateway, with requests queued
behind one lock, instead of opening the port twice and colliding on the bus.

The broker identifies a serial port by its path, verbatim. Use the same path
(for example `/dev/serial/by-id/...`) and the same baud rate, parity and stop
bits in every integration on the port. *Connection already in use* in the
setup menu lists the ports and gateways already open, to pick one exactly.

## Installation

Requires Home Assistant 2026.10 or newer.

**Marketplace** (Home Assistant 2026.11 and newer): *Settings → Marketplace →
Add from link*, enter `arturmietek/ha-eletechsup-modbus`, install it and restart Home
Assistant. Adding from a link needs a GitHub account connected to the
Marketplace.

**HACS** (Home Assistant 2026.10): *HACS → ⋮ → Custom repositories*, add
`https://github.com/arturmietek/ha-eletechsup-modbus` as an *Integration*, install it and
restart Home Assistant.

**Manual:** copy `custom_components/eletechsup` into your Home Assistant
`config/custom_components/` directory and restart.

## Setup

*Settings → Devices & services → Add integration → Eletechsup Modbus*, then
pick how the module's RS-485 line is reached (a serial port, a Modbus TCP
gateway, or a connection already in use), its model and its unit ID. The
module is read once before the entry is created.

*Configure* holds the settings that can change later:

- **Unit ID**: after readdressing the module (with the vendor's tools), enter
  its new address here. The new address is probed first; the device, its
  entities, their names and areas stay, so automations keep working. The
  integration never writes the address to the module.
- **Poll interval** (default 10 s).

## Entities

| Entity | Kind | Notes |
|---|---|---|
| Channel *n* current / voltage | sensor | measurement, read every poll in one request |
| Channel *n* correction | number (config) | ratio the module scales the channel by, 1000 = 1:1 |
| Baud rate, parity | sensor (diagnostic) | the module's own link settings |
| Modbus address | sensor (diagnostic) | the unit ID it is polled at |

Correction ratios and link settings are read at setup and then hourly. If
they cannot be read, the measurements carry on.

Converting a reading into what it measures (a 4–20 mA pressure sensor into a
tank level, say) is left to a template sensor in Home Assistant, so the same
module can serve any sensor.

## Register map

| Register | Space | Contents |
|---|---|---|
| 0x0000–0x0001 | input (FC04) | channel readings, 0.01 mA / 0.01 V |
| 0x00C0–0x00C1 | holding (FC03/FC06) | correction ratio per channel |
| 0x00FE | holding | baud rate code (0 = 1200 … 3 = 9600 … 7 = 115200) |
| 0x00FF | holding | parity code (0 = none, 1 = even, 2 = odd) |

The vendor's manual also maps the readings to holding 0x00A0–0x00A1; the
input registers are the ones verified on a real R4IVB02.

## License

MIT
