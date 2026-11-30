# FoxAir heat pump for Home Assistant

Run your **FoxAir / PHNIX air-to-water heat pump** from Home Assistant. Local Modbus TCP, no cloud, no YAML.

![Version](https://img.shields.io/badge/version-0.7.56-blue) ![HA](https://img.shields.io/badge/Home%20Assistant-%3E%3D2026.11-green) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

![FoxAir Demo](docs/screenshots/foxair_demo.gif)

## What you get

| | |
| --- | --- |
| 🌡️ **Thermostat** | Off / Heat with heating, cooling and hot-water presets. It shows the temperature the pump controls on: outlet, inlet, buffer tank or room. |
| 🚿 **Hot water** | Tank temperature and target, within the pump's own limits. |
| 📈 **Heating curve** | Slope and offset, or 7 points on firmware 3.5. A live graph shows where the pump is on the curve. |
| ⚡ **COP and power** | Heating power, electrical power and COP. A chart shows how much COP you gain with lower water temperature. |
| ☀️ **Solar surplus** | One switch that tells the pump to use extra solar power (SG Ready), for EVCC or your automations. Needs firmware 3.3+ and one pump setting, see the [guide](docs/GUIDE.md#pv-surplus-sg-ready). |
| 🎛️ **Settings** | Heating, cooling and hot-water setpoints, pump modes, zone mixing valves. |
| 🔍 **Live data** | Temperatures, pressures, flow, compressor, fan, voltages, runtime and starts. |
| 🚨 **Faults** | One alarm sensor that lists the active faults. |
| 🛡️ **Safe by default** | Installer settings stay hidden until you turn on Expert mode. Values are checked before they are written. |

Works with several pumps, also on one RS485 gateway. English, German and Russian.

## Before you start

- Home Assistant 2026.11 or newer.
- The pump's RS485 port connected to your network through a **Modbus TCP gateway**, for example an Elfin EW11 (tested: port 8899, slave ID 1).
- The gateway accepts only one connection. Stop other apps that talk to it.

<!-- ha-marketplace:exclude-start -->
## Install

1. **Settings → Marketplace → Add from link**, paste `https://github.com/tnako/ha-foxair`. Custom repositories need a [GitHub connection](https://www.home-assistant.io/integrations/marketplace#connecting-github).
2. Open **FoxAir Modbus Heat Pump**, press **Install**. Setup opens right away, no restart.
3. Fill in:
   - **Host:** IP address of your gateway
   - **Port** and **slave ID:** usually 8899 and 1
   - **Entity prefix:** keep `foxair` if you have one pump

Updates show up like any other Home Assistant update. Coming from HACS? It moves to the Marketplace by itself. Manual install: [guide](docs/GUIDE.md#manual-installation).
<!-- ha-marketplace:exclude-end -->

## After setup

- **Main device:** power, mode, thermostat, hot water, the curve graph and the COP chart.
- **Sub-devices:** the rest, grouped by topic: heating curve, setpoints, pump, defrost, SG Ready, faults and more.
- **Expert mode:** Settings → Devices & services → FoxAir → ⚙️ Options. Shows installer settings. Change only what you understand, and note the old value first.
- **Firmware:** some features need firmware 3.3+ or 3.5. They appear on their own; the version is the "Main Software Version" sensor.
- **Second pump:** add the integration again with its own entity prefix and slave ID.

## Help

- Something looks wrong? On the FoxAir device page press **Download diagnostics** and attach the file to an [issue](https://github.com/tnako/ha-foxair/issues). It contains no passwords.
- [Guide](docs/GUIDE.md): thermostat sources (H25), solar surplus, firmware features, several pumps, development.
- [Debug logging](docs/DEBUG.md) · [Changelog](CHANGELOG.md) · [Roadmap](docs/ROADMAP.md) · [Factory defaults per model](docs/FACTORY_DEFAULTS.md)

Register maps are based on the reverse engineering in [dosordie/FoxAir_Control](https://github.com/dosordie/FoxAir_Control). MIT license, see [LICENSE](LICENSE).
