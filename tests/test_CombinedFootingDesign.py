"""
Tests for the combined footing analysis and design.

The footing used here is the same one in examples/Combined_Footing_Mosley_bungey.ipynb.
The expected values are calculated in this file using statics and the equations in the
Eurocode 2, so that the results of the library can be compared with them.
"""

import math

import pytest

from FoundationDesign import CombinedFootingAnalysis, CombinedFootingDesign

LENGTH, WIDTH, THICKNESS = 4.6, 2.3, 0.85
COLUMN_X = (0.54, 3.54)
COLUMN_Y = 1.145
COLUMN_SIZE = (0.3, 0.4)
SLS = (1000 + 200, 1400 + 300)
ULS = (1.35 * 1000 + 1.5 * 200, 1.35 * 1400 + 1.5 * 300)
FCK, FYK = 30, 500
# effective depths for 30mm cover and 16mm bars. The bars along x are at the bottom
DX, DY = THICKNESS - 0.030 - 0.008, THICKNESS - 0.030 - 0.016 - 0.008


@pytest.fixture(scope="module")
def footing():
    footing = CombinedFootingAnalysis(4600, 2300, 300, spacing_btwn_columns=3000)
    footing.update_column_1_geometry(300, 300, 540, 1145)
    footing.update_column_2_geometry(400, 400, 3540, 1145)
    footing.update_column_1_axial_loads(1000, 200)
    footing.update_column_2_axial_loads(1400, 300)
    footing.foundation_loads(850, 0, 18, 24, consider_self_weight=False)
    return footing


@pytest.fixture(scope="module")
def design(footing):
    design = CombinedFootingDesign(
        footing, fck=FCK, fyk=FYK, concrete_cover=30, bar_diameterX=16, bar_diameterY=16
    )
    design.update_punching_shear_stress_factor(1.5)
    return design


def beam(x, length, loads):
    """
    Function to calculate the shear force and bending moment at a distance x along the footing.
    The assumption here is that the soil pressure varies linearly under the footing.
    """
    total = sum(load for load, _ in loads)
    moment = sum(load * (position - length / 2) for load, position in loads)
    slope = 12 * moment / length**3
    start = total / length - slope * length / 2
    before = [(load, position) for load, position in loads if position < x]
    shear = start * x + slope * x**2 / 2 - sum(load for load, _ in before)
    bending = start * x**2 / 2 + slope * x**3 / 6
    bending -= sum(load * (x - position) for load, position in before)
    return shear, bending


LOADS_X = list(zip(ULS, COLUMN_X))
LOADS_Y = [(sum(ULS), COLUMN_Y)]


def test_loads_and_base_size(footing):
    assert footing.total_axial_force_uls() == pytest.approx([1650, 2340])
    assert footing.total_force_Z_dir_uls() == pytest.approx(3990)
    assert footing.minimum_area_required() == pytest.approx(sum(SLS) / 300, abs=0.001)


def test_best_column_positions_put_the_loads_at_the_centre(footing):
    first, second = footing.foundation_geometry_optimizer()[:2]
    assert first == pytest.approx(LENGTH / 2 - 3 * SLS[1] / sum(SLS), abs=0.005)
    assert second - first == pytest.approx(3)


def test_bearing_pressure(footing):
    along_x = sum(n * (LENGTH / 2 - x) for n, x in zip(SLS, COLUMN_X)) / sum(SLS)
    along_y = WIDTH / 2 - COLUMN_Y
    average = sum(SLS) / (LENGTH * WIDTH)
    largest = average * (1 + 6 * along_x / LENGTH + 6 * along_y / WIDTH)
    assert max(footing.pad_base_pressures_sls()) == pytest.approx(largest, rel=0.001)
    assert "PASS" in footing.bearing_pressure_check_sls()["status"]


def test_design_moments(design):
    faces = [x + s * c / 2 for x, c in zip(COLUMN_X, COLUMN_SIZE) for s in (-1, 1)]
    bottom = max(beam(x, LENGTH, LOADS_X)[1] for x in faces)
    between = [COLUMN_X[0] + 3 * i / 3000 for i in range(1, 3001)]
    top = -min(beam(x, LENGTH, LOADS_X)[1] for x in between)
    assert design.get_design_moment_X() == pytest.approx([top, bottom], rel=0.001)
    faces = [COLUMN_Y - 0.15, COLUMN_Y + 0.15]
    bottom = max(beam(y, WIDTH, LOADS_Y)[1] for y in faces)
    assert design.get_design_moment_Y() == pytest.approx([0, bottom], rel=0.001, abs=0.001)


def test_design_shear_forces(design):
    sections = [
        x + s * (c / 2 + DX) for x, c in zip(COLUMN_X, COLUMN_SIZE) for s in (-1, 1)
    ]
    largest = max(abs(beam(x, LENGTH, LOADS_X)[0]) for x in sections if 0 < x < LENGTH)
    assert design.get_design_shear_force_X() == pytest.approx(largest, rel=0.001)
    sections = [COLUMN_Y - 0.15 - DY, COLUMN_Y + 0.15 + DY]
    largest = max(abs(beam(y, WIDTH, LOADS_Y)[0]) for y in sections)
    assert design.get_design_shear_force_Y() == pytest.approx(largest, rel=0.001)


def test_minimum_reinforcement_governs(design):
    # minimum area of steel according to clause 9.2.1.1, fctm is from table 3.1
    ratio = 0.26 * 0.3 * FCK ** (2 / 3) / FYK
    for d, moments, width, steel in (
        (DX, design.get_design_moment_X(), WIDTH, design.area_of_steel_reqd_X_dir()),
        (DY, design.get_design_moment_Y(), LENGTH, design.area_of_steel_reqd_Y_dir()),
    ):
        minimum = ratio * 1000 * d * 1000
        for moment, area in zip(moments, steel["area_required_per_m"]):
            bending = moment * 1e6 / (FYK / 1.15 * 0.95 * d * 1000) / width
            assert bending < minimum
            assert area == pytest.approx(minimum, rel=0.001)


def test_one_way_shear_resistance(design):
    # the minimum shear resistance is used here according to clause 6.2.2(1)
    for d, width, check in (
        (DX, WIDTH, design.tranverse_shear_check_Xdir()),
        (DY, LENGTH, design.tranverse_shear_check_Ydir()),
    ):
        k = 1 + math.sqrt(200 / (d * 1000))
        resistance = 0.035 * k**1.5 * math.sqrt(FCK) * width * d * 1000
        assert check["design_shear_resistance"] == pytest.approx(resistance, rel=0.002)
        assert "PASS" in check["status"]


def test_punching_shear_at_the_column_faces(design):
    d = (DX + DY) / 2
    pressure = sum(ULS) / (LENGTH * WIDTH)
    # maximum punching shear resistance according to clause 6.4.5(3), alpha_cc is 0.85
    maximum = 0.5 * 0.6 * (1 - FCK / 250) * 0.85 * FCK / 1.5
    for load, size, check in zip(
        ULS,
        COLUMN_SIZE,
        (design.col_1_punching_shear_column_face(), design.col_2_punching_shear_column_face()),
    ):
        stress = 1.5 * (load - pressure * size**2) / (4 * size * d) / 1000
        assert f"{maximum:.3f}N" in check["status"]
        shown = float(check["status"].split("stress of ")[1].split("N")[0])
        assert shown == pytest.approx(stress, rel=0.002)
        assert "PASS" in check["status"]


def thinner_design():
    """
    Function to create the same footing with a thickness of 700mm. The shear is critical between
    the columns, where the top of the footing is in tension.
    """
    footing = CombinedFootingAnalysis(4600, 2300, 300, spacing_btwn_columns=3000)
    footing.update_column_1_geometry(300, 300, 540, 1145)
    footing.update_column_2_geometry(400, 400, 3540, 1145)
    footing.update_column_1_axial_loads(1000, 200)
    footing.update_column_2_axial_loads(1400, 300)
    footing.foundation_loads(700, 0, 18, 24, consider_self_weight=False)
    return CombinedFootingDesign(footing, fck=FCK, fyk=FYK, concrete_cover=30)


def test_bottom_steel_does_not_help_shear_between_the_columns():
    design = thinner_design()
    before = design.tranverse_shear_check_Xdir()
    design.reinforcement_prov_flexure_X_dir_Bottom(3000)
    after = design.tranverse_shear_check_Xdir()
    assert "FAIL" in before["status"]
    assert after == before


def test_top_steel_increases_the_shear_resistance_between_the_columns():
    design = thinner_design()
    design.reinforcement_prov_flexure_X_dir_TOP(3500)
    d = 0.700 - 0.030 - 0.008
    k = 1 + math.sqrt(200 / (d * 1000))
    ratio = 3500 / (d * 1e6)
    resistance = 0.12 * k * (100 * ratio * FCK) ** (1 / 3) * WIDTH * d * 1000
    shear = abs(beam(COLUMN_X[1] - 0.2 - d, LENGTH, LOADS_X)[0])
    check = design.tranverse_shear_check_Xdir()
    assert check["design_shear_resistance"] == pytest.approx(resistance, rel=0.002)
    assert ("PASS" in check["status"]) == (resistance >= shear)
    assert "PASS" in check["status"]


def test_top_steel_entered_is_remembered():
    design = thinner_design()
    design.reinforcement_prov_flexure_X_dir_TOP(3500)
    design.reinforcement_prov_flexure_Y_dir_Top(2500)
    assert design.reinforcement_prov_flexure_X_dir_TOP()["area_provided"] == 3500
    assert design.reinforcement_prov_flexure_Y_dir_Top()["area_provided"] == 2500
    assert design.reinforcement_prov_flexure_X_dir_Bottom()["area_provided"] != 3500
