"""Acceptance scenario against a real Home Assistant container.

    python scripts/build_release.py
    python tests/e2e/run_e2e.py            # needs docker and aiohttp

Installs the *release archive* into a fresh container, runs the acceptance
scenario with two real users, restarts Home Assistant and verifies the history.
A second, independent container proves the same archive installs unchanged.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import io
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import aiohttp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PASSWORD = "e2e-only-password"
CHECKS: list[str] = []


def check(condition: bool, message: str) -> None:
    CHECKS.append(("PASS " if condition else "FAIL ") + message)
    print(CHECKS[-1], flush=True)


def docker(*args: str) -> str:
    return subprocess.run(["docker", *args], check=True, capture_output=True, text=True).stdout


def start(name: str, port: int, image: str, archive: Path) -> str:
    stage = Path(tempfile.mkdtemp(prefix="eal-e2e-"))
    shutil.copy(HERE / "config" / "configuration.yaml", stage / "configuration.yaml")
    ignore = shutil.ignore_patterns("__pycache__")
    shutil.copytree(HERE / "custom_components", stage / "custom_components", ignore=ignore)
    with zipfile.ZipFile(archive) as package:
        package.extractall(stage / "custom_components" / "entity_audit_log")
    subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    docker("create", "--name", name, "-p", f"127.0.0.1:{port}:8123", image)
    docker("cp", f"{stage}/.", f"{name}:/config")
    docker("start", name)
    shutil.rmtree(stage)
    return f"http://127.0.0.1:{port}"


class Client:
    def __init__(self, session: aiohttp.ClientSession, base: str) -> None:
        self.session, self.base = session, base
        self.tokens: dict = {}
        self.sequence = 0

    async def wait(self, path: str, token: bool = False) -> None:
        for _ in range(180):
            try:
                headers = self.headers if token else {}
                async with self.session.get(self.base + path, headers=headers) as response:
                    ready = response.status == 200 and (
                        not token or (await response.json()).get("state") == "RUNNING"
                    )
                    if ready:
                        return
            except aiohttp.ClientError:
                pass
            await asyncio.sleep(1)
        raise TimeoutError(path)

    @property
    def headers(self) -> dict:
        return {"Authorization": f"Bearer {self.tokens['access_token']}"}

    async def exchange(self, code: str) -> None:
        data = {"grant_type": "authorization_code", "code": code, "client_id": self.base + "/"}
        async with self.session.post(self.base + "/auth/token", data=data) as response:
            self.tokens = await response.json()

    async def onboard(self, name: str, username: str) -> None:
        body = {
            "client_id": self.base + "/",
            "name": name,
            "username": username,
            "password": PASSWORD,
            "language": "en",
        }
        async with self.session.post(self.base + "/api/onboarding/users", json=body) as response:
            code = (await response.json())["auth_code"]
        await self.exchange(code)
        for step, data in (
            ("core_config", {}),
            ("analytics", {}),
            ("integration", {"client_id": self.base + "/", "redirect_uri": self.base + "/"}),
        ):
            async with self.session.post(
                f"{self.base}/api/onboarding/{step}", json=data, headers=self.headers
            ) as response:
                await response.read()

    async def login(self, username: str) -> None:
        flow_body = {
            "client_id": self.base + "/",
            "handler": ["homeassistant", None],
            "redirect_uri": self.base + "/",
        }
        async with self.session.post(self.base + "/auth/login_flow", json=flow_body) as response:
            flow = await response.json()
        body = {"client_id": self.base + "/", "username": username, "password": PASSWORD}
        async with self.session.post(
            f"{self.base}/auth/login_flow/{flow['flow_id']}", json=body
        ) as response:
            code = (await response.json())["result"]
        await self.exchange(code)

    async def post(self, path: str, data: dict) -> dict | list:
        async with self.session.post(self.base + path, json=data, headers=self.headers) as response:
            assert response.status in (200, 201), (path, response.status, await response.text())
            return await response.json()

    async def service(self, name: str, data: dict) -> None:
        await self.post("/api/services/" + name.replace(".", "/"), data)

    async def ws(self, kind: str, **data) -> dict:
        async with self.session.ws_connect(self.base + "/api/websocket") as socket:
            await socket.receive_json()
            await socket.send_json({"type": "auth", "access_token": self.tokens["access_token"]})
            assert (await socket.receive_json())["type"] == "auth_ok"
            await socket.send_json({"id": 1, "type": kind, **data})
            return await socket.receive_json()

    async def audit(self, command: str, **data) -> dict:
        reply = await self.ws(f"entity_audit_log/{command}", **data)
        assert reply["success"], reply
        return reply["result"]

    async def install(self) -> None:
        flow = await self.post(
            "/api/config/config_entries/flow",
            {"handler": "entity_audit_log", "show_advanced_options": False},
        )
        result = await self.post(
            f"/api/config/config_entries/flow/{flow['flow_id']}",
            {
                "audit_user": True,
                "audit_automation": True,
                "audit_script": True,
                "audit_unattributed": True,
                "retention_days": 365,
                "noise_filtering": True,
            },
        )
        check(result["type"] == "create_entry", f"config flow creates an entry on {self.base}")


async def records(client: Client, **filters) -> list[dict]:
    result = await client.audit("records/query", filters=filters, page_size=100, descending=False)
    return result["records"]


async def scenario(args: argparse.Namespace) -> None:
    archive = ROOT / "dist" / "entity_audit_log.zip"
    base = start(args.name, args.port, args.image, archive)
    second = start(args.name + "-second", args.port + 1, args.image, archive)
    thermostat = "climate.living_room"
    async with aiohttp.ClientSession() as session:
        martin, petra = Client(session, base), Client(session, base)
        await martin.wait("/api/onboarding")
        await martin.onboard("Martin", "martin")
        await martin.wait("/api/config", token=True)
        version = None
        async with session.get(base + "/api/config", headers=martin.headers) as response:
            version = (await response.json())["version"]
        print("Home Assistant", version)

        reply = await martin.ws("config/auth/create", name="Petra", group_ids=["system-users"])
        petra_id = reply["result"]["user"]["id"]
        await martin.ws(
            "config/auth_provider/homeassistant/create",
            user_id=petra_id,
            username="petra",
            password=PASSWORD,
        )
        await petra.login("petra")
        # Onboarding already creates some areas; reuse them.
        listed = (await martin.ws("config/area_registry/list"))["result"]
        areas = {a["name"].casefold(): a["area_id"] for a in listed}
        for area, entity in (
            ("Living room", thermostat),
            ("Bedroom", "climate.bedroom"),
            ("Kitchen", "light.kitchen"),
        ):
            if area.casefold() not in areas:
                created = await martin.ws("config/area_registry/create", name=area)
                areas[area.casefold()] = created["result"]["area_id"]
            await martin.ws(
                "config/entity_registry/update", entity_id=entity, area_id=areas[area.casefold()]
            )

        await martin.install()
        # The fixture's control services are not part of the scenario.
        await martin.audit(
            "config/update",
            changes={"excluded_domains": ["test_thermostat"], "correlation_window": 10},
        )

        async def settle(seconds: float = 6.5) -> None:
            await asyncio.sleep(seconds)  # beyond Home Assistant's 5 s context retention

        def temperature(value: float) -> dict:
            return {"entity_id": thermostat, "temperature": value}

        await martin.service("climate.set_temperature", temperature(23))
        await settle()
        await petra.service("climate.set_temperature", temperature(19))
        await settle()
        await martin.post("/api/events/heat_now", {})
        await settle()
        await martin.service("test_thermostat.device_report", {"temperature": 22})
        await settle()
        await martin.service("test_thermostat.set_responsive", {"responsive": False})
        await martin.service("climate.set_temperature", temperature(24))
        await settle(13)

        # Additional realistic activity for the overview and screenshots.
        await petra.service("light.turn_on", {"entity_id": "light.kitchen", "brightness_pct": 80})
        await martin.post("/api/events/night_mode", {})
        await asyncio.sleep(1)
        await martin.service("script.evening_heating", {})
        await asyncio.sleep(3)

        docker("restart", args.name)
        await martin.wait("/api/config", token=True)
        await asyncio.sleep(3)

        history = await records(martin, entity_ids=[thermostat], properties=["temperature"])
        table = [
            (
                r["actor"],
                r["previous_value"],
                r["requested_value"],
                r["observed_value"],
                r["status"],
                r["source_type"],
                r["confidence"],
            )
            for r in history
        ]
        for row in table:
            print("   ", row)
        expected = [
            ("Martin", 21, 23, 23, "confirmed", "user", "verified"),
            ("Petra", 23, 19, 19, "confirmed", "user", "verified"),
            ("Heating automation", 19, 20, 20, "confirmed", "automation", "verified"),
            (None, 20, None, 22, "observed", "unknown", "unknown"),
            ("Martin", 22, 24, None, "unconfirmed", "user", "verified"),
        ]
        check(table == expected, "acceptance table matches after a Home Assistant restart")

        martin_id = history[0]["user_id"]
        check(
            len(await records(martin, user_ids=[martin_id], entity_ids=[thermostat])) == 2,
            "filter by user and thermostat",
        )
        check(
            len(await records(martin, properties=["temperature"], range="today")) >= 5,
            "filter by target temperature and date range",
        )
        script_effect = await records(
            martin, script_ids=["script.evening_heating"], entity_ids=["climate.bedroom"]
        )
        check(
            [(r["actor"], r["source_name"], r["status"]) for r in script_effect]
            == [("Martin", "Evening Heating Script", "confirmed")],
            "script keeps the initiating user and the mechanism",
        )
        light = await records(martin, entity_ids=["light.kitchen"])
        check(
            [(r["actor"], r["status"]) for r in light] == [("Petra", "confirmed")],
            "light brightness command confirmed",
        )
        check(bool(history[0]["context_id"]), "technical context is available")

        url = (
            await martin.audit(
                "export",
                format="csv",
                filters={"user_ids": [martin_id], "entity_ids": [thermostat]},
            )
        )["url"]
        async with session.get(base + url) as response:
            rows = list(csv.DictReader(io.StringIO((await response.text()).lstrip("﻿"))))
        check(response.status == 200 and len(rows) == 2, "signed CSV export of filtered results")
        async with session.get(base + "/api/entity_audit_log/export") as response:
            check(response.status == 401, "unauthenticated export rejected")
        async with session.get(
            base + "/api/entity_audit_log/export", headers=petra.headers
        ) as response:
            check(response.status == 403, "non-admin export rejected")
        denied = await petra.ws("entity_audit_log/records/query")
        check(denied["error"]["code"] == "unauthorized", "non-admin query rejected")
        async with session.get(base + "/entity_audit_log_static/entity-audit-log.js") as response:
            check(
                response.status == 200 and len(await response.read()) > 20000,
                "bundled frontend is served",
            )
        panels = (await martin.ws("get_panels"))["result"]
        panel = panels.get("entity-audit-log", {})
        check(
            panel.get("require_admin") is True and panel.get("title") == "Audit Log",
            "admin-only sidebar panel is registered",
        )
        storage = await martin.audit("stats/storage")
        check(
            storage["health"]["healthy"] and storage["counters"]["errors"] == 0,
            "database healthy and no processing errors",
        )
        check((await martin.audit("maintenance/integrity"))["result"] == "ok", "integrity check")

        started = await martin.ws(
            "backup/generate",
            agent_ids=["backup.local"],
            include_database=False,
            include_homeassistant=True,
        )
        info: dict = {}
        for _ in range(60):
            await asyncio.sleep(2)
            info = (await martin.ws("backup/info"))["result"]
            if info["state"] == "idle" and info["backups"]:
                break
        storage = await martin.audit("stats/storage")
        check(
            started["success"]
            and bool(info.get("backups"))
            and not storage["health"]["paused"]
            and storage["health"]["healthy"],
            "Home Assistant backup completes and auditing resumes afterwards",
        )

        other = Client(session, second)
        await other.wait("/api/onboarding")
        await other.onboard("Jana", "jana")
        await other.wait("/api/config", token=True)
        await other.install()
        await other.service("climate.set_temperature", temperature(25))
        await asyncio.sleep(2)
        independent = await records(other)
        check(
            [(r["actor"], r["observed_value"]) for r in independent] == [("Jana", 25)],
            "second instance is independent, same archive, no code changes",
        )

        Path(args.state).write_text(json.dumps({"base": base, "tokens": martin.tokens}))

    for container in (args.name, args.name + "-second"):
        log = subprocess.run(["docker", "logs", container], capture_output=True, text=True)
        lines = [
            line
            for line in (log.stdout + log.stderr).splitlines()
            if "entity_audit_log" in line
            and ("ERROR" in line or "Traceback" in line or "Detected blocking" in line)
        ]
        check(not lines, f"no integration errors or blocking-call warnings in {container}")
        for line in lines[:10]:
            print("   ", line)
    subprocess.run(["docker", "rm", "-f", "-v", args.name + "-second"], capture_output=True)
    if not args.keep:
        subprocess.run(["docker", "rm", "-f", "-v", args.name], capture_output=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", default="ghcr.io/home-assistant/home-assistant:2026.12.0")
    parser.add_argument("--name", default="eal-e2e")
    parser.add_argument("--port", type=int, default=18123)
    parser.add_argument("--keep", action="store_true", help="leave the first container running")
    parser.add_argument("--state", default=str(Path(tempfile.gettempdir()) / "eal-e2e.json"))
    asyncio.run(scenario(parser.parse_args()))
    failed = [c for c in CHECKS if c.startswith("FAIL")]
    print(f"\n{len(CHECKS) - len(failed)} passed, {len(failed)} failed")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
