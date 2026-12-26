import math

import pytest

from FoundationDesign import CombinedFootingAnalysis, PadFoundation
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
