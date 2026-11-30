# FoxAir integration guide

Details behind the short [README](../README.md).

## Thermostat: which temperature it shows (H25)

The climate entity follows the unit's own control settings, it never assumes outlet water:

| Setting | Climate current temperature | Climate target |
| --- | --- | --- |
| H25 = Outlet / Inlet / Buffer water | T02 / T01 / T07 | R02 heating, R03 cooling; the live curve target (2014) while heating with H36 = linear or 7-point curve |
| H25 = Room | T09 | R70 target room temperature |

With H36 = on the heating curve drives the target, so changing the thermostat target (for example with the +/- buttons) shifts the curve offset (1235) by the same amount. The slope stays unchanged, so the whole curve moves up or down. With the V3.5 7-point curve (H36 = 2) the same +/- moves all seven points by the same amount. The new target shows at once and is replaced by the device value (2014) once the unit has recalculated.

The climate attributes `control_source`, `current_addr` and `target_addr` show which registers are in use. If they disagree with H25, run `tools/check_regs.py` (the `CLIMATE:*` rows) and include its output plus a diagnostics download in the issue. The heating-curve image always plots the heating water side; its y-axis names the H25 sensor.

## Climate, hot water and heating curve

- **Climate** → `Off` / `Heat` + presets `Heating`, `Cooling`, `Heating+Hot Water`, `Cooling+Hot Water`
- **Hot water** → `water_heater.foxair_dhw`: tank temperature (T08), target (R01) within the unit's R36/R37 limits
- **Heating curve** → Slope / Offset / Mode → live `sensor.foxair_heating_curve_target` + graph image entity

## PV surplus (SG Ready)

`switch.foxair_pv_surplus` (firmware 3.3+): on = SG Ready mode 4 High PV, off = mode 2 normal, written to the virtual SG input 8801. Needs **SG01 = Modbus / virtual SG input** (1334 = 3), no SG contacts wired.

With firmware 3.4+ and **SG01 = Extended: Modbus 8801** (1334 = 7) the switch writes 3 High PV for on and 2 Neutral for off, and SG status shows Low PV / Neutral / High PV.

In EVCC use the *Home Assistant switch* charger with this entity. The unit applies a new SG mode at most every 10 minutes: the switch shows the request at once, `sensor.foxair_sgstatus` shows the mode the unit accepted. Mode 4 behaviour (setpoint raise, power) is set in the SG block (SG03-SG08).

## Firmware-gated features

The firmware is read from register 2104; entities below appear only when the unit's firmware meets the gate.

- **3.3+**: SG Ready modes 1/2 (SG01 / 1334), manual defrost / silent flag / manual heat (1016), power-off-memory autostart (1018), compressor starts counter (2023)
- **3.5**: 7-point heating curve (H36 = 2, points 1250-1255 + 1235 as the 0 °C point, on the "Heating curve" device together with slope/offset; each shown only in the H36 mode that uses it), external outdoor sensor (1463 select, 2033 external / 2136 internal T04, 2048 effective), heating/summer cut-off (1464 threshold, 1465 delay in min, 2146 bit 4 active) and SG01 = AI Saving (1334 = 4)

## Faults, counters, computed values

- **Fault alarm** — `binary_sensor.foxair_fault` (problem) is on while any documented fault bit is set; `active_faults` lists them
- **Runtime counters** — compressor runtime (2032, h) and compressor starts (2023) as total counters, read from the unit
- **Computed sensors** — heating power, electrical power, COP from `flow·ΔT`

## Several pumps

Set the **entity prefix** when adding the integration so several pumps don't collide (default: `foxair`). Each pump needs its own entry with a unique prefix (`house1`, `cottage`) AND a different Modbus slave ID (1, 2, …). Devices render as `House1 Heat Pump (slave 2)` with sub-devices (`House1 — Setpoints [R] (slave 2)`), entities as `sensor.house1_1158`.

Host/port/slave/prefix stay editable via ⋯ → Reconfigure (a prefix change renames all entity IDs of that pump). Pumps on one RS485 gateway (different slave IDs, same host:port) share one Modbus connection, so their requests never overlap. Diagnostics show host/port/slave/prefix per entry.

## Options

⋯ on the integration card: turn on **Expert mode** (+ ack) to expose installer controls; pick an **Electrical power source for COP**.

## COP Potential chart

The image on the main device shows the live COP dot against a spec curve and two dashed lines: today's conservative bound and the same water 5 K cooler. The popup shows the COP gain for 2 K and 5 K lower flow temperature.

## Requirements

- Home Assistant **>= 2026.11**
- Python `pymodbus>=3.10.0` (installed by Home Assistant)
- FoxAir/PHNIX on Modbus TCP (tested with an Elfin EW11 at the default `host:8899 slave 1`)

## Updates

Updates arrive through the `update.foxair_modbus_heat_pump_update` entity; after an update a repair under Settings → System → Repairs offers the restart.

## How it works

Reads go through a single `pymodbus.AsyncModbusTcpClient` (the EW11 gateway allows only one TCP client) and a `FoxAirCoordinator` polling every 30 s. Entities read via shared metadata and write back with a fast 350 ms read-back. Each register carries `risk`, `requires_expert`, and `hidden` flags — hidden ones (system/reserved) are never created, polled, or written. Internals: [ARCHITECTURE.md](ARCHITECTURE.md).

## Manual installation

Copy `custom_components/foxair` to `/config/custom_components/foxair` (HAOS: `scp -r custom_components/foxair homeassistant@homeassistant.local:/usr/share/hassio/homeassistant/custom_components/`), then restart.

## Debug logging

```yaml
logger:
  logs:
    custom_components.foxair: debug
    pymodbus: info
```

More in [DEBUG.md](DEBUG.md).

## Development

- Generate metadata: `python3 tools/build_metadata.py`
- Sort / fix translations: `python3 tools/fix_translations.py`
- Validate: `python tools/validate.py`
- Audit registers: `python tools/check_regs.py` (set `HASS_URL` + `HA_ADMIN_USER`/`HA_ADMIN_PASSWORD` or `HASS_TOKEN` in `.env`; `--direct` for raw Modbus, `--codes H01,P02` to filter)
- Deploy: `tools/deploy.sh` (reads `HA_HOST` from `.env`)
- README demo GIF: `tools/demo_gif.py` (setup in the script header)

Tool reference: [tools/README.md](../tools/README.md).
