"""Failed CWA requests must not expose the API key through chained tracebacks or logs."""

import logging
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
import requests

from minxionghydrocast.ingestion.credentials import redact_authorization_url
from minxionghydrocast.ingestion.cwa_event_collector import (
    CwaEventFrame,
    CwaEventPlan,
    download_event_frames,
)
from minxionghydrocast.ingestion.cwa_file_api import CwaDownloadRequest, download_cwa_file
from minxionghydrocast.ingestion.cwa_history import CwaHistoryRequest, fetch_history_index
from minxionghydrocast.ingestion.cwa_history_data import (
    CwaHistoryDataRequest,
    download_history_data,
)
from minxionghydrocast.ingestion.cwa_rainfall_api import CwaRainGaugeAdapter
from minxionghydrocast.ingestion.http_client import ReliableJsonClient, RetryPolicy
from minxionghydrocast.pipelines import event_discovery

API_KEY = "CWA-REAL-SECRET"
DATA_TIME = "2026-07-02T15:30:00+08:00"


def failing_get(url, *, params=None, **_kwargs):
    # requests puts the full URL, including the Authorization query value, in its message.
    prepared = requests.Request("GET", url, params=params).prepare()
    assert API_KEY in prepared.url
    raise requests.ConnectionError(f"Max retries exceeded with url: {prepared.url}")


def not_found(url, *, params=None, **_kwargs):
    # A frame that CWA no longer serves. raise_for_status() puts the full URL in its message.
    response = requests.Response()
    response.status_code = 404
    response.url = requests.Request("GET", url, params=params).prepare().url
    assert API_KEY in response.url
    return response


@pytest.fixture(params=[(failing_get, "ConnectionError"), (not_found, "HTTPError")], ids=lambda p: p[1])
def failure(request):
    return request.param


def rain_gauges(_tmp_path, http_get):
    CwaRainGaugeAdapter(
        authorization=API_KEY,
        county_code="10010",
        client=ReliableJsonClient(
            http_get=http_get,
            retry_policy=RetryPolicy(attempts=2, backoff_seconds=0),
            minimum_interval_seconds=0,
        ),
    ).collect()


def file_api(tmp_path, http_get):
    download_cwa_file(
        CwaDownloadRequest(data_id="O-A0059-001"),
        authorization=API_KEY,
        output_path=tmp_path / "radar.json",
        http_get=http_get,
        retry_attempts=1,
    )


def history_index(_tmp_path, http_get):
    fetch_history_index(
        CwaHistoryRequest(data_id="O-A0059-001"),
        authorization=API_KEY,
        http_get=http_get,
    )


def history_data(tmp_path, http_get):
    download_history_data(
        CwaHistoryDataRequest(data_id="O-A0002-001", data_time=DATA_TIME),
        authorization=API_KEY,
        output_path=tmp_path / "gauge.xml",
        http_get=http_get,
    )


def event_frames(tmp_path, http_get):
    frame = CwaEventFrame(data_time=DATA_TIME, url="", filename="frame.json", file_format="JSON")
    download_event_frames(
        CwaEventPlan(
            event_id="event",
            data_id="O-A0059-001",
            start_time=DATA_TIME,
            end_time=DATA_TIME,
            frame_count=1,
            frames=(frame,),
        ),
        output_dir=tmp_path,
        authorization=API_KEY,
        http_get=http_get,
        retry_attempts=1,
    )


@pytest.mark.parametrize(
    "request_source",
    [rain_gauges, file_api, history_index, history_data, event_frames],
)
def test_failed_request_traceback_hides_api_key(request_source, failure, tmp_path, caplog):
    http_get, error_name = failure
    with caplog.at_level(logging.DEBUG), pytest.raises(RuntimeError) as exc_info:
        request_source(tmp_path, http_get)

    rendered = "".join(traceback.format_exception(exc_info.value))
    assert error_name in rendered
    assert exc_info.value.__cause__ is None
    assert exc_info.value.__context__ is None
    assert API_KEY not in rendered
    assert API_KEY not in caplog.text


def interrupt(_seconds):
    raise KeyboardInterrupt


@pytest.mark.parametrize("command", ["file", "frames", "json"])
def test_interrupting_a_retry_wait_hides_api_key(command, monkeypatch, tmp_path):
    monkeypatch.setattr("time.sleep", interrupt)
    frame = CwaEventFrame(data_time=DATA_TIME, url="", filename="frame.json", file_format="JSON")
    with pytest.raises(KeyboardInterrupt) as exc_info:
        if command == "file":
            download_cwa_file(
                CwaDownloadRequest(data_id="O-A0059-001"),
                authorization=API_KEY,
                output_path=tmp_path / "radar.json",
                http_get=failing_get,
            )
        elif command == "frames":
            download_event_frames(
                CwaEventPlan(
                    event_id="event",
                    data_id="O-A0059-001",
                    start_time=DATA_TIME,
                    end_time=DATA_TIME,
                    frame_count=1,
                    frames=(frame,),
                ),
                output_dir=tmp_path,
                authorization=API_KEY,
                http_get=failing_get,
            )
        else:
            CwaRainGaugeAdapter(
                authorization=API_KEY,
                county_code="10010",
                client=ReliableJsonClient(http_get=failing_get, sleep=interrupt),
            ).collect()

    assert API_KEY not in "".join(traceback.format_exception(exc_info.value))


class MalformedHeaderHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.wfile.write(b"HTTP/1.1 200 OK\r\nbroken header line\r\nContent-Length: 0\r\n\r\n")

    def log_message(self, *_args):
        pass


def test_urllib3_logs_hide_api_key(caplog):
    server = HTTPServer(("127.0.0.1", 0), MalformedHeaderHandler)
    thread = threading.Thread(target=server.handle_request)
    thread.start()
    try:
        with caplog.at_level(logging.DEBUG):
            requests.get(
                f"http://127.0.0.1:{server.server_port}/x",
                params={"Authorization": API_KEY, "format": "JSON"},
                timeout=10,
            )
    finally:
        thread.join(10)
        server.server_close()

    # One message each from urllib3.connection (WARNING) and urllib3.connectionpool (DEBUG).
    assert "Failed to parse headers" in caplog.text
    assert caplog.text.count("/x?Authorization=REDACTED&format=JSON") == 2
    assert API_KEY not in caplog.text


@pytest.mark.parametrize(
    "url",
    [
        f"https://host/x?Authorization={API_KEY}&format=JSON",
        f"https://host/x?authorization={API_KEY}",
        f"https://host/login?next=%2Fx%3FAuthorization%3D{API_KEY}%26format%3DJSON&lang=zh",
        "https://host/login?next=CWA-01234567-89AB-CDEF-0123-456789ABCDEF",
    ],
)
def test_redirect_targets_are_stored_without_api_key(url):
    redacted = redact_authorization_url(url)

    assert API_KEY not in redacted
    assert "CWA-01234567" not in redacted
    assert redacted.startswith("https://host/")
    assert "REDACTED" in redacted


def test_event_discovery_failure_log_hides_api_key(failure, monkeypatch, tmp_path, caplog):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CWA_API_KEY", API_KEY)
    monkeypatch.setenv("WRA_API_KEY", "WRA-REAL-SECRET")
    monkeypatch.setattr(event_discovery, "verified_get", failure[0])
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "mhc event discover",
            "--data-root",
            str(tmp_path / "data"),
            "--repository-root",
            str(tmp_path / "repository"),
            "--retry-attempts",
            "1",
        ],
    )

    with pytest.raises(SystemExit):
        event_discovery.main()

    assert "event discovery failed" in caplog.text
    assert API_KEY not in caplog.text
