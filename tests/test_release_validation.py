import math

import pytest

from FoundationDesign import (
    CombinedFootingAnalysis,
    CombinedFootingDesign,
    PadFoundation,
    padFoundationDesign,
)
from FoundationDesign.concretedesignfunc import (
    bending_reinforcement,
    reinforcement_provision,
    shear_stress_check_1d,
)
from FoundationDesign.datavalidation import (
    assert_number,
    assert_strictly_positive_number,
)


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_assert_number_rejects_non_finite_values(value):
    with pytest.raises(ValueError, match="finite"):
        assert_number(value, "load")


@pytest.mark.parametrize("value", [0, -1])
def test_strictly_positive_number_rejects_zero_and_negative(value):
    with pytest.raises(ValueError, match="> 0"):
        assert_strictly_positive_number(value, "dimension")


@pytest.mark.parametrize("bad_load", [math.nan, math.inf, -math.inf])
def test_pad_invalid_axial_load_does_not_change_existing_load(bad_load):
    footing = PadFoundation(2000, 2000, 200, 200, 1000, 1000)
    footing.column_axial_loads(permanent_axial_load=100)

    with pytest.raises(ValueError):
        footing.column_axial_loads(permanent_axial_load=bad_load)

    assert footing.permanent_axial_load == 100


def test_pad_allows_column_footprint_to_align_with_footing_edge():
    footing = PadFoundation(2000, 2000, 400, 400, 200, 1000)
    assert footing.col_pos_xdir == pytest.approx(0.2)


@pytest.mark.parametrize("x_position", [199, 1801])
def test_pad_rejects_column_footprint_outside_footing(x_position):
    with pytest.raises(ValueError, match="footprint"):
        PadFoundation(2000, 2000, 400, 400, x_position, 1000)


@pytest.mark.parametrize("bad_value", [math.nan, math.inf, -math.inf])
def test_foundation_loads_reject_non_finite_values_without_mutation(bad_value):
    footing = PadFoundation(2000, 2000, 200, 200, 1000, 1000)
    footing.foundation_loads(400, 100, 18, 24)

    with pytest.raises(ValueError):
        footing.foundation_loads(foundation_thickness=bad_value)

    assert footing.foundation_thickness == pytest.approx(0.4)
    assert footing.soil_depth_abv_foundation == pytest.approx(0.1)


def test_zero_vertical_load_is_allowed_but_eccentricity_is_undefined():
    footing = PadFoundation(2000, 2000, 200, 200, 1000, 1000)
    footing.column_axial_loads()

    with pytest.raises(ValueError, match="vertical"):
        footing.eccentricity_X_direction_sls()


def test_combined_columns_can_touch_footing_edges_with_positive_gap():
    footing = CombinedFootingAnalysis(3000, 2000)
    footing.update_column_1_geometry(300, 300, 150, 1000)
    footing.update_column_2_geometry(300, 300, 2850, 1000)

    assert footing.column_1_geometry[2] == pytest.approx(0.15)
    assert footing.column_2_geometry[2] == pytest.approx(2.85)


@pytest.mark.parametrize("second_x", [700, 800])
def test_combined_columns_must_leave_positive_gap(second_x):
    footing = CombinedFootingAnalysis(3000, 2000)
    footing.update_column_1_geometry(300, 300, 1000, 1000)

    with pytest.raises(ValueError, match="positive gap"):
        footing.update_column_2_geometry(300, 300, second_x, 1000)


def test_failed_combined_geometry_update_preserves_previous_geometry():
    footing = CombinedFootingAnalysis(3000, 2000)
    footing.update_column_1_geometry(300, 300, 1000, 1000)
    old_geometry = footing.column_1_geometry.copy()

    with pytest.raises(ValueError, match="footprint"):
        footing.update_column_1_geometry(300, 300, 100, 1000)

    assert footing.column_1_geometry == old_geometry


def test_bearing_check_fails_when_the_base_lifts_off():
    footing = PadFoundation(2500, 2500, 300, 300, 1250, 1250, 400)
    footing.foundation_loads(450, 0, 18, 24)
    footing.column_axial_loads(500)
    assert footing.bearing_pressure_check_sls()["status"].startswith("PASS")

    footing.column_moments_xdir(350)
    result = footing.bearing_pressure_check_sls()
    assert result["minimum_pad_pressure"] < 0
    assert result["status"].startswith("Fail - Negative base pressure")


@pytest.mark.parametrize("capacity", [600, 600.0])
def test_minimum_area_for_heavy_load(capacity):
    footing = PadFoundation(2500, 2500, 300, 300, 1250, 1250, capacity)
    footing.foundation_loads(450, 0, 18, 24)
    footing.column_axial_loads(3000)
    # 3000 / (600 - 0.45 * 24) = 5.09 m2, next 50 mm step is 2.30 m square
    assert footing.minimum_area_required() == pytest.approx(2.3**2)


def test_combined_minimum_area_for_heavy_load():
    footing = CombinedFootingAnalysis(4000, 2500, 600)
    footing.update_column_1_geometry(300, 300, 500, 1250)
    footing.update_column_2_geometry(300, 300, 3500, 1250)
    footing.foundation_loads(450, 0, 18, 24)
    footing.update_column_1_axial_loads(1500)
    footing.update_column_2_axial_loads(1500)
    assert footing.minimum_area_required_wt_moment() == pytest.approx(2.3**2)


def test_minimum_area_reports_when_no_size_works():
    footing = PadFoundation(2500, 2500, 300, 300, 1250, 1250, 10)
    footing.foundation_loads(450, 0, 18, 24)
    footing.column_axial_loads(500)
    with pytest.raises(ValueError, match="No square base"):
        footing.minimum_area_required()


@pytest.mark.parametrize(
    "wind, vertical, passes",
    [
        (250, 367.5, True),  # downward wind is favourable, so ignored
        (0, 367.5, True),
        (-100, 367.5 - 1.5 * 100, True),  # combination 1 governs from here
        (-200, 367.5 - 1.5 * 200, False),
        (-300, 0, False),  # net uplift leaves no resistance
    ],
)
def test_sliding_resistance_allows_for_wind_uplift(wind, vertical, passes):
    footing = PadFoundation(2500, 2500, 300, 300, 1250, 1250)
    footing.foundation_loads(450, 0, 18, 24)
    footing.column_axial_loads(300, 0, wind)
    footing.column_horizontal_loads_xdir(0, 0, 40)
    result = padFoundationDesign(footing, 30, 500).sliding_resistance_check()

    combination_1 = wind < 0
    tangent = math.tan(math.radians(20)) / (1 if combination_1 else 1.25)
    assert result["foundation_horizontal_force"] == pytest.approx(
        60 if combination_1 else 52
    )
    assert result["sliding_resistance"] == pytest.approx(vertical * tangent, rel=2e-3)
    assert ("PASS" in result["status"]) is passes


def _pad_steel_design():
    footing = PadFoundation(2500, 2500, 300, 300, 1250, 1250)
    footing.foundation_loads(450, 0, 18, 24)
    footing.column_axial_loads(500)
    return padFoundationDesign(footing, 30, 500)


def _combined_steel_design():
    footing = CombinedFootingAnalysis(4000, 2500)
    footing.update_column_1_geometry(300, 300, 500, 1250)
    footing.update_column_2_geometry(300, 300, 3500, 1250)
    footing.foundation_loads(500, 0, 18, 24)
    footing.update_column_1_axial_loads(700)
    footing.update_column_2_axial_loads(700)
    return CombinedFootingDesign(footing, 30, 500)


@pytest.mark.parametrize(
    "make_design, method, required_by, index",
    [
        (_pad_steel_design, "reinforcement_provision_flexure_X_dir", "X", None),
        (_pad_steel_design, "reinforcement_provision_flexure_Y_dir", "Y", None),
        (_combined_steel_design, "reinforcement_prov_flexure_X_dir_TOP", "X", 0),
        (_combined_steel_design, "reinforcement_prov_flexure_X_dir_Bottom", "X", 1),
        (_combined_steel_design, "reinforcement_prov_flexure_Y_dir_Top", "Y", 0),
        (_combined_steel_design, "reinforcement_prov_flexure_Y_dir_Bottom", "Y", 1),
    ],
)
def test_user_steel_area_is_checked(make_design, method, required_by, index):
    design = make_design()
    provide = getattr(design, method)
    required = getattr(design, f"area_of_steel_reqd_{required_by}_dir")()[
        "area_required_per_m"
    ]
    if index is not None:
        required = required[index]

    assert provide()["status"].startswith("Provide H")
    assert "PASS" in provide(required)["status"]
    result = provide(required - 1)
    assert "FAIL" in result["status"]
    assert result["area_provided"] == required - 1


@pytest.mark.parametrize("make_design", [_pad_steel_design, _combined_steel_design])
def test_punching_factor_accepts_any_valid_value(make_design):
    design = make_design()
    assert design.beta == 0
    for beta in (1, 1.2, 1.5, 0):
        assert design.update_punching_shear_stress_factor(beta) == beta
        assert design.beta == beta
    with pytest.raises(ValueError, match="beta"):
        design.update_punching_shear_stress_factor(0.5)


def test_results_follow_changes_to_the_footing():
    design = _pad_steel_design()
    before = design.get_design_moment_X()
    design.PadFoundation.column_axial_loads(1000)
    assert design.get_design_moment_X() == pytest.approx(2 * before, rel=1e-4)
    design.PadFoundation.uls_strength_factor_permanent = 2.7
    assert design.get_design_moment_X() == pytest.approx(4 * before, rel=1e-4)


def test_steel_above_500_and_unsupported_strength():
    assert reinforcement_provision(500, 600)[0] == "H"
    with pytest.raises(ValueError, match="600"):
        reinforcement_provision(500, 650)


def test_section_too_small_for_moment():
    with pytest.raises(ValueError, match="too small"):
        bending_reinforcement(3000, 0.4, 25, 500, 2000)


def test_transverse_shear_strength_is_limited_to_c50():
    assert shear_stress_check_1d(400, 0.01, 55) == shear_stress_check_1d(400, 0.01, 50)


@pytest.mark.parametrize("direction", ["X", "Y"])
def test_combined_compression_warning_is_kept_for_top_steel(direction, monkeypatch):
    design = _combined_steel_design()
    # K = 0.2 for the top steel, small moment for the bottom steel
    width, depth = (2500, design.dx) if direction == "X" else (4000, design.dy)
    top = 0.2 * 30 * width * (depth * 1000) ** 2 / 1e6
    monkeypatch.setattr(design, f"get_design_moment_{direction}", lambda: [top, 1])
    result = getattr(design, f"area_of_steel_reqd_{direction}_dir")()
    assert result["compression_status"] is not None
