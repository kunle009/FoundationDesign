"""Punching shear checks compared with the formulas written out."""

import math

import pytest

from FoundationDesign import (
    CombinedFootingAnalysis,
    CombinedFootingDesign,
)


@pytest.fixture
def combined_footing():
    footing = CombinedFootingAnalysis(5000, 3000)
    footing.update_column_1_geometry(400, 400, 1500, 1500)
    footing.update_column_2_geometry(400, 400, 3500, 1500)
    footing.foundation_loads(600, 0, 18, 24)
    footing.update_column_1_axial_loads(permanent_axial_load=800)
    footing.update_column_2_axial_loads(permanent_axial_load=1000)
    return footing


@pytest.mark.parametrize("multiple", [1, 2])
@pytest.mark.parametrize("column, load, x", [(1, 800, 1.5), (2, 1000, 3.5)])
def test_combined_footing_punching_stress(combined_footing, column, load, x, multiple):
    design = CombinedFootingDesign(combined_footing, fck=30, fyk=500)
    d = (design.dx + design.dy) / 2
    distance = multiple * d

    # soil pressure under the centre of the column, it varies along x only
    q_left, _, q_right, _ = combined_footing.pad_base_pressures_uls()
    pressure = q_left + (q_right - q_left) * x / 5
    area = 2 * (0.4 + 0.4) * distance + math.pi * distance**2
    perimeter = 2 * (0.4 + 0.4) + 2 * math.pi * distance
    force = 1.35 * load + (1.35 * 0.6 * 24 - pressure) * area

    result = getattr(design, f"col_{column}_punching_shear_check_{multiple}d")()
    stress = result.get("ved_design", result.get("design_punching_shear_stress"))
    assert stress == pytest.approx(force / (perimeter * d * 1000), rel=1e-3)
