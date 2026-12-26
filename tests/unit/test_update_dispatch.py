# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — dispatch updater tests.
"""Tests for the benchmark-result dispatch table updater."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools import update_dispatch


def test_rewrite_dispatch_preserves_last_updated_when_timestamp_is_none() -> None:
    """Without a timestamp the table text is unchanged."""
    text = (
        'schema_version = "1.0.0"\n'
        'last_updated = "2026-06-04T1024"\n'
        "\n"
        "[kernels]\n"
        '"kinematic.merge_window" = ["rust", "python"]\n'
    )

    after = update_dispatch.rewrite_dispatch(
        text,
        {"kinematic.merge_window": ["rust", "python"]},
        new_last_updated=None,
    )

    assert after == text


def _write_result(directory: Path, stem: str, kernel: str, ordering: list[tuple[str, float]]) -> None:
    tests = [{"name": f"test_bench_{backend}_step", "mean_ns": mean} for backend, mean in ordering]
    (directory / f"{stem}.json").write_text(json.dumps({"kernel": kernel, "tests": tests}), encoding="utf-8")


def _measured_rust_before_python(directory: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Give the tool one result file in which Rust is faster than Python."""
    results = directory / "results"
    results.mkdir()
    _write_result(results, "merge_window", "merge_window", [("python", 30.0), ("rust", 10.0)])
    monkeypatch.setattr(update_dispatch, "RESULTS_DIR", results)


def test_collect_backend_orderings_ranks_the_fastest_first(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Backends are ranked by the sum of their means, fastest first."""
    monkeypatch.setattr(update_dispatch, "RESULTS_DIR", tmp_path)
    _write_result(
        tmp_path,
        "capacitor_bank",
        "capacitor_bank",
        [("python", 30.0), ("rust", 10.0), ("julia", 5.0), ("julia", 15.0)],
    )
    assert update_dispatch.collect_backend_orderings() == {"lifecycle.capacitor_bank": ["rust", "julia", "python"]}


def test_collect_backend_orderings_names_the_kernel(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A known kernel gets its domain, an unknown one keeps its name, a missing name is that of the file."""
    monkeypatch.setattr(update_dispatch, "RESULTS_DIR", tmp_path)
    _write_result(tmp_path, "a", "merge_window", [("rust", 1.0)])
    _write_result(tmp_path, "b", "mystery", [("rust", 1.0)])
    tests = [{"name": "test_bench_rust_step", "mean_ns": 1.0}]
    (tmp_path / "file_name.json").write_text(json.dumps({"tests": tests}), encoding="utf-8")
    assert set(update_dispatch.collect_backend_orderings()) == {"kinematic.merge_window", "mystery", "file_name"}


def test_collect_backend_orderings_skips_records_without_backend_or_mean(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Records without a backend in their name or a numeric mean do not rank."""
    monkeypatch.setattr(update_dispatch, "RESULTS_DIR", tmp_path)
    tests = [
        {"name": "test_capacitor_step", "mean_ns": 1.0},
        {"name": "test_bench_rust_step", "mean_ns": "slow"},
        {"name": "test_bench_python_step", "mean_ns": 5.0},
    ]
    (tmp_path / "a.json").write_text(json.dumps({"kernel": "merge_window", "tests": tests}), encoding="utf-8")
    assert update_dispatch.collect_backend_orderings() == {"kinematic.merge_window": ["python"]}


def test_collect_backend_orderings_missing_dir_is_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A missing results directory gives no rankings."""
    monkeypatch.setattr(update_dispatch, "RESULTS_DIR", tmp_path / "absent")
    assert update_dispatch.collect_backend_orderings() == {}


def test_collect_backend_orderings_skips_invalid_and_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Invalid and empty result files are skipped."""
    monkeypatch.setattr(update_dispatch, "RESULTS_DIR", tmp_path)
    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "no_tests.json").write_text(json.dumps({"kernel": "merge_window", "tests": []}), encoding="utf-8")
    (tmp_path / "no_backend.json").write_text(
        json.dumps({"kernel": "merge_window", "tests": [{"name": "plain", "mean_ns": 1.0}]}), encoding="utf-8"
    )
    assert update_dispatch.collect_backend_orderings() == {}


def test_rewrite_dispatch_replaces_ranked_and_refreshes_timestamp() -> None:
    """Ranked kernels are rewritten with comments kept, unranked ones untouched, and the timestamp refreshed."""
    text = (
        'last_updated = "2026-01-01T0000"\n'
        '"kinematic.merge_window" = ["python", "rust"]    # comment\n'
        '"lifecycle.capacitor_bank" = ["python"]\n'
    )
    after = update_dispatch.rewrite_dispatch(
        text,
        {"kinematic.merge_window": ["rust", "python"]},
        new_last_updated="2026-06-22T1300",
    )
    assert 'last_updated = "2026-06-22T1300"' in after
    assert '"kinematic.merge_window" = ["rust", "python"]    # comment' in after
    assert '"lifecycle.capacitor_bank" = ["python"]' in after  # unranked kernel untouched


def test_rewrite_dispatch_preserves_absent_trailing_newline() -> None:
    """A table without a final newline stays without one."""
    text = '"kinematic.merge_window" = ["python"]'
    after = update_dispatch.rewrite_dispatch(text, {}, new_last_updated=None)
    assert after == text
    assert not after.endswith("\n")


@pytest.mark.parametrize(
    ("existing", "measured", "expected"),
    [
        (["rust", "python", "mojo", "julia"], ["rust", "python", "julia"], ["rust", "python", "mojo", "julia"]),
        (["rust", "python", "mojo", "julia"], ["python", "rust", "julia"], ["python", "rust", "mojo", "julia"]),
        (["python"], ["rust", "python"], ["python", "rust"]),
    ],
)
def test_rewrite_dispatch_keeps_the_slot_of_an_unmeasured_backend(
    existing: list[str], measured: list[str], expected: list[str]
) -> None:
    """Measured backends re-rank among their own slots; one that is new to the line is appended."""
    # Mojo has no promoted result rows, so it must keep its curated slot.
    line = f'"kinematic.merge_window" = {json.dumps(existing)}'
    after = update_dispatch.rewrite_dispatch(line, {"kinematic.merge_window": measured}, new_last_updated=None)
    assert after == f'"kinematic.merge_window" = {json.dumps(expected)}'


def test_main_check_reports_stale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The --check command exits 1 for a stale table."""
    dispatch = tmp_path / "dispatch.toml"
    dispatch.write_text('"kinematic.merge_window" = ["python", "rust"]\n', encoding="utf-8")
    monkeypatch.setattr(update_dispatch, "DISPATCH_PATH", dispatch)
    monkeypatch.setattr(update_dispatch, "PACKAGED_SNAPSHOT_PATH", tmp_path / "snapshot.toml")
    _measured_rust_before_python(tmp_path, monkeypatch)
    assert update_dispatch.main(["--check"]) == 1
    assert "stale" in capsys.readouterr().err


def test_main_check_stale_table_with_current_snapshot_reports_only_stale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A stale table with a current snapshot reports only the stale table."""
    dispatch = tmp_path / "dispatch.toml"
    dispatch.write_text('"kinematic.merge_window" = ["python", "rust"]\n', encoding="utf-8")
    snapshot = tmp_path / "snapshot.toml"
    snapshot.write_text(dispatch.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(update_dispatch, "DISPATCH_PATH", dispatch)
    monkeypatch.setattr(update_dispatch, "PACKAGED_SNAPSHOT_PATH", snapshot)
    _measured_rust_before_python(tmp_path, monkeypatch)
    assert update_dispatch.main(["--check"]) == 1
    err = capsys.readouterr().err
    assert "stale" in err
    assert "out of step" not in err


def test_main_check_reports_out_of_step_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A snapshot out of step with the table is reported."""
    dispatch = tmp_path / "dispatch.toml"
    dispatch.write_text('"kinematic.merge_window" = ["rust", "python"]\n', encoding="utf-8")
    snapshot = tmp_path / "snapshot.toml"
    snapshot.write_text('"kinematic.merge_window" = ["python"]\n', encoding="utf-8")
    monkeypatch.setattr(update_dispatch, "DISPATCH_PATH", dispatch)
    monkeypatch.setattr(update_dispatch, "PACKAGED_SNAPSHOT_PATH", snapshot)
    _measured_rust_before_python(tmp_path, monkeypatch)
    assert update_dispatch.main(["--check"]) == 1
    assert "out of step" in capsys.readouterr().err


def test_main_check_up_to_date(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The --check command exits 0 when everything is current."""
    dispatch = tmp_path / "dispatch.toml"
    dispatch.write_text('"kinematic.merge_window" = ["rust", "python"]\n', encoding="utf-8")
    snapshot = tmp_path / "snapshot.toml"
    snapshot.write_text(dispatch.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(update_dispatch, "DISPATCH_PATH", dispatch)
    monkeypatch.setattr(update_dispatch, "PACKAGED_SNAPSHOT_PATH", snapshot)
    _measured_rust_before_python(tmp_path, monkeypatch)
    assert update_dispatch.main(["--check"]) == 0


def test_main_writes_when_changed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The command rewrites the table and writes a byte-identical packaged snapshot."""
    dispatch = tmp_path / "dispatch.toml"
    dispatch.write_text('last_updated = "old"\n"kinematic.merge_window" = ["python", "rust"]\n', encoding="utf-8")
    snapshot = tmp_path / "snapshot.toml"
    monkeypatch.setattr(update_dispatch, "DISPATCH_PATH", dispatch)
    monkeypatch.setattr(update_dispatch, "PACKAGED_SNAPSHOT_PATH", snapshot)
    _measured_rust_before_python(tmp_path, monkeypatch)
    assert update_dispatch.main([]) == 0
    assert '"kinematic.merge_window" = ["rust", "python"]' in dispatch.read_text(encoding="utf-8")
    # The packaged snapshot is written in the same pass and byte-matches the table.
    assert snapshot.read_bytes() == dispatch.read_bytes()


def test_main_missing_dispatch_file_returns_1(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A missing table makes the command exit 1."""
    monkeypatch.setattr(update_dispatch, "DISPATCH_PATH", tmp_path / "absent.toml")
    assert update_dispatch.main([]) == 1


def test_main_no_rankings_returns_0(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No rankings make the command exit 0."""
    dispatch = tmp_path / "dispatch.toml"
    dispatch.write_text("[kernels]\n", encoding="utf-8")
    monkeypatch.setattr(update_dispatch, "DISPATCH_PATH", dispatch)
    monkeypatch.setattr(update_dispatch, "RESULTS_DIR", tmp_path / "no-results")
    assert update_dispatch.main([]) == 0
