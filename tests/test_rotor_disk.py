"""Lead 81: uncalibrated rotorDisk text writer."""

from __future__ import annotations

from pathlib import Path

from fansim.cfd.rotor_disk import (
    DEFAULT_FORCE_SCALE,
    frame_rotate,
    write_rotor_disk,
)

ROOT = Path(__file__).resolve().parents[1]


def test_dictionary_rules(tmp_path):
    mrf = tmp_path / "system"
    mrf.mkdir()
    (mrf / "topoSetDict").write_text("MRF stays\n", encoding="utf-8")
    paths = write_rotor_disk(tmp_path, rpm=2000, n_blades=9, tip_radius_m=0.06)
    text = paths["fvOptions"].read_text(encoding="utf-8")
    assert "trimModel       fixedTrim;" in text
    assert "fixedTrimCoeffs" in text
    assert "theta0" in text and "theta1c" in text and "theta1s" in text
    assert "flapCoeffs" in text
    assert "beta0" in text and "beta1c" in text and "beta2s" in text
    assert "tipEffect       1;" not in text
    assert "tipEffect       1.0" not in text
    assert "rhoInf" not in text
    assert "axis            (0 0 -1)" in text
    assert "rpm             2000" in text
    assert "UNVERIFIED" in text
    topo = paths["topoSetDict.rotorDisk"].read_text(encoding="utf-8")
    assert topo.startswith("// UNVERIFIED") or "UNVERIFIED" in topo
    assert (mrf / "topoSetDict").read_text(encoding="utf-8") == "MRF stays\n"
    assert DEFAULT_FORCE_SCALE == 0.71
    cl, cd = frame_rotate(1.0, 0.0, 0.0)
    assert abs(cl - 1.0) < 1e-12 and abs(cd) < 1e-12
    cl, cd = frame_rotate(0.8, 0.1, 0.3)
    # Cl_slot = Cl cos φ − Cd sin φ; Cd_slot = Cl sin φ + Cd cos φ
    import math
    phi = 0.3
    assert abs(cl - (0.8 * math.cos(phi) - 0.1 * math.sin(phi))) < 1e-12
    assert abs(cd - (0.8 * math.sin(phi) + 0.1 * math.cos(phi))) < 1e-12


def test_nothing_else_imports_it():
    hits = []
    for path in (ROOT / "fansim").rglob("*.py"):
        if path.name == "rotor_disk.py":
            continue
        text = path.read_text(encoding="utf-8")
        if "rotor_disk" in text:
            hits.append(str(path))
    assert hits == []
