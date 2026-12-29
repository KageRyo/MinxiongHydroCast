"""Failed CWA requests must not expose the API key through chained tracebacks or logs."""

import logging
import sys
import traceback

import pytest
import requests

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


def rain_gauges(_tmp_path):
    CwaRainGaugeAdapter(
        authorization=API_KEY,
        county_code="10010",
        client=ReliableJsonClient(
            http_get=failing_get,
            retry_policy=RetryPolicy(attempts=2, backoff_seconds=0),
            minimum_interval_seconds=0,
        ),
    ).collect()


def file_api(tmp_path):
    download_cwa_file(
        CwaDownloadRequest(data_id="O-A0059-001"),
        authorization=API_KEY,
        output_path=tmp_path / "radar.json",
        http_get=failing_get,
        retry_attempts=1,
    )


def history_index(_tmp_path):
    fetch_history_index(
        CwaHistoryRequest(data_id="O-A0059-001"),
        authorization=API_KEY,
        http_get=failing_get,
    )


def history_data(tmp_path):
    download_history_data(
        CwaHistoryDataRequest(data_id="O-A0002-001", data_time=DATA_TIME),
        authorization=API_KEY,
        output_path=tmp_path / "gauge.xml",
        http_get=failing_get,
    )


def event_frames(tmp_path):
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
        http_get=failing_get,
        retry_attempts=1,
    )


@pytest.mark.parametrize(
    "request_source",
    [rain_gauges, file_api, history_index, history_data, event_frames],
)
def test_failed_request_traceback_hides_api_key(request_source, tmp_path, caplog):
    with caplog.at_level(logging.DEBUG), pytest.raises(RuntimeError) as exc_info:
        request_source(tmp_path)

    rendered = "".join(traceback.format_exception(exc_info.value))
    assert "ConnectionError" in rendered
    assert API_KEY not in rendered
    assert API_KEY not in caplog.text


def test_event_discovery_failure_log_hides_api_key(monkeypatch, tmp_path, caplog):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CWA_API_KEY", API_KEY)
    monkeypatch.setenv("WRA_API_KEY", "WRA-REAL-SECRET")
    monkeypatch.setattr(event_discovery, "verified_get", failing_get)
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
