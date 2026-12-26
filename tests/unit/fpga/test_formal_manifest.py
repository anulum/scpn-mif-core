# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — MIF-010 formal proof-status manifest tests.
"""Tests for the formal proof-status manifest generator and drift gate."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from tools import formal_manifest
from tools.formal_manifest import (
    MANIFEST_PATH,
    SUITES,
    build_manifest,
    check_manifest,
    render,
    render_catalogue_markdown,
    write_manifest,
)


def test_committed_manifest_is_current() -> None:
    """The committed formal manifest has no drift."""
    assert check_manifest() == []


def test_manifest_covers_every_discovered_sby() -> None:
    """The manifest lists exactly the discovered .sby tasks."""
    manifest = build_manifest()
    discovered = sorted(sby.stem for suite in SUITES for sby in (formal_manifest.FORMAL_ROOT / suite).glob("*.sby"))
    assert sorted(task["name"] for task in manifest["tasks"]) == discovered
    assert manifest["task_count"] == len(discovered)


def test_manifest_records_mode_depth_catalogue_and_input_digests() -> None:
    """Each task records its mode, depth and rationale, engine, expected status and the inputs it depends on."""
    manifest = build_manifest()
    by_name = {task["name"]: task for task in manifest["tasks"]}

    safety = by_name["mif_trigger_fabric_safety"]
    assert safety["mode"] == "prove"
    assert safety["depth"] == 14
    assert safety["depth_interpretation"] == "k-induction horizon"
    assert "LOCK_HOLD_CYCLES=5" in safety["depth_rationale"]
    assert safety["engines"] == ["smtbmc z3"]
    assert safety["expected_status"] == "pass"
    # The proof must depend on the RTL it binds, the harness, and the task file.
    paths = {dep["path"] for dep in safety["depends_on"]}
    assert "hdl/src/triggers/mif_trigger_fabric.sv" in paths
    assert "hdl/formal/mif_trigger_fabric_formal.sv" in paths
    assert "hdl/formal/safety/mif_trigger_fabric_safety.sby" in paths
    assert all(len(dep["sha256"]) == 64 for task in manifest["tasks"] for dep in task["depends_on"])

    bounded = by_name["mif_aer_async_fifo_safety"]
    assert bounded["mode"] == "bmc"
    assert bounded["depth"] == 16
    assert bounded["depth_interpretation"] == "bounded safety horizon"

    liveness = by_name["mif_trigger_fabric_liveness"]
    assert liveness["mode"] == "cover"
    assert liveness["depth_interpretation"] == "bounded witness horizon"
    assert {prop["kind"] for prop in liveness["named_properties"]} == {"cover"}


_DEMO_TASK = {
    "depth_rationale": "Depth four spans reset, observation, and induction closure.",
    "properties": [{"id": "demo.safety", "kind": "assertion", "statement": "The demo stays safe."}],
}


def _demo_tree(root: Path, *, options: str = "mode prove\ndepth 4\n", catalogue: object | None = None) -> Path:
    """Write a source tree with one proof task called demo and return its formal root."""
    formal_root = root / "hdl" / "formal"
    (formal_root / "safety").mkdir(parents=True)
    source = root / "hdl" / "src" / "triggers"
    source.mkdir(parents=True)
    (source / "fabric.sv").write_text("module fabric; endmodule\n", encoding="utf-8")
    (formal_root / "safety" / "demo.sby").write_text(
        f"[options]\n{options}\n[engines]\nsmtbmc z3\n\n[script]\nread_verilog -sv fabric.sv\n\n"
        "[files]\n../../src/triggers/fabric.sv\n",
        encoding="utf-8",
    )
    document = {"schema_version": "1.0.0", "tasks": {"demo": _DEMO_TASK}} if catalogue is None else catalogue
    (formal_root / "property_catalogue.json").write_text(json.dumps(document), encoding="utf-8")
    return formal_root


def test_check_detects_input_drift(tmp_path: Path) -> None:
    """Changing an RTL input after generation makes the check report drift."""
    formal_root = _demo_tree(tmp_path)
    src = tmp_path / "hdl" / "src" / "triggers"
    manifest_path = tmp_path / "docs" / "_generated" / "formal_manifest.json"
    kwargs = {"manifest_path": manifest_path, "formal_root": formal_root, "repo": tmp_path}

    write_manifest(**kwargs)
    assert check_manifest(**kwargs) == []

    (src / "fabric.sv").write_text("module fabric; wire x; endmodule\n", encoding="utf-8")
    drift = check_manifest(**kwargs)
    assert drift
    assert "stale formal manifest" in drift[0]


def test_check_reports_missing_manifest(tmp_path: Path) -> None:
    """A missing manifest is reported."""
    errors = check_manifest(manifest_path=tmp_path / "absent.json")
    assert errors
    assert "missing formal manifest" in errors[0]


def test_check_reports_missing_and_stale_catalogue_document(tmp_path: Path) -> None:
    """A missing or stale property catalogue document is reported."""
    manifest_path = tmp_path / "formal_manifest.json"
    manifest_path.write_text("{}\n", encoding="utf-8")
    catalogue_doc = tmp_path / "formal_property_catalogue.md"

    assert check_manifest(manifest_path=manifest_path, catalogue_doc_path=catalogue_doc) == [
        "missing formal property catalogue: formal_property_catalogue.md"
    ]

    manifest = build_manifest()
    manifest_path.write_text(render(manifest), encoding="utf-8")
    catalogue_doc.write_text("stale\n", encoding="utf-8")
    assert check_manifest(manifest_path=manifest_path, catalogue_doc_path=catalogue_doc) == [
        "stale formal property catalogue: formal_property_catalogue.md — run `python tools/formal_manifest.py`"
    ]


def test_missing_catalogue_is_refused(tmp_path: Path) -> None:
    """Without the property catalogue no manifest is built."""
    with pytest.raises(ValueError, match="missing formal property catalogue"):
        build_manifest(formal_root=_demo_tree(tmp_path), repo=tmp_path, catalogue_path=tmp_path / "absent.json")


@pytest.mark.parametrize(
    ("document", "match"),
    [
        ({"schema_version": "0", "tasks": {}}, "expected catalogue schema_version"),
        ({"schema_version": "1.0.0", "tasks": {}}, "task mismatch"),
        (
            {"schema_version": "1.0.0", "tasks": {"demo": {"depth_rationale": "", "properties": []}}},
            "has no depth_rationale",
        ),
        (
            {"schema_version": "1.0.0", "tasks": {"demo": {"depth_rationale": "why", "properties": []}}},
            "has no named properties",
        ),
        (
            {
                "schema_version": "1.0.0",
                "tasks": {"demo": {"depth_rationale": "why", "properties": [{"id": "demo"}]}},
            },
            "malformed property entry",
        ),
        (
            {
                "schema_version": "1.0.0",
                "tasks": {
                    "demo": {
                        "depth_rationale": "why",
                        "properties": [{"id": "demo", "kind": "unknown", "statement": "claim"}],
                    }
                },
            },
            "invalid kind",
        ),
        (
            {
                "schema_version": "1.0.0",
                "tasks": {
                    "demo": {
                        "depth_rationale": "why",
                        "properties": [
                            {"id": "duplicate", "kind": "assertion", "statement": "one"},
                            {"id": "duplicate", "kind": "assertion", "statement": "two"},
                        ],
                    }
                },
            },
            "duplicate or invalid property id",
        ),
        (
            {
                "schema_version": "1.0.0",
                "tasks": {
                    "demo": {
                        "depth_rationale": "why",
                        "properties": [{"id": "demo", "kind": "assertion", "statement": ""}],
                    }
                },
            },
            "has no statement",
        ),
    ],
)
def test_malformed_catalogue_is_refused(tmp_path: Path, document: dict[str, object], match: str) -> None:
    """A catalogue with another schema, other tasks or a malformed property is refused."""
    formal_root = _demo_tree(tmp_path, catalogue=document)
    with pytest.raises(ValueError, match=match):
        build_manifest(formal_root=formal_root, repo=tmp_path, catalogue_path=formal_root / "property_catalogue.json")


@pytest.mark.parametrize("options", ["mode prove\n", "depth 4\n"])
def test_task_without_mode_or_depth_is_refused(tmp_path: Path, options: str) -> None:
    """A .sby file without mode or depth is refused."""
    formal_root = _demo_tree(tmp_path, options=options)
    with pytest.raises(ValueError, match="must declare mode and depth"):
        build_manifest(formal_root=formal_root, repo=tmp_path, catalogue_path=formal_root / "property_catalogue.json")


def test_catalogue_mode_mismatch_fails_closed(tmp_path: Path) -> None:
    """A prove task whose properties are not assertions is refused."""
    catalogue = json.loads(formal_manifest.CATALOGUE_PATH.read_text(encoding="utf-8"))
    catalogue["tasks"]["mif_trigger_fabric_safety"]["properties"][0]["kind"] = "cover"
    path = tmp_path / "catalogue.json"
    path.write_text(json.dumps(catalogue), encoding="utf-8")
    with pytest.raises(ValueError, match="mode 'prove' requires 'assertion'"):
        build_manifest(catalogue_path=path)


def test_render_is_stable_and_newline_terminated() -> None:
    """Rendering is repeatable and ends with a newline."""
    manifest = build_manifest()
    text = render(manifest)
    assert text.endswith("\n")
    assert render(manifest) == text


def test_committed_manifest_matches_disk() -> None:
    """The committed manifest and catalogue document equal fresh renders."""
    assert MANIFEST_PATH.read_text(encoding="utf-8") == render(build_manifest())
    assert formal_manifest.CATALOGUE_DOC_PATH.read_text(encoding="utf-8") == render_catalogue_markdown(build_manifest())


def test_main_check_passes_when_clean(capsys: pytest.CaptureFixture[str]) -> None:
    """The --check command exits 0 for the committed manifest."""
    assert formal_manifest.main(["--check"]) == 0
    assert capsys.readouterr().err == ""


def test_main_check_reports_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The --check command exits 1 and prints the drift."""
    monkeypatch.setattr(formal_manifest, "REPO_ROOT", tmp_path)
    assert formal_manifest.main(["--check"]) == 1
    assert "missing formal manifest: formal_manifest.json" in capsys.readouterr().err


def test_main_writes_manifest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The command without --check writes the manifest and the catalogue that the check accepts."""
    shutil.copytree(formal_manifest.REPO_ROOT / "hdl", tmp_path / "hdl", ignore=shutil.ignore_patterns("build"))
    committed = MANIFEST_PATH.read_text(encoding="utf-8")
    manifest = tmp_path / "docs" / "_generated" / "formal_manifest.json"
    monkeypatch.setattr(formal_manifest, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(formal_manifest, "FORMAL_ROOT", tmp_path / "hdl" / "formal")
    monkeypatch.setattr(formal_manifest, "MANIFEST_PATH", manifest)
    monkeypatch.setattr(
        formal_manifest, "CATALOGUE_DOC_PATH", tmp_path / "docs" / "reference" / "formal_property_catalogue.md"
    )
    assert formal_manifest.main([]) == 0
    assert "docs/_generated/formal_manifest.json" in capsys.readouterr().out
    assert manifest.read_text(encoding="utf-8") == committed
    assert formal_manifest.main(["--check"]) == 0


def test_named_property_progress_is_measured_and_fail_closed() -> None:
    """Named-property progress counts against the 70-property target and states its basis."""
    manifest = build_manifest()
    progress = manifest["proof_inventory"]
    target = progress["specification_target"]
    catalogued = progress["catalogued_properties"]
    assert target == {"safety": 30, "liveness": 25, "timing": 15, "total": 70}
    assert catalogued["total"] == catalogued["safety"] + catalogued["liveness"] + catalogued["timing"]
    assert all(count >= 0 for count in catalogued.values())
    assert progress["meets_specification_target"] == (catalogued["total"] >= target["total"])
    assert "stable IDs" in progress["basis"]


def test_every_task_carries_named_properties_and_raw_hygiene_counts() -> None:
    """Every task has named properties of its mode's kind and raw counts, with unique ids matching the total."""
    manifest = build_manifest()
    property_ids: list[str] = []
    for task in manifest["tasks"]:
        assert task["depth"] > 0
        assert task["depth_rationale"]
        expected_kind = "cover" if task["mode"] == "cover" else "assertion"
        assert {prop["kind"] for prop in task["named_properties"]} == {expected_kind}
        property_ids.extend(prop["id"] for prop in task["named_properties"])
        raw_counts = task["raw_statement_counts"]
        assert set(raw_counts) == {"asserts", "covers", "assumes"}
        assert all(isinstance(count, int) and count >= 0 for count in raw_counts.values())
    assert len(property_ids) == len(set(property_ids))
    assert len(property_ids) == manifest["proof_inventory"]["catalogued_properties"]["total"]

    fabric_safety = next(t for t in manifest["tasks"] if t["name"] == "mif_trigger_fabric_safety")
    assert fabric_safety["raw_statement_counts"]["asserts"] > 0
    assert "statement count" in manifest["raw_statement_hygiene"]["basis"]
