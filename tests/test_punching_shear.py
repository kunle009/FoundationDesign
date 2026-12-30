"""Punching shear checks compared with the formulas written out."""

import math

import pytest

from FoundationDesign import (
    CombinedFootingAnalysis,
    CombinedFootingDesign,
)
from FoundationDesign.concretedesignfunc import (
    punching_perimeter,
    punching_perimeter_moduli,
    punching_shear_stress,
    soil_pressure_relief,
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


def test_complete_perimeter_modulus_equals_expression_6_41():
    c1, c2, a = 0.5, 0.3, 0.8
    column = (5 - c1 / 2, 5 + c1 / 2, 5 - c2 / 2, 5 + c2 / 2)
    expected = [
        p**2 / 2 + p * q + 2 * q * a + 4 * a**2 + math.pi * a * p
        for p, q in ((c1, c2), (c2, c1))
    ]
    assert punching_perimeter_moduli(column, a, 10, 10) == pytest.approx(
        expected, rel=1e-5
    )


def test_cut_perimeter_uses_its_own_modulus():
    # 2d perimeter cut to two straight lines by a narrow strip footing 0.3 m wide
    column, a = (1.85, 2.15, 0.0, 0.3), 0.8
    perimeter = punching_perimeter(column, a, 4, 0.3)
    moduli = punching_perimeter_moduli(column, a, 4, 0.3)
    assert perimeter == pytest.approx(0.6, rel=0.05)
    assert moduli[0] == pytest.approx(0.6 * 0.95, rel=0.05)

    _, beta = punching_shear_stress(
        200, perimeter, 0.4, a, 0.3, 0.3, moment_xdir=50, moduli=moduli
    )
    assert beta == pytest.approx(1 + 0.6 * 50 / 200 * perimeter / moduli[0])


def test_fixed_beta_is_used_as_given():
    stress, beta = punching_shear_stress(
        200, 2, 0.4, 0.8, 0.3, 0.3, moment_xdir=50, beta=1.5, moduli=(1, 1)
    )
    assert beta == 1.5
    assert stress == pytest.approx(1.5 * 200 / (2 * 0.4) / 1000)


def test_soil_relief_over_whole_footing_balances_the_load():
    # a region covering the whole base must collect the whole net force
    relief = soil_pressure_relief((1.4, 1.6, 0.9, 1.1), 9, 3, 2, 600, 0.2, 0.1, 20)
    assert relief == pytest.approx(600 - 20 * 3 * 2, rel=1e-6)


def test_combined_footing_columns_get_the_same_2d_check():
    footing = CombinedFootingAnalysis(4000, 2500)
    footing.update_column_1_geometry(300, 300, 500, 1250)
    footing.update_column_2_geometry(300, 300, 3500, 1250)
    footing.foundation_loads(500, 0, 18, 24)
    footing.update_column_1_axial_loads(700)
    footing.update_column_2_axial_loads(700)
    design = CombinedFootingDesign(footing, fck=30, fyk=500)
    first = design.col_1_punching_shear_check_2d()
    second = design.col_2_punching_shear_check_2d()
    assert first["design_punching_shear_stress"] > 0
    assert first["design_punching_shear_stress"] == pytest.approx(
        second["design_punching_shear_stress"]
    )


@pytest.mark.parametrize(
    "loads, moments_x, moments_y, expected",
    [
        ((900, 1500), (0, 0), (0, 0), (0.276, 0.457)),
        ((900, 1500), (80, 120), (0, 0), (0.323, 0.499)),
        ((900, 1500), (0, 0), (80, 120), (0.312, 0.511)),
        ((1100, 1100), (150, -150), (0, 0), (0.403, 0.403)),
    ],
)
def test_hand_calculations_from_pull_request_6(loads, moments_x, moments_y, expected):
    footing = CombinedFootingAnalysis(6000, 3000)
    footing.update_column_1_geometry(400, 400, 1250, 1500)
    footing.update_column_2_geometry(400, 400, 4750, 1500)
    footing.foundation_loads(450, 0, 18, 24)
    for i in (0, 1):
        getattr(footing, f"update_column_{i + 1}_axial_loads")(loads[i])
        getattr(footing, f"update_column_{i + 1}_moments_xdir")(moments_x[i])
        getattr(footing, f"update_column_{i + 1}_moments_ydir")(moments_y[i])
    design = CombinedFootingDesign(footing, fck=30, fyk=500)
    for i in (0, 1):
        result = getattr(design, f"col_{i + 1}_punching_shear_check_2d")()
        assert result["design_punching_shear_stress"] == pytest.approx(
            expected[i], abs=6e-4
        )
    assert "FAIL" in design.col_2_punching_shear_check_2d()["status"] or (
        expected[1] < 0.426
    )
