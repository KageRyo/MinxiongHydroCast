import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from minxionghydrocast.operations import snapshot_store
from minxionghydrocast.operations.snapshot_store import (
    DatasetPayload,
    RunLockError,
    SnapshotStore,
    SnapshotStoreError,
)

TAIPEI_TZ = ZoneInfo("Asia/Taipei")


def dataset() -> DatasetPayload:
    return DatasetPayload(
        name="rain_gauges",
        product_type="official_observation",
        records=[{"station": "Minxiong", "observed_at": "2026-07-11T10:00:00+08:00"}],
        fieldnames=["station", "observed_at"],
        health={
            "state": "healthy",
            "ready": True,
            "observed_at": "2026-07-11T10:00:00+08:00",
            "age_minutes": 0,
            "max_age_minutes": 30,
            "schema_sha256": "fixture",
            "schema_errors": [],
        },
    )


def publish(store: SnapshotStore, now: datetime) -> dict[str, object]:
    return store.publish(
        mode="live",
        started_at=now.isoformat(),
        completed_at=now.isoformat(),
        datasets=[dataset()],
        health={
            "state": "healthy",
            "ready": True,
            "datasets": {"rain_gauges": "healthy"},
        },
        now=now,
    )


def test_snapshot_store_publishes_immutable_dataset_and_latest_pointer(tmp_path):
    store = SnapshotStore(tmp_path / "operations")
    now = datetime(2026, 7, 11, 10, 0, tzinfo=TAIPEI_TZ)

    manifest = publish(store, now)

    assert store.read_latest()["snapshot_id"] == manifest["snapshot_id"]
    assert store.read_latest_attempt()["status"] == "ok"
    assert store.read_dataset(manifest, "rain_gauges") == [
        {"station": "Minxiong", "observed_at": "2026-07-11T10:00:00+08:00"}
    ]
    details = manifest["datasets"]["rain_gauges"]
    assert len(details["sha256"]) == 64
    assert len(details["schema_sha256"]) == 64
    assert store.verify_snapshot(manifest) == []


def test_snapshot_store_rejects_tampered_dataset(tmp_path):
    store = SnapshotStore(tmp_path / "operations")
    now = datetime(2026, 7, 11, 10, 0, tzinfo=TAIPEI_TZ)
    manifest = publish(store, now)
    details = manifest["datasets"]["rain_gauges"]
    dataset_path = (
        store.snapshots_dir / manifest["snapshot_id"] / details["path"]
    )
    dataset_path.write_text("corrupt\n", encoding="utf-8")

    assert store.verify_snapshot(manifest) == [
        "rain_gauges: dataset checksum mismatch",
        "rain_gauges: CSV header does not match manifest fields",
    ]
    with pytest.raises(SnapshotStoreError, match="dataset checksum mismatch"):
        store.read_dataset(manifest, "rain_gauges")


def test_failed_attempt_does_not_replace_latest_readable_snapshot(tmp_path):
    store = SnapshotStore(tmp_path / "operations")
    now = datetime(2026, 7, 11, 10, 0, tzinfo=TAIPEI_TZ)
    latest = publish(store, now)

    failed = store.publish_failure(
        mode="live",
        started_at=(now + timedelta(minutes=10)).isoformat(),
        completed_at=(now + timedelta(minutes=10)).isoformat(),
        failure_reason="source unavailable",
        now=now + timedelta(minutes=10),
    )

    assert store.read_latest()["snapshot_id"] == latest["snapshot_id"]
    assert store.read_latest_attempt()["snapshot_id"] == failed["snapshot_id"]
    assert store.read_latest_attempt()["status"] == "error"


def test_snapshot_store_rejects_manifest_outside_snapshot_directory(tmp_path):
    store = SnapshotStore(tmp_path / "operations")
    store.initialize()
    outside = tmp_path / "outside.json"
    outside.write_text("{}\n", encoding="utf-8")
    store.latest_path.write_text(
        json.dumps(
            {
                "manifest": "../../outside.json",
                "manifest_sha256": "not-used",
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(
        SnapshotStoreError,
        match="snapshot manifest is outside snapshots directory",
    ):
        store.read_latest()


def test_snapshot_store_round_trips_atomic_report(tmp_path):
    store = SnapshotStore(tmp_path / "operations")

    path = store.write_report("shadow_report.json", {"shadow_gate_passed": False})

    assert path == store.root / "shadow_report.json"
    assert store.read_report("shadow_report.json") == {"shadow_gate_passed": False}


def test_collection_lock_rejects_overlapping_process(tmp_path):
    store = SnapshotStore(tmp_path / "operations")

    with store.collection_lock():
        with pytest.raises(RunLockError, match="collection already running"):
            with store.collection_lock():
                pass


@pytest.mark.parametrize(
    "recorded_pid",
    [os.getpid(), os.getppid(), 99_999_999],
    ids=["own-pid", "other-live-pid", "dead-pid"],
)
def test_collection_lock_ignores_pid_left_by_a_killed_run(tmp_path, recorded_pid):
    # After a restart, or in a container where every run is PID 1, the PID of a killed run can
    # belong to this process or to an unrelated live one.
    store = SnapshotStore(tmp_path / "operations")
    store.initialize()
    store.lock_path.write_text(
        json.dumps({"pid": recorded_pid, "acquired_at": "2026-07-11T10:00:00+08:00"}),
        encoding="utf-8",
    )

    with store.collection_lock():
        lock = json.loads(store.lock_path.read_text(encoding="utf-8"))
        assert lock["pid"] == os.getpid()

    assert not store.lock_path.exists()


def test_collection_lock_is_held_across_processes_until_the_owner_dies(tmp_path):
    store = SnapshotStore(tmp_path / "operations")
    owner = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import sys, time\n"
            "from pathlib import Path\n"
            "from minxionghydrocast.operations.snapshot_store import SnapshotStore\n"
            "with SnapshotStore(Path(sys.argv[1])).collection_lock():\n"
            "    print('locked', flush=True)\n"
            "    time.sleep(60)\n",
            str(store.root),
        ],
        env={**os.environ, "PYTHONPATH": str(Path(snapshot_store.__file__).parents[2])},
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert owner.stdout.readline() == "locked\n"
        with pytest.raises(RunLockError, match="collection already running"):
            with store.collection_lock():
                pass
    finally:
        owner.kill()
        owner.communicate()

    with store.collection_lock():
        pass


def test_prune_removes_expired_unreferenced_snapshots(tmp_path):
    store = SnapshotStore(tmp_path / "operations")
    old = datetime(2026, 7, 1, 10, 0, tzinfo=TAIPEI_TZ)
    recent = datetime(2026, 7, 11, 10, 0, tzinfo=TAIPEI_TZ)
    old_manifest = publish(store, old)
    recent_manifest = publish(store, recent)

    removed = store.prune(retention_days=5, now=recent)

    assert removed == [old_manifest["snapshot_id"]]
    assert store.read_latest()["snapshot_id"] == recent_manifest["snapshot_id"]


@pytest.mark.parametrize("content", ["", "[]", '{"completed_at": "2026-07-01T10:00:00"}'])
def test_prune_keeps_unreadable_manifests_and_removes_the_rest(tmp_path, content):
    store = SnapshotStore(tmp_path / "operations")
    old = datetime(2026, 7, 1, 10, 0, tzinfo=TAIPEI_TZ)
    recent = datetime(2026, 7, 11, 10, 0, tzinfo=TAIPEI_TZ)
    damaged = publish(store, old)["snapshot_id"]
    expired = publish(store, old)["snapshot_id"]
    publish(store, recent)
    (store.snapshots_dir / damaged / "manifest.json").write_text(content, encoding="utf-8")

    assert store.prune(retention_days=5, now=recent) == [expired]
    assert (store.snapshots_dir / damaged).is_dir()


def test_interrupted_failure_record_leaves_no_partial_snapshot(tmp_path, monkeypatch):
    store = SnapshotStore(tmp_path / "operations")

    def killed_while_writing(path, payload):
        path.write_bytes(payload[:10])
        raise KeyboardInterrupt

    monkeypatch.setattr(snapshot_store, "_write_bytes_durable", killed_while_writing)
    with pytest.raises(KeyboardInterrupt):
        store.publish_failure(
            mode="live",
            started_at="2026-07-11T10:00:00+08:00",
            completed_at="2026-07-11T10:00:00+08:00",
            failure_reason="source unavailable",
        )

    assert store.scan_manifests() == ([], [])
