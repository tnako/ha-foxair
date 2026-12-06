## 0.7.57 - 2026-12-06
- fix: HA 2026.12 compatibility. DeviceInfo has been a dataclass since 2026.11, and dict-style access now logs "which is deprecated as device infos are dataclasses" (it stops working in 2027.12). The main device is now pre-created with `async_get_or_create_from_info`, and tab sub-devices set `via_device_id` as an attribute instead of building a dict and stripping `via_device`. The 6 warnings at startup are gone, and the device links are unchanged.
- gate: validate.py fails on dict-style DeviceInfo access in const.py/`__init__.py` and on the device info `ATTR_*` constants that `homeassistant.const` deprecated in 2026.12. Test stubs model DeviceInfo as an attribute object, matching the real dataclass, so pytest catches this class.
- add: `"connectivity": ["modbus"]` in manifest.json for the new Marketplace connectivity filter.

## 0.7.56 - 2026-11-30
- chore: drop the one-time cleanup of the efficiency analyser retired in 0.7.50: the long-term statistics purge with its `recorder` after-dependency, the store file and history option removal, and the 14 `_efficiency_*` retired unique_id suffixes. Every install already ran it, so it had nothing left to do.

## 0.7.55 - 2026-11-28
- change: "COP Potential" now answers what happens when flow temperature drops. Two dashed lines only, amber for today's conservative analysed spec bound and cyan for 5 K lower water; the space between shades through green for the 2 K step. The popup lists COP now, at -2 K and at -5 K with the resulting absolute flow temperature. The legend and source strings are model-agnostic, so the card makes no claim tied to one hardware variant.
- change: the per-kelvin COP lever comes from the module's own analysed W35/W45 spec curves (median, clamped to 2-2.5%/K) instead of an external datasheet. Both lines and every popup number multiply that same baseline, so the picture and the numbers agree.
- remove: the power-saving caption and the exact model reference from the COP card, plus the unused source strings in EN/DE/RU.
- test: render gate checks two dashed lines, the anchored vector gradient, amber sitting below cyan at the live point, and the popup arithmetic in all three languages.

## 0.7.54 - 2026-11-27
- add: "COP Potential" image on the main device page: combined median spec curve (FoxAIR, Panasonic, Daikin, NIBE, Mitsubishi, Vaillant, plus a 17% field adjustment), live COP dot with popup legend, dynamic COP axis, live inlet/outlet water in the subtitle, EN/DE/RU.
- fix: check_regs recognises H36 points mode, so the climate target is compared with curve register 2014 instead of R02.
- remove: the theoretical Carnot ceiling from the image. It cannot be reached in practice and made the chart harder to read.

## 0.7.53 - 2026-11-25
- change: minimum Home Assistant is now 2026.11 (hacs.json, README, info.md, ROADMAP); the HACS install section for 2026.10 and older is gone.
- fix: climate and water heater use `_attr_native_temperature_unit`, `native_current_temperature` and `native_target_temperature`. The old names logged deprecation warnings on HA 2026.11 and stop working in 2027.11.
- fix: number entities R41, Z15, SG05, SG06 and SG07 had the temperature device class without a unit (HA warning, stops working in 2027.5). Numbers now fall back to the register type's unit from `foxair_config.json` `types`, like sensors already did.
- change: validate.py fails on the deprecated climate/water heater temperature names.

## 0.7.52 - 2026-11-24
- fix: Home Assistant could cancel FoxAir setup with "Bootstrap stage 2 timeout" (#5, thanks @X3NON-11). Setup awaited the retired efficiency statistics cleanup, and `async_list_statistic_ids` only answers from cache when every id exists, so on installs without those statistics it always queried the recorder DB, which is busy during bootstrap. The cleanup now just queues `async_clear_statistics` (no-op for absent ids) in a background task.
- fix: post-setup work (device cleanup, register bursts, refresh after write) runs via `entry.async_create_background_task`, so bootstrap never waits on it and it is cancelled on unload.
- change: validate.py fails on `hass.async_create_task` in `__init__.py`/`coordinator.py`, awaited recorder/statistics work in `async_setup_entry` and `async_list_statistic_ids` in `__init__.py`.

## 0.7.51 - 2026-11-21
- change: Home Assistant 2026.11 ships HACS as the built-in Marketplace. The migration is automatic and needs no code change here: the integration never reads HACS storage, `hass.data["hacs"]` or `hacs_dispatch_*` signals, and `hacs.json` stays the catalog format. Verified on a live HAOS 2026.11.2: the FoxAir update entity carried over with its entity ID, installed v0.7.50 == latest.
- change: README installation now covers the Marketplace flow (Settings → Marketplace → Add from link, GitHub connection needed for custom repositories, install lands straight in the setup flow) and keeps the HACS steps for 2026.10 and older. The install sections are wrapped in `ha-marketplace:exclude` markers so the Marketplace repository page does not repeat them next to its own Install button.
- change: manifest adds `categories: ["climate.heat_pumps_air_conditioning"]` (Marketplace catalog data; the HACS action warned about the missing key). info.md refreshed — it still claimed HA ≥2026.3 and the old pooled-read architecture.

## 0.7.50 - 2026-10-27
- remove: the efficiency analyser (EEF) is gone. Its results did not hold up, so the Efficiency sub-device, its six entities (status, index, daily COP, E02 autotest, Apply, Undo EEF changes), the three history entity options and the read-only Assist/MCP tool `foxair__GetEfficiencyReport` are removed. The integration no longer writes E02 by itself; settings stay as they are on the pump.
- cleanup on update: the first start removes the Efficiency device and its entity registry entries, the analyser store file (`.storage/foxair.efficiency.<entry_id>`), the history options and the long-term statistics of the efficiency sensors (daily COP, index, defrosts, expected COP). Other statistics are untouched. Dashboard cards that show `*_efficiency_*` entities have to be removed by hand.

## 0.7.49 - 2026-10-27
- fix(modbus): two or more pumps on one RS485 gateway (same host:port, different slave IDs) now share ONE Modbus TCP connection and ONE lock. Before, every config entry opened its own client with its own lock, so their requests overlapped on the bus. A gateway without multi-host support sends each bus reply to every TCP client, so pymodbus logged "request ask for id=1 but got id=2". Reproduced with real pymodbus 3.16 against a simulated broadcast gateway: the 0.7.48 coordinator opened 2 clients and logged 60 id mismatches in 60 reads, the fixed coordinator opened 1 client and logged 0. Gateway multi-host settings are no longer needed for this.
- fix(modbus): the poll's connect/reconnect now runs under the lock (a reconnect could otherwise replace the shared client while another pump on the same gateway was mid-read). Unloading or reconfiguring one pump keeps the connection for the others, the last one closes it, and a failed setup that HA retries releases its share. The config-flow connection test reuses an already open gateway connection instead of opening a second one.

## 0.7.48 - 2026-10-18
- fix(image): in curve mode the live dot sits on the curve. Its height stays the pump's target (2014), its AT is where the curve gives that target: the pump follows a smoothed AT (~30 min), so the instant T04 put the dot up to ~2 °C off the line.

## 0.7.47 - 2026-10-18
- change(efficiency): autotest stage 1 tests E02 = 4 / 5 (factory) / 6 / 7 (was 3 / 4 / 5 / 6); E02 range 4-7 °C (was 3-6): nothing writes 3 or 3.5 any more (Apply, autotest, stage 2), stage 2 can test up to 7. A running stage 1 on the old values moves to the new ones on update and keeps its blocks (blocks on 3 are no longer shown or judged); the new rotation starts with the next block.

## 0.7.46 - 2026-10-17
- feat(efficiency): `E02 autotest` switch (Efficiency device, needs expert mode). The integration writes E02 itself on a daily rotation, no Apply presses: stage 1 tests E02 = 3 / 4 / 5 (factory) / 6 in 6 h blocks (local midnight, 06, 12, 18), every value once a day in a Latin-square order reshuffled every 4 days, so each value gets night and day hours and the same weather. Stage 2 tests the stage-1 result and ±0.5 in 8 h blocks. Each stage runs 10 days, up to 14 when heating was short. A block counts after a 1 h settling time with at least 2 h of heating and no electric heater, scored as heat out / electricity in including defrost against the Carnot COP of its own flow and outdoor temperatures; values are compared with day and slot effects removed and a Student-t 95 % interval. A value replaces the reference only when its whole interval is above it. With the live block noise (7.3 % per 6 h block, Oct 11-17), a simulation of 10 days keeps factory in 94 % of runs when nothing differs and finds a +12 % value in 90 %.
- feat(efficiency): the autotest stops and writes back E02 at its start value when switched off, when a write fails or on short cycling (status `problem`). An E02 change by hand stops it and keeps your value. Days with another setting changed by hand are left out. The status shows the value now and the block end (`next_check`), the `autotest` attribute carries stage, values and per-value results.
- feat(efficiency): `Undo EEF changes` button: writes back what the integration changed (Apply or autotest; E02 only) to its value before the first such change and forgets every test: steady buckets, settings groups, change log, autotest. Defrost/start history and recorder days stay. The status `undo` attribute shows what it would write. Changes made by the integration are tagged `by: apply|autotest|undo` in the change log. For logs from before this version, the value before the first single E02 0.5 K step is taken as the origin (live: E02 5.0, from the Apply on 10-10).
- change(efficiency): only E02 is ever suggested or written, range 3-6 °C (was 2-6). F05 and D03 are no longer suggested; their findings stay. Apply, autotest and undo share one write path with range check, expected-value check and read-back; the repo test asserts it is the only Modbus write in the efficiency runtime.
- test: autotest schedule balance, DST, block scoring, analysis (finds a real difference, removes day/slot effects), false-pick and power on simulated live noise, stages end to end, hand changes, failed writes, undo, E02-only guard; real-HA e2e (HA 2026.10.2 + fake Modbus pump seeded from the live unit): switch on writes only E02, undo restores 5.5 and clears history, state survives a reload, off restores, a display change stops it (fails on 0.7.45).

## 0.7.45 - 2026-10-17
- fix(efficiency): the settings test that is running shows up in the efficiency index `groups` right after Apply, with verdict `settling` for the first 24 h and `collecting` until its first steady buckets. Before, it appeared only once it had measured data, so a dashboard table of `groups` listed old tests (one marked worse) but not the one in progress (live: E02=6.0 missing after Apply on 10-17).
- test: the running test is a group from the moment of the change and leaves the list when reverted (fails on 0.7.44).

## 0.7.44 - 2026-10-16
- fix(efficiency): the "flow warmer than on earlier days" problem holds until the flow is clearly back. It was raised at 3.0 K and cleared at 2.9 K, and live the flow sat at 2.8-3.1 K for days, so the status flipped between problem and testing 11 times since 10-11. It now clears below 2.5 K; on the same live history that leaves 2 changes.
- test: the flow finding latches between refreshes (fails on 0.7.43).

## 0.7.43 - 2026-10-16
- fix(sensor): internal outdoor sensor T04 (`sensor.<prefix>_2136`) always shows its reading. It was tied to the outdoor sensor select and stayed unavailable with the internal sensor selected, the normal case (FoxAir_Control data, live 13.7 °C = 2048).
- feat(sg): SG01 offers the extended SG/PV family of firmware V3.4+: 5 single contact (Neutral / High PV), 6 dual contacts (Low / Neutral / High PV), 7 Modbus 8801 (Low / Neutral / High PV), from FoxAir_Control docs/sg_ready.md. 7 is confirmed in practice upstream, 5 and 6 only from the firmware.
- fix(sg): with SG01 = 7 the PV surplus switch writes 3 High PV for on and 2 Neutral for off; it wrote 4, which the unit does not accept in that mode. SG status shows Low PV / Neutral / High PV and the virtual SG input select offers only those three. New marker `sg_ready` in foxair_config.json drives all three.
- test: PV surplus values per SG01 family (fails on 0.7.42), SG01 options per firmware; end-to-end on HA 2026.10.1 (2136 shown, SG01 3 vs 7 writes, status labels and input options).

## 0.7.42 - 2026-10-15
- fix(sensor): every polled register gets its sensor, also the slow-poll ones the first refresh skips with expert mode on. 23 sensors had no entity, among them `sensor.foxair_sgstatus` (stuck unavailable, the mode the PV surplus switch relies on), A40 nominal flow, device state and display version. They show unknown until their first read.
- fix(button): manual defrost and heating boost work while the unit sets other bits in the same word. The unit reported 512 (bit 9), the press wrote 513 and was blocked as out of range without any message. The write check now only refuses changes to bits the integration does not own.
- fix(climate): in curve mode the thermostat offers only targets the curve can reach. Lowering the target pushed the +20 °C point of the 7-point curve below its 15 °C limit and failed with "Unknown error"; min/max now stop where the first curve point hits its register limit (live: 19.8 instead of 15).
- fix: a write the heat pump or the range check refuses shows "<entity>: the heat pump did not accept the change (...)" in the UI for climate, hot water, number, select, time, switch and button. Switches and buttons used to snap back silently, the others showed "Unknown error".
- fix(cleanup): binary sensors of bitfield bits that are no longer exposed (2019 bits 13-15, now marked reserved) are removed on startup instead of lingering as unavailable.
- test: write check keeps foreign bits, curve-limited climate range; end-to-end on HA 2026.10.1 with a fake pump seeded from a live unit (rare sensors created, defrost press lands as 513, curve floor, refused writes raise).

## 0.7.41 - 2026-10-15
- fix(efficiency): an inconclusive test no longer reads "1 more heating day(s) needed" forever. Once a test group has its 3 heating days but the COP difference is inside the noise (|delta| <= ci95), the advice is `keep` with reason `inconclusive` and `days_left` counts down to the 10-day limit. Before, `max(3 - days, 1)` stayed at 1, so on the live unit E02=5.5 showed "1 more day" for days at +3.0 % ± 5.3 %.
- fix(efficiency): the status for that case says so: "Testing E02=5.5: COP 3 % ± 5.3 % against the reference, not clear yet. Checked after every heating day, decided within N heating day(s) at the latest." `next_check` is the next day, since the verdict can change after any heating day.
- test: inconclusive test group reports `inconclusive`, the real deadline and a next-day check.

## 0.7.40 - 2026-10-13
- fix(curve image): every curve point keeps its value. Labels near the live dot were hidden, so with the outdoor temperature at 13.5 °C the +5, +10 and +20 °C values were missing and the start/stop/target pills overlapped. Labels are now placed around the lines and markers instead of on top of them, each next to its own point; only the point under the live dot drops its label.
- fix(curve image): the live target, start and stop values sit in one card with a single line to the dot, each row in the same style: "Curve target 27.1C" (or "Fixed setpoint"), "Stop heating", "Start heating", with the same marker as on the chart.
- fix(curve image): more space between the x-axis title and the tick labels.
- test: the render test checks that every curve point shows its value and runs 400 random curves (edge temperatures, points under the dot, narrow/wide hysteresis, EN/DE/RU) for overlapping text and text on markers. `tools/render_test.py --out DIR` writes the rendered SVGs.

## 0.7.39 - 2026-10-13
- fix(efficiency): the `past_year` side of `comparison` weights every matched day equally. It averaged each reference day once, so colder days of the last 30, which match many more past-year days, dominated its outdoor/indoor temperature and COP: on the live unit 11.2 °C past year against 13.6 °C now for the same matched days. Temperatures are now the mean of each matched day's reference mean, COP the sum of per-day mean heat over per-day mean electricity. `elec_kwh` was already per day and is unchanged.

## 0.7.38 - 2026-10-13
- fix(efficiency): the 30-day comparison now compares only matched days. The calendar table (all 30 days against the same 30 days a year ago) sat next to the same-weather headline and contradicted it: on the live unit 106.1 vs 110.4 kWh (-4 %, last year 8 heating days, this year 28) under a -42 % headline that covered 15 days. `comparison` is now flat: `now` (the matched heating days) and `past_year` (the same-weather past-year days they were matched to), each with electricity, outdoor/indoor temperature and COP, plus `elec_pct`, `cop_pct`, `matched_days`, `heating_days`, `reference_days`. `last_30_days`, `same_30_days_last_year`, `vs_last_year` and `vs_same_weather_past_year` are gone.

## 0.7.37 - 2026-10-13
- feat(efficiency): the period comparison is now the last 30 full days. Daily COP's `periods` attribute is replaced by `comparison` (also in the LLM report): electricity, heating days, outdoor/indoor temperature and COP of the last 30 days next to the same 30 days a year ago, plus the headline `vs_same_weather_past_year`: each heating day (≥1 kWh) of the last 30 against the median of past-year heating days at the same outdoor temperature (±1.5 K), scaled to that day's indoor temperature, summed to actual vs expected kWh with the matched-day count. The week-vs-week view is gone: neighbouring weeks rarely have the same weather, so its numbers mostly measured the weather. A held-out-month check on last season's data puts the same-weather estimate at -1 to +0 % median error (p10..p90 about ±27 % per day).
- fix(efficiency): the period COP uses only heating days with recorded heat (`cop_days`), so one missing day no longer blanks it.

## 0.7.36 - 2026-10-13
- fix(options): with expert mode already on, every save of the options demanded the "I understand the risk" box again; it is never stored, so it always came back unticked, the save was refused with a short error and the new history entity choices were thrown away (the energy picker looked empty after Submit). The acknowledgement is now asked only when expert mode is being turned on.

## 0.7.35 - 2026-10-13
- feat(efficiency): daily rows come from Home Assistant's long-term statistics instead of the analyser's own counter. They survive restarts, reinstalls and storage resets, use local days (midnight to midnight in the HA time zone, before: UTC), and up to 400 days are there right after setup. They are rebuilt on start and the last 2 days are topped up every hour. Defrost heat taken back from the water is subtracted from the day's heat. A day needs 20 hours of energy statistics and 5 kWh of heat.
- feat(efficiency): Options -> History picks the entities those days read: an electricity energy meter, an outdoor and an indoor temperature sensor (entity pickers filtered by device class). Empty = the pump's own electrical energy and T04. A sensor with a long history makes last-year comparisons work from day one; heat always comes from the pump's energy counters. The entities in use are in the `sources` attribute of Daily COP and in the LLM report.
- feat(efficiency): Daily COP has a `periods` attribute (also in the LLM report): last 7 full days vs the 7 before, and this month so far vs the same dates last year. Each shows electricity, heat and COP (only when heat is recorded for every day), electricity per kelvin-day (indoor minus outdoor), and electricity against reference days with the same outdoor (±1 K) and indoor (±0.7 K) temperature. `comparable: false` with the reason when a period has fewer than 3 full days. Not recorded to the database (no history bloat).
- fix(efficiency): a settings change undone within 30 minutes (mis-click, quick try) is no change: it neither marks the day as mixed nor restarts the 24 h settling of a running test. The change log still lists both edits.
- fix(efficiency): days before the analyser first read the settings are "settings unknown" and never join a settings group.
- refactor(efficiency): the 968-line `efficiency.py` is split into `efficiency_model.py` (steady-bucket COP model), `efficiency_history.py` (recorder days, daily model, periods), `efficiency_advisor.py` (findings, next step, status text) and `efficiency.py` (state, persistence, refresh). Stored analyser data keeps its format, so a running test continues; the old stored daily rows are dropped (the recorder has them).
- chore: `recorder` in `after_dependencies`, so the statistics are ready when the integration starts.

- fix(defrost): during defrost the cycle reverses and pulls heat back out of the heating water, but the unit's thermal power register (T59) only reports the size of that flow, never its direction. It showed +4.8 to +7.5 kW while the outlet ran 3-5 K colder than the inlet (three defrosts, night of 2026-10-13, outdoor 0.7-2 °C). "Energy — Defrost" now counts the heat taken from the water (flow × ΔT, inlet minus outlet); before it booked T59 as heat produced (+0.74 kWh that night where ~0.6 kWh was actually taken). Heating power and "COP — Heating" are empty during defrost instead of showing a false COP spike. The whole-day COP was already right

## 0.7.33 - 2026-10-12
- fix(energy): the pump's own energy counters read both words. Heating/cooling electric and heat (2118/2120/2122/2124), electric total (2079) and DHW electric/heat (2126/2128) are now one kWh value each (high word × 65536 + low word) instead of only the low word, which would wrap at 65535 kWh. They show in Live in normal mode. The separate high-word sensors (2125, 2127) are removed. The low-word value is only updated when its high word was read in the same poll
- fix(faults): new fault word ERR10 (2084, fan driver: F101, F102, F105, F108, F109, F112, F113, F120) is part of the Fault alarm; it was a raw sensor named "9". ERR01-ERR09 bit names now carry the display codes (F00, F14, E032, P182, ...) and 26 newly documented bits (fan motor overload, zone sensors, mixing valve, hydraulic module, high-pressure sensor) are added
- feat(limits): frequency limiter status (2139, V3.5) shows all known causes: water spread (A24), temperature difference (A27), low pressure (A38), input current and discharge temperature. It is visible in normal mode now (read-only)
- fix(efficiency): polls with an active frequency limiter (2139 ≠ 0) no longer count as steady heating, so a capped compressor does not show up as lower efficiency in the COP buckets
- fix(registers): 1022 (circulation pump flow offset, m³/h), 1353/1354 (zone 1/2 room temperature offset) and 1355 (internal outdoor sensor T04 offset) were unnamed "Reserved" numbers. They are read-only expert sensors now; 1022 shifts the flow the heat/COP calculation uses, 1355 shifts the outdoor temperature the curve uses
- feat(registers): expert read-only sensors for cooling minimum margin above dew point (1388), room/T04 ΔT switching threshold (1389) and minimum defrost time (1402)
- fix(cleanup): number entities whose register is no longer writable are removed from the registry on restart
- fix(i18n): names for the new and renamed registers in en/de/ru; Load outputs 2 (2018) gets a proper name. The translation generator no longer overwrites shortened curated names (curve points, summer cut-off, 2014, 2136) with long register names

## 0.7.32 - 2026-10-12
- fix(efficiency): Apply stays unavailable while a test runs; it no longer offers "make them the reference now" mid-test
- fix(efficiency): settings you choose are never undone. A tested manual change only ends in "make the current settings the new reference" (nothing written), and Apply refuses to write any watch-only setting
- feat(efficiency): silent mode (H22), control sensor (H25) and curve mode (H36) are tracked as watch-only, so changing one starts its own measurement instead of mixing into a running test
- fix(efficiency): Daily COP shows yesterday even when settings changed that day, with `comparable: false` and the reason, instead of an older day

## 0.7.31 - 2026-10-11
- fix(efficiency): the Apply button is unavailable (greyed out) when there is nothing to apply and while a write runs, so a press always does something visible
- fix(efficiency): a `problem` status no longer hides what else is going on: the message always adds "Also: ..." with the running test or pending step (e.g. "Testing E02=5.5: measuring starts after a 24 h settling time")

## 0.7.30 - 2026-10-11
- change(efficiency): one status, one button. `Efficiency status` (learning / waiting_for_heating / suggestion / testing / no_change / problem) with one `message` replaces Finding, Next step, Next decision, EEV settings group, Expected COP and Defrosts (their data moved to status attributes). `Apply suggestion` replaces Set EEV baseline and does exactly what the status says: writes the suggested value with read-back (only if the pump still holds the expected old value), or makes an accepted result or a manual change the new reference. A worse manual change is never locked in. Old entities are removed from the registry on restart
- feat(efficiency): flow temperature check: the last 24 h against earlier days at the same outdoor temperature. 3 K or more above shows `problem` with the COP cost; a pending step stays listed
- change(llm): the report returns the same `status` (state, message, apply action, next check) and `flow_vs_history`

## 0.7.29 - 2026-10-10
- fix(efficiency): the sensors no longer contradict each other. `Finding` shows `action_suggested` while a change/revert/accept waits for you (a real issue still wins), and `Next change allowed` is renamed `Next decision`: it is never in the past, and unknown while a suggestion is pending. Both come from one rule each in `efficiency.py` (`headline`, `due_at`), also used by the LLM report (`headline`)
- change: a pending suggestion carries `since` (when it first appeared) instead of overloading `not_before`

## 0.7.28 - 2026-10-10
- fix(efficiency): a due `change` suggestion kept moving its `not_before` (Next change) to the latest hourly refresh, so the timestamp always looked a little in the past. It now keeps the time it first became due, also across restarts (advice is stored)

## 0.7.27 - 2026-10-08
- change(llm): the report has no device-specific rules text any more. It returns `suggestion_policy`, built from the advisor ladder: which settings may be suggested (step, range, metric, directions) and which tracked settings are watch-only
- feat(llm): one report per configured heat pump under `units`, each with `unit` (title, prefix, Modbus slave); optional `unit` argument selects one pump by prefix, title, slave id or entry id
- change: requires Home Assistant 2026.10 (integration LLM tool platform); hacs.json, README and roadmap updated

## 0.7.26 - 2026-10-08
- feat(llm): read-only Assist/MCP tool `foxair__GetEfficiencyReport` (HA 2026.10+): live readings, next step with message, findings, per-group COP comparison, daily COP, current settings and the last 10 setting changes. Offered only when the Foxair climate entity is exposed to Assist; it never writes to the pump. Reachable by a non-admin, local-only user through the Model Context Protocol Server at `/api/mcp/assist`

## 0.7.25 - 2026-10-08
- fix(efficiency): state is saved every 5 min, not only when a window closes. An HA restart (no unload) lost the daily totals since the last save, so a day could be dropped for low coverage
- feat(efficiency): `Daily COP` has `last_day_skipped` (day, reasons, coverage) when the last day did not count
- feat(efficiency): fan curve F05 is tested both ways in 2 K steps (-10 to 2 °C), slower fan first, only when the fan is below its maximum and the 7-day median outdoor temperature is at least 3 °C
- change(efficiency): F26 (fan maximum) is no longer suggested; it stays at the factory 600 rpm

## 0.7.24 - 2026-10-07
- fix(efficiency): steady windows are no longer dropped when the compressor starts, warms up or stops inside them. Those polls are skipped instead; a window still needs 6 steady minutes and is still dropped on defrost, electric heater or a settings change. Warm-up is 10 min (was 15). With mild-weather runs of 20-40 min the old rule kept 3 windows from 3.5 h of running in a day; a replay of that day now keeps 9, so the baseline fills and suggestions start
- feat(efficiency): `Next change allowed` shows an estimated date (today + missing heating days, attributes `estimated`, `days_left`, `reason`) while the baseline or a test group is collecting, instead of unknown

## 0.7.23 - 2026-10-06
- fix(defaults): GL-9 candidates re-derived against the printed PHNIX parameter table (Kaisai KHX and Cooper&Hunter Ecopower technical manuals, identical Default column), which replaces the Modbus protocol PDF as the generic source. A value is accepted when the factory-reset FoxAir GL-15-1 agrees with the manual or with the FoxAir GL9 recording; the manual alone never overrides FoxAir, which differs from it on 8 codes where both FoxAir units agree. E02 = 5.0 is now supported (reset unit + manual); E07-1/2/3 stay `null`. Conflicts drop from 15 to 8. `docs/FACTORY_DEFAULTS.md` regenerated with the new sources, levels and deviation tables

## 0.7.22 - 2026-10-06
- fix(defaults): the GL-9 values are candidates with a confidence level each, not confirmed factory values. No public GL-9 factory dump exists; sources are a factory-reset GL-15-1, the display firmware defaults, a GL9 app recording of unknown tuning state, and the generic PHNIX protocol. Values where the sources disagree (16, incl. E02 and E07-1/2/3) are now `null` with their candidates. The earlier GL-15-1 dump (owner had already changed settings) is no longer used. `docs/FACTORY_DEFAULTS.md` explains each source and level

## 0.7.21 - 2026-10-06
- docs(defaults): `data/foxair_factory_defaults.json` with GL-9 factory values (EEV, fan, compressor, defrost, protection, pump), taken from WarmLink PW66 screenshots in the photovoltaikforum thread and cross-checked against FoxAir_Control. `docs/FACTORY_DEFAULTS.md` lists the sources, where they disagree, and how to compare a unit. Comparison only: the integration never writes these values
- test(defaults): every code in the defaults file exists in the metadata, fits the register range and names a known source

## 0.7.20 - 2026-10-06
- feat(efficiency): tracks fan, water pump, compressor, defrost and heater settings (37 in total) next to the EEV ones. A change to any of them is logged and gets its own comparison group, so it no longer lands in the EEV result. Existing history is kept and re-keyed when the new settings are first read
- feat(efficiency): "Daily COP" sensor with a whole-day score (heat / electricity incl. defrost, cycling, hot water and standby) against a day model. Settings that act outside steady running (D, P, C, A, H) are judged on it with a 5-day minimum
- feat(efficiency): defrost log. Each cycle is recorded with start, duration, heating time before, interval, electricity, outdoor and coil temperature. New "Defrosts (24 h)" sensor and a "short defrosts on timer" finding
- feat(efficiency): the advisor also suggests F26 600 -> 630 -> 660 rpm (only while the fan sits at its maximum, 660 hard cap) and D03 +15 min (only for short defrosts right after the D03 minimum). P11 and A40 are never suggested. New "fan at its maximum" finding

## 0.7.19 - 2026-10-06
- feat(efficiency): new "Efficiency" sub-device with an analyser that compares EEV settings at equal weather and load. 10-minute steady heating buckets (no defrost, electric heater or warm-up) feed a COP = eta x Carnot model fitted on the baseline settings. Sensors: efficiency index (last 24 h vs baseline, %), expected COP, current settings group vs baseline, finding (short cycling, superheat off target, superheat costing COP). Button: set EEV baseline. Each settings group gets better/worse/inconclusive with a 95 % interval over days once it has 3 days of data. EEV settings are read every 10 minutes without expert mode, and history persists in HA storage
- feat(efficiency): "Next step" and "Next change allowed" sensors. They suggest one E02 step (0.5 K, 2-6 K) with direction from the data, then say keep (24 h after any change, then until the test has 3 heating days), revert, accept, wait for heating or check the curve when it short-cycles. Steps already tested worse or inconclusive aren't repeated. Every EEV change, from the unit, app or HA, is logged with time and old/new values
- fix(eev): E03-2 to E03-5 and E07-1 to E07-5 accept 0-500 steps. The parsed ranges (1-3, 0-23, 0-59, 4-7) rejected the unit's real values (e.g. E03-1 = 230), and E03-3/E03-5 were a Yes/No select instead of a step count
- fix(tools): modbus_probe.py and check_regs.py accept only the reply whose transaction id, unit and byte count match the request. After a retry, a late reply was taken as the answer to the next read, which shifted values (H27 read 2425) and could make `--restore` write a wrong value back

## 0.7.18 - 2026-09-30
- fix(devices): sub-device entities no longer fail to load on HA 2026.9. HA raises instead of warning when a DeviceInfo still carries the deprecated `via_device` during entity setup (home-assistant/core#180469), so `bind_device_info` now always strips it and adds `via_device_id` only when the main device resolves; a failed lookup leaves the sub-device unlinked instead of dropping its entities. The HA < 2025 `async_get_device` fallback is removed (deprecated with an error in 2026.9), and a failed main-device pre-create is logged as a warning
- fix(modbus): requires `pymodbus>=3.10.0` (HA 2026.9 ships 3.13.1). Reads and writes pass `device_id=` directly instead of retrying with `slave=` on any TypeError, which hid real errors

## 0.7.17 - 2026-09-28
- fix(curve): the seven curve points on the Heating curve device now list from -20 °C to +20 °C. HA sorts a device's entities by name, so the names carry an index: "Point 1: -20 °C" to "Point 7: +20 °C" (1235 is "Point 4: 0 °C" in 7-point mode), in English, German and Russian
- fix(curve image): in 7-point mode the x axis gets a tick and value at every point, including -5 °C and +5 °C

## 0.7.16 - 2026-09-28
- fix(curve): slope and offset no longer sit on the main device regardless of the curve mode. They moved to the "Heating curve" device, next to the six points, and each control is available only in the H36 mode that uses it: slope in linear mode (H36 = 1), the six points in 7-point mode (H36 = 2), offset 1235 in both. 1235 is renamed with the mode: "Offset (flow at 0 °C)" with H36 = 1 and "Point 0 °C" with H36 = 2, where it is the 0 °C point of the 7-point curve (metadata `name_by_dep_value`; the name updates on the next poll after H36 changes). Checked live on V3.5: with H36 = 2, changing the slope leaves the curve target (2014) unchanged. Registry `depends_on_values` drives this; all platforms share one availability check
- fix(curve image): in 7-point mode the footer shows the 0 °C point ("0C point"). That point is the offset register 1235, not one of the six extra points, so six points at 45 °C with offset 32 give a curve that dips to 32 at 0 °C, as the unit itself does
- fix(names): shorter entity names on the main and Heating curve devices ("Point -20 °C", "Slope", "H36: AT compensation", "Curve target", "Summer cut-off from", "Outdoor sensor", "External AT sensor fault") in English, German and Russian. `tools/validate.py` fails on names over 30 characters there
- tooling: `tools/modbus_probe.py` needs two matching reads before it counts a watched value as changed; the bridge sometimes returns a single 0

## 0.7.15 - 2026-09-28
- feat(curve): V3.5 7-point heating curve. H36 (1236) gets a third option "7-point curve" (raw 2), offered and writable only on firmware V3.5. Six new setpoint numbers on a new "Heating curve" sub-device (keeps the main device small, together with the outdoor sensor select), "Curve point at -20/-10/-5/+5/+10/+20 °C outdoor" (1250-1255, 15-65 °C), with the offset 1235 as the 0 °C point; the unit interpolates linearly between them. Before V3.5 these addresses are the system clock and stay hidden
- feat(climate): with the 7-point curve active the thermostat +/- moves all seven points by the same delta in one write, so the curve keeps its shape. `control_mode` reports `weather_points`; new attributes `at_source` and `summer_cutoff_active`
- feat(curve image): the 7-point curve is drawn with square markers at each point and labelled "7-point curve". The footer adds the outdoor sensor in use (External / Internal T04 / T04 because the external value is invalid) and the summer cut-off state; the threshold is marked on the graph and the blocked AT range is shaded (stronger while active). Footer cells that do not fit wrap onto a second row instead of overflowing
- feat(sensor): external outdoor temperature sensor (FoxAir_Control externer_at_fuehler.md), firmware V3.5. New select "Outdoor temperature sensor" (1463: Internal T04 / External, NTC 2.2 kOhm on terminals 3/4) and Live sensors "External outdoor temperature" (2033) and "Internal outdoor temperature (T04)" (2136); T04 (2048) keeps showing the effective value the curve uses. Without a sensor the unit reads 2033 = 3276.7 °C and sets ERR04 bit 7 (new binary sensor "External outdoor sensor missing or invalid"); the integration then reports the source as fallback, and the firmware uses T04. Defrost, crankcase heater, fan and R29-R34 always use the internal T04
- feat(protection): heating/summer cut-off is now writable and visible without expert mode on V3.5: threshold 1464 (10-30 °C) and delay 1465 in minutes (0-720, 0 = off). Heating is blocked after the effective AT stays at or above the threshold for the delay, and released at threshold - 3 K. "Heating/summer cut-off active" (2146 bit 4) is no longer expert-only
- feat(sg): SG01 (1334) offers "AI Saving / dynamic tariff" (raw 4) on firmware V3.5, the value the app sets for AI Saving
- fix(write): select values gated by firmware (registry `value_min_firmware`) are rejected on older firmware even when written through a service call
- fix(select): F01 fan motor type option 4 "DC Fan Motor External Drive" showed its raw slug; it now has an English/German/Russian name
- tooling: `tools/modbus_probe.py` reads a unit live and runs verified writes (`--watch <addr>` for the effect, `--until-bit`, `--restore` in `finally`), with retries for bridges that drop the first request after a connect. Host/port/unit come only from `.env` or the environment
- tooling: `tools/validate.py` fails on select options without a translated state; `tools/gen_bitfield_translations.py` also writes the code-based bit keys the entities use (e.g. `foxair_err04_bit7`); bitfield tests derive expected entities from metadata instead of hardcoded counts
- docs: `docs/ARCHITECTURE.md` (register to entity, device, markers, translations) and a "live unit first" section in AGENTS.md
- Verified live on a V3.5 unit (2104 = 35): H36 = 2 makes 2014 follow the curve point at the current AT; 1463 = 1 sets ERR04 bit 7 without a sensor; 1465 = 1 min raises 2146 bit 4 after about 64 s with 1464 below the AT; 1464/1465 read back after write
- New entity names are English/German/Russian. Home Assistant creates the V3.5 entities after the first poll that reads firmware 2104; older units are unchanged

## 0.7.14 - 2026-09-26
- fix(poll): registers past the 90th word of a batch were never read. The unit answers a read of more than 90 registers with only the first 90 and no error, so with `modbus.max_span` 100 D02-D07 (1106-1112) and Timer 2/3 (1287-1296) stayed empty and F25/F26/D01 (1103-1105) were read only at startup. Batches are now capped at 90 registers, and a read that returns fewer registers than requested is listed in diagnostics `stats.short_reads`
- fix(poll): a batch that does not answer now costs at most ~10 s of the 30 s poll instead of ~22-32 s: every Modbus client uses timeout 5 s with 1 retry (was 8 s with the pymodbus default of 3). The "No response received" log filter matches any retry count
- feat(diagnostics): `stats.batch_errors` counts failures per batch (`<start>x<count>`) and `stats.max_ms` keeps the slowest poll, to pin down which batch fails
- fix(climate): the thermostat showed Heating while the unit idled between cycles, because the run status 2012 keeps reporting the selected mode. `hvac_action` is now Idle when the compressor is proven off and neither electric heater output (2019 bits 7/8, 2018 bit 0) is on; defrost stays Defrosting
- fix(poll): load outputs (2018/2019, including "compressor running"), contacts/SG Ready (2034) and pump PWM feedback (2116) moved from the rare tier (5-10 min) to the quick tier (30 s); still 6 reads per quick poll
- fix(sensor): compressor target/actual/max frequency (2071-2073) now in Hz and fan speed/target (2074-2076) in rpm. Home Assistant asks once to accept the new unit for the long-term statistics of these sensors

## 0.7.13 - 2026-09-25
- feat(faults): `binary_sensor.<prefix>_fault` (problem, Fault device) is on while any documented fault bit of ERR01-ERR09 is set. Attributes `active_faults` (English names) and `fault_keys` (e.g. `err01_bit8`) list the active ones, so one automation covers every fault
- feat(dhw): `water_heater.<prefix>_dhw` for the DHW tank: tank temperature T08 (2047), target R01 (1157) limited to R36/R37 (1176/1177), unavailable when H28 = no DHW function. State is heat_pump while the mode word 1012 includes DHW, else off. It is read-only: on/off and mode stay on the climate presets because 1012 combines heating/cooling with DHW
- feat(sg): `switch.<prefix>_pv_surplus` (firmware 3.3+) for EVCC (Home Assistant switch charger) and HA automations without SG contacts: on writes SG mode 4 High PV, off writes mode 2 normal to the virtual SG input 8801. Requires SG01 (1334) = 3. The unit applies a new SG mode at most every 10 minutes (FoxAir_Control docs/sg_ready.md); `sensor.<prefix>_sgstatus` shows the accepted mode
- feat(counters): compressor runtime (2032, h) is now polled and shown as a total counter (duration, total_increasing). It is read with its own single-register request and batches never span it: 2029-2032 inside one batch broke the EW11 response in v0.4.24. 2029-2031 stay blocked. FoxAir_Control documents 2032 as runtime in hours, the same raw value as DIAG 6048
- feat(counters): compressor starts (2023, firmware 3.3+) shown without expert mode on the Live device as a total counter
- fix(poll): new `isolated_addrs` in foxair_config.json: listed registers are read alone, never inside a batch, and a failed single read loses only that register
- docs: README lists the new entities and the PV surplus setup; ROADMAP brought up to date
## 0.7.12 - 2026-09-25
- feat(firmware): heating/summer cut-off from firmware V3.5 (FoxAir_Control #138). New expert-only read-only entities in Protection/Limits: outdoor-temperature threshold (1464, °C), delay (1465, raw value until the unit is confirmed) and "Heating/summer cut-off active" (2146 bit 4). Only created on firmware V3.5 and later; older units are unchanged
- feat(firmware): "Low-pressure frequency limiter active (A38)" status (2139 bit 4, FoxAir_Control #139), expert-only, firmware V3.5 and later
- docs(registers): A38 (1342) description now explains that below 0.2 bar the limiter is off (firmware default 0), the two limiter stages, the link to 2139 bit 4 and the forced 100 % pump (2115)
- feat(climate): with AT compensation (H36) active, the thermostat target is no longer rejected. The +/- buttons now shift the heating curve offset (1235) by the same delta, so the whole curve moves and the slope stays unchanged. The requested target shows immediately until the unit reports the new curve target (2014), at most 90 s. The target range is the heating setpoint limits R10/R11 instead of being pinned to the current curve value
- The other bits of 2139/2146 and registers 2140-2145/2147-2149 stay hidden. Writing 1464/1465 stays disabled until the behaviour is confirmed on a real V3.5 unit

## 0.7.11 - 2026-09-25
- fix(names): 22 expert entities (silent-mode timer start/stop, power timer 1-6 on/off times) showed only "FoxAir Heat pump" as their name. They now have proper names in English, German and Russian, and validate fails when an entity has no name for its own platform
- fix(devices): silent-mode timer (1244-1249), power timers (1281-1325) and circulation-pump timers (1326-1331) moved from the main device to the Timer device. They stay expert-only, entity ids are unchanged
- fix(firmware): power timers are only created on firmware V3.4 and later. On older firmware an active power timer replaces the heating curve with a fixed setpoint; existing entities are removed there
- fix(safety): circulation-pump timers are read-only sensors (raw value) until their encoding is confirmed on a real unit; the old time entities are removed

## 0.7.10 - 2026-09-25
- fix(live): EEV steps (2020) now show in the Live section without expert mode, like the mobile app. The register was wrongly grouped with the hidden EVI registers and never appeared, even in Outputs. EVI EEV steps (2022) moved to Live too but stay hidden (no EVI hardware)

## 0.7.9 - 2026-09-25
- fix(ci): every push to main that bumps VERSION now publishes the GitHub release automatically. One Release workflow runs the gate (validate, tests, render), creates the tag and publishes the release in the same run; the separate Auto-tag workflow is gone. A tag pushed by the workflow token never starts another workflow, which is why v0.7.8 got a tag but no release. Re-running the workflow repairs a half-finished release, and a bumped VERSION without its changelog section fails the run
- chore(release): release notes come from tools/release_notes.py (exact version match, fails when the section is missing); tests guard the pipeline so tag and release cannot be split again
- note: this release also ships everything listed under 0.7.8, which was tagged but never published

## 0.7.8 - 2026-09-25
- fix(climate): the thermostat now follows H25 (temperature control selection). Current temperature comes from the selected sensor (outlet T02, room T09, buffer T07, inlet T01) instead of always outlet water, and the target follows the same choice (room: R70). Switching H25 to inlet no longer leaves the thermostat showing outlet values. H25 is polled every 30 s so a switch shows up quickly
- fix(climate): cooling with the heating curve enabled showed the heating-curve target and refused manual changes; cooling now uses the cooling setpoint R03 and its own limits
- fix(climate): setting a temperature with an explicit mode (automations, scripts) always wrote the heating setpoint, even while cooling
- fix(climate): the target slider uses the unit's own setpoint limits (R08-R11); run status 3 (sterilization) shows as heating instead of idle; turning on from DHW-only mode selects Heating
- fix(curve image): the card no longer draws the heating curve while cooling or under room control; its y-axis names the sensor H25 regulates on
- fix(ci): Auto-tag no longer fails when the release tag was already pushed by hand
- feat(compat): runs and tests on Python 3.9 through 3.14 (CI matrix 3.9 / 3.13 / 3.14)
- refactor: one resolver (active_control) decides sensor, setpoint, curve and limits from H25, operating mode and H36 for both climate and curve card; all registers and mode values come from foxair_config.json
- refactor: removed unused code: vendored foxair_modbus package and its generator, the separate curve SVG/panel HTTP views (use the heating-curve image entity; the /api/foxair/heating-curve-panel URL is gone), orphaned tools, and the hass.data coordinator mirror
- chore(gates): validate checks switch wiring (marker registers exist, quick-polled, non-expert; H25 mapping complete and translated; no hardcoded marker registers in climate/image); check_regs adds live CLIMATE rows comparing the thermostat with H25; new tests cover every H25 value x curve x heat/cool

## 0.7.7 - 2026-09-22
- feat(curve image): heating-curve card redesigned for readability. Each mode now draws only its active line — curve mode shows the blue curve with flow values at every 10C tick, fixed mode shows just the amber setpoint line with its value (no more phantom curve numbers). The bottom legend box was replaced by a dashboard-style stat footer: uppercase captions over large bold values (Mode, Flow at 0C, Slope, Limits R10–R11, Start R04, Stop R05), with start/stop colored to match the dashed hysteresis boundaries on the chart
- feat(curve image): plot area grew about 70px taller on the same canvas since the old legend rows are gone
- feat(i18n): new caption keys (cap_mode, cap_slope, cap_design, cap_limits, cap_start, cap_stop) translated in en/de/ru
- chore(tests): render harness now asserts mode isolation (no fixed line in curve mode, no curve values in fixed mode) and stat-footer presence across all three languages

## 0.7.6 - 2026-09-22
- fix(reliability): sensors whose register keeps missing its Modbus poll cycles (three tier intervals, at least two minutes) now go unavailable instead of freezing at the last value — a stuck EW11 no longer masquerades as a live compressor stage or defrost state. Diagnostics gained a freshness block showing tracked/stale registers and the oldest age
- fix(poll): the tiered poll and the startup burst now share a single Modbus read loop, so pacing, reconnect and error handling can no longer drift apart between the two paths
- fix(poll): a connect failure during a routine poll is now reported the proper Home Assistant way (entities briefly unavailable, next poll retries) instead of the setup-time error path
- feat(curve image): the live dot on the heating curve shows compressor state — green with a soft pulse while running, grey while idle on target; while the first poll is still fetching data the card shows a skeleton chart with a ghost curve instead of a blank dark panel
- chore: config entries store the coordinator via runtime_data (HA quality scale); Taskfile accepts PY/FOXAIR_PY interpreter override so gates run on machines with an old system python

## 0.7.5 - 2026-09-20
- fix(poll): compressor frequencies T30/T31 are now polled on the quick tier so the actual and target compressor frequency update in step with the rest of the live compressor cluster (T36 phase current, T37 DC-bus voltage), instead of lagging on the medium schedule

## 0.7.4 - 2026-09-20
- fix: the two SG Ready selects no longer collide. Both the SG Ready selection and the SG Ready active mode carried the same internal register code, so Home Assistant dropped the second entity with a "does not generate unique IDs" warning at startup. The active mode is now SG01A with its own entity — thanks to the user for spotting it in the logs

## 0.7.3 - 2026-09-20
- feat: the heat pump now tracks how much energy it delivers per mode — five new sensors: Energy — Heating, Energy — Cooling, Energy — DHW, Energy — Defrost and Energy — Electrical (kWh). They plug straight into the Home Assistant Energy dashboard. Counters continue from where they stopped after an HA restart, so nothing is lost by rebooting; they reset only if you delete the integration or reset the entity
- feat: COP is now split into three — COP — Heating, COP — Cooling and COP — DHW (your existing COP sensor simply became COP — Heating, nothing to reconfigure). Each one only shows a number while the heat pump is actually running in that mode, so you always see a real operating COP, never a stale leftover
- feat: smarter accounting behind the scenes. The heat pump now tells the integration what it is doing (heating, cooling, hot water, defrost), and energy is booked to the right mode — no more heating credit while it is making hot water or cooling the floor. Defrost gets its own energy meter, since during a defrost cycle heat flows out of your house rather than in, and a pump-only circulation break counts as nothing
- fix: heating power and COP no longer disappear on v3.4 units during normal operation. The firmware sometimes reports compressor frequency 0 for a whole poll while the compressor is actually running; the integration now cross-checks the unit's electrical draw against the water-side heat balance (flow × temperature rise) before concluding the compressor is off. Genuine pump-only breaks stay suppressed
- i18n: all new sensors are named in English, German and Russian, and sort nicely together on the device page
- diagnostics: the diagnostics download now shows the current mode, all three COPs and the energy counters, making support questions faster to answer

## 0.7.2 - 2026-09-19
- fix(cop): no more phantom heating power and COP while only the water pump runs. On v3.3+ the unit keeps counting T59 while the compressor is off, and pump-only circulation also skews inlet/outlet temps, so the flow x deltaT fallback invented watts out of thin air. Heating power (and with it COP) is now gated on real compressor activity: compressor frequency T31 > 0, or the compressor bit in the outputs word 2019. Compressor off means no heat, no matter what the registers claim. Units without those registers (old v1.3, verified against its diagnostics) keep the old behaviour unchanged
- feat(outputs): the second load-output word (2018) is now decoded as a proper output bitfield on the Outputs device: DHW tank electric heater, zone 1 and zone 2 pump feedback, cooling 3-way valve show as separate binary sensors. Replaces the raw "Lastausgang" sensor that misread the packed word as on/off
- fix(outputs): three unconfirmed reserved outputs (2019 bits 13-15) removed — the controller has no matching relay behind them
- chore(evi): EVI live values are hidden for units without EVI: T10/T11 (EVI inlet/outlet temperatures) and the EEV / EVI-EEV step counters are no longer created or polled. The expert EVI/EEV settings (E09, E10, E13, E14, H27) remain available in expert mode

## 0.7.1 - 2026-09-19
- feat(cop): pre-v3.3 firmware units now get COP automatically, with zero configuration. Old firmware leaves the power registers T54/T59/T60 at 0, so the integration now estimates electrical power as AC input volts x current (T34 x T35, apparent power — COP reads slightly low, fine for the trend). Units on v3.3+ and external-meter setups are unaffected

## 0.7.0 - 2026-09-19
- feat(entities): clean, code-based entity ids (sensor.foxair_t04, number.foxair_r02 instead of long address-based names). Old registry entries are removed automatically on first start. Heads-up: entity ids changed, so dashboards and automations pointing at the old ids need a one-time update
- feat(device): device names no longer contain the host address; multi-pump setups are told apart by their prefix alone
- refactor(select): English option labels now live in the register definitions (app_values). The duplicated German-to-English map is gone, so option slugs can no longer drift between code and data
- i18n: around 70 sensor names now show proper English and Russian instead of German leftovers (fan speeds, mixing valve, defrost, setpoints, compressor limits and more)
- chore: Home Assistant 2026.9 is now the minimum version
- chore: validate prints all errors instead of the first 60, checks translations by code-based keys; tests updated to the new entity identity; retired icon keys cleaned up
## 0.6.18 - 2026-09-18
- fix(metadata): add missing register 8801 (SG Ready Active Mode) to foxair_phnix_registers.json — was in translations + select.py but absent from register defs, causing orphan translation keys
## 0.6.17 - 2026-09-18
- fix(evi): T10/T11 go unavailable when H27 = no EVI (depends_on H27, like G01-G04 on G05); non-expert users keep seeing them since H27 itself is expert-gated
## 0.6.16 - 2026-09-18
- fix(t35): AC Input Current moved out of Diagnostics into Live sensors and rescaled RAW to 0.1 A steps (was showing 25 A, now 2.5 A)
## 0.6.15 - 2026-09-18
- fix(changelog): reworded 0.6.14 entry, no code change
## 0.6.14 - 2026-09-18
- fix(power): T59/T54 reading 0 no longer forces heating/electrical power to 0 — 0 means the unit does not compute it, so heating power falls back to flow × deltaT; use the Options external meter for electrical power + COP until the firmware reports T54
## 0.6.13 - 2026-09-18
- feat(stats): per-tier error counters (quick_errors/medium_errors/rare_errors) — a diagnostics file now shows which tier is dying instead of one flat error count
## 0.6.12 - 2026-09-18
- fix(poll): one dead Modbus batch no longer wipes the whole cycle — tier-ordered batches (quick first), reconnect-and-continue on timeouts (abort only after 3 in a row), 0.35s EW11 read pacing; rare tier (H31 etc.) survives single timeouts
## 0.6.11 - 2026-09-18
- fix(diagnostics): Download diagnostics now fetches key addrs live (H31 pump type, T59/T54/T60/T39/T31/T36/T37/T34, T01/T02, firmware, curve) when the normal poll cycle missed them, writes them back so computed sensors see them, and drops the 250-entry cap — a file can never again silently omit the regs needed to answer the question
## 0.6.10 - 2026-09-18
- chore(config): all hardcoded address sets moved into foxair_config.json — CORE_MAIN / POPULAR / core-non-expert / T-Live orphans / sensor-hidden are now JSON lists consumed dynamically, with a validate gate banning literals in Python; also drops 8801 from the poll set (documentation-only SG reference, absent from the register map) so no dead word is ever requested on any firmware
## 0.6.9 - 2026-09-18
- fix(devices): Live and other sub-devices (Outputs, SG, Timer, Fault) could silently collapse into the main Heat Pump device with missing units — inside HA the config import is lazy, so device labels and sensor types stayed empty at entity setup; the coordinator now pushes the loaded config before entities are created, and a validate gate plus regression test lock this in
## 0.6.8 - 2026-09-17
- fix(power-fallback): heating-power fallback used the DHW tank sensor (2047/T08) as water inlet — now uses the real inlet 2045 (T01 Einlasswasser) with outlet 2046 (T02 Auslasswasser): P = flow(T39) x 4186 x dT / 3600; units that do not report T59 get a correct self-calculated heating power and COP
## 0.6.7 - 2026-09-17
- fix(diagnostics): full register dump (up to 250 entries) instead of the first 50 — power/COP/flow regs (T54/T59/T60/T39, 2xxx range) are now always included, plus a computed section with heating/electrical power, COP, source register values and external-meter state, so missing COP is directly explainable from the file
## 0.6.6 - 2026-09-13
- fix(curve-image): live dot in AT-compensation mode sits on the pump's own target (register 2014, Temperature Value After Weather Compensation) instead of the offset/slope formula — the graph dot, the central pill and the 2014 sensor now always agree; formula kept only as fallback when 2014 is missing
## 0.6.5 - 2026-09-08
- feat(curve-image): AT compensation image shows a single live dot on the active target (violet device dot removed; fixed mode dots the fixed line, not the preview curve) with a two-tone heating/idle band around it — green heating side down to the dashed R04 start line, slate idle side up to the dashed R05 stop line (R04/R05 live from 1160/1161, clamped to R10/R11)
- feat(curve-image): dotted-outline start/stop markers at live AT with temp pills (Start heating X / Stop heating Y) above and below the central target-number pill — pills precompute boxes, anchor apart and dodge each other; tick value labels near the dot are skipped; zero-overlap/zero-out-of-window audit is now a permanent render_test gate (3 langs x 6 cases x 9 hysteresis combos)
- feat(curve-image): friendlier legend — fixed 2x2 grid (curve / fixed / live dot / band preview) with bold active mode + summary line incl. R04/R05; X tick at AT=0 shows plain 0C; RU pair is Start/Stop heating (no more Idle/waiting wording), live pill is just the target number (target may drive inlet, outlet or room temp)
- perf(curve-image): feDropShadow raster filter removed (blurred text on phone GPUs when scaled down) — floating labels use a vector paint-order halo; system-ui font stack; threshold/summary type 14->15; pill widths measure cyrillic wider than latin so RU text no longer overflows
- chore(numbers): number entities stay uniform sliders (box-stepper experiment reverted — mixed rows looked inconsistent; exact phone input goes through number.set_value / Assist)
## 0.6.4 - 2026-09-08
- fix(switches): plain switches (1244/1247 silent-timer enable) had no optimistic state — UI went stale up to 300s (rare tier) after every toggle; same fix class as the 0.6.0 bit-switch optimistic state, with poll-caught-up base check
- refactor(time-split): TIME_SPLIT minute-slave pairs (1245->1246, 1248->1249) moved from hardcoded lists in 3 platforms to foxair_config.json markers.time_split, compiled into metadata (time_split_minute / time_split_slave); add a new composite by editing JSON only
- chore: 2020/2022 (EEV steps, read-only sensors) stay in popular_addrs — POPULAR only sets enabled-default for them, no behavior change
## 0.6.3 - 2026-09-08
- feat(normal-mode): P02/P03 (pump interval/run times), P10 (pump speed) and P11 (pump control temp diff) visible without expert mode (non_expert_addrs + popular_addrs)
- perf(modbus): batch span 45->100, gap 8->30 (foxair_config.json modbus.* consumed by coordinator) — first refresh drops from 16 to 7 serial bus round-trips on the EW11; dead-range split logic unchanged so 200-215/2029-2032 are never spanned
## 0.6.2 - 2026-09-08
- feat(normal-mode): expert tabs A/D/P/G/Z partially visible without expert mode — all setpoints and user-facing settings from the app's Common pages are now normal-mode: A antifreeze/limits (A04/A23/A27/A28/A31-A35), D defrost (D03/D17/D19/D24/D26), R full tab (R01-R07/R16/R17/R35/R70-R74), P pump (P01/P05/P06/P09), G disinfection (G01-G05), Z zone (Z01/Z03/Z05/Z08-Z10/Z14-Z17/Z19/Z20); config-driven via non_expert_addrs + popular_addrs (registry re-enables integration-disabled rows)
- feat(outputs): O load outputs (O01-O13, EEV O15/O17) routed to their own FoxAir Outputs [O] device and visible in normal mode (was expert-only main-device bits); 2019/2020/2022 block=O
## 0.6.1 - 2026-09-07
- fix(h22): H22 (Silent Mode) showed as an electric-chip icon and, when an alias_switch was configured, a duplicate switch entity appeared alongside the raw select — the alias_switch for 1030 is removed; the plain select (Silent-Modus aus/ein) is now the single H22 face in all modes with icon mdi:volume-off
- fix(h22): H22 was expert-only and excluded from normal-mode polling, leaving the alias switch state unknown; 1030 now polled in normal mode (non_expert_addrs) and ungated
- fix(h32): forced switching time (H32) was appearing deactivated in normal mode; now in popular_addrs so it is enabled by default, with registry migration that re-enables integration-disabled rows
- fix(r-setpoints): R01/R02/R03 (1157/1158/1159) moved from the main device to FoxAir — Setpoints [R] in normal and expert mode
- fix(registry): stale alias-switch uids (`*_silent_mode`) and switch translations/icons cleaned up

## 0.6.0 - 2026-09-07
- feat(bitfield): new binary_sensor platform expands every BITFIELD register with a bit_map into per-bit entities (95 total: S01 switch/SG contacts, O load outputs, ERR01-ERR09 faults, ERR = problem class, reserved bits skipped, unknown-until-polled never shown as off) — raw decimal sensors retired with registry cleanup
- feat/bitsplit: multi-bit R/W words declared in foxair_config.json (bit_split: kind button|switch|status + mask, compiled into metadata) instead of raw selects — 1016 gives defrost/boost buttons with read-modify-write; generic for future words, validated shape + translations
- feat(alias): alias_switch JSON format exposes a plain register as a normal-mode switch — H22 silent enable is one slider (switch.foxair_silent_mode) in both modes; 1016 bit1 proven manual-override flag (not live status), H22 select stays expert-only
- fix(silent): silent switch actually drives the pump now (was writing the 1016 status word while H22 governs) + optimistic state so the slider reacts instantly instead of waiting up to 5 min for the rare poll
- feat(s-device): S01 contacts moved to their own FoxAir Switches [S] sub-device (was main-device noise); new blocks.labels gate fails the build on unlabeled blocks
- feat(normal-mode): H05/H07/H18/H20/H21/H25/H28/H32/H37/H40 + H36 user settings visible without expert mode (H30/H43 excluded); config-driven popular_addrs enables them by default (H32 was appearing deactivated)
- fix(i18n): H07 is Display/Remote control (was Master/Slave, EN name even said Dry Contact); H25 unabbreviated + typo/inlet fixes (EN/DE/RU)
- fix(ha-deps): via_device replaced with via_device_id (registry lookup, removal 2027.8); registry scans use async_entries_for_config_entry (removal 2027.9); both fail the build if reintroduced
- chore: CHANGELOG bullets are - not |- (pipe opens a table row on GitHub/HACS); validate enforces pipe-free lines + top section == VERSION

## 0.5.10 - 2026-09-07
- fix(external-meter): `elec_source=external_meter` was offered in Options but unimplemented — `compute_electrical_power` returned None for anything but `foxair_register`, so electrical power + COP stayed unknown; now reads `external_meter_entity` state (kW auto-converted to W) with live refresh on meter changes via `async def` tracker
- fix(first-poll): first refresh was quick-tier only and entities are created once from first-poll data — all 28 medium addrs (compressor freq 2071-2073, fan speeds 2074-2076, EVI temps, energy counters) never got entities; first poll now includes medium + cheap non-expert rare
- fix(thread-safety): `lambda` in `async_track_state_change_event` ran in executor thread → "calls async_write_ha_state from a thread other than the event loop" warnings; replaced with `async def` handlers
- chore(hidden): humidity trio 2178-2180 (temp/humidity/dewpoint, always 0 — no physical sensor) hidden from UI + polling
- chore(gates): validate.py enforces elec_source parity, no-lambda state writes, first-poll tier coverage; new `tests/test_computed.py` (8 tests: sources, kW conversion, COP gates); AGENTS.md invariants recorded

## 0.5.9 - 2026-09-07
- fix(i18n): duplicate heatpump error showed raw key "alread_" instead of translated text — `already_configured` was only under `config.abort` but `config_flow.py` uses it as a form error (`errors["base"]`), so HA looked for it under `config.error` and found nothing → displayed the raw key. Moved it to `config.error` in all 4 files and localized: ru "Этот тепловой насос уже настроен — проверьте хост, порт и ID ведомого", de "Diese Wärmepumpe ist bereits konfiguriert — Host, Port und Slave-ID prüfen". Also fixed English-only `config.abort.already_configured` in ru/de, and English `Slave ID` label in ru.de reconfigure step. Added config section to `fix_translations.py` and validation guard in `validate.py` + test to catch future regressions.

## 0.5.7 - 2026-09-06
- fix(computed-sensors): implemented missing `compute_heating_power`, `compute_electrical_power`, `compute_cop` functions in new `computed.py` module — entities `foxair_heating_power`, `foxair_electrical_power`, `foxair_cop` now return valid values from device registers (2054, 2059, 2060, 2077) with fallback calculations instead of being grayed out (NameError)
- fix(manual-control-silent): removed `depends_on: 1030` from register 1016 (Manual Control / Silent Status) — entity is now always available as read-only status regardless of Silent Mode (H22/1030) setting; regenerated metadata via `build_metadata.py`
- feat(multi-pump): full support for multiple FoxAir/PHNIX heat pumps — config flow with Modbus probe + conflict detection (unique host:port:slave + unique prefix), `async_set_unique_id` per entry, reconfigure with conflict check, prefix-aware entity cleanup on rename, device names include `(slave N)`, views require `entry_id` query param, SVG/panel show pump picker when no `entry_id` provided, all platforms use `get_slave_id()` for device association

## 0.5.6 - 2026-09-03
- feat(enum-sensors): registry-driven enum sensors for value_map-based registers (2011, 2012, 2015, 2018) — native_value returns raw key, state translations provide localized labels, SensorDeviceClass.ENUM set dynamically in sensor.py
- feat(depends_on): conditional availability — entities with depends_on are unavailable (hidden) when their dependency register reads 0/off/false; affects number/select/switch/time/sensor platforms
- feat(depends_on): registry-driven — depends_on field added to foxair_metadata.json for 1017, 1153-1155, 2125, 2441-2443, 2449, 2892-2896, 2898-2899
- feat(depends_on): register-driven — depends_on field added to foxair_phnix_registers.json for 1017 (→1030), 1153-1155 (→1156)
- feat(depends_on): build_metadata.py propagates depends_on from register json into metadata json; all existing registers get depends_on: null
- chore: removed dedicated FoxHeatingCurveTargetSensor class + heating_curve.py import — sensor.foxair_2014 (After compensation) now serves as the live curve target when H36=On (registry-driven, supports depends_on)
- chore: const.py CORE_MAIN_ADDRS reordered (1030 removed) — 1030 now gated via depends_on on 1017
- chore: views.py heating curve panel docs updated to reference sensor.foxair_2014 instead of sensor.foxair_heating_curve_target
- chore: fix_translations.py generates GER→EN/RU state translations for enum sensors with value_map

## 0.5.5 - 2026-09-03
- fix(i18n): heating curve image always showed English — `translation_key` was prefix-dependent (`phnix_heating_curve` has no translations) and `has_entity_name=False` with hardcoded `Heating Curve` name bypassed translation; now stable `foxair_heating_curve` key, `has_entity_name=True`, computed sensors also use stable `foxair_*` keys, SVG translations reload on language change

## 0.5.4 - 2026-09-02
- fix: show firmware version as \"v3.3\" (not \"33.0\") — register 2104 now uses `format: firmware` in metadata to signal native_value formatting (major*10+minor -> vX.Y), no hardcoded address
## 0.5.3 - 2026-09-02
- feat(fw-gate): register 1334 (SG Ready modes 1/2), 1016 (manual defrost / silent flag / manual heat), and 1018 (power-off-memory autostart) are firmware-gated to Firmware >= 3.3. Firmware version is auto-detected from register 2104 (raw value = major*10+minor, e.g. 33 = v3.3); register 2104 is now polled on quick tier and exposed as `sensor.foxair_2104` (Main Software Version). On firmware < 3.3 (or when not yet detected), the three SG/feature registers are silently hidden from entity creation, polling, and writes; they appear automatically when the integration reloads after a firmware upgrade. `min_firmware` field added to `foxair_config.json` overrides + `foxair_metadata.json`, enforced in coordinator `_tier_addrs` (skip), `_validate_write` (block), and all platform `async_setup_entry` (skip creation) + `_cleanup_orphaned_entities` (remove stale)
- chore(lint): fix all ruff E701/E702/E401/E722/F401/F841 violations — expand one-liner `if x: return` / `try: stmt` / `else: stmt` / `class X: pass` into proper blocks and split semicolon-joined statements; remove unused imports/vars (`UpdateFailed`, `MODBUS_MAX_SPAN/GAP`, `QUICK_INTERVAL`, `DOMAIN` in number.py, `status` in sensor extra_state_attributes, `at` in views SvgView, `sys`/`urllib.request` in tools)
- chore(lint): replace remaining bare `except:` with `except Exception:` (vendor/heat_pump, gen_foxair_modbus, capture_final) — bare excepts swallow CancelledError under HA 2026

## 0.5.1 - 2026-09-02
- chore(code-review): replace bare `except:` with `except Exception:` across all runtime platforms (sensor/number/select/switch/time/image/views/heating_curve/diagnostics) — bare excepts swallow `KeyboardInterrupt`/`CancelledError` and mask real errors under HA 2026's stricter exception handling; remove duplicate `BAR_X10` key in number.py DTYPE_CLASS
## 0.5.0 - 2026-09-01
- feat(prefix): configurable entity prefix (`name_prefix` in config flow) — allows multiple FoxAir/PHNIX heat pumps without entity_id collisions; device names, entity IDs, translation keys, and unique IDs all derive from prefix (default: `foxair`)
- feat(timer): circulation pump 1326-1331 now time picker (TIME_DECIMAL HHMM 730→07:30) instead of 0-2359 slider; silent timer now 2×time + 2×switch (1245/1248 composite HH:MM via hour+minute pair, 1244/1247 as toggles) instead of 6 selects/sliders; new platform `switch` (SWITCH dtype) + types TIME_DECIMAL/TIME_SPLIT
- fix(i18n): strip CODE prefix from register names (H42/D30/T35) — source of double prefix `H42: H42 ...` in de translation

## 0.4.45 - 2026-09-01
- fix(tooling): parse_range gate `< 500` missed exact-bound values (0 bis 500) — now `<=` with per-type limits; E03/E07/E08/E10/E14/E17 and T 2020/2022 now derive min/max from description instead of fallback

## 0.4.43 - 2026-09-01
- fix(F): F18/F19/F23 were DIGI1 select (0..1) showing "unknown" for raw 220/200/830 rpm — now RPM 10..1300 with number platform; F28/F29 now °C (were temp without unit)
- fix(tooling): build_metadata parse_range now handles RPM/WATT 10..1300 / 50..1000 without mis-parsing KG timer note 1281–1325; F18/F19/F23/F25/F26 now derive correct min/max

## 0.4.42 - 2026-09-01
- fix(i18n): move heating_curve image labels under `state` (hassfest only allows name/state/state_attributes/unit_of_measurement under entity.image — top-level axis_x/legend_* failed `Invalid strings.json` validation). SVG loader now unwraps `state.*` prefix, 3 languages updated.

## 0.4.41 - 2026-09-01
- fix(i18n): H32 force-switch time now MINUTES (0-180 min, was DIGI1 select showing unknown), H42/D30 pan-heater threshold/delay now correctly translated en/de/ru, all Compressor C01-C12 and E/G/P/T pump/diagnostics now translated in ru (166 missing), en German residue fixed
- feat(tools): validate.py now enforces full translation coverage — every visible register must have foxair_<addr> in en/de/ru with CODE: prefix, ru must contain Cyrillic and differ from en, en must not contain German residue, poll_tier must be quick/medium/rare; catches H32/H42/D30/C regressions automatically

## 0.4.40 - 2026-09-01
- chore: version bump

## 0.4.39 - 2026-09-01
- fix(hoas): eliminate HOAS error/warning spam — three root causes:
  - fix(const): lazy-load foxair_config.json off event loop (blocking-call warning)
  - fix(device): pre-create main device before sub-devices (via_device warning)
  - fix(poll): downgrade transient Modbus drops to DEBUG + filter duplicate pymodbus ERROR

## 0.4.38
- fix(coordinator): "Разрешить разморозку" (Allow defrost, reg 1014) and Silent Mode On/Off (H22, reg 1030) showed "unknown" on device page after HA restart — these are binary value_map selects (DIGI1, options disabled/enabled) on the main device with `poll_tier: rare` (300/600s), so the first rare poll fires ~90s after startup; before that `coordinator.data[1014]` is empty and `select.current_option()` returns None → state renders as "unknown". Fix: the coordinator's first poll (startup catch-up) now always includes `CORE_MAIN_ADDRS` (1011/1012/1014/1030/...etc.) regardless of tier, so core control registers are populated immediately — they keep their rare tier for ongoing polling (no bus overhead). This is NOT an expert-mode issue — `requires_expert` was already false for both. Also corrected the DIGI1 generic fallback range from (0-5) to (0-1) in build_metadata.py (DIGI1 with value_map is binary; 0-5 was wrong and only affected non-value_map RAW fallback).

## 0.4.37
- fix(timer): TIMER_BITPAIR day-of-week bitmask (KG13-KG60, addrs 1268-1270) now uses select entity with named day options ('off', 'mon', 'tue', 'weekdays_mon_fri', 'weekends_sat_sun', 'every_day_mon_sun', etc.) instead of confusing 0/1 selects. The select entity decodes the low byte of the 16-bit register and writes the selected byte to both timer slots. Fixed entity category logic in select.py to match number.py — safe-risk entities with tab codes are now visible by default.

## 0.4.36
- feat(timer): KG timer start/stop (KG1-KG12 / addrs 1256-1267) now use HA `time` entity platform instead of rendering as boolean/select. New `time.py` platform converts TIME_HHMM registers (HH high-byte / MM low-byte) to proper `datetime.time` with native Lovelace time picker UI. Added `time` to `PLATFORMS` in `__init__.py`, excluded `time` platform entities from `sensor.py` to prevent duplication, and added `foxair_time_` prefix to `_cleanup_orphaned_entities`. Translations added to `strings.json` + `en/de/ru.json`.|
## 0.4.35
- fix(data): hide display-firmware / unusable addresses that rendered as unbounded sliders showing bare "0" — added hidden ranges `[1015, 1015]` (Sprachauswahl / language selection, unknown value map), `[1017, 1017]` (Logo-Auswahl / logo selection, unknown value map), `[1025, 1026]` (H38/H39 display-firmware language/logo codes, value map unknown), `[1078, 1079]` (ASM Zone2 compensation params), `[1348, 1352]` (C13-E21 display-firmware parameters not visible in app) to `foxair_config.json`. Address 1016 (Silent Status bitfield) also stays hidden — the proper Silent Mode On/Off toggle is addr 1030 (H22) which is now exposed in normal mode.
- fix(data): add min/max ranges for remaining editable number entities that lacked them — `1335` SG sleep time 0-180min, `1036` indoor unit type 0-3, `1061` fan power curve 0-2000rpm, `1204` main pump power 0-500W, `1326-1331` circulation timer HHMM 0-2359, `1332/1333` timer bitmasks 0-65535. All formerly rendered as unbounded sliders (no min/max).
- feat(data): make Silent Mode toggle (H22 / addr 1030) visible in normal mode (not expert-only) by adding it to `CORE_NON_EXPERT_ADDRS` in `build_metadata.py` — already a proper On/Off select with value_map, was hidden behind expert gate despite being a user-facing control.
## 0.4.34
- refactor(image): legend helper `_legend_item` now draws both marker and text label internally, eliminating fragile external text-offset math (was `x - label_w - 30`, now computed inside the helper from `SWATCH_W`/`LEGEND_GAP`/`LEGEND_ITEM_GAP` constants). Marker-to-text gap fixed to 1px, inter-item spacing 30px. Separator bar between line-swatch and dot-marker groups preserved. render_test.py now asserts exact 1px gap and marker types (line vs dot).
## 0.4.33
- fix(coordinator): H36 AT-compensation select (reg 1236) write blocked with "out of range [1.0, 6.0]" — switching from Curve to Fixed mode failed. Root cause: `_validate_write` applied numeric min/max range checking to select entities (value_map-driven enum 0/1), which should not be range-gated. Fix: select/time platforms now skip the min/max range check entirely (they validate as Modbus words only). This also fixes the same latent bug for 7 other selects with min>0 (1020, 1024, 1032, 1041, 1046, 1069, 1236).
- fix(data): `build_metadata.py` `parse_range` regex used `..` (any-two-chars) instead of `\.\.` (literal dots), causing false range matches on register-number-bearing descriptions — e.g. "Register 1236 = H36" parsed as range [1, 6]. This corrupted min/max for 107 addresses, silently truncating number-entity sliders (e.g. 1039 Frostschutzdiff was 0-1°C instead of 0-50°C; time HHMM entities 0-3 instead of 0-23; zone temps 0-2 instead of -30..60). Fix: regex now uses `\.\.` for literal two-dot separators. Regenerated `foxair_metadata.json` (279 entries changed across 107 addresses).
## 0.4.31
- fix(image): heating curve SVG regression — restored axis tick dots at -30/-20/-10/0/10/20 (were removed in the 0.4.27 rewrite leaving only labels), fixed live-AT-label overlap with the reference cross at AT=0 and the after-compensation label (now clamped to left of dot with adaptive left/right placement), and eliminated legend right-summary collision by switching from right-aligned overflow-prone layout to a two-row legend (swatch+labels on top row, compact summary left-aligned on bottom row) with actual width estimation instead of `len()*7` heuristic.
## 0.4.30
- feat(privacy/safety): permanently hide reserved/system addrs — new `hidden` flag per register in `foxair_metadata.json`, ranges configured in `foxair_config.json` `hidden`. Covers protocol block headers (auto via type=BLOCK), `Reserviert`/block-header Reserve words, WiFi barcode/PHNIX ProductKey (200-215, 1001-1008), system clock (1250-1255), factory-test ASM (1361-1380), System-2/leftover ASM orphans, internal status & firmware info (2033-2149), service/OTA/board addrs (50000+). 193 registers hidden; expert view 591→398; normal mode unchanged. Hidden addrs are never created as entities (sensor/number/select), never polled (coordinator), writes are rejected, and `_cleanup_orphaned_entities` removes them from the registry in BOTH modes (previously skipped when expert=on).
- fix(modbus): write flush no longer opens a second TCP client to the EW11 — `_do_flush()` reused a fresh `AsyncModbusTcpClient` while the poll connection was live; the single-socket gateway merges both streams → `transaction_id=37 but got id=1, Skipping` / `Repeating...` frame corruption after every UI write. Writes now go through the shared poll connection under `self._lock` with 0.25 s EW11 pacing.
- fix(coordinator): dead-range filter compared str keys against int set (`k not in dead_addrs` never matched) → addr 200-215 ProductKey block was polled in expert mode → `No response received after 3 retries`. Now `int(k)`; plus poll loop aborts remaining batches on a connection-level failure and forces reconnect next cycle instead of storming a dead socket.

## 0.4.29
- feat(devices): nicer names for the split T devices — renamed to `FoxAir — Live [T_Live]` and `FoxAir — Diagnostic [T_Diagnostic]` (dropped the redundant "Diagnostics/" prefix from the device labels).

## 0.4.28
- feat(devices): split T Diagnostics/Live into two devices — Live (always visible, default) and Diagnostic (expert-only). Live device contains operational registers (temps, pressure, power, COP, flow, compressor freq, voltages, currents, fan speeds, energy counters); Diagnostic device contains ASM-derived values (T-Diag1-3), EVI temps (T10/T11), max driver frequency (T32), and secondary/duplicate paths (2136-2138). Diagnostic registers now have `requires_expert: true` and route to device `FoxAir — Diagnostics/Diagnostic [T_Diagnostic]` via `tab` field in metadata. Live registers route to `FoxAir — Diagnostics/Live [T_Live]`.

## 0.4.27
- fix(climate): H36 AT-compensation enable (reg 1236) was treated as expert-only (block H in EXPERT_BLOCKS), so it was never polled in non-expert mode — `control_mode` always returned "fixed" even when set to "curve". Now 1236 is in CORE_NON_EXPERT_ADDRS, polled quick-tier, and the select entity is created/visible without expert mode.
- fix(views): heating curve SVG legend no longer overlaps the plot — moved to a dedicated bottom strip with a dark background box, repositioned band/fixed-line/dot labels to the left side of the curve, expanded canvas from 800x400 to 800x460.
## 0.4.25
- refactor: introduce `foxair_config.json` as single source of truth for blocks, data types, dead ranges, functional markers, and per-register overrides — consumed by `build_metadata.py`, `const.py`, `coordinator.py`, `climate.py`, `heating_curve.py`, `sensor.py`, `views.py`, `diagnostics.py`; replaces ~60 hardcoded address constants and ~230 lines of duplicated tables in const.py/build_metadata.py.
- refactor(coordinator): DEAD_RANGES now loaded from config; `dead_ranges` config key drives batch splitting (200-215, 2029-2032) — same behavior, tunable without code changes.
- refactor(climate): replace magic address 1011/1012/1158/1159/2014/2048 with `coord.marker()` accessors (`status.power`, `status.mode`, `setpoints.heating/cooling_target`, `heat_curve.live_target`, `heat_curve.at_sensor`).
- refactor(heating_curve): use `heat_curve` marker for slope/offset/AT-sensor instead of hardcoded 1234/1235/2048.
- refactor(views/diagnostics): heating curve panel and diagnostics use marker resolution for curve addresses.
- refactor(const): DTYPE_SPEC, BLOCK_SHORT, EXPERT_BLOCKS, BLOCK_ORDER, poll intervals, modbus limits, CORE_MAIN_ADDRS all derived from foxair_config.json at import time.
- chore: bump version.

## 0.4.24
- fix(select): eliminate blocking file read in `load_value_map` — `select.py` re-read the 5770-line register JSON synchronously in `FoxSelect.__init__`, which HA 2026.8+'s blocking-call detector flagged, causing select entities (SG01 etc.) to fail setup and show "unknown". Now uses coordinator's already-async-loaded `_regmap`.
- fix(coordinator): split Modbus batches around dead/unreadable register ranges (200-215, 2029-2032) — previously read(2011, 31) spanned write-only T-Diag5-8 registers, and the EW11 bridge corrupted the batch response ("No response after 3 retries"). Now splits into non-spanning sub-batches.
- fix(metadata): mark T-Diag5-8 (2029-2032, write-only FC16) as `risk: blocked` and remove from `T_MEDIUM` poll tier in `build_metadata.py` so they are never polled.

## 0.4.23
- fix(i18n): lowercase translation keys (`foxair_s_s02`..`s10`) — HA rejects uppercase in keys
- fix(vendor): correct register 1131 comment `# E01 DIGI1` (was wrong `# E17`)
- chore(docs): remove stale v0.3 archive, fix `max_span`/`max_gap` in DEBUG.md, sync ROADMAP to 0.4.22

## 0.4.22
- fix(sensor): `NameError: name 'code' is not defined` in `_sensor_key` — 0.4.20 removed the `code = ...` assignment but kept `entity_sort_key(addr, code, block)`, so the whole sensor platform failed to set up (all ~170 sensors incl. every `T` Diagnostics entity were missing; only legacy `modbus`-platform sensors remained). Restored the assignment.

## 0.4.21
- fix(i18n): de-dup `CODE: CODE ...` double prefix (`H42: H42 Einschalt...`, `D30: D30 ...`) and add missing `T-Diag`/`H30`/`Z08`/`E03-*` prefixes — all `strings.json`/`en`/`de`/`ru` now strictly `CODE: Name` like `modbus/tabs.txt` for strong friendly-name sort; no `entity_id` change (stable).
- fix(devices): validate `T`/`O`/`S`/`ERR` still create `FoxAir — Diagnostics/Live [T]` etc via `device_for_addr` — `T`/`O` missing on the test HA host was `modbus` yaml overlap, `ha-foxair` `T` now 54 `quick+medium` polled and shown.

## 0.4.20
- fix(order): revert `0.4.19` `entity_id` (`object_id`) to `0.4.18` — keep `entity_id` stable (`dont change entity names`), only friendly names control order.
- feat(order): friendly names now `CODE: Name` prefix (`H01: Auto start`, `T02: Outlet...`) exactly like `modbus/tabs.txt` — alphabetical by friendly name == `H→A→F→D→E→R→P→G→C→Z→O→S→T` strong order; `sensor`/`number`/`select` still `sorted(..., key=entity_sort_key)` for creation order.

## 0.4.19
- feat(order): strong `entity_id` order via `entity_object_id` — `sensor`/`number`/`select` now `foxair_{block:02d}_{code:03d}_{code}_{addr:05d}` lexically == `modbus/tabs.txt` (handles `E03-1` after `E19`, `Z→O→S→T` vs alphabetical, `H→A` etc) — reinstall (delete+add) recreates `entity_id`s in strict tab order; friendly names unchanged (`Name [CODE]` suffix).

## 0.4.18
- feat(order): strict `tabs.txt` order `H→A→F→D→E→R→P→G→C→Z→O→S→T` — `BLOCK_SHORT`/`APP_TAB_TITLES` reordered, `TABS_CODE_ORDER[232]` + `entity_sort_key` in `const.py`; `sensor/number/select` now `sorted(..., key=entity_sort_key)` instead of random dict order — each menu and each entity in required order, fixes hoas random order. `FoxAir_Control` main table now also `code_sort_key` + `_register_sort_key` sorted by tabs order not numeric.
- fix(devices): `2046 T02`/`2048 T04` removed from `CORE_MAIN_ADDRS` — all `T` now strictly under device `FoxAir — Diagnostics/Live [T]` (was 2 addrs forced to MAIN for curve convenience, now 1:1 with `tabs.txt`).

## 0.4.17
- fix(ci): `entity.climate.foxair_climate.state.hvac_mode` object → flat `state.off/heat` strings (hassfest `value should be a string`).

## 0.4.16
- fix(devices): add `O` (Outputs) and `S` (Switches) per `modbus/tabs.txt` — `2034` and future `O/S` addrs no longer fall back to main device; matches `H/A/F/D/E/C/R/T/Z/G/P` + `SG/KG` layout.

## 0.4.15
- fix(H36): `1236` AT-Kompensation `1-6` → `0-1` (Nein/Ja) — `select 1236` from fixed (`0`) was rejected as out of range; same for `1046 H37`. Both now `0-1` in `foxair_metadata.json` (proven via `foxair_phnix_registers.json` value_map).

## 0.4.14
- fix(validate): allow `select`/`time`/`SG`/`Timer` without `min/max` (79 addrs had `missing limits` — e.g. `SG01`, `KG*`, `TIMER_MODE`, `TIME_HHMM`) — now permits `value_map`/`safe RAW 0-65535` instead of blocking (keeps `dangerous` RAW block).

## 0.4.13
- fix(climate): preset `Cooling` failed "1012 missing limits" — metadata has no min/max for 1012; add hard limits `1011 0-1`, `1012 0-4` bypass in `_validate_write` (also fixes `1011+1012` batch).

## 0.4.12
- fix(i18n): climate `Off/On` (`Выкл/Вкл`, `Aus/Ein`) — flat `state.off/heat` + nested `state.hvac_mode` for HA 2026.8 (was only nested, still showed "Обогрев"). Clear browser cache / reload translations after update.

## 0.4.11
- fix(climate): `hvac_modes` now shows **Off/On** (was Off/Heating) via `state.hvac_mode heat→On` translations (en/de/ru); `Off` is pure `1011=0`.
- fix(climate): presets (Heating/Cooling/…+Hot Water) via single `FC16 1011+1012` batched write — no "conflict with registry" when switching to cooling while Off.
- feat(core): 3s debounced write coalescer in coordinator (`async_write_many`) — rapid `1011+1012` / number/select changes merge into one `FC16` per contiguous block (e.g. `1011+1012` = one call), restores EW11 calm.

## 0.4.10
- fix(modbus): revert transport `modbus_connection` → `pymodbus AsyncModbusTcpClient` for polling — EW11 `extra data`/`transaction_id mismatch` makes `modbus_connection` drop `1011×2`/`2029×45` even with `message_spacing 0.22` (proven live: `pymodbus` 1011×45 ok, `modbus_connection` fail). Keep `0.22s` gap between batches (as 0.3) and tiered `poll_tier` (quick 30s 75 regs / medium 120s 42 regs / rare 300s/600s via `foxair_metadata.json`) with `pymodbus`. Config flow probe also reverted to simple `connect()` (was `read 1011,1`).

## 0.4.9
- fix(modbus): restore EW11 half-duplex gap `message_spacing=0.22s` (was 0) in `ModbusConnection` for both poll and config_flow probe — fixes `transaction_id mismatch` / `Repeating` / `No response` on EW11 that caused `1011×65` then `2029×45` failures after 0.4.0 (0.3 had `sleep 0.22` between POLL_BLOCKS).

## 0.4.8
- fix(poll): swap rare intervals — less data when non-expert → 300s (10×30s), more data when expert (352 rare) → 600s (20×30s) to keep bus calm (was vice versa 300s expert / skip non-expert).

## 0.4.7
- feat(poll): 3-tier polling (quick 30s / medium 120s / rare 300s) — 75 quick (R setpoints 1157-1243 + 1011/1012 power/mode + 1234-1236 curve + T primary 2045/2046/AT/flow/power/COP 2054/2059/2060/2077 + 2013/2014 curve) / 42 medium (T secondary EVI/pressures/fan + Z targets + P10 + KWH) / 352 rare (H/A/C/F/D/E/Z/G/P/SG/KG/ERR) — `poll_tier` in `foxair_metadata.json` for easy tuning, expert `rare` only if `enable_expert` (saves ~18 batches when off). First poll quick+medium only (117 regs, 13 batches) to avoid EW11 overload; write stays optimistic 0.35s + verify.
- fix: `max_span 45` kept (65→45 in 0.4.6) + tiered cuts avg bus from ~31 batches/30s to ~8/30s (quick) + 5/120s + 18/300s.

## 0.4.6
- fix(modbus): EW11 gateway drops large reads — `read_holding_registers(1011,65)` → `Modbus Error: No response` then `1346,13` transaction_id mismatch (your log). `max_span 65→45, max_gap 12→8` (live tested EW11-host:8899: 65/60 fail, 55/45/30 ok). Reduces per-request words and fragmentation; pooled reads now align with pre-0.4 `POLL_BLOCKS` 45-60 sizes.

## 0.4.5
- fix(config_flow): connectivity `cannot_connect` after 0.4 migration — Modbus read timeout 3s→5s + TCP fallback (raw `open_connection`) restoring pre-0.4 `connect()` behavior; fixes false negatives when gateway accepts TCP but register 1011 read races
- fix(config_flow): slave ID (and port) were slider due to `vol.Range` — now plain `int` number box with manual 1-247 / 1-65535 validation; shows `Slave ID = 1` as expected
- fix(i18n): restore `enable_expert` friendly text in setup (was raw `enable_expert` key) — add `config.user.data.enable_expert` + `config.user.description {warn}` + `config.error.cannot_connect/need_ack` in strings/en/de/ru (EN/DE/RU localized); options `need_ack` also localized

## 0.4.4
- chore(repo): audit and clean leftovers — update README/docs to 0.4.3, archive v0.3 reviews, validate tools, update data/README
  - README 0.4.3 (591 regs, pooled reads, humidity/energy, vendor, curve panel, HA ≥2026.3) replacing outdated 0.4 roadmap blurb
  - docs/ROADMAP 0.4.3 current + 0.5 plan (HA 2026.9 shared bus)
  - archive `ARCHITECTURE_REVIEW.md`/`SECURITY_REVIEW.md` v0.3 → `docs/archive/*_v0.3.md` + archive README (outdated POLL_BLOCKS/573 counts)
  - tools kept: `build_metadata`+`gen_foxair_modbus` core, `fix_translations` maintenance — added `tools/README.md` with run command; `modbus/tabs.txt` header; `data/README` 591 table; `hacs.json` 2024.1→2026.3, `info.md` expanded; `icons.json`+`brand/` duplication kept intentionally (HACS vs HA runtime)

## 0.4.3
- chore(i18n): reorder translations by numeric key (2127→2136→2178→50043→50500) — fixes 50043-50512 inserted between 2128 and 2136; sort all entity domains (sensor/number/select) numerically, non-numeric (cop etc) after; update fix_translations generator to sort on save

## 0.4.2
- i18n: validate & fix translations — English default everywhere, no German leak
  - added 18 missing sensors (2178-2180 humidity/dewpoint, 50043-50512 C37B/C544, productkey 200-215 updated) + 3 computed (heating_power/electrical_power/cop) to strings.json; strings↔en now 1:1 (595 sensor, 231 number, 86 select) with English default
  - fixed German leak in en: Block Header Packet 3-8 (1181-1190,1271-1278,1361-1368,1451-1458,1547-1548,2001-2008,2091-2098) were still German; also 50501-50512 Hardwarecode etc; 2125-2128 & 2136-2138 outdated candidate/Reserved now DHW energy & T04/power
  - de/ru completeness: 0 missing keys vs en; de German, ru Russian (Cyrillic) for popular, English fallback for diagnostics as before; switch foxair_power added to all
  - edge: de/ru block headers now correct (German vs English fallback for ru diagnostics), all select states verified

## 0.4.1
- sync: registers/knowledge from FoxAir_Control 0.2.62 (up to 5607b5a) — 18 new, 300+ corrections
  - new read-only diagnostics: humidity sensor 2178 (°C), relative humidity 2179 (% rF), dewpoint 2180 (°C); DHW energy 32-bit counters 2125-2128 (electric/thermal high/low); T04 second path 2136, WP power 2137/2138 without booster
  - corrected: 2057 AC Input Current, 2071 compressor setpoint freq (2072 is actual), 2109 internal status, 2125-2128 naming, 2136-2138 vs placeholder
  - relabeled: 200-215 from BLOCK to PHNIX/Aliyun ProductKey ASCII (privacy — excluded from HA poll, not polled), 50500-50512 C544 board info + 50043-50044 C37B OTA status (excluded from poll — direct Modbus only), SG Ready 1334 virtual mode 8801 documented in knowledge (10-min hold)
  - cleanup: removed empty `tab:""` (256 entries) and per-code `tab:"H"/"A"` noise, fixed WiFi barcode serial WF2210250475→WF2403150123 in knowledge, sensor DTYPE for U16/ASCII
- vendor: foxair_modbus regenerated 469 fields (+3 humidity, product/service ranges excluded from poll), metadata 574→591 entries, diagnostics group for new T sensors

## 0.4.0
- feat(modbus): migrate to pip `modbus-connection` model via vendored `foxair-modbus` (HA ≥2026.3). Own `ModbusConnection(ModbusTcpParams)` via `modbus_connection.pymodbus` — no 2026.9 required.
- feat(lib): new standalone `foxair-modbus` vendor — single source from `foxair_phnix_registers.json`, 466 `Component` fields (`gauge`/`integer`), pooled reads via `max_span=65`/`max_gap=12` (one per space vs 12 `POLL_BLOCKS`).
- perf: pooled reads (fewer Modbus round-trips, lower bridge load) via `Component.async_update()`.
- refactor: coordinator owns `ModbusUnit` (not `AsyncModbusTcpClient`), drops manual `POLL_BLOCKS`/`scaled()`/`_lock` connect logic (~40% slimmer); config_flow probes via owned `ModbusConnection`; `__init__.py` lifecycle `await conn.close()` on unload.
- fix: retains 0.3.45 500 fix + 0.3.46 climate On/Off + i18n.
- note: v0.5 will switch to HA-bundled `modbus-connection` and require 2026.9, dropping pip install.

## 0.3.46
- fix(climate): hvac is now pure On/Off — `hvac_modes=[Off, Heat]` where Heat means On (1011=1, 1012 kept). Presets are the 4 DHW combos: `Heating` (1), `Cooling` (2), `Heating + Hot Water` (3), `Cooling + Hot Water` (4). `Hot Water only` (0) is legacy read-only mapped to Heating+Hot Water and not selectable. `async_set_hvac_mode` Off writes 1011=0, On writes 1011=1 (0->defaults to Heating). `async_set_preset_mode` powers on and writes 1012. No more Heating-vs-Cooling conflict between mode and preset.
- fix(i18n): add missing `elec_source`/`external_meter_entity`/`v_gain`/`v_offset`/`i_gain`/`i_offset` translations to `en`/`ru`/`de` so Options shows friendly labels instead of raw `elec_source`.

## 0.3.45
- fix(config_flow): fix 500 on Options flow — HA cannot convert `vol.Any(In(...), "")` to UI schema. Reverted to plain `vol.In` / `vol.Coerce(float)` validators (all power fields stay `Optional` with defaults) so enabling Expert with just the ack works and the form loads.

## 0.3.44
- fix(config_flow): COP calibration no longer blocks Expert mode — all power fields (`elec_source`, `external_meter_entity`, `v_gain`/`v_offset`/`i_gain`/`i_offset`) are now truly optional with permissive validators (`vol.Any` + empty-string allowed) and empty values keep existing/defaults. `expert_ack` is Optional, `elec_source` defaults to `foxair_register` (no calibration). Enabling expert with just the ack now succeeds.
- i18n: added missing options strings for the 6 power fields so they show as optional in the UI.

## 0.3.43
- fix(climate): On/Off is now a proper climate mode (`hvac_modes=[Off, Heat, Cool]` via reg 1011) instead of a separate boolean switch. `switch.foxair_power` removed from PLATFORMS — power is controlled via the climate card. `async_set_hvac_mode` now writes 1011 for Off and 1011+1012 (preserving DHW bit) for Heat/Cool.
- fix(climate): preset friendly names — `Hot Water only`, `Heating`, `Heating + Hot Water`, `Cooling`, `Cooling + Hot Water` (raw 0..4). Display, attributes and setters all use the same names.
- fix(config_flow): COP calibration no longer mandatory for Expert mode — `elec_source` is now `Optional` (defaults to `foxair_register`, no calibration). All COP fields keep defaults and existing options are merged, not discarded, when expert is toggled.

## 0.3.42
- fix: removed the phantom `computed` platform that broke integration load ("Setup failed for 'computed': Integration not found"). The heating-power / electrical-power / COP sensors now live on the standard `sensor` platform (moved into sensor.py). `computed.py` deleted.
- note: `foxair_heating_power` / `foxair_electrical_power` / `foxair_cop` keep the same unique_ids as the old YAML template sensors — once the old modbus/template block is removed from configuration.yaml the new integration versions take over the same entity_ids (continuous InfluxDB history). Until then the old template sensors win the duplicate-id.

## 0.3.41
- fix(climate): AT-compensation target now reads the heat pump's own computed curve target (reg 2014, "Temperaturwert nach Wetterkompensation") — exact parity with the vendor app (was off by a constant ~0.8°C from the linear offset/slope recompute). Formula retained as fallback.
- fix(climate): separated On/Off from the mode selector. The climate card is now purely the operation-mode selector (Heat / Cool / HeatCool + DHW presets); power On/Off lives exclusively on the separate `switch.foxair_power` (reg 1011). Setting a mode no longer toggles power.

## 0.3.40
- feat: computed (derived) sensors — `foxair_heating_power`, `foxair_electrical_power`, `foxair_cop`.
  - Heating power = (flow/3600)·ρ·cp·ΔT from registers 2077/2045/2046, with an EMA flow smoother + "hold-last-good" guard for the flaky water-flow sensor and forced zero when the compressor is off.
  - Electrical-power source for COP is configurable in Options: FoxAir Unit Power register 2054 (default, accurate, no calibration), V×A (2062×2057) with tunable gain/offset, or an external HA power-meter entity.
  - COP = heating_power / electrical_power, guarded against standby/garbage values.

## 0.3.39
- feat: optimistic UI updates for toggles/mode changes — Power switch (1011), climate hvac_mode, and climate preset_mode now flip instantly on tap instead of waiting for the Modbus round-trip. Failed writes roll back; coordinator read-back/poll reconciles to the real device value.

## 0.3.38
- feat: separate Power switch (switch.foxair_power, reg 1011) so On/Off is no longer bundled into the climate mode selector.
- fix(climate): target temperature is now shown in AT-compensation (weather-curve) mode — pinned to the live curve value (offset − slope·AT) with min==max so the slider is visible but locked (target is derived, not directly settable). Fixed setpoint still editable in fixed mode.

## 0.3.37
- fix(climate): in AT-compensation (weather-curve) mode (H36 / reg 1236 = 1) the climate card now shows the computed curve target (offset − slope·AT, reg 2048) instead of the fixed setpoint register. The target-temperature slider is hidden in curve mode (PRESET_MODE stays to switch modes); setting temp directly in curve mode is rejected with a hint to tune slope/offset. Fixed setpoint still shown only in fixed mode.

## 0.3.36
- fix: add repository-root `brand/` directory (icon.png + @2x, logo) so the HACS store card shows the integration icon. The inner `custom_components/foxair/brand/` feeds HA's local /api/brands; HACS store listing needs the root-level `brand/` (see HACS issue #5171).

## 0.3.35
- feat: optimistic UI updates for number + select writes — slider/mode shows the new value instantly on release instead of waiting for the Modbus round-trip (can be ~1-2s). Failed writes roll back; coordinator read-back/poll reconciles to the real device value.

## 0.3.34
- feat: heating-curve image — labelled data points every 10 °C (−30,−20,−10,0,10,20) showing the flow value on the curve. AT=0 already covered by the anchor cross; right-edge label kept inside the plot.

## 0.3.33
- fix: slope (1234) slider range now 0..3.5 (was 0..100 — raw DIGI5 range shown unscaled). Added RANGE_OVERRIDES in build_metadata; DIGI5 generic fallback corrected to displayed 0..10.

## 0.3.32
- feat: heating-curve image — add reference cross at design point (AT=0 → flow=offset), so it's clear the curve is anchored at 0 °C outside = offset flow. Dashed vertical (AT=0) + horizontal (offset) lines, labeled dot, and the AT=0 x-axis tick now reads "0°→37°".

## 0.3.31
- fix: heating-curve formula — reference point is AT = 0, not AT = 20. Correct formula `flow(AT) = offset - slope·AT` (offset = flow at 0 °C outside temp). Previous `offset + slope·(20-AT)` drew the line ~6 °C too high. Verified against reference points -30:46 … 20:31.

## 0.3.30
- fix: add `mdi:heat-pump` icon fallback on all entities (climate/sensor/number/select) so they render an icon even if `brand/` PNG is unavailable (manifest `icon` key stays removed — invalid in HA schema, breaks CI)

## 0.3.29
- fix: remove invalid `icon` key from manifest.json (HA manifest schema rejects it; CI "Invalid manifest" error). In-HA icon is served from `brand/`; HACS card icon remains a known HACS limitation (issue #5171)

## 0.3.28
- feat: offer "Enable expert mode" boolean during first integration setup (config flow) and carry it into entry options so advanced/dangerous parameters are exposed immediately; also available in Options

## 0.3.27
- fix: restore heating-curve controls on main device — 1234 (slope), 1235 (offset), 1236 (H36 fixed/AT-compensation) and R02/R10/R11 (target/min/max water temp) are now `safe` and not expert-gated, so they appear without enabling expert mode (regression from expert-gate added after 0.3.9)

## 0.3.26
- fix: HACS store icon — add `"icon": "mdi:heat-pump"` to manifest.json (HACS reads manifest icon for the repository card); remove ineffective `/foxair/brand` static-path registration (HA 2026.3 serves brand/ PNGs automatically via local brands API)

## 0.3.25
- fix: heating curve image now always draws a line — AT-compensation curve (blue, clamped to R10/R11) when H36=1, constant line at R02 (amber) when H36=0, faint curve preview in fixed mode; slope normalized and offset respected; standalone SVG view aligned

## 0.3.24
- fix: align register tab assignments with official app split (H/A/F/D/E/R/P/G/C/Z/O/S/T); added authoritative `modbus/tabs.txt` from official app docs; regenerated `foxair_metadata.json` so device pages and entity grouping match official UI

## 0.3.23
- fix: serve local brand assets from integration via `/foxair/brand` so device icon/logo load even if HACS frontend resource cache or CDN brand lookup fails

## 0.3.22
- fix: heating curve image renders as sharp SVG instead of raster PNG; redraws only when curve values change (slope/offset/mode/AT/fixed/after-comp/R10/R11) and shows a placeholder when data is missing

## 0.3.21
- fix: improve register grouping to match official app tab split (H/A/F/D/E/R/P/G/C/Z/O/S/T) — entities now organized by app tabs instead of legacy block-only grouping; metadata and device names updated accordingly

## 0.3.20
- fix: image curve now -30..+20 step 10° (was -20..+20), minor grid 5° retained. Curve drawn -30..+20 with 0.5° smoothness. Fixed R02 dashed now only when H36=0 (fixed mode); in curve mode (H36=1) only blue curve shows per user report 'you draw only fixed while mode = curve'.

## 0.3.19
- fix: revert 0.3.18 light theme — bad photo match. Restore dark #0f172a 1200×720 with muted blue 96,165,250, dark fill, dark label boxes. Keep larger size so device page shows not icon but bigger image near slope/offset (crisp when expanded).

## 0.3.18
- feat: light-theme 1200×720 heating curve image — white bg, grey major/minor grid, blue 4px curve with light-blue fill, orange dashed fixed R02, red live dot with halo+label box, larger fonts via DejaVuSans, crisp on device page near slope/offset controls.

## 0.3.17
- feat: fast write cycle — after FC16, 350ms single-register read-back on ephemeral client patches coordinator.data + async_update_listeners (≈0.8s UI update) instead of waiting 30s full poll. Background full refresh still scheduled.

## 0.3.16
- fix: slope write still reverting after FC16 — use ephemeral write client (poll client polluted by Elfin broadcast extra data) + 600ms post-write refresh. Live-tested 0.22s gap reduces but not eliminates desync; write isolation fixes persistence.

## 0.3.14
- fix: slope/offset writes not persisting — switch FC06 write_register to FC16 write_registers (FoxAir_Control core uses FC16 build_write_frame) + 120ms inter-block poll delay to fix Elfin EW11 transaction_id desync (read stale / pdu without request)

## 0.3.13
- feat: image.foxair_heating_curve on FoxAir Heat Pump device — live heating curve PNG via PIL (no YAML/Lovelace) — AT vs Flow, slope 1234 offset 1235 R10/R11 clamp, fixed R02, current AT dot from 2048/2014, auto-refresh on coordinator

## 0.3.12
- fix: icon 403 brands CDN fallback — rebuild local brand icons (icon.svg → brand/icon.png 256 + icon@2x 512 etc via cairosvg) per HA 2026.3 docs https://developers.home-assistant.io/blog/2026/02/24/brands-proxy-api — local /api/brands/integration/foxair/icon.png now serves icon on Integrations/devices pages (HACS dashboard still via data-v2.hacs.xyz until hacs/integration#5171 merges fallback)

## 0.3.11
- fix: AT Compensation Slope/Offset show unknown — poll 1126×125 truncated by Elfin bridge to 90 regs so 1234 sat at offset 108 outside reply; split POLL_BLOCKS to 60/65 (12 blocks) so 1234-1236 now via 1186×65
- fix: Offset 37.0 exceeded old -5..5 limit — widen 1235 to -30..70°C (live raw 370 → 37.0) so number shows value; slope 0.3 (raw 3, DIGI5/10) already in 0.1..3.0

## 0.3.10
- i18n: fix Timer (KG) German-only — 1256-1270 WP Ein/Aus Timer Startzeit/Stopzeit and Aktiv/Tage Bitmaske now HP On/Off Timer Start/End and Active/Days Bitmask in en (de keeps WP Ein/Aus), ru transliteration; sensor/select duplicate for TIMER_BITPAIR already hidden via sensor dedup

## 0.3.9
- ux: surface heating curve on Main Heat Pump — 1234 Slope (K) 0.1-3.0 and 1235 Offset (B) -5..5°C and 1236 Mode fixed/curve now on FoxAir Heat Pump device as normal controls (was hidden as AT Compensation under config)
- rename 1234/1235 to Heating Curve Slope/Offset and 1236 to Heating Curve Mode with fixed vs Weather compensation (was No/Yes), plus Heating Curve Target sensor name fix; 1236 select now fixed/curve slugs matching translations

## 0.3.8
- chore: remove versioned code comments added in 0.3.7 (no functional change, same per-block devices + dedup)

## 0.3.7
- refactor: reorganize into per-block HA devices mirroring FoxAir_Control ParameterSettingsDialog BLOCK_SHORT (H/A/F/D/E/C/R/T/Z/G/P/SG/KG/ERR) + Main Heat Pump on top
- Main device [climate + 1011 ON/OFF + 1012 mode + 1157-1159 setpoints + 1234-1236 curve + 2048/2046 live] stays first (climate card)
- each block becomes sub-device FoxAir — <label> [BLOCK] via Main (e.g. Setpoints [R], Diagnostics/Live [T], Pump [P], Defrost [D], Compressor [C], EVI/EEV [E], Fan [F], Protection [A], Hardware [H], Zone [Z], SG Ready [SG], Legionella [G]); grouping uses metadata.block identical to FoxAir_Control data/foxair_phnix_registers.json + BLOCK_SHORT_DE
- fix duplication: sensor no longer created for editable number/select (was R06 1174 sensor + number both foxair_1174) — writable owns entity only — cuts ~70 duplicates, editable stays number/select, read-only stays sensor
- min/max still from FoxAir_Control data/foxair_phnix_knowledge.json description parsing (e.g. "-40.0 10.0°C,TEMP1" -> -40/10, "0,0 bis 10,0°C" -> 0/10, "1 180min" -> 1/180) via build_metadata.py parse_range + per-type fallbacks; unbounded or Rxx-bounded (R36 bis R37) fallback to safe range so write fail-closed

## 0.3.6
- i18n: fix SG & all 61 dropdowns German-only — options now use HA state translation slugs (off/on/single_contact/dhw etc) with proper en/de/ru; 1334 Single/Dual contact, 1011 Off/On, 1012 DHW/Heating/Cooling etc; select.py now uses translation_key + slug maps + legacy fallback; strings + translations for 86 selects

## 0.3.5
- ci: fix hassfest dependencies — add http (views) + frontend (panel) to dependencies (was only frontend), fixes [DEPENDENCIES] Using component http error from 0.3.4

## 0.3.4
- fix 15-review batch: coordinator reconnect + partial poll merge + json off loop + 0.05s (was 0.3s×7), diagnostics full stats/sample/curve, security parse_range hex/degenerate fail-closed + 37 null fallback, climate DHW R01 1157 + HEAT_COOL raw4 + 2012 hvac_action + dynamic min/max, arch TIME_HHMM→sensor, a11y mdi:binary→logic-gate + heating_curve_target icon, sensor MINUTES no DURATION, number DTYPE + category POPULAR aligned, views hoisted + logged, heating_curve envelope R10/R11 + R31/R34, const DEVICE central, manifest frontend dep, panel auto-sidebar, README heating curve

## 0.3.3
- heating curve (Way B) inside integration — no Lovelace edits: auto sidebar panel "FoxAir Curve" (iframe /api/foxair/heating-curve-panel) + SVG endpoint /api/foxair/heating_curve.svg (AT -20..20 vs Flow 10..70, R10/R11 band, fixed R02 dashed, live AT dot + 2014 validation)
- Way A fixed R02 (1158) vs Way B slope (1234 0.1..3.0) + offset (1235 -5..5) + H36 enable (1236) — curve formula target=35+offset+slope*(20-AT) clamped R10/R11 & R31/R34 envelope; Zone Z kept separate (Z06/Z07 mixing, not curve)
- sensor.foxair_heating_curve_target computed from live AT 2048, exposed with panel/svg attrs; slope/offset made advanced (no expert ack) and added to POPULAR
- panel + views registered in __init__.py via hass.http + frontend.async_register_built_in_panel (awaited), views.py + heating_curve.py new

## 0.3.2
- hotfix: restore missing _load_map after dedup regression (0.3.1 coordinator had 0 _load_map -> UpdateFailed); verified 1 _load_map + get_metadata + async_write_register
- validate: py_compile all platforms, coordinator now correctly loads 573 metadata entries, climate heating/cooling verified R02 20-60 R03 7-28

## 0.3.1
- audit fixes: dedup coordinator _load_map, climate heating/cooling flows (target R02 vs R03 mode-aware RAW 0-4 DHW/Heat/Cool mapping, hvac_action from compressor freq 2072, validated writes via coordinator), const 2057 popular conflict removed, select value_map cached (75× file IO -> 1), metadata R02/R03 limits corrected to R10/R11 R08/R09 (20-60 / 7-28), build_metadata now ignores Rxx bis Ryy interdependent ranges
- optimisation: shield-alert remains for dangerous, number BOX for dangerous, slider for safe; device info centralized; translation keys preserved de/ru

## 0.3.0
- v0.3 metadata: every register now has group, editable, min/max/step, risk, platform (tools/build_metadata.py -> data/foxair_metadata.json 573 entries: 107 blocked, 197 safe, 158 advanced, 111 dangerous; 332 editable: 231 number + 75 select + 24 time)
- protection: 3-tier risk (safe/advanced/dangerous) identical to FoxAir_Control groups H/A/F/D/E/C/R/P/Z/G/SG/KG/T; sensor shows readback, number/select provide writes only when validated
- expert mode: config_flow options `enable_expert` + `expert_ack` (required) — without it, dangerous (A/C/E/F/D/H10 etc 110 regs) are not created and writes blocked; advanced (P/Z/G) are CONFIG category, dangerous are DIAGNOSTIC disabled by default
- validated writes: coordinator.async_write_register checks editable, expert ack, min/max (parsed 117 ranges from knowledge like "-40 bis 10°C"), inverse scaling, modbus FC16; out-of-range blocked and logged
- UX: box vs slider mode, shield-alert icon for dangerous, group/risk/min/max exposed as sensor attributes, options reload triggers entity re-creation
- icons: extended to number/select (231+75) with group icons
- translations: added options strings for en/de/ru + number/select keys (FoxAir_Control naming)

## 0.2.11
- RU: T-Diag1-3 popular sensors now Russian (were English fallback)

## 0.2.10
- fix translations: remaining 9 German names (SG Ready Auswahl/aktiver Modus/Schlafmodus/Leistung, Heizungsvorlauf/Raumtemperatur/AC-Spannung/DC-Bus etc.) now EN/RU

## 0.2.9
- fix CI hassfest: manifest keys sorted (domain, name, then alphabetical) - previous error: Manifest keys are not sorted correctly

## 0.2.8
- fix CI hassfest: remove invalid 'icon' from manifest (hassfest error: not a valid option at 'icon'), HACS now passes

## 0.2.7
- fix CI: hacs.json remove invalid 'hacs' key, add content_in_root; manifest add integration_type device + quality_scale custom; validate workflow ignore topics/brands until repo topics/brands PR configured

## 0.2.6
- registry review vs FoxAir_Control + modbus folder: fix scaling & units for 13 missing types (TIME_HHMM, STEPS_N, MINUTES/SECONDS/HOURS/DAYS, BITFIELD, TIMER_*, COP_X100, DIGI6/DIGI19)
- expand POLL_BLOCKS 5->7 frames to cover full 1001-1540 + 2001-2149 (was missing 20 non-BLOCK sensors: factory test 1371-1380, pump P11-P16 1432-1444, etc.)
- sensor DTYPE_MAP now covers all 30 registry types with correct device_class/unit
- TIME_HHMM now shows HH:MM string instead of raw int

## 0.2.5
- translations: entity_id stays English (foxair_{addr}), friendly names now properly localized in 3 languages
- strings.json/en.json English (source), de.json German, ru.json Russian (was German/English fallback)
- Russian: full translation for all visible/popular sensors (T, R, H, P, SG) + block headers, fallback English only for 189 diagnostic internals

## 0.2.4
- fix translations: all 573 entity names now English in strings.json/en.json (replaces remaining German like Abgastemperatur, Auslasswassertemperatur, Niederdruck, etc.)
- fix orphan devices: auto-cleanup legacy per-block devices (foxair_H, foxair_A…) left from <0.2.3 - they appeared as 11 unavailable "FoxAir Modbus Heat Pump" devices
- ru.json synced to English fallback (was German) so Russian UI no longer shows German names
- BLOCK_SHORT labels translated to English

# Changelog

## 0.2.3 - 2026-08-27
- Fix: back to 1 device (was 20 devices per block) - grouping via name prefix [R01]/[T01] like Control

## 0.2.2 - 2026-08-27
- Fix climate SyntaxError, blocking file, Modbus storm

## 0.2.1 - 2026-08-27
- Friendly names + block grouping

## 0.2.0 - 2026-08-27
- Full bulk + climate
