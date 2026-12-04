"""The repo's committed gate records against the code and the docs: the
shipped model is the one the records say passed, and the gate table in
docs/ep-model.md is the one the records render."""

from __future__ import annotations

from pathlib import Path

import pytest

from fpl import gates
from fpl.ep import DEFAULT_CONFIG, ModelConfig

REPO = Path(__file__).resolve().parent.parent
GATES_ROOT = REPO / "data" / "model" / "gates"
COMBINED = GATES_ROOT / "combined.json"
EP_MODEL_DOC = REPO / "docs" / "ep-model.md"


@pytest.mark.parametrize("combined", [pytest.param(
    COMBINED, id="combined-record" if COMBINED.exists() else "no-combined-record-yet")])
def test_default_config_matches_gate_records(combined):
    """Production runs what the gates shipped plus what the user overrode."""
    if not combined.exists():
        return
    record = gates.read_record(GATES_ROOT, gates.COMBINED)
    overrides = gates.load_overrides(GATES_ROOT)
    assert DEFAULT_CONFIG == gates.production_config(record, overrides)


def test_every_committed_override_changes_a_model_setting():
    """A user override names a ModelConfig field (load_overrides refuses
    anything else) and moves production off the gate-shipped value."""
    if not COMBINED.exists():
        return
    shipped = ModelConfig(**gates.read_record(GATES_ROOT, gates.COMBINED).shipped_config)
    for override in gates.load_overrides(GATES_ROOT):
        assert getattr(shipped, override.field) != override.config_value, override.field
        assert getattr(DEFAULT_CONFIG, override.field) == override.config_value, override.field


def test_ep_model_gate_block_matches_records():
    block = gates.block(EP_MODEL_DOC.read_text(encoding="utf-8"))
    rendered = gates.render(gates.load_records(GATES_ROOT), gates.load_overrides(GATES_ROOT))
    assert block.strip() == rendered.strip()


@pytest.mark.parametrize("path", sorted((GATES_ROOT / gates.ARCHIVE_DIR).glob("*.json")),
                         ids=lambda path: path.name)
def test_archived_records_still_validate(path):
    gates.GateRecord.model_validate_json(path.read_text(encoding="utf-8"))


def test_manifest_starts_with_the_baseline_entry():
    entries = gates.load_manifest(GATES_ROOT / gates.MANIFEST)
    assert entries[0] == gates.ManifestEntry(name="baseline", kind="model", argv=())


def test_every_manifest_entry_parses_against_the_recorded_baseline():
    """--record-all parses every entry before it scores any, so one that
    does not parse stops the whole run."""
    from fpl.backtest import _entry_variant, _recorded_baseline

    baseline = _recorded_baseline(GATES_ROOT)
    for entry in gates.load_manifest(GATES_ROOT / gates.MANIFEST):
        _entry_variant(entry, baseline)


def test_p4_calibrated_positions_match_record():
    if not COMBINED.exists():
        return
    from fpl import objective
    from fpl.models import Position

    p4 = gates.read_record(GATES_ROOT, gates.COMBINED).comparison["p4"]
    calibrated = frozenset(
        Position[pos] for pos, v in p4.items()
        if v["starters"] is not None and v["starters"]["skill"] is not None
        and v["starters"]["skill"] > 0)
    assert objective.P4_CALIBRATED == calibrated
