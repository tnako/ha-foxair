#!/usr/bin/env python3
"""Offline tests for const.bind_device_info (no HA installed).

Sub-devices link to the main device by registry id (via_device_id).
DeviceInfo is a dataclass since HA 2026.11 and dict-style access is
deprecated (removal 2027.12): bind_device_info sets the attribute and
leaves the sub-device unlinked when the lookup is unavailable.

Run: pytest tests/test_device_bind.py -v
"""
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components/foxair"


def _stub_modules(with_registry=True):
    ha = types.ModuleType("homeassistant")
    ha.helpers = types.ModuleType("homeassistant.helpers")
    ha.helpers.entity = types.ModuleType("homeassistant.helpers.entity")

    class DeviceInfo:
        def __init__(self, identifiers=None, name=None, manufacturer=None,
                     model=None, via_device_id=None):
            self.identifiers = identifiers
            self.name = name
            self.manufacturer = manufacturer
            self.model = model
            self.via_device_id = via_device_id

    ha.helpers.entity.DeviceInfo = DeviceInfo
    sys.modules["homeassistant"] = ha
    sys.modules["homeassistant.helpers"] = ha.helpers
    sys.modules["homeassistant.helpers.entity"] = ha.helpers.entity
    if with_registry:
        dr = types.ModuleType("homeassistant.helpers.device_registry")

        class FakeDevice:
            id = "main-dev-id"

        class FakeReg:
            def __init__(self):
                self.seen = None

            def async_get_device_by_identifier(self, identifier, config_entry_id):
                self.seen = (identifier, config_entry_id)
                return FakeDevice()

        reg = FakeReg()
        dr.async_get = lambda hass: reg
        sys.modules["homeassistant.helpers.device_registry"] = dr
        return reg
    sys.modules.pop("homeassistant.helpers.device_registry", None)
    return None


def _load_const():
    for m in [m for m in list(sys.modules) if m.startswith("foxpkgbind")]:
        del sys.modules[m]
    _stub_modules(with_registry=True)
    pkg = types.ModuleType("foxpkgbind")
    pkg.__path__ = []
    sys.modules["foxpkgbind"] = pkg
    src = (CC / "const.py").read_text().replace(
        "from .const import", "from foxpkgbind.const import")
    mod = types.ModuleType("foxpkgbind.const")
    mod.__dict__["__file__"] = str(CC / "const.py")
    sys.modules["foxpkgbind.const"] = mod
    exec(compile(src, str(CC / "const.py"), "exec"), mod.__dict__)
    return mod


const = _load_const()


def test_sub_device_binds_to_registry_id():
    reg = _stub_modules(with_registry=True)
    info = const.device_for_block("T", "eid", "T_Live", "foxair", 1, "h", 502)
    assert info.via_device_id is None
    bound = const.bind_device_info(object(), "eid", info)
    assert bound is info
    assert bound.via_device_id == "main-dev-id"
    assert reg.seen == (("foxair", "eid"), "eid")
    assert not hasattr(bound, "via_device")


def test_main_device_untouched():
    reg = _stub_modules(with_registry=True)
    info = const.main_device("eid", "foxair", 1, "h", 502)
    bound = const.bind_device_info(object(), "eid", info)
    assert bound.via_device_id is None
    assert reg.seen is None


def test_fallbacks_leave_sub_device_unlinked():
    def fresh():
        return const.device_for_block("T", "eid", "T_Live", "foxair", 1, "h", 502)
    assert const.bind_device_info(None, "eid", fresh()).via_device_id is None
    assert const.bind_device_info(object(), None, fresh()).via_device_id is None
    reg = _stub_modules(with_registry=True)
    reg.async_get_device_by_identifier = lambda identifier, config_entry_id: None
    assert const.bind_device_info(object(), "eid", fresh()).via_device_id is None
    _stub_modules(with_registry=False)
    assert const.bind_device_info(object(), "eid", fresh()).via_device_id is None
    _stub_modules(with_registry=True)


def test_apply_config_restores_routing_after_lazy_fallback():
    # Inside HA the import runs on the event loop: BLOCK_SHORT/DTYPE_SPEC
    # stay fallback-empty until the coordinator pushes the executor-loaded
    # config via apply_config(). Simulate: wipe, route (must fall back to
    # main), apply, route again (must hit the Live sub-device).
    import json
    const.BLOCK_SHORT.clear()
    const.DTYPE_SPEC.clear()
    fallback = const.device_for_block("T", "eid", "T_Live", "foxair", 1, "h", 502)
    assert "Live" not in str(fallback.name)
    cfg = json.loads((CC / "data/foxair_config.json").read_text(encoding="utf-8-sig"))
    const.apply_config(cfg)
    assert "T_Live" in const.BLOCK_SHORT
    assert len(const.DTYPE_SPEC) > 50
    live = const.device_for_block("T", "eid", "T_Live", "foxair", 1, "h", 502)
    assert "Live" in str(live.name)
