#!/usr/bin/env python3
"""Render docs/screenshots/foxair_demo.gif from the current tree.

Runs a throwaway Home Assistant on localhost with this checkout's integration
and a fake pump seeded from a read-only register dump of a real unit, so the
GIF shows real values but no private IPs, users or add-ons.

One-time setup (separate venv, never the test venv):
  uv venv -p 3.14 $TMPDIR/demo-venv
  uv pip install -p $TMPDIR/demo-venv "homeassistant==2026.11.3" pymodbus playwright
  $TMPDIR/demo-venv/bin/python -m playwright install chromium-headless-shell
  ffmpeg on PATH

Run:
  $TMPDIR/demo-venv/bin/python tools/demo_gif.py              # dump from MODBUS_HOST (.env)
  $TMPDIR/demo-venv/bin/python tools/demo_gif.py --regs r.json  # reuse a dump
"""
from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
DATA = ROOT / "custom_components/foxair/data"
DEMO_OVERRIDES = {1236: 2, 1035: 0, 1028: 1}
FRAMES = [
    ("01_integration", None),
    ("02_device", None),
    ("03_climate", "climate.foxair_climate"),
    ("04_curve", "image.foxair_heating_curve_image"),
    ("05_cop", "image.foxair_cop_potential_image"),
    ("06_dhw", "water_heater.foxair_dhw"),
]


def dump_registers() -> dict[int, int]:
    from modbus_probe import Probe, load_env

    env = load_env()
    if not env.get("MODBUS_HOST"):
        sys.exit("set MODBUS_HOST in .env or pass --regs")
    meta = json.loads((DATA / "foxair_metadata.json").read_text())
    cfg = json.loads((DATA / "foxair_config.json").read_text())
    dead = {a for lo, hi in cfg["dead_ranges"] for a in range(lo, hi + 1)}
    iso = set(cfg.get("isolated_addrs", []))
    addrs = sorted({int(k) for k, v in meta.items() if k.isdigit() and not v.get("hidden")
                    and v.get("risk") != "blocked" and int(k) not in dead and int(k) < 50000} | {8801})
    spans, cur = [], []
    for a in addrs:
        if a in iso:
            spans.append([a])
            continue
        if cur and (a - cur[0] >= 90 or any(x in dead or x in iso for x in range(cur[-1] + 1, a))):
            spans.append(cur)
            cur = []
        cur.append(a)
    spans.append(cur)
    p = Probe(env["MODBUS_HOST"], int(env.get("MODBUS_PORT") or 502), int(env.get("MODBUS_SLAVE") or 1))
    regs: dict[int, int] = {}
    try:
        for s in spans:
            try:
                regs.update({s[0] + i: w for i, w in enumerate(p.read(s[0], s[-1] - s[0] + 1))})
            except Exception as e:
                print(f"skip {s[0]}-{s[-1]}: {e}")
    finally:
        p.close()
    print(f"dumped {len(regs)} registers")
    return regs


def fake_pump(regs_file: str, port: int) -> None:
    from pymodbus.datastore import ModbusDeviceContext, ModbusSequentialDataBlock, ModbusServerContext
    from pymodbus.server import StartAsyncTcpServer

    regs = [0] * 9000
    for k, v in json.loads(Path(regs_file).read_text()).items():
        regs[int(k)] = v
    ctx = ModbusServerContext(devices={1: ModbusDeviceContext(hr=ModbusSequentialDataBlock(1, regs))}, single=False)
    asyncio.run(StartAsyncTcpServer(context=ctx, address=("127.0.0.1", port)))


class Api:
    def __init__(self, base: str):
        self.base, self.cid, self.token = base, base + "/", None

    def call(self, path, body=None, method=None):
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        raw = urllib.request.urlopen(req, timeout=120).read()
        return json.loads(raw) if raw else {}

    def wait_up(self, timeout=180):
        end = time.time() + timeout
        while time.time() < end:
            try:
                urllib.request.urlopen(self.base + "/api/onboarding", timeout=3)
                return
            except Exception:
                time.sleep(2)
        sys.exit("Home Assistant did not start")

    def onboard(self):
        r = self.call("/api/onboarding/users", {"client_id": self.cid, "name": "Demo", "username": "demo",
                                                "password": "demo-demo-1", "language": "en"})
        form = urllib.parse.urlencode({"grant_type": "authorization_code", "code": r["auth_code"],
                                       "client_id": self.cid}).encode()
        tok = json.loads(urllib.request.urlopen(urllib.request.Request(self.base + "/auth/token", data=form)).read())
        self.token = tok["access_token"]
        for path, body in (("/api/onboarding/core_config", {}), ("/api/onboarding/analytics", {}),
                           ("/api/onboarding/integration", {"client_id": self.cid, "redirect_uri": self.cid})):
            self.call(path, body)
        return tok

    def add_foxair(self, pump_port):
        f = self.call("/api/config/config_entries/flow", {"handler": "foxair", "show_advanced_options": False})
        r = self.call(f"/api/config/config_entries/flow/{f['flow_id']}",
                      {"host": "127.0.0.1", "port": pump_port, "slave": 1, "name_prefix": "foxair",
                       "enable_expert": False})
        return r["result"]["entry_id"]

    def states(self):
        return {s["entity_id"]: s["state"] for s in self.call("/api/states")}

    def wait_entities(self, entry_id, timeout=240):
        need = [eid for _, eid in FRAMES if eid]
        end, reloaded, st = time.time() + timeout, False, {}
        while time.time() < end:
            st = self.states()
            if all(st.get(e) not in (None, "unavailable", "unknown") for e in need):
                return
            if not reloaded and time.time() > end - timeout / 2:
                self.call(f"/api/config/config_entries/entry/{entry_id}/reload", {})
                reloaded = True
            time.sleep(5)
        sys.exit(f"entities not ready: {[e for e in need if st.get(e) in (None, 'unavailable', 'unknown')]}")


def screenshots(base: str, tok: dict, out_dir: Path) -> list[Path]:
    from playwright.sync_api import sync_playwright

    tokens = dict(tok, hassUrl=base, clientId=base + "/", expires=int(time.time() * 1000) + 1800 * 1000)
    init = (f"localStorage.setItem('hassTokens', {json.dumps(json.dumps(tokens))});"
            "localStorage.setItem('selectedTheme', JSON.stringify({theme:'default',dark:true}));")
    scroll = """() => { const f = r => { for (const e of r.querySelectorAll('*')) { if (e.shadowRoot) f(e.shadowRoot);
        if (e.localName === 'img' && e.closest && r.host) { e.scrollIntoView({block: 'end'}); return; } } }; f(document); }"""
    more_info = """eid => document.querySelector('home-assistant').dispatchEvent(
        new CustomEvent('hass-more-info', {detail: {entityId: eid}, bubbles: true, composed: true}))"""
    paths = []
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(viewport={"width": 1280, "height": 800}, color_scheme="dark")
        ctx.add_init_script(init)
        pg = ctx.new_page()
        pg.goto(base + "/config/integrations/integration/foxair", wait_until="domcontentloaded")
        pg.wait_for_timeout(7000)
        dev = pg.evaluate("() => document.querySelector('home-assistant').hass"
                          ".entities['climate.foxair_climate'].device_id")
        for name, eid in FRAMES:
            if name == "02_device":
                pg.goto(base + f"/config/devices/device/{dev}", wait_until="domcontentloaded")
                pg.wait_for_timeout(6000)
            if eid:
                pg.evaluate(more_info, eid)
                pg.wait_for_timeout(3500)
                pg.evaluate(scroll)
                pg.wait_for_timeout(800)
            path = out_dir / f"{name}.png"
            pg.screenshot(path=str(path))
            paths.append(path)
            if eid:
                pg.keyboard.press("Escape")
                pg.wait_for_timeout(1200)
        b.close()
    return paths


def make_gif(frames: list[Path], out: Path, seconds: float) -> None:
    lst = frames[0].parent / "frames.txt"
    lst.write_text("".join(f"file '{f.name}'\nduration {seconds}\n" for f in frames) + f"file '{frames[-1].name}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf",
                    "split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none",
                    "-loop", "0", str(out)], check=True)
    print(f"wrote {out} ({out.stat().st_size // 1024} KB)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Render the README demo GIF from the current tree")
    ap.add_argument("--regs", help="register dump JSON {addr: raw}; default: read MODBUS_HOST")
    ap.add_argument("--out", default=str(ROOT / "docs/screenshots/foxair_demo.gif"))
    ap.add_argument("--ha-port", type=int, default=18123)
    ap.add_argument("--pump-port", type=int, default=15020)
    ap.add_argument("--seconds", type=float, default=2.2)
    ap.add_argument("--keep", action="store_true", help="keep the work dir")
    ap.add_argument("--_fakepump", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args._fakepump:
        fake_pump(args._fakepump, args.pump_port)
        return 0
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found")

    work = Path(tempfile.mkdtemp(prefix="foxair-demo-"))
    regs = {int(k): v for k, v in json.loads(Path(args.regs).read_text()).items()} if args.regs else dump_registers()
    regs.update(DEMO_OVERRIDES)
    regs_file = work / "regs.json"
    regs_file.write_text(json.dumps(regs))

    cfg = work / "config"
    shutil.copytree(ROOT / "custom_components/foxair", cfg / "custom_components/foxair",
                    ignore=shutil.ignore_patterns("__pycache__"))
    (cfg / "configuration.yaml").write_text(
        "homeassistant:\n  name: Home\n  unit_system: metric\n  time_zone: Europe/Berlin\n  country: DE\n"
        "  latitude: 52.52\n  longitude: 13.40\n  elevation: 30\n"
        f"http:\n  server_host: 127.0.0.1\n  server_port: {args.ha_port}\n"
        "frontend:\nconfig:\nhistory:\nlogbook:\nsystem_health:\nlogger:\n  default: warning\n")
    http = {"server_port": args.ha_port, "server_host": ["127.0.0.1"],
            "cors_allowed_origins": ["https://cast.home-assistant.io"], "login_attempts_threshold": -1,
            "ip_ban_enabled": True, "ssl_profile": "intermediate_v6", "use_x_frame_options": True,
            "created_at": "2026-01-01T00:00:00+00:00", "error": None, "error_message": None}
    (cfg / ".storage").mkdir()
    (cfg / ".storage/http").write_text(json.dumps({"version": 3, "minor_version": 1, "key": "http", "data": {
        "stable": http, "pending": None, "yaml_migration_done": True}}))

    procs = []
    try:
        procs.append(subprocess.Popen([sys.executable, __file__, "--_fakepump", str(regs_file),
                                       "--pump-port", str(args.pump_port)], stderr=subprocess.DEVNULL))
        log = open(work / "ha.log", "w")
        procs.append(subprocess.Popen([sys.executable, "-m", "homeassistant", "-c", str(cfg)],
                                      stdout=log, stderr=subprocess.STDOUT))
        api = Api(f"http://127.0.0.1:{args.ha_port}")
        api.wait_up()
        tok = api.onboard()
        api.wait_entities(api.add_foxair(args.pump_port))
        frames = screenshots(api.base, tok, work)
        make_gif(frames, Path(args.out), args.seconds)
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                p.kill()
        if args.keep:
            print(f"work dir: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
