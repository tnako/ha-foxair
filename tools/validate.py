#!/usr/bin/env python3
"""One-shot local validation. Prints only failures (or 'OK ...'). No noise.

Checks: VERSION==manifest.json, translations CODE: prefix sanity (no double
prefix; every tabs.txt code has a prefixed name in en/de/ru), python syntax,
full translation coverage (every visible register has en/de/ru entry,
ru != en, no unknown poll_tier), config.error keys for every errors[] key
used in config_flow.py, switch wiring (markers.status/heat_curve/setpoints/
control_source: every register exists, quick-polled, non-expert; H25 mapping
complete + translated; no marker register literals in climate.py/image.py).
Usage: tools/validate.py [--strict]
  --strict: also fail on hidden-or-reserved ru==en (default: only visible)
"""
import ast
import json
import re
import sys
import pathlib

R = pathlib.Path(__file__).resolve().parent.parent
CC = R / "custom_components/foxair"
errs = []
warns = []

ver = (R / "VERSION").read_text().strip()
man = json.loads((CC / "manifest.json").read_text())
if ver != man.get("version"):
    errs.append(f"VERSION={ver} manifest={man.get('version')}")

# README version badge must match VERSION (prevents stale public badge)
readme = (R / "README.md").read_text() if (R / "README.md").exists() else ""
m = re.search(r"badge/version-([0-9]+\.[0-9]+\.[0-9]+)", readme)
if not m:
    errs.append("README: version badge not found (expected ![Version](https://img.shields.io/badge/version-X.Y.Z-blue))")
elif m.group(1) != ver:
    errs.append(f"README badge v{m.group(1)} != VERSION v{ver} — update README.md badge")

# CHANGELOG.md must render as bullet lists on GitHub/HACS (release notes are
# shown as markdown). 2026-09: entries written as `|- ...` rendered as broken
# tables instead of lists (`|` opens a table row). Bullets are `- `.
_cl = (R / "CHANGELOG.md").read_text(encoding="utf-8-sig").splitlines() if (R / "CHANGELOG.md").exists() else []
for _ln, _line in enumerate(_cl, 1):
    if _line.startswith("|"):
        errs.append(f"CHANGELOG:{_ln}: line starts with '|' (renders as table on GitHub/HACS) — use '- ' bullets")
        break
_sections = [l for l in _cl if l.startswith("## ")]
if not _sections:
    errs.append("CHANGELOG: no '## X.Y.Z - YYYY-MM-DD' sections")
else:
    _top = re.match(r"## (\d+\.\d+\.\d+) - (\d{4}-\d{2}-\d{2})", _sections[0])
    if not _top:
        errs.append(f"CHANGELOG: top section malformed: '{_sections[0][:60]}' (want '## X.Y.Z - YYYY-MM-DD')")
    elif _top.group(1) != ver:
        errs.append(f"CHANGELOG top v{_top.group(1)} != VERSION v{ver}")
    # older sections keep their historical shape (some lack dates) — only the
    # top (current release) section is enforced

# tabs.txt codes (official tab order)
codes = set(re.findall(r"^\s*\*?\s*([A-Z]{1,2}\d{1,3}[a-z]?):", (R / "modbus/tabs.txt").read_text(), re.M))
strict = "--strict" in sys.argv

# load translations
translations = {}
for lang in ("en", "de", "ru"):
    f = CC / "translations" / f"{lang}.json"
    if not f.exists():
        errs.append(f"missing translations/{lang}.json")
        continue
    data = json.loads(f.read_text())
    names = {}
    # translations are grouped by platform: entity.<platform>.foxair_<addr>
    for platform, items in data.get("entity", {}).items():
        for k, v in items.items():
            if isinstance(v, dict) and "name" in v:
                # key is foxair_<addr> (e.g. foxair_1045)
                m = re.match(r"foxair_(\d+)", k)
                addr = int(m.group(1)) if m else None
                names[k] = v["name"]
                if addr is not None:
                    # also store by addr for coverage checks
                    pass
            else:
                errs.append(f"{lang}: malformed entry {k}")
    translations[lang] = {"raw": data, "names": names}
    # double prefix check
    for k, n in names.items():
        if re.match(r"^[A-Z]{1,2}\d{1,3}[a-z]?:\s*[A-Z]{1,2}\d{1,3}[a-z]?\s", n):
            errs.append(f"{lang}: double prefix: {k} -> {n[:60]}")
    prefixed = {m.group(1) for n in names.values() if (m := re.match(r"^([A-Z]{1,2}\d{1,3}[a-z]?):", n))}
    if miss := sorted(codes - prefixed):
        errs.append(f"{lang}: tabs.txt codes w/o prefixed name: {', '.join(miss)}")

_cfgflow = (CC / "config_flow.py").read_text()
_form_error_keys = set(re.findall(r'errors\["\w+"\]\s*=\s*"(\w+)"', _cfgflow))
for lang in ["strings", "en", "de", "ru"]:
    _file = CC / "strings.json" if lang == "strings" else CC / "translations" / f"{lang}.json"
    _fdata = json.loads(_file.read_text())
    _cfg_err = _fdata.get("config", {}).get("error", {})
    for ek in sorted(_form_error_keys):
        if ek not in _cfg_err:
            errs.append(f"{lang}: config.error missing key '{ek}' used in config_flow.py errors[]")

# load metadata for coverage + poll_tier checks
meta_path = CC / "data/foxair_metadata.json"
if meta_path.exists():
    meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    # visible = hidden==False
    cyr = re.compile(r"[А-Яа-яЁё]")
    # German residue markers for en check (en should not contain these German words)
    german_markers = re.compile(r"Gehaeuse|Wannenheizung|Einschalt|Heizung|Kühl|Verdampfer|Lüfter|Mischventil", re.I)

    # build addr->name map per lang keyed by foxair_<addr>
    addr_to_meta = {int(k): v for k, v in meta.items() if k.isdigit()}
    _bitmapped = {int(k) for k, v in json.loads((CC / "data/foxair_phnix_registers.json").read_text(encoding="utf-8")).items() if k.isdigit() and isinstance(v, dict) and v.get("bit_map")}
    for lang in ("en", "de", "ru"):
        if lang not in translations:
            continue
        names = translations[lang]["names"]

    # per-lang orphan check: translation key with no metadata
    meta_addrs = set(addr_to_meta.keys())
    for lang in ("en", "de", "ru"):
        if lang not in translations:
            continue
        t_keys = set()
        for k in translations[lang]["names"]:
            m = re.match(r"foxair_(\d+)", k)
            if m:
                t_keys.add(int(m.group(1)))
        orphan = sorted(t_keys - meta_addrs)
        if orphan:
            warns.append(f"{lang}: {len(orphan)} orphan translation keys not in metadata: {orphan[:10]}")

    # coverage: every non-hidden metadata entry must have translation in each lang
    for addr, rec in addr_to_meta.items():
        hidden = rec.get("hidden", False)
        if hidden and not strict:
            # hidden never shown; skip coverage/cyrillic but still check poll_tier
            pass
        else:
            code = rec.get("code", "")
            code_key = f"foxair_{re.sub(r'[^a-z0-9]+', '_', code.lower()).strip('_')}" if code else f"foxair_{addr}"
            for lang in ("en", "de", "ru"):
                if lang not in translations:
                    continue
                name = translations[lang]["names"].get(code_key)
                if name is None:
                    errs.append(f"{lang}: missing translation for {code_key} ({code or 'no-code'} addr {addr} hidden={hidden})")
                    continue
                _plat = rec.get("platform")
                if not hidden and _plat and addr not in _bitmapped and rec.get("format") != "bit_split" and not rec.get("time_split_slave") and not rec.get("u32_slave") and code_key not in translations[lang]["raw"].get("entity", {}).get(_plat, {}):
                    errs.append(f"{lang}: {code_key} (addr {addr}) has no entity.{_plat} translation - HA shows only the device name")
                if code:
                    if not name.startswith(f"{code}:"):
                        errs.append(f"{lang}: {code_key} name must start with '{code}:' got '{name[:40]}'")
                # ru: visible entries must be translated (Cyrillic) and not identical to en
                if lang == "ru" and not hidden and code:
                    # allow acronym-only values like COP, SG (no Cyrillic expected)
                    tail = name.split(":", 1)[1].strip() if ":" in name else name
                    if tail in ("COP", "SG", "SG Ready", "SGstatus"):
                        pass
                    elif not cyr.search(name):
                        errs.append(f"ru: {code_key} ({code}) not translated (no Cyrillic): '{name[:60]}'")
                # de: visible entries with code should differ from en if en is English? we only check en german residue
            # also check poll_tier
            tier = rec.get("poll_tier")
            if tier not in ("quick", "medium", "rare"):
                errs.append(f"metadata {addr} ({rec.get('code')}) poll_tier invalid: {tier}")

    # cross-lang identical check: ru == en for visible entries
    if "en" in translations and "ru" in translations:
        en_names = translations["en"]["names"]
        ru_names = translations["ru"]["names"]
        for addr, rec in addr_to_meta.items():
            if rec.get("hidden") and not strict:
                continue
            code = rec.get("code", "")
            code_key = f"foxair_{re.sub(r'[^a-z0-9]+', '_', code.lower()).strip('_')}" if code else f"foxair_{addr}"
            en_n = en_names.get(code_key)
            ru_n = ru_names.get(code_key)
            if en_n and ru_n and en_n == ru_n:
                # allow identical for purely numeric/reserved names (e.g. "1355: Reserved" is same in all langs except de)
                # but for codes with meaningful name, identical means untranslated
                if code:
                    tail = en_n.split(":", 1)[1].strip() if ":" in en_n else en_n
                    if tail in ("COP", "SG", "SG Ready") or "Reserved" in en_n and not strict:
                        warns.append(f"ru==en (allowed) {code_key}: '{en_n[:40]}'")
                    else:
                        errs.append(f"ru: {code_key} ({code}) identical to en (untranslated): '{en_n[:60]}'")

    # en german residue
    if "en" in translations:
        for k, n in translations["en"]["names"].items():
            # skip headers without code
            if german_markers.search(n):
                # allow "PHNIX" etc not matching; already filtered
                errs.append(f"en: {k} contains German residue: '{n[:60]}'")
else:
    warns.append("metadata.json not found — skipping coverage checks")

for p in CC.rglob("*.py"):
    try:
        ast.parse(p.read_text())
    except SyntaxError as e:
        errs.append(f"syntax {p.name}:{e.lineno} {e.msg}")

# async_write_register must be called with exactly 2 positional args (addr, value).
# The coordinator signature is `async def async_write_register(self, addr, value)`.
# A third arg (e.g. self._meta) is a stale-call bug. (Checked via AST, like syntax.)
for p in CC.rglob("*.py"):
    tree = ast.parse(p.read_text())
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "async_write_register"
        ):
            if len(node.args) > 2:
                errs.append(
                    f"async_write_register {p.name}:{node.lineno}: "
                    f"called with {len(node.args)} args (expected 2: addr, value)"
                )

# --- no absolute local paths / hardcoded hosts in tracked files ---  # secrets:allow
# Public repo: must not contain hardcoded user paths or hardcoded private IPs/hosts.
_abs_pat = re.compile(r"/Users/|/home/[a-z0-9_.-]+/(?:work|GIT|projects|Desktop|Documents)", re.I)  # secrets:allow
_hard_host_pat = re.compile(r"HA_HOST\s*=\s*[^\s#\"']+")
_ip_pat = re.compile(r"\b(?:192\.168\.|10\.|172\.(?:1[6-9]|2[0-9]|3[01])\.)\d{1,3}\.\d{1,3}")
try:
    import subprocess as _sp
    _tracked = _sp.check_output(["git", "ls-files", "-z"], cwd=str(R)).decode().split("\x00")
except Exception:
    _tracked = []
for _rel in _tracked:
    if not _rel or _rel.startswith("tests/") or _rel.startswith(".git/"):
        continue
    if _rel == ".env.example":
        _txt2 = (R / _rel).read_text(errors="ignore") if (R / _rel).exists() else ""
        for _ln, _line in enumerate(_txt2.splitlines(), 1):
            _stripped = _line.strip()
            if not _stripped or _stripped.startswith("#"):
                continue
            if _abs_pat.search(_line):
                errs.append(f"secrets: {_rel}:{_ln} contains absolute local path: {_line.strip()[:120]}")
            _m = _hard_host_pat.search(_line)
            if _m and "HA_HOST=" in _line:
                _val = _line.split("=", 1)[1].strip().split()[0].strip('"\'')
                if _val:
                    errs.append(f"secrets: {_rel}:{_ln} hardcoded HA_HOST value (must be empty, filled via .env): {_line.strip()[:120]}")
        continue
    _fp = R / _rel
    if not _fp.is_file():
        continue
    if _fp.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".zip", ".gz", ".pyc"):
        continue
    try:
        _txt = _fp.read_text(errors="ignore")
    except Exception:
        continue
    for _ln, _line in enumerate(_txt.splitlines(), 1):
        if "secrets:allow" in _line:
            continue
        if "/Users/" in _line or _abs_pat.search(_line):  # secrets:allow
            errs.append(f"secrets: {_rel}:{_ln} contains absolute local path: {_line.strip()[:120]}")
        if _ip_pat.search(_line):
            errs.append(f"secrets: {_rel}:{_ln} contains private IP (use HA_HOST from .env): {_line.strip()[:120]}")
        if "root@" in _line and "$HA_HOST" not in _line and "${HA_HOST" not in _line:
            errs.append(f"secrets: {_rel}:{_ln} hardcoded root@host (use root@$HA_HOST from .env): {_line.strip()[:120]}")

# --- 2026-09-07 incident gates ---
# 1. Options/backend parity: every elec_source choice offered in config_flow
#    must be handled in computed.compute_electrical_power (an offered-but-
#    unimplemented source shows an unknown sensor with no error anywhere).
_m = re.search(r'"elec_source".*?vol\.In\(\[(.*?)\]\)', _cfgflow, re.S)
if _m:
    _offered = set(re.findall(r'"([^"]+)"', _m.group(1)))
    _comp_src = (CC / "computed.py").read_text()
    _handled = set(re.findall(r'source == "([^"]+)"', _comp_src))
    if _unhandled := sorted(_offered - _handled):
        errs.append(f"elec_source offered but unhandled in computed.py: {_unhandled}")
else:
    errs.append("elec_source vol.In not found in config_flow.py")

# 1b. Options parity (generalized): every key in the OptionsFlow schema must
#    be consumed outside config_flow.py (2026-09-07: v_gain/v_offset/i_gain/
#    i_offset were offered in Options for years but read nowhere — expert_ack
#    is the only intentional exception: ack-only checkbox, popped on save).
_opts_keys = set(re.findall(r'vol\.(?:Optional|Required)\("([^"]+)"', _cfgflow[_cfgflow.find("class FoxAirOptionsFlow"):]))
_ACK_ONLY = {"expert_ack"}
_other_src = "".join(
    f.read_text() for f in sorted(CC.glob("*.py")) if f.name != "config_flow.py"
)
for _k in sorted(_opts_keys - _ACK_ONLY):
    if f'"{_k}"' not in _other_src and f"'{_k}'" not in _other_src:
        errs.append(f"options parity: '{_k}' offered in OptionsFlow but never read outside config_flow.py (remove or implement)")

# 1c. bit_split format (foxair_config.json -> metadata): every format==
#    bit_split entry needs valid bits (kind button|switch, unique slugs,
#    mask covering exactly the bits), must be editable + polled (hidden
#    addrs are never polled, so split bits would be dead), and every slug
#    needs a translation key foxair_<addr>_<slug> in strings + en/de/ru.
if meta_path.exists():
    _meta_all = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    _str_names = set()
    for _f in [CC / "strings.json"] + [CC / "translations" / f"{_l}.json" for _l in ("en", "de", "ru")]:
        try:
            _d = json.loads(_f.read_text(encoding="utf-8-sig"))
            for _plat, _items in _d.get("entity", {}).items():
                for _k, _v in _items.items():
                    if isinstance(_v, dict) and "name" in _v:
                        _str_names.add((_f.name, _k))
        except (OSError, json.JSONDecodeError):
            pass
    for _addr, _rec in _meta_all.items():
        if not _addr.isdigit() or _rec.get("format") != "bit_split":
            continue
        _bits = _rec.get("bits") or {}
        if not _bits:
            errs.append(f"bit_split {_addr}: empty bits")
            continue
        if bad_kinds := sorted({b.get("kind") for b in _bits.values()} - {"button", "switch", "status"}):
            errs.append(f"bit_split {_addr}: bad kinds {bad_kinds} (want button|switch|status)")
        _slugs = [b.get("slug") for b in _bits.values()]
        if not all(_slugs) or len(set(_slugs)) != len(_slugs):
            errs.append(f"bit_split {_addr}: slugs must be unique non-empty")
        _keys = [b.get("key") for b in _bits.values()]
        if not all(_keys) or len(set(_keys)) != len(_keys):
            errs.append(f"bit_split {_addr}: keys must be unique non-empty")
        _covered = 0
        for _b in _bits:
            _covered |= 1 << int(_b)
        if _rec.get("mask") != _covered:
            errs.append(f"bit_split {_addr}: mask {_rec.get('mask')} != bits-covered {_covered}")
        if not _rec.get("editable"):
            errs.append(f"bit_split {_addr}: must be editable (R/W word)")
        if _rec.get("hidden"):
            errs.append(f"bit_split {_addr}: must not be hidden (hidden addrs are never polled)")
        for _spec in _bits.values():
            _key = f"foxair_{_spec.get('key')}"
            for _fn in ("strings.json", "en.json", "de.json", "ru.json"):
                if (_fn, _key) not in _str_names:
                    errs.append(f"bit_split {_addr}: translation key '{_key}' missing in {_fn}")
        _alias = _rec.get("alias_switch")
        if _alias:
            if not _alias.get("key") or not isinstance(_alias.get("on"), int) or not isinstance(_alias.get("off"), int):
                errs.append(f"alias_switch {_addr}: need key + int on/off")
            if not _rec.get("editable"):
                errs.append(f"alias_switch {_addr}: target must be editable")
            if _rec.get("hidden"):
                errs.append(f"alias_switch {_addr}: target must not be hidden (never polled)")
            _akey = f"foxair_{_alias.get('key')}"
            for _fn in ("strings.json", "en.json", "de.json", "ru.json"):
                if (_fn, _akey) not in _str_names:
                    errs.append(f"alias_switch {_addr}: translation key '{_akey}' missing in {_fn}")

# 1d. HA forward-compat: deprecated registry/device APIs fail the build.
# (2026-09: via_device -> via_device_id, removal 2027.8; registry .devices /
# .entities mapping access, removal 2027.9. Both warn via helpers/frame.)
for _p in CC.rglob("*.py"):
    _src = _p.read_text()
    if ".devices.values()" in _src or ".entities.values()" in _src:
        errs.append(f"ha-deprecated {_p.name}: registry mapping access (.devices/.entities.values()) — use async_entries_for_config_entry")
    if _p.name != "const.py" and ".async_get_device(" in _src:
        errs.append(f"ha-deprecated {_p.name}: registry.async_get_device() (use async_get_device_by_identifier)")
for _p in CC.rglob("*.py"):
    if _p.name == "const.py":
        continue
    if re.search(r"via_device\s*=", _p.read_text()):
        errs.append(f"ha-deprecated {_p.name}: via_device= parameter (use const.bind_device_info -> via_device_id)")
_devinfo_dict = re.compile(r"""\b(dev_info|device_info)(\[["']|\.(get|keys|items|update)\()|\bdict\((dev_info|device_info|info)\)|\*\*(dev_info|device_info|info)\b|["']\w+["']\s+(not\s+)?in\s+(dev_info|device_info|info)\b""")
for _p in (CC / "const.py", CC / "__init__.py"):
    for _n, _line in enumerate(_p.read_text().splitlines(), 1):
        if _devinfo_dict.search(_line):
            errs.append(f"ha-deprecated {_p.name}:{_n}: dict-style DeviceInfo access (dataclass since 2026.11, removal 2027.12) — use attributes / async_get_or_create_from_info")
for _p in CC.rglob("*.py"):
    if re.search(r"from homeassistant\.const import[^\n]*\bATTR_(CONFIGURATION_URL|CONNECTIONS|DEFAULT_NAME|HW_VERSION|IDENTIFIERS|MANUFACTURER|MODEL|MODEL_ID|SERIAL_NUMBER|SUGGESTED_AREA|SW_VERSION)\b", _p.read_text()):
        errs.append(f"ha-deprecated {_p.name}: device info ATTR_* constant from homeassistant.const (removal 2027.12)")

# 1e. Device routing: every non-empty metadata block/tab must have a label
# in foxair_config.json blocks.labels — otherwise device_for_block silently
# falls through to the main device (2026-09: S01 contacts landed on main).
_cfg_labels = set(json.loads((CC / "data/foxair_config.json").read_text(encoding="utf-8-sig")).get("blocks", {}).get("labels", {}))
if meta_path.exists():
    _meta_all2 = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    _blocks_used = set()
    for _addr2, _rec2 in _meta_all2.items():
        if not _addr2.isdigit():
            continue
        for _fld in ("block", "tab"):
            _b = _rec2.get(_fld) or ""
            if _b and _b != _rec2.get("code"):
                _blocks_used.add(_b)
    if _unlabeled := sorted(_blocks_used - _cfg_labels):
        errs.append(f"device routing: blocks/tabs without label (fall through to main device): {_unlabeled}")
# non_expert_addrs + popular_addrs (foxair_config.json) must reference real metadata addrs
_cfg_extra = json.loads((CC / "data/foxair_config.json").read_text(encoding="utf-8-sig"))
if meta_path.exists():
    _meta_all3 = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    for _a in _cfg_extra.get("non_expert_addrs", []):
        if str(_a) not in _meta_all3:
            errs.append(f"non_expert_addrs: {_a} not in metadata")
    for _a in _cfg_extra.get("core_non_expert_addrs", []):
        if str(_a) not in _meta_all3:
            errs.append(f"core_non_expert_addrs: {_a} not in metadata")
    for _a in _cfg_extra.get("popular_addrs", []):
        if str(_a) not in _meta_all3:
            errs.append(f"popular_addrs: {_a} not in metadata")

# 2. Thread safety: async_write_ha_state must never run inside a lambda —
#    HA dispatches plain-function event callbacks in an executor thread
#    (2026-09-07: lambda in async_track_state_change_event spammed
#    "calls async_write_ha_state from a thread other than the event loop").
#    Use `async def` handlers, which HA runs in the event loop.
for p in CC.rglob("*.py"):
    try:
        _tree = ast.parse(p.read_text())
    except SyntaxError:
        continue
    for node in ast.walk(_tree):
        if isinstance(node, ast.Lambda):
            for sub in ast.walk(node):
                if (
                    isinstance(sub, ast.Call)
                    and ((isinstance(sub.func, ast.Attribute) and sub.func.attr == "async_write_ha_state")
                         or (isinstance(sub.func, ast.Name) and sub.func.id == "async_write_ha_state"))
                ):
                    errs.append(f"thread-safety {p.name}:{node.lineno}: async_write_ha_state inside lambda (use async def handler)")
                    break
        if (
            isinstance(node, ast.Call)
            and ((isinstance(node.func, ast.Attribute) and node.func.attr == "async_track_state_change_event")
                 or (isinstance(node.func, ast.Name) and node.func.id == "async_track_state_change_event"))
            and any(isinstance(a, ast.Lambda) for a in node.args)
        ):
            errs.append(f"thread-safety {p.name}:{node.lineno}: lambda passed to async_track_state_change_event (use async def handler)")

# 3. First-poll coverage: async_setup_entry creates entities from coord.data
#    exactly once, so any tier excluded from the first poll never gets entities
#    (2026-09-07: quick-only first poll hid all 28 medium addrs incl. compressor
#    freq 2071-2076 — no error, entities just never appeared).
try:
    _ctree = ast.parse((CC / "coordinator.py").read_text())
    _found_first = False
    for node in ast.walk(_ctree):
        if (
            isinstance(node, ast.If)
            and isinstance(node.test, ast.Name)
            and node.test.id == "is_first"
        ):
            _found_first = True
            _assigns = {}
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assign) and len(sub.targets) == 1 and isinstance(sub.targets[0], ast.Name):
                    _assigns[sub.targets[0].id] = sub.value
            _dm = _assigns.get("do_medium")
            if not (isinstance(_dm, ast.Constant) and _dm.value is True):
                errs.append("first-poll: do_medium must be True in `if is_first` (else medium-tier entities are never created)")
            _dr = _assigns.get("do_rare")
            _rare_ok = isinstance(_dr, ast.Constant) and _dr.value is True
            if not _rare_ok and isinstance(_dr, ast.UnaryOp) and isinstance(_dr.op, ast.Not):
                _rare_ok = True  # `do_rare = not enable_expert` — cheap safe-rare only
            if not _rare_ok:
                errs.append("first-poll: do_rare must be True (or `not enable_expert`) in `if is_first` (else rare-tier entities are never created)")
            break
    if not _found_first:
        errs.append("first-poll: `if is_first` block not found in coordinator.py")
except SyntaxError:
    pass

# 4. Config-lazy-load: inside HA the import runs on the event loop, so const
#    globals (BLOCK_SHORT/labels, DTYPE_SPEC, POPULAR_ADDRS, MODBUS spans)
#    start as fallbacks. The coordinator must push the executor-loaded config
#    via const.apply_config() in _load_config, or sub-devices silently fall
#    back to the main device and units/device classes go missing
#    (2026-09: T_Live sensors landed on the main "Heat Pump" device +
#    no units, because BLOCK_SHORT was still {} at entity setup).
try:
    _load_cfg_src = (CC / "coordinator.py").read_text()
except OSError:
    _load_cfg_src = ""
if "const.apply_config" not in _load_cfg_src and "apply_config(" not in _load_cfg_src:
    errs.append("lazy-config: coordinator._load_config must call const.apply_config(cfg) (else BLOCK_SHORT/POPULAR stay fallback inside HA)")
try:
    _const_src = (CC / "const.py").read_text()
    _m = re.search(r"def device_for_block\(.*?\):(.*?)(?=\ndef |\Z)", _const_src, re.S)
    if _m and "_ensure_cfg()" in _m.group(1):
        errs.append("lazy-config: device_for_block must not call _ensure_cfg() (blocking I/O on HA event loop)")
except OSError:
    pass

# 6. Poll-loop resilience (2026-09-18: 15 EW11 timeouts wiped all 269 rare
#    addrs incl. H31 because one dead batch aborted the whole cycle):
#    tier-ordered batches (quick first), reconnect-and-continue (abort only
#    after 3 consecutive connection failures), 0.35s EW11 read pacing.
try:
    _coord_src = (CC / "coordinator.py").read_text()
except OSError:
    _coord_src = ""
if _coord_src:
    if "tier_groups" not in _coord_src:
        errs.append("poll-resilience: tier-ordered batches (tier_groups) missing in coordinator.py — one dead batch must not kill later tiers")
    if "consec_conn_fail" not in _coord_src:
        errs.append("poll-resilience: reconnect-and-continue (consec_conn_fail) missing in coordinator.py — single timeout must not abort the cycle")
    if "await asyncio.sleep(0.22" in _coord_src:
        errs.append("poll-resilience: 0.22s read pacing in coordinator.py — EW11 half-duplex needs 0.35s (writes keep 0.25s, reads must be 0.35s)")

try:
    _init_src = (CC / "__init__.py").read_text()
except OSError:
    _init_src = ""
for _name, _src in (("__init__.py", _init_src), ("coordinator.py", _coord_src)):
    if "hass.async_create_task(" in _src:
        errs.append(f"setup-blocking: {_name} uses hass.async_create_task, use entry.async_create_background_task so bootstrap never waits on it")
_setup_body = _init_src.split("async def async_setup_entry", 1)[-1].split("\nasync def ", 1)[0]
if re.search(r"await\s+[\w.]*statistic", _setup_body):
    errs.append("setup-blocking: recorder/statistics work awaited in async_setup_entry, run it as a background task")
if "async_list_statistic_ids" in _init_src:
    errs.append("setup-blocking: async_list_statistic_ids in __init__.py misses the cache for absent ids and waits on the recorder DB, queue async_clear_statistics directly")
for _name in ("climate.py", "water_heater.py"):
    _src = (CC / _name).read_text()
    for _old in ("_attr_temperature_unit", "def current_temperature(", "def target_temperature("):
        if _old in _src:
            errs.append(f"deprecated HA API (removed 2027.11): {_name} uses {_old.replace('def ', '').rstrip('(')}, use the native_ variant")

# 7. Diagnostics live-fetch (2026-09-18: H31 missing from a user file because
#    the rare cycle failed — diagnostics must fetch key addrs live instead of
#    forcing another round-trip with the user, and must never cap the dump).
try:
    _diag_src = (CC / "diagnostics.py").read_text()
except OSError:
    _diag_src = ""
if _diag_src:
    if "KEY_ADDRS" not in _diag_src or "_fetch_addrs" not in _diag_src:
        errs.append("diagnostics: KEY_ADDRS live-fetch via coord._fetch_addrs missing in diagnostics.py (key addrs must be fetched when the poll cycle missed them)")
    if "key_fetch" not in _diag_src:
        errs.append("diagnostics: key_fetch {requested, still_missing} report missing in diagnostics.py output")
    if "[:250]" in _diag_src or "list(data.items())[:250" in _diag_src:
        errs.append("diagnostics: capped register dump ([:250]) in diagnostics.py — coord.data peaks ~380 entries, any slice hides the regs needed for debugging")

# 5. No hardcoded address sets in Python: CORE_MAIN_ADDRS / POPULAR_ADDRS /
#    sensor-hidden addrs come from foxair_config.json only (populated by
#    const._apply_dict at load). Literals rot: 8801 was polled as a real
#    register for months but is documentation-only (absent from the register
#    map), and T59/T60 are absent below firmware v3.3.
try:
    _const_src2 = (CC / "const.py").read_text()
except OSError:
    _const_src2 = ""
for _lit in ("1011, 1012", "1011,1012", "range(1157", "HIDDEN = {", "2057}"):
    if _lit in _const_src2 or _lit in (CC / "sensor.py").read_text():
        errs.append(f"hardcoded-addrs: literal '{_lit}' in const.py/sensor.py — address sets live in foxair_config.json only")
        break
try:
    _bm_src = (R / "tools/build_metadata.py").read_text()
    for _lit in ("BLOCK_T_LIVE = {", "CORE_NON_EXPERT_ADDRS = {"):
        if _lit in _bm_src:
            errs.append(f"hardcoded-addrs: literal '{_lit}...' in tools/build_metadata.py — move to foxair_config.json")
            break
except OSError:
    pass

# 8. Switch wiring (2026-09: H25 "control by inlet" had no effect — climate
#    hardcoded the outlet sensor and never read H25). Registers that change
#    what other entities mean are resolved in heating_curve.active_control()
#    from foxair_config.json markers; these gates keep that wiring intact.
#    a) every register named in a runtime marker exists, is polled on the quick
#       tier and is visible without expert mode (a stale switch = stale entity);
#    b) control_source.by_value covers every H25 value_map entry, each key is an
#       H25 select option slug, each entry names its sensor;
#    c) entity code (climate/image) reads switch registers via markers only.
_RUNTIME_MARKERS = ("status", "heat_curve", "setpoints", "control_source")
try:
    _cfg8 = json.loads((CC / "data/foxair_config.json").read_text(encoding="utf-8"))
    _meta8 = json.loads((CC / "data/foxair_metadata.json").read_text(encoding="utf-8"))
    _regs8 = json.loads((CC / "data/foxair_phnix_registers.json").read_text(encoding="utf-8"))
except (OSError, ValueError) as _e:
    errs.append(f"switch-wiring: cannot load data files: {_e}")
    _cfg8 = {}
_mk8 = _cfg8.get("markers", {}) if _cfg8 else {}


def _marker_addrs(obj, path):
    if isinstance(obj, dict):
        for k, val in obj.items():
            if k != "mode_values":
                yield from _marker_addrs(val, f"{path}.{k}")
    elif isinstance(obj, int) and not isinstance(obj, bool):
        yield path, obj


for _name in _RUNTIME_MARKERS if _mk8 else ():
    if _name not in _mk8:
        errs.append(f"switch-wiring: markers.{_name} missing in foxair_config.json")
        continue
    for _path, _a in _marker_addrs(_mk8[_name], f"markers.{_name}"):
        if _path.endswith(".default"):
            continue
        _m = _meta8.get(str(_a))
        if not _m:
            errs.append(f"switch-wiring: {_path}={_a} not in foxair_metadata.json")
        elif _m.get("hidden") or _m.get("requires_expert") or _m.get("poll_tier") != "quick":
            errs.append(f"switch-wiring: {_path}={_a} ({_m.get('code')}) must be visible, non-expert and poll_tier quick (is {_m.get('poll_tier')}, hidden={_m.get('hidden')}, expert={_m.get('requires_expert')})")
if _mk8.get("control_source"):
    _cs8 = _mk8["control_source"]
    _sel8 = (_cs8.get("addr_single") or {}).get("selector")
    _vm8 = set(((_regs8.get(str(_sel8)) or {}).get("value_map") or {}))
    _bv8 = _cs8.get("by_value") or {}
    if set(_bv8) != _vm8:
        errs.append(f"switch-wiring: control_source.by_value keys {sorted(_bv8)} != register {_sel8} value_map {sorted(_vm8)}")
    if str(_cs8.get("default")) not in _bv8:
        errs.append(f"switch-wiring: control_source.default {_cs8.get('default')!r} not in by_value")
    _code8 = (_meta8.get(str(_sel8)) or {}).get("code", "").lower()
    for _lang in ("strings", "translations/en", "translations/de", "translations/ru"):
        try:
            _st8 = json.loads((CC / f"{_lang}.json").read_text(encoding="utf-8"))["entity"]["select"][f"foxair_{_code8}"]["state"]
        except (OSError, KeyError, ValueError):
            errs.append(f"switch-wiring: {_lang}.json has no select foxair_{_code8} states")
            continue
        for _raw, _e8 in _bv8.items():
            if _e8.get("key") not in _st8:
                errs.append(f"switch-wiring: control_source.by_value[{_raw}].key {_e8.get('key')!r} is not a foxair_{_code8} option in {_lang}.json")
    for _raw, _e8 in _bv8.items():
        if not _e8.get("current"):
            errs.append(f"switch-wiring: control_source.by_value[{_raw}] has no current sensor")
    _mv8 = (_mk8.get("status") or {}).get("mode_values") or {}
    for _k in ("heating", "cooling", "heating_dhw", "cooling_dhw", "dhw_only"):
        if _k not in _mv8:
            errs.append(f"switch-wiring: markers.status.mode_values.{_k} missing")
    _switch_addrs = {a for n in _RUNTIME_MARKERS for _p, a in _marker_addrs(_mk8.get(n, {}), n)}
    for _f in ("climate.py", "image.py"):
        try:
            _tree = ast.parse((CC / _f).read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            continue
        _hits = sorted({n.value for n in ast.walk(_tree)
                        if isinstance(n, ast.Constant) and type(n.value) is int and n.value in _switch_addrs})
        if _hits:
            errs.append(f"switch-wiring: {_f} uses marker register literal(s) {_hits} — read them via coordinator.marker()/active_control()")

# 9. Select option states: every option select.py offers (value_map slugged
#    like select._build_option_maps, or a fixed VIRTUAL_SG_MAP) needs a
#    translated state in strings/en/de/ru, otherwise HA shows the raw slug
#    (2026-09: F01 raw 4 "dc_fan_motor_external_drive" had no state).
def _sel_slug(_s):
    _s = re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", _s.lower())).strip("_") or "option"
    return "opt_" + _s if _s[0].isdigit() else _s


try:
    _sel_src = (CC / "select.py").read_text(encoding="utf-8")
    _fixed9 = {}
    for _node in ast.walk(ast.parse(_sel_src)):
        if isinstance(_node, ast.Assign) and any(getattr(t, "id", "") == "VIRTUAL_SG_MAP" for t in _node.targets):
            _fixed9 = {str(k): list(v.values()) for k, v in ast.literal_eval(_node.value).items()}
    _lang9 = {l: json.loads((CC / f"{l}.json").read_text(encoding="utf-8")).get("entity", {}).get("select", {})
              for l in ("strings", "translations/en", "translations/de", "translations/ru")}
    for _a9, _m9 in (_meta8 or {}).items():
        if (not _a9.isdigit() or _m9.get("platform") != "select" or not _m9.get("editable")
                or _m9.get("hidden") or _m9.get("format") == "bit_split"):
            continue
        _r9 = _regs8.get(_a9) or {}
        if _a9 in _fixed9:
            _opts9 = _fixed9[_a9]
        elif _r9.get("value_map"):
            _opts9, _used9 = [], set()
            for _raw9 in sorted(_r9["value_map"], key=lambda x: int(x) if x.lstrip("-").isdigit() else x):
                _lab9 = (_r9.get("app_values") or {}).get(_raw9) or _r9["value_map"][_raw9]
                _lab9 = {"NO": "No", "YES": "Yes", "no EVI": "No EVI"}.get(_lab9, _lab9)
                _s9 = _b9 = _sel_slug(_lab9)
                _i9 = 2
                while _s9 in _used9:
                    _s9, _i9 = f"{_b9}_{_i9}", _i9 + 1
                _used9.add(_s9)
                _opts9.append(_s9)
        else:
            continue
        _key9 = "foxair_" + (_sel_slug(_m9["code"]) if _m9.get("code") else _a9)
        for _l9, _sec9 in _lang9.items():
            _miss9 = [o for o in _opts9 if o not in ((_sec9.get(_key9) or {}).get("state") or {})]
            if _miss9:
                errs.append(f"select-states: {_l9}.json {_key9} (addr {_a9}) has no state for option(s) {_miss9}")
except (OSError, SyntaxError, ValueError) as _e9:
    errs.append(f"select-states: cannot check: {_e9}")

# 10. Short names on the everyday devices: HA prefixes the device name and
#     truncates in cards/tiles, so main-device and Heating curve (HC) entities
#     visible without expert mode must stay <= 30 chars in every language.
_NAME_MAX = 30
try:
    _core10 = set((_cfg8.get("markers", {}).get("core_main_addrs") or {}).get("addr_list") or [])
    _ents10 = {l: json.loads((CC / f"{l}.json").read_text(encoding="utf-8")).get("entity", {})
               for l in ("strings", "translations/en", "translations/de", "translations/ru")}
    for _a10, _m10 in (_meta8 or {}).items():
        if not _a10.isdigit() or _m10.get("hidden") or _m10.get("requires_expert"):
            continue
        if not (int(_a10) in _core10 or _m10.get("tab") == "HC"):
            continue
        _key10 = "foxair_" + (_sel_slug(_m10["code"]) if _m10.get("code") else _a10)
        for _l10, _ent10 in _ents10.items():
            _n10 = ((_ent10.get(_m10.get("platform") or "sensor") or {}).get(_key10) or {}).get("name") or ""
            if len(_n10) > _NAME_MAX:
                errs.append(f"name-length: {_l10}.json {_key10} (addr {_a10}) '{_n10}' is {len(_n10)} > {_NAME_MAX} chars")
        # mode-dependent name variants (name_by_dep_value -> <key>_<suffix>)
        for _suf10 in (_m10.get("name_by_dep_value") or {}).values():
            for _l10, _ent10 in _ents10.items():
                _nv10 = ((_ent10.get(_m10.get("platform") or "sensor") or {}).get(f"{_key10}_{_suf10}") or {}).get("name") or ""
                if not _nv10:
                    errs.append(f"name-variant: {_l10}.json has no {_key10}_{_suf10} name (addr {_a10} name_by_dep_value)")
                elif len(_nv10) > _NAME_MAX:
                    errs.append(f"name-length: {_l10}.json {_key10}_{_suf10} '{_nv10}' is {len(_nv10)} > {_NAME_MAX} chars")
except (OSError, ValueError, NameError) as _e10:
    errs.append(f"name-length: cannot check: {_e10}")

if warns:
    print("WARN:")

    for w in warns[:30]:
        print(f"  {w}")
if errs:
    print("FAIL:")
    for e in errs:
        print(f"  {e}")
    sys.exit(1)
print(f"OK v{ver} — {len(codes)} tab codes, en/de/ru prefixes + syntax clean")
if meta_path.exists():
    print(f"  coverage: {len([v for v in addr_to_meta.values() if not v.get('hidden')])} visible addrs translated, tiers ok")
