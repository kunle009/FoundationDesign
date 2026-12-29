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
    footing.update_column_1_geometry(400, 300, 1500, 1600)
    footing.update_column_2_geometry(500, 350, 3500, 1400)
    footing.foundation_loads(600, 0, 18, 24)
    footing.update_column_1_axial_loads(permanent_axial_load=800)
    footing.update_column_2_axial_loads(permanent_axial_load=1000)
    return footing


@pytest.mark.parametrize("multiple", [1, 2])
@pytest.mark.parametrize(
    "column, load, c1, c2, x, y",
    [(1, 800, 0.4, 0.3, 1.5, 1.6), (2, 1000, 0.5, 0.35, 3.5, 1.4)],
)
def test_combined_footing_punching_stress(
    combined_footing, column, load, c1, c2, x, y, multiple
):
    design = CombinedFootingDesign(combined_footing, fck=30, fyk=500)
    d = (design.dx + design.dy) / 2
    distance = multiple * d

    # soil pressure under the centre of the column by statics, footing 5 x 3 m
    weight = 1.35 * 0.6 * 24
    moment_x = 1.35 * (800 * (1.5 - 2.5) + 1000 * (3.5 - 2.5))
    moment_y = 1.35 * (800 * (1.6 - 1.5) + 1000 * (1.4 - 1.5))
    pressure = (
        1.35 * (800 + 1000) / (5 * 3)
        + weight
        + moment_x * (x - 2.5) / (3 * 5**3 / 12)
        + moment_y * (y - 1.5) / (5 * 3**3 / 12)
    )
    # area inside the perimeter, with the column itself
    area = c1 * c2 + 2 * (c1 + c2) * distance + math.pi * distance**2
    perimeter = 2 * (c1 + c2) + 2 * math.pi * distance
    force = 1.35 * load + (weight - pressure) * area

    result = getattr(design, f"col_{column}_punching_shear_check_{multiple}d")()
    stress = result.get("ved_design", result.get("design_punching_shear_stress"))
    assert stress == pytest.approx(force / (perimeter * d * 1000), rel=1e-3)
