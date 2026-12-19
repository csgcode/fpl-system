import json
from datetime import datetime, timedelta, timezone

import pytest

from fpl.store import (
    ArchiveCollisionError,
    SnapshotMissingError,
    SnapshotStore,
    UnsafeSnapshotNameError,
)


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2026, 8, 21, 12, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, hours: float = 0, microseconds: float = 0) -> None:
        self.now += timedelta(hours=hours, microseconds=microseconds)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def store(tmp_path, clock) -> SnapshotStore:
    return SnapshotStore(tmp_path, now=clock)


def test_save_load_roundtrip_with_fetch_metadata(store, clock):
    store.save(2, "bootstrap", {"a": 1}, "https://example.test/api")
    assert store.load(2, "bootstrap") == {"a": 1}
    assert store.fetched_at(2, "bootstrap") == clock.now


def test_age_hours_tracks_clock(store, clock):
    store.save(2, "bootstrap", {}, "url")
    clock.advance(hours=6)
    assert store.age_hours(2, "bootstrap") == pytest.approx(6.0)


def test_age_hours_none_when_missing(store):
    assert store.age_hours(2, "bootstrap") is None


def test_refresh_archives_previous_snapshot(store, clock, tmp_path):
    store.save(2, "bootstrap", {"version": 1}, "url")
    clock.advance(hours=1)
    store.save(2, "bootstrap", {"version": 2}, "url")

    assert store.load(2, "bootstrap") == {"version": 2}
    archived = list((tmp_path / "gw2" / ".archive").glob("bootstrap-*.json"))
    assert len(archived) == 1
    assert '"version": 1' in archived[0].read_text()


def test_sub_second_refreshes_both_survive_in_archive(store, clock, tmp_path):
    store.save(2, "bootstrap", {"version": 1}, "url")
    clock.advance(microseconds=1)
    store.save(2, "bootstrap", {"version": 2}, "url")
    clock.advance(microseconds=1)
    store.save(2, "bootstrap", {"version": 3}, "url")

    archived = sorted((tmp_path / "gw2" / ".archive").glob("bootstrap-*.json"))
    assert len(archived) == 2
    assert {p.read_text() for p in archived} >= {'{\n "version": 1\n}'}
    assert store.load(2, "bootstrap") == {"version": 3}


def test_archive_collision_refuses_to_replace_earlier_snapshot(store, tmp_path):
    """A stopped clock makes two archives claim the same stamp; the earlier
    snapshot must survive, even at the cost of failing the write."""
    store.save(2, "bootstrap", {"version": 1}, "url")
    store.save(2, "bootstrap", {"version": 2}, "url")
    with pytest.raises(ArchiveCollisionError):
        store.save(2, "bootstrap", {"version": 3}, "url")

    archived = list((tmp_path / "gw2" / ".archive").glob("bootstrap-*.json"))
    assert len(archived) == 1
    assert '"version": 1' in archived[0].read_text()
    assert store.load(2, "bootstrap") == {"version": 2}


def test_load_missing_raises_typed_error(store):
    with pytest.raises(SnapshotMissingError):
        store.load(3, "fixtures")


def test_snapshot_missing_error_carries_optional_hint(store):
    error = SnapshotMissingError(3, "bootstrap")
    assert error.fetch_hint is None
    assert error.with_hint("bootstrap --gw 3").fetch_hint == "bootstrap --gw 3"


def test_nested_snapshot_names(store):
    store.save(2, "players/summary-7", {"history": []}, "url")
    assert store.exists(2, "players/summary-7")
    assert store.load(2, "players/summary-7") == {"history": []}


@pytest.mark.parametrize(
    "name",
    [
        "../escape",
        "players/../../escape",
        "/etc/passwd",
        "..",
        "",
        "players//summary-7",
    ],
)
def test_unsafe_names_are_rejected(store, name):
    with pytest.raises(UnsafeSnapshotNameError):
        store.save(2, name, {}, "url")


def test_unsafe_name_never_writes_outside_the_root(store, tmp_path):
    with pytest.raises(UnsafeSnapshotNameError):
        store.save(2, "../../escape", {}, "url")
    assert not (tmp_path.parent / "escape.json").exists()


def test_fetched_at_none_when_meta_missing(store, tmp_path):
    store.save(2, "bootstrap", {"a": 1}, "url")
    (tmp_path / "gw2" / ".meta" / "bootstrap.json").unlink()
    assert store.fetched_at(2, "bootstrap") is None
    assert store.age_hours(2, "bootstrap") is None


@pytest.mark.parametrize(
    "meta_text",
    ["not json at all", "{}", '{"fetched_at": null}', '{"fetched_at": "nonsense"}',
     '{"fetched_at": 17}', "[]"],
)
def test_fetched_at_none_when_meta_unusable(store, tmp_path, meta_text):
    store.save(2, "bootstrap", {"a": 1}, "url")
    (tmp_path / "gw2" / ".meta" / "bootstrap.json").write_text(meta_text)
    assert store.fetched_at(2, "bootstrap") is None
    assert store.age_hours(2, "bootstrap") is None


def test_fetched_at_coerces_naive_timestamp_to_utc(store, tmp_path, clock):
    store.save(2, "bootstrap", {"a": 1}, "url")
    (tmp_path / "gw2" / ".meta" / "bootstrap.json").write_text(
        '{"fetched_at": "2026-08-21T06:00:00", "source_url": "url"}'
    )
    assert store.fetched_at(2, "bootstrap") == datetime(
        2026, 8, 21, 6, 0, tzinfo=timezone.utc
    )
    assert store.age_hours(2, "bootstrap") == pytest.approx(6.0)


def test_corrupt_meta_still_archives_on_refresh(store, tmp_path):
    store.save(2, "bootstrap", {"version": 1}, "url")
    (tmp_path / "gw2" / ".meta" / "bootstrap.json").write_text("corrupt")
    store.save(2, "bootstrap", {"version": 2}, "url")
    assert store.load(2, "bootstrap") == {"version": 2}
    assert list((tmp_path / "gw2" / ".archive").glob("bootstrap-*.json"))


def test_interrupted_write_leaves_the_previous_snapshot_intact(
    store, clock, tmp_path, monkeypatch
):
    store.save(2, "bootstrap", {"version": 1}, "url")
    clock.advance(hours=1)
    monkeypatch.setattr(
        "fpl.store.os.replace", lambda *_: (_ for _ in ()).throw(OSError("disk full"))
    )

    with pytest.raises(OSError):
        store.save(2, "bootstrap", {"version": 2}, "url")

    archived = list((tmp_path / "gw2" / ".archive").glob("bootstrap-*.json"))
    assert len(archived) == 1
    assert '"version": 1' in archived[0].read_text()
    assert not (tmp_path / "gw2" / "bootstrap.json").exists()


def test_save_leaves_no_temp_files_behind(store, tmp_path):
    store.save(2, "bootstrap", {"a": 1}, "url")
    assert not list((tmp_path / "gw2").glob("*.tmp"))
    assert not list((tmp_path / "gw2" / ".meta").glob("*.tmp"))


def test_save_text_writes_utf8_with_archive_and_sidecar(store, clock, tmp_path):
    path = store.save_text(2, "players-slim.csv", "id,name\n1,Ødegaard\n", "derived://x")
    assert path.read_text(encoding="utf-8").endswith("Ødegaard\n")
    assert store.file_path(2, "players-slim.csv") == path

    clock.advance(hours=1)
    store.save_text(2, "players-slim.csv", "id,name\n2,Muñoz\n", "derived://x")
    archived = list((tmp_path / "gw2" / ".archive").glob("players-slim-*.csv"))
    assert len(archived) == 1
    assert "Ødegaard" in archived[0].read_text(encoding="utf-8")
    meta = (tmp_path / "gw2" / ".meta" / "players-slim.csv").read_text()
    assert "derived://x" in meta


def test_save_text_meta_does_not_collide_with_json_snapshot(store, tmp_path):
    store.save(2, "prior-season", {"players": {}}, "url")
    store.save_text(2, "prior-season.csv", "x\n", "url")
    assert (tmp_path / "gw2" / ".meta" / "prior-season.json").is_file()
    assert (tmp_path / "gw2" / ".meta" / "prior-season.csv").is_file()


def test_save_records_final_and_basis_in_the_sidecar(store, clock):
    store.save(8, "event-live-e7", {}, "url", final=True, basis="x")

    meta = store.meta(8, "event-live-e7")
    assert meta["final"] is True
    assert meta["basis"] == "x"
    assert store.fetched_at(8, "event-live-e7") == clock.now


def test_save_records_a_reason_when_given(store):
    store.save(8, "event-live-e7", {}, "url", reason="refetch requested")
    assert store.meta(8, "event-live-e7")["reason"] == "refetch requested"


def test_old_sidecar_without_final_reads_as_not_final(store, tmp_path):
    store.save(2, "bootstrap", {}, "url")
    (tmp_path / "gw2" / ".meta" / "bootstrap.json").write_text(
        '{"fetched_at": "2026-08-21T06:00:00+00:00", "source_url": "url"}'
    )

    meta = store.meta(2, "bootstrap")
    assert meta["final"] is False
    assert meta["source_url"] == "url"
    assert store.is_final(2, "bootstrap") is False


@pytest.mark.parametrize("meta_text", ["{corrupt", "[]", '{"final": "yes"}'])
def test_unusable_sidecar_is_never_final(store, tmp_path, meta_text):
    store.save(2, "bootstrap", {}, "url")
    (tmp_path / "gw2" / ".meta" / "bootstrap.json").write_text(meta_text)
    assert store.is_final(2, "bootstrap") is False


def test_meta_of_a_missing_snapshot_is_not_final(store):
    assert store.meta(2, "bootstrap") == {"final": False}
    assert store.is_final(2, "bootstrap") is False


def test_non_final_save_keeps_the_sidecar_shape(store, tmp_path):
    store.save(2, "bootstrap", {}, "url")
    meta = json.loads((tmp_path / "gw2" / ".meta" / "bootstrap.json").read_text())
    assert set(meta) == {"fetched_at", "source_url"}


def _bootstrap_showing(checked: tuple[int, ...]) -> dict:
    return {"events": [{"id": r, "data_checked": True} for r in checked]}


def _save_at(root, when, gw, name, payload, **kwargs):
    SnapshotStore(root, now=lambda: when).save(gw, name, payload, "url", **kwargs)


T0 = datetime(2026, 9, 1, 12, 0, tzinfo=timezone.utc)


def test_a_final_sidecar_proves_an_event_live_final(tmp_path):
    from fpl.store import live_final

    _save_at(tmp_path, T0, 8, "event-live-e7", {}, final=True, basis="x")

    proof = live_final(tmp_path, 8, 7)

    assert proof is not None
    assert proof.path == tmp_path / "gw8" / ".meta" / "event-live-e7.json"
    assert proof.fetched_at == T0
    assert proof.basis == f"gw8/.meta/event-live-e7.json final sidecar, fetched {T0.isoformat()}"


@pytest.mark.parametrize("bootstrap_gw", [8, 9])
@pytest.mark.parametrize("lead", [timedelta(hours=2), timedelta(0)])
def test_a_kept_later_bootstrap_fetched_at_or_before_proves_it(tmp_path, bootstrap_gw, lead):
    from fpl.store import live_final

    _save_at(tmp_path, T0 - lead, bootstrap_gw, "bootstrap", _bootstrap_showing((7,)))
    _save_at(tmp_path, T0, 8, "event-live-e7", {})

    proof = live_final(tmp_path, 8, 7)

    assert proof is not None
    assert proof.path == tmp_path / f"gw{bootstrap_gw}" / "bootstrap.json"
    assert proof.fetched_at == T0 - lead
    assert proof.basis == (f"gw{bootstrap_gw}/bootstrap.json fetched "
                           f"{(T0 - lead).isoformat()} shows event 7 data_checked")
    assert SnapshotStore(tmp_path).is_final(8, "event-live-e7") is True


def test_a_bootstrap_fetched_after_the_snapshot_proves_nothing(tmp_path):
    from fpl.store import live_final

    _save_at(tmp_path, T0, 8, "event-live-e7", {})
    _save_at(tmp_path, T0 + timedelta(seconds=1), 8, "bootstrap", _bootstrap_showing((7,)))

    assert live_final(tmp_path, 8, 7) is None


def test_a_bootstrap_not_showing_the_round_checked_proves_nothing(tmp_path):
    from fpl.store import live_final

    _save_at(tmp_path, T0 - timedelta(hours=1), 8, "bootstrap", _bootstrap_showing((6,)))
    _save_at(tmp_path, T0, 8, "event-live-e7", {})

    assert live_final(tmp_path, 8, 7) is None


def test_a_bootstrap_of_the_round_or_earlier_proves_nothing(tmp_path):
    from fpl.store import live_final

    _save_at(tmp_path, T0 - timedelta(hours=1), 7, "bootstrap", _bootstrap_showing((7,)))
    _save_at(tmp_path, T0, 8, "event-live-e7", {})

    assert live_final(tmp_path, 8, 7) is None


def test_an_archived_bootstrap_proves_nothing(tmp_path):
    """Archives are git-ignored: a proof must be reproducible from tracked files."""
    from fpl.store import live_final

    _save_at(tmp_path, T0 - timedelta(hours=2), 8, "bootstrap", _bootstrap_showing((7,)))
    _save_at(tmp_path, T0 + timedelta(hours=1), 8, "bootstrap", _bootstrap_showing((7,)))
    _save_at(tmp_path, T0, 8, "event-live-e7", {})

    assert list((tmp_path / "gw8" / ".archive").glob("bootstrap-*.json"))
    assert live_final(tmp_path, 8, 7) is None
    assert SnapshotStore(tmp_path).is_final(8, "event-live-e7") is False


def test_no_snapshot_or_no_fetch_time_is_not_final(tmp_path):
    from fpl.store import live_final

    _save_at(tmp_path, T0 - timedelta(hours=1), 8, "bootstrap", _bootstrap_showing((7,)))
    assert live_final(tmp_path, 8, 7) is None

    _save_at(tmp_path, T0, 8, "event-live-e7", {})
    (tmp_path / "gw8" / ".meta" / "event-live-e7.json").write_text("{corrupt")
    assert live_final(tmp_path, 8, 7) is None


def test_an_unreadable_bootstrap_proves_nothing(tmp_path):
    from fpl.store import live_final

    _save_at(tmp_path, T0 - timedelta(hours=1), 8, "bootstrap", _bootstrap_showing((7,)))
    (tmp_path / "gw8" / "bootstrap.json").write_text("{corrupt")
    _save_at(tmp_path, T0, 8, "event-live-e7", {})

    assert live_final(tmp_path, 8, 7) is None


def test_dir_name_keys_snapshot_directories(tmp_path):
    store = SnapshotStore(tmp_path, dir_name=str)
    store.save(8455, "history", {"a": 1}, "seed://test")
    store.save(8455, "history", {"a": 2}, "seed://test")
    assert json.loads((tmp_path / "8455" / "history.json").read_text()) == {"a": 2}
    assert (tmp_path / "8455" / ".meta" / "history.json").is_file()
    assert len(list((tmp_path / "8455" / ".archive").glob("history-*.json"))) == 1
