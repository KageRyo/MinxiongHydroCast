#!/usr/bin/env python3
"""Smoke-test the installed wheel's CLI and synthetic observation service."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from importlib import metadata
from pathlib import Path

HOST = "127.0.0.1"


def request(port: int, path: str, *, expected_status: int = 200) -> tuple[int, bytes]:
    try:
        # The demo service only listens on loopback and serves plain HTTP.
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=2) as response:
            status = response.status
            body = response.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = exc.read()
    if status != expected_status:
        raise RuntimeError(f"{path} returned {status}, expected {expected_status}: {body!r}")
    return status, body


def wait_for_port(process: subprocess.Popen[bytes], log: Path) -> int:
    for _attempt in range(50):
        output = log.read_text(encoding="utf-8", errors="replace")
        if process.poll() is not None:
            raise RuntimeError(f"mhc serve exited with status {process.returncode}: {output}")
        match = re.search(
            r"^\[OK\] Serving MinxiongHydroCast operations at http://127\.0\.0\.1:([0-9]+)$",
            output,
            re.MULTILINE,
        )
        if match:
            return int(match[1])
        time.sleep(0.1)
    raise RuntimeError("mhc serve did not report its listening port")


def main() -> None:
    distribution = metadata.distribution("minxiong-hydrocast")
    expected_release_tag = os.environ.get("MHC_EXPECTED_RELEASE_TAG")
    if expected_release_tag is not None:
        package_tag = f"v{distribution.version}"
        if expected_release_tag != package_tag:
            raise RuntimeError(
                "GitHub release tag must match the wheel version: "
                f"{expected_release_tag} != {package_tag}"
            )
    console_scripts = sorted(
        entry_point.name
        for entry_point in distribution.entry_points
        if entry_point.group == "console_scripts"
    )
    if console_scripts != ["mhc"]:
        raise RuntimeError(f"wheel must expose only the mhc executable: {console_scripts}")

    subprocess.run(["mhc", "--help"], check=True)
    with tempfile.TemporaryDirectory(prefix="mhc-wheel-smoke-") as temporary:
        root = Path(temporary)
        subprocess.run(["mhc", "event", "replay", "--demo", "--output", str(root / "replay.html")], check=True)
        coverage = root / "coverage.json"
        subprocess.run(["mhc", "data", "archive-coverage", "--demo", "--output", str(coverage)], check=True)
        coverage_report = json.loads(coverage.read_text())
        if coverage_report["totals"]["expected"] != 6 or coverage_report["totals"]["usable"] != 1:
            raise RuntimeError("installed archive coverage demo produced unexpected counts")
        if coverage_report["network_requests_performed"] != 0:
            raise RuntimeError("offline coverage demo must not make network requests")
        store = root / "operations"
        subprocess.run(
            [
                "mhc",
                "collect",
                "--region",
                "minxiong",
                "--mode",
                "demo",
                "--once",
                "--store",
                str(store),
                "--summary-output",
                str(root / "summary.json"),
                "--log-output",
                str(root / "runs.jsonl"),
            ],
            check=True,
        )
        server_log = root / "server.log"
        with server_log.open("wb") as log:
            server = subprocess.Popen(
                ["mhc", "serve", "--host", HOST, "--port", "0", "--store", str(store)],
                env={**os.environ, "PYTHONUNBUFFERED": "1"},
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        try:
            port = wait_for_port(server, server_log)
            request(port, "/healthz")
            _status, operator_body = request(port, "/")
            if "水情觀測" not in operator_body.decode("utf-8"):
                raise RuntimeError("installed operator template is missing")
            _status, readiness_body = request(port, "/readyz", expected_status=503)
            readiness = json.loads(readiness_body)
            if readiness["state"] != "demo" or readiness["ready"] is not False:
                raise RuntimeError(f"demo readiness must remain blocked: {readiness}")

            _status, status_body = request(port, "/api/v1/status")
            status = json.loads(status_body)
            expected_datasets = {
                "rainfall_alerts",
                "rain_gauges",
                "flood_sensors",
                "region_features",
                "location_reference",
            }
            if set(status["datasets"]) != expected_datasets:
                raise RuntimeError(f"unexpected demo datasets: {status['datasets']}")

            _status, metrics = request(port, "/metrics")
            if b"minxionghydrocast_ready 0" not in metrics:
                raise RuntimeError("Prometheus readiness metric is missing or unsafe")

            _status, forecast_body = request(port, "/api/v1/experimental-forecasts")
            forecast = json.loads(forecast_body)
            if forecast["available"] is not False:
                raise RuntimeError("demo forecast gate must remain blocked")
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)


if __name__ == "__main__":
    main()
