import math
import unittest

import pytest

from FoundationDesign import ColumnLoad, PadFoundation, PileCapAnalysis, PileCapDesign
from FoundationDesign.concretedesignfunc import punching_perimeter_moduli


def configured_analysis(length, width, pile_positions, columns, **settings):
    """Build a pile cap through its separate public setup methods."""
    analysis = PileCapAnalysis(length, width)
    analysis.set_pile_positions(
        pile_positions,
        pile_diameter=settings.get("pile_diameter", 0),
        pile_embedment=settings.get("pile_embedment", 0),
    )
    analysis.foundation_loads(
        settings.get("foundation_thickness", 0),
        settings.get("concrete_unit_weight", 24),
        settings.get("consider_self_weight", True),
    )
    analysis.pile_capacities(
        settings.get("pile_allowable_compression"),
        settings.get("pile_allowable_tension"),
        settings.get("pile_allowable_shear"),
    )
    for column in columns:
        index = analysis.add_column_geometry(column.x, column.y, column.length, column.width)
        analysis.column_axial_loads(column.permanent, column.imposed, column.wind, index)
        analysis.column_horizontal_loads_xdir(
            column.permanent_horizontal_x, column.imposed_horizontal_x,
            column.wind_horizontal_x, index,
        )
        analysis.column_horizontal_loads_ydir(
            column.permanent_horizontal_y, column.imposed_horizontal_y,
            column.wind_horizontal_y, index,
        )
        analysis.column_moments_xdir(
            column.permanent_moment_x, column.imposed_moment_x,
            column.wind_moment_x, index,
        )
        analysis.column_moments_ydir(
            column.permanent_moment_y, column.imposed_moment_y,
            column.wind_moment_y, index,
        )
    if settings.get("permanent_surcharge_pressure", 0) or settings.get("imposed_surcharge_pressure", 0):
        analysis.surcharge_loads(
            settings.get("permanent_surcharge_pressure", 0),
            settings.get("imposed_surcharge_pressure", 0),
        )
    return analysis


class PileCapAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.analysis = configured_analysis(
            3000, 1800,
            [(400, 400), (2600, 400), (400, 1400), (2600, 1400)],
            [ColumnLoad(1500, 900, permanent=700, imposed=200)],
            foundation_thickness=800,
        )

    def test_analysis_returns_finite_design_actions(self):
        for result in (self.analysis.get_design_moment_X(), self.analysis.get_design_moment_Y(),
                       self.analysis.get_design_shear_force_X(), self.analysis.get_design_shear_force_Y()):
            self.assertTrue(all(value >= 0 for value in (result if isinstance(result, list) else [result])))

    def test_supported_pile_counts_are_layout_driven(self):
        for count in (2, 4, 5, 6, 7, 8, 9, 10):
            positions = [(100 + 100 * i, 100 + 75 * i) for i in range(count)]
            model = configured_analysis(2000, 1500, positions,
                                        [ColumnLoad(1000, 750, permanent=100)])
            self.assertEqual(len(model.pile_positions), count)

    def test_standard_layouts_generate_centered_in_bounds_coordinates(self):
        for count in (2, 4, 5, 6, 7, 8, 9, 10):
            layout = PileCapAnalysis.standard_layout(count, 400, spacing_ratio=2.5)
            model = configured_analysis(
                layout["foundation_length"], layout["foundation_width"],
                layout["pile_positions"],
                [ColumnLoad(layout["foundation_length"] / 2,
                            layout["foundation_width"] / 2, permanent=100)],
                pile_diameter=400,
            )
            self.assertEqual(len(model.pile_positions), count)
            self.assertAlmostEqual(
                sum(x for x, _ in layout["pile_positions"]) / count,
                layout["foundation_length"] / 2,
            )
            self.assertAlmostEqual(
                sum(y for _, y in layout["pile_positions"]) / count,
                layout["foundation_width"] / 2,
            )
            for x, y in layout["pile_positions"]:
                self.assertGreaterEqual(x, 200 + layout["edge_distance"])
                self.assertGreaterEqual(y, 200 + layout["edge_distance"])
                self.assertLessEqual(x, layout["foundation_length"] - 200 - layout["edge_distance"])
                self.assertLessEqual(y, layout["foundation_width"] - 200 - layout["edge_distance"])

    def test_standard_layout_spacing_ratio_sets_minimum_pile_spacing(self):
        layout = PileCapAnalysis.standard_layout(5, 400, spacing_ratio=2.7)
        positions = layout["pile_positions"]
        distances = [
            ((positions[i][0] - positions[j][0]) ** 2
             + (positions[i][1] - positions[j][1]) ** 2) ** 0.5
            for i in range(len(positions)) for j in range(i + 1, len(positions))
        ]
        self.assertAlmostEqual(min(distances), 2.7 * 400, places=5)

    def test_rejects_bad_pile_count_and_outside_pile(self):
        with self.assertRaises(ValueError):
            PileCapAnalysis(2000, 1500).set_pile_positions(
                [(100, 100), (500, 300), (900, 600)])
        with self.assertRaises(ValueError):
            PileCapAnalysis(2000, 1500).set_pile_positions([(100, 100), (2100, 100)])
        with self.assertRaises(ValueError):
            PileCapAnalysis(2000, 1500).set_pile_positions(
                [(100, 400), (500, 400)], pile_diameter=400)

    def test_flexural_design_exposes_depth_and_steel(self):
        design = PileCapDesign(self.analysis, fck=30, fyk=500, concrete_cover=50,
                               bar_diameterX=20, bar_diameterY=20)
        result = design.area_of_steel_reqd_X_dir()
        self.assertGreater(result["area_required_per_m"], 0)
        self.assertIn("compression_status", result)
        self.assertGreater(design.get_design_shear_force_X(), 0)
        self.assertIn("status", design.tranverse_shear_check_Xdir())
        self.assertIn("status", design.punching_shear_column_face())
        self.assertIn("status", design.punching_shear_check_1d())
        self.assertIn("steel_label", design.reinforcement_provision_flexure_Y_dir())

    def test_pile_punching_requires_diameter(self):
        design = PileCapDesign(self.analysis)
        with self.assertRaises(ValueError):
            design.pile_punching_shear_column_face()

    def test_pile_checks_with_geometry(self):
        analysis = configured_analysis(
            3000, 1800,
            [(400, 400), (2600, 400), (400, 1400), (2600, 1400)],
            [ColumnLoad(1500, 900, permanent=700, imposed=200)],
            foundation_thickness=800, pile_diameter=400,
            pile_allowable_compression=1000, pile_allowable_tension=200,
            pile_allowable_shear=100,
        )
        design = PileCapDesign(analysis, fck=30, fyk=500)
        self.assertEqual(len(design.pile_axial_loads_uls()), 4)
        self.assertIn("status", design.pile_punching_shear_column_face())
        self.assertIn("status", design.pile_punching_shear_check_1d())
        self.assertEqual(len(design.corner_pile_shear_check()), 4)
        self.assertEqual(len(design.pile_axial_capacity_check()), 4)
        self.assertIn("status", design.pile_shear_capacity_check())

    def test_horizontal_and_moment_loads_enter_analysis(self):
        analysis = configured_analysis(
            3000, 1800,
            [(400, 400), (2600, 400), (400, 1400), (2600, 1400)],
            [ColumnLoad(1500, 900, permanent=500, permanent_horizontal_x=25,
                        permanent_moment_x=20)],
            foundation_thickness=800,
        )
        self.assertGreater(analysis.get_design_moment_X()[0], 0)
        self.assertNotEqual(analysis.pile_positions, ())

    def test_x_moment_and_x_horizontal_load_act_on_x_beam(self):
        piles = [(350, 350), (1550, 350), (350, 1550), (1550, 1550)]
        base = configured_analysis(
            1900, 1900,
            piles, [ColumnLoad(950, 950, permanent=600)],
            foundation_thickness=900,
        )
        loaded = configured_analysis(
            1900, 1900, piles,
            [ColumnLoad(950, 950, permanent=600, permanent_horizontal_x=120,
                        permanent_moment_x=40)],
            foundation_thickness=900,
        )
        self.assertNotAlmostEqual(base.get_design_moment_X()[1], loaded.get_design_moment_X()[1])
        self.assertAlmostEqual(base.get_design_moment_Y()[1], loaded.get_design_moment_Y()[1], places=3)
        reactions = PileCapDesign(loaded).pile_axial_loads_uls()
        self.assertAlmostEqual(reactions[0], reactions[2], places=3)
        self.assertAlmostEqual(reactions[1], reactions[3], places=3)

    def test_vertical_column_load_is_carried_by_pile_supports(self):
        analysis = configured_analysis(
            1900, 700, [(350, 350), (1550, 350)],
            [ColumnLoad(950, 350, permanent=800, imposed=400)],
            foundation_thickness=1000, concrete_unit_weight=25,
        )
        expected = 1.35 * 800 + 1.5 * 400 + 1.35 * 1.9 * 0.7 * 1.0 * 25
        self.assertAlmostEqual(sum(PileCapDesign(analysis).pile_axial_loads_uls()), expected, places=2)
        self.assertGreater(analysis.get_design_shear_force_X(), 0)

    def test_surcharge_resolves_area_pressure_and_enters_analysis_as_distributed_load(self):
        analysis = configured_analysis(
            1900, 1900,
            [(350, 350), (1550, 350), (350, 1550), (1550, 1550)],
            [ColumnLoad(950, 950, permanent=600, length=450, width=450)],
            foundation_thickness=900, concrete_unit_weight=25,
            permanent_surcharge_pressure=4, imposed_surcharge_pressure=6,
        )
        surcharge = analysis.surcharge_loads(4, 6)
        area_loads = analysis.foundation_loads(900, 25)
        self.assertAlmostEqual(surcharge["loaded_surface_area"], 3.4075)
        self.assertAlmostEqual(surcharge["permanent_surcharge_load"], 13.63)
        self.assertAlmostEqual(surcharge["imposed_surcharge_load"], 20.445)
        self.assertAlmostEqual(area_loads["foundation_self_weight"], 81.225)
        self.assertAlmostEqual(area_loads["total_permanent_area_load"], 94.855, places=2)
        expected = 1.35 * (600 + 81.225 + 13.63) + 1.5 * 20.445
        self.assertAlmostEqual(sum(PileCapDesign(analysis).pile_axial_loads_uls()), expected, places=2)

    def test_two_pile_line_allows_axial_reactions_without_unresisted_moment(self):
        analysis = configured_analysis(
            1900, 700, [(350, 350), (1550, 350)],
            [ColumnLoad(950, 350, permanent=800, imposed=400)],
            foundation_thickness=1000,
        )
        reactions = PileCapDesign(analysis).pile_axial_loads_uls()
        self.assertEqual(len(reactions), 2)
        self.assertAlmostEqual(reactions[0], reactions[1], places=3)


@pytest.fixture
def four_piles():
    """2.1 m square, 1 m deep cap on four 450 mm piles, with loads along x."""
    analysis = configured_analysis(
        2100, 2100, [(375, 375), (1725, 375), (375, 1725), (1725, 1725)],
        [ColumnLoad(1050, 1050, permanent=1200, imposed=500, length=500, width=500,
                    permanent_horizontal_x=80, permanent_moment_x=60)],
        foundation_thickness=1000, concrete_unit_weight=25, pile_diameter=450,
        pile_embedment=75, permanent_surcharge_pressure=4, imposed_surcharge_pressure=5,
    )
    analysis.pile_capacities(1000, 200, 60, 600, 150, 45)
    return PileCapDesign(analysis, 30, 500, 50, 25, 25)


# Hand calculation for the cap above, in kN and m
PERMANENT = 1200 + 25 * 1.0 * 2.1**2 + 4 * (2.1**2 - 0.5**2)
IMPOSED = 500 + 5 * (2.1**2 - 0.5**2)
MOMENT_LOAD = (60 + 80 * 1.0) * 0.675 / (4 * 0.675**2)
PILE = 1.35 * (PERMANENT / 4 + MOMENT_LOAD) + 1.5 * IMPOSED / 4
PRESSURE = 1.35 * (25 * 1.0 + 4) + 1.5 * 5
DX, DY = 1 - 0.075 - 0.05 - 0.0125, 1 - 0.075 - 0.05 - 0.0375
D = (DX + DY) / 2
AV = 0.675 - 0.25 - 0.3 * 0.45 + 0.075


def test_pile_loads_by_hand(four_piles):
    assert four_piles.pile_axial_loads_uls()[3] == pytest.approx(PILE, abs=0.001)
    pile = four_piles.pile_axial_capacity_check()[3]
    second = PERMANENT / 4 + MOMENT_LOAD + 1.3 * IMPOSED / 4
    assert pile["design_axial_force"] == pytest.approx(second, abs=0.001)
    assert pile["utilisation"] == pytest.approx(second / 600, abs=0.001)
    assert pile["combination"] == 2
    shear = four_piles.pile_shear_capacity_check()
    assert shear["design_shear_force_per_pile"] == pytest.approx(1.35 * 80 / 4)
    assert (shear["utilisation"], shear["combination"]) == (0.45, 1)


def test_bending_and_shear_by_hand(four_piles):
    moment = 2 * PILE * (0.675 - 0.25 + 0.075) - PRESSURE * 2.1 * 0.8**2 / 2
    assert four_piles.get_design_moment_X() == pytest.approx(moment, abs=0.001)
    shear = four_piles.tranverse_shear_check_Xdir()
    assert shear["column_face_shear_force"] == pytest.approx(
        2 * PILE - PRESSURE * 2.1 * 0.8, abs=0.001)
    # av is less than 0.5d, so the pile loads are multiplied by 0.5d / 2d
    assert AV < 0.5 * DX
    assert shear["design_shear_force"] == pytest.approx(
        2 * PILE * 0.25 - PRESSURE * 2.1 * (0.8 - AV), abs=0.001)


def test_punching_by_hand(four_piles):
    # The shortest perimeter runs out to two cap edges, so beta is 1.5
    side = 0.5 + 0.8
    perimeter = 2 * side + math.pi * AV / 2
    area = (side + AV) ** 2 - AV**2 * (1 - math.pi / 4)
    force = (1.35 * 1200 + 1.5 * 500 + 1.35 * 25 * area
             + (1.35 * 4 + 1.5 * 5) * (area - 0.25))
    column = four_piles.punching_shear_check_critical()
    assert column["distance_from_column_face"] == pytest.approx(AV)
    assert column["ved_design"] == pytest.approx(1.5 * force / perimeter / D / 1000, rel=1e-4)
    # Corner pile, with the edge distance reduced by the 75 mm tolerance
    perimeter = 2 * (0.375 - 0.075) + math.pi * (0.225 + D) / 2
    pile = four_piles.pile_punching_shear_check_1d()
    assert pile["design_punching_shear_stress"] == pytest.approx(PILE / perimeter / D / 1000, rel=1e-4)


def test_corner_pile_by_hand(four_piles):
    four_piles.pile_diameter = 300
    corner = four_piles.corner_pile_shear_check()
    assert [c["pile_index"] for c in corner] == [1, 2, 3, 4]
    side = 2 * 0.375 + (0.15 + D - 0.075) * math.sqrt(2)
    basic = four_piles.punching_shear_check_1d()["punching_shear_stress"] / 2
    assert corner[3]["design_shear_resistance"] == pytest.approx(
        basic * side * math.sqrt(2) * D * 1000, rel=0.002)


def two_columns(tolerance=0, **kwargs):
    """Six-pile cap with two unequal columns, loaded in both directions."""
    cap = PileCapAnalysis(4200, 1800)
    cap.set_pile_positions([(x, y) for y in (400, 1400) for x in (400, 2100, 3800)],
                           400, 100, tolerance)
    cap.foundation_loads(900, 25, True, 500, 18)
    for index, x, load in ((1, 900, 900), (2, 3200, 1300)):
        assert cap.add_column_geometry(x, 900, 400, 400) == index
        cap.column_axial_loads(load, 300, 50, index)
        cap.column_horizontal_loads_xdir(20, 10, 15, index)
        cap.column_moments_xdir(30, 10, 5, index)
        cap.column_moments_ydir(12, 4, 3, index)
    return cap


@pytest.mark.parametrize("axis, span", [("X", 4.2), ("Y", 1.8)])
def test_section_forces_agree_with_beam_model(axis, span):
    cap = two_columns()
    design, beam = PileCapDesign(cap, 30, 500), cap._beam(axis)
    position = cap._axis_data(axis, cap._uls_factors())[3][0][0]
    assert [float(r) for r in beam.get_reaction(position)] == pytest.approx([0, 0, 0], abs=0.01)
    for section in (0.55 * span, 0.62 * span, 0.7 * span):
        moment = float(beam.get_bending_moment(section)) / 1000
        for side in (-1, 1):
            assert design._section_forces(axis, section, side, cap._uls_factors())[0] == pytest.approx(moment, abs=0.01)


def test_top_steel_is_required_when_piles_between_columns_push_up():
    steel = PileCapDesign(two_columns(75), 30, 500).area_of_steel_reqd_X_dir()
    assert steel["top_area_required_per_m"] > 0


def test_pile_tolerance_increases_the_moment():
    assert (PileCapDesign(two_columns(75), 30, 500).get_design_moment_X()
            > PileCapDesign(two_columns(0), 30, 500).get_design_moment_X())


def test_wind_uplift_is_checked_with_reduced_permanent_load(four_piles):
    cap = four_piles.PileCap
    cap.column_axial_loads(200, 0, 0)
    cap.column_horizontal_loads_xdir(0, 0, 250)
    cap.column_moments_xdir(0)
    pile = PileCapDesign(cap, 30, 500, 75, 20, 20).pile_axial_capacity_check()[0]
    expected = (PERMANENT - 1000) / 4 - 1.5 * 250 * 1.0 * 0.675 / (4 * 0.675**2)
    assert pile["design_axial_force"] == pytest.approx(expected, abs=0.001)
    assert "tension" in pile["status"]
    cap.pile_capacities(1350)
    with pytest.raises(ValueError, match="tension"):
        PileCapDesign(cap, 30, 500).pile_axial_capacity_check()


def test_entered_steel_is_checked_and_used(four_piles):
    low = four_piles.tranverse_shear_check_Xdir()["design_shear_resistance"]
    assert "FAIL" in four_piles.reinforcement_provision_flexure_X_dir(500)["status"]
    assert "PASS" in four_piles.reinforcement_provision_flexure_X_dir(9000)["status"]
    assert four_piles.tranverse_shear_check_Xdir()["design_shear_resistance"] > low


def test_punching_at_2d_uses_the_unenhanced_resistance(four_piles):
    assert four_piles.punching_shear_check_2d()["shear_resistance_max"] == pytest.approx(
        four_piles.punching_shear_check_1d()["punching_shear_stress"] / 2, abs=0.001)


def test_beta(four_piles):
    base = four_piles.punching_shear_column_face()["design_punching_shear_stress"]
    four_piles.update_punching_shear_stress_factor(2.3)
    assert four_piles.punching_shear_column_face()["design_punching_shear_stress"] == pytest.approx(2 * base)
    with pytest.raises(ValueError):
        four_piles.update_punching_shear_stress_factor(0.5)


def test_large_column_moment_raises_automatic_beta(four_piles):
    base = four_piles.punching_shear_column_face()["design_punching_shear_stress"]
    four_piles.PileCap.column_moments_xdir(400)
    assert four_piles.punching_shear_column_face()["design_punching_shear_stress"] > base


@pytest.mark.parametrize("direction", ("xdir", "ydir"))
def test_moment_directions_match_the_pad(direction):
    pad = PadFoundation(2000, 2000, 300, 300, 1000, 1000)
    cap = PileCapAnalysis(2000, 2000)
    cap.set_pile_positions([(400, 400), (1600, 400), (400, 1600), (1600, 1600)])
    cap.add_column_geometry(1000, 1000)
    cap.foundation_loads(600)
    for model in (pad, cap):
        model.column_axial_loads(800)
        getattr(model, f"column_moments_{direction}")(100)
    low, along_x, along_y, _ = PileCapDesign(cap).pile_axial_loads_uls()
    x, y = pad.eccentricity_X_direction_sls(), pad.eccentricity_Y_direction_sls()
    assert (x > 0, y > 0) == (along_x > low, along_y > low)


def test_one_line_of_piles_cannot_resist_moment_across_it():
    cap = PileCapAnalysis(1900, 700)
    cap.add_column_geometry(950, 350)
    cap.column_moments_ydir(10)
    cap.set_pile_positions([(350, 350), (1550, 350)], 400)
    with pytest.raises(ValueError, match="along y"):
        PileCapDesign(cap_with_depth(cap)).pile_axial_loads_uls()


def cap_with_depth(cap):
    """Give a cap a thickness of 800 mm."""
    cap.foundation_loads(800)
    return cap


@pytest.mark.parametrize("count", (2, 4, 5, 6, 7, 8, 9, 10))
def test_every_check_runs_for_every_layout(count):
    layout = PileCapAnalysis.standard_layout(count, 450, 3)
    length, width = layout["foundation_length"], layout["foundation_width"]
    cap = PileCapAnalysis(length, width)
    cap.set_pile_positions(layout["pile_positions"], 450, 75)
    cap.foundation_loads(1100, 25)
    cap.add_column_geometry(length / 2, width / 2, 500, 500)
    cap.column_axial_loads(200 * count, 100 * count)
    cap.pile_capacities(1000, 100, 50)
    design = PileCapDesign(cap, 30, 500, 50, 20, 20)
    for check in (design.tranverse_shear_check_Xdir, design.tranverse_shear_check_Ydir,
                  design.punching_shear_column_face, design.punching_shear_check_1d,
                  design.punching_shear_check_2d, design.punching_shear_check_critical,
                  design.pile_punching_shear_column_face, design.pile_punching_shear_check_1d,
                  design.pile_shear_capacity_check, design.reinforcement_provision_flexure_X_dir,
                  design.reinforcement_provision_flexure_Y_dir):
        assert check()["status"]
    assert len(design.corner_pile_shear_check()) == (0 if count == 2 else 4)
    assert all("PASS" in p["status"] for p in design.pile_axial_capacity_check())


if __name__ == "__main__":
    unittest.main()


@pytest.mark.parametrize("count", (2, 4, 5, 6, 7, 8, 9, 10))
def test_layout_and_loading_plots_show_every_pile(count):
    layout = PileCapAnalysis.standard_layout(count, 450, 3)
    length, width = layout["foundation_length"], layout["foundation_width"]
    cap = PileCapAnalysis(length, width)
    cap.set_pile_positions(layout["pile_positions"], 450, 75)
    cap.foundation_loads(1100, 25)
    cap.add_column_geometry(length / 2, width / 2, 500, 500)
    cap.column_axial_loads(200 * count, 100 * count)
    plan = cap.plot_geometry(show_plot=False)
    circles = [shape for shape in plan.layout.shapes if shape.type == "circle"]
    centres = [((c.x0 + c.x1) * 500, (c.y0 + c.y1) * 500) for c in circles]
    assert len(centres) == count
    for centre, position in zip(centres, layout["pile_positions"]):
        assert centre == pytest.approx(position)
    total = 1.35 * (200 * count + 1.1 * 25 * length * width / 1e6) + 1.5 * 100 * count
    for loading in (cap.plot_pilecap_loading_X, cap.plot_pilecap_loading_Y):
        fig = loading(show_plot=False)
        assert fig.layout.font.family == plan.layout.font.family == "Arial"
        labels = [n.text for n in fig.layout.annotations if n.text and "pile" in n.text]
        reactions = [float(text.split(" kN")[0].replace("<b>", "")) for text in labels]
        piles = [int(text.split("<br>")[1].split()[0]) for text in labels]
        assert sum(piles) == count
        assert sum(reactions) == pytest.approx(total, abs=0.3)


@pytest.mark.parametrize("axis", ("X", "Y"))
def test_force_plots_use_the_library_style_and_mark_the_column_faces(four_piles, axis):
    along_x = axis == "X"
    load = MOMENT_LOAD if along_x else 0
    pile = 1.35 * (PERMANENT / 4 + load) + 1.5 * IMPOSED / 4
    moment = getattr(four_piles, f"plot_bending_moment_{axis}")(show_plot=False)
    shear = getattr(four_piles, f"plot_shear_force_{axis}")(show_plot=False)
    # hand calculation at the right column face, 0.8 m from the edge of the cap
    face = 2 * pile * (0.675 - 0.25) - PRESSURE * 2.1 * 0.8**2 / 2
    marks = {round(note.x, 3): note for note in moment.layout.annotations}
    assert marks[1.3].y == pytest.approx(face, abs=0.001)
    assert " kN.m</b>" in marks[1.3].text
    marks = {round(note.x, 3): note for note in shear.layout.annotations}
    assert -marks[1.3].y == pytest.approx(2 * pile - PRESSURE * 2.1 * 0.8, abs=0.001)
    assert " kN</b>" in marks[1.3].text
    for fig in (moment, shear):
        assert fig.layout.font.family == "Arial"
        shaded = [shape for shape in fig.layout.shapes if shape.type == "rect"]
        assert [(s.x0, s.x1) for s in shaded] == [pytest.approx((0.8, 1.3))]


def close_columns(x1=1600, x2=2400, y1=1200, y2=1200, loads=(1000, 1000), size=400):
    """
    Function to create a cap on six piles with two columns, without self weight.
    """
    cap = PileCapAnalysis(4000, 2400)
    cap.set_pile_positions([(x, y) for y in (400, 2000) for x in (400, 2000, 3600)], 450)
    cap.foundation_loads(900, consider_self_weight=False)
    for x, y, load in ((x1, y1, loads[0]), (x2, y2, loads[1])):
        cap.column_axial_loads(load, column_index=cap.add_column_geometry(x, y, size, size))
    return cap


def test_columns_that_overlap_or_touch_are_rejected():
    for x in (2000, 2100, 2400):
        cap = PileCapAnalysis(4000, 2400)
        cap.add_column_geometry(2000, 1200, 400, 400)
        with pytest.raises(ValueError, match="overlap or touch"):
            cap.add_column_geometry(x, 1200, 400, 400)
        assert len(cap.columns) == 1


def test_third_column_is_rejected():
    cap = close_columns()
    with pytest.raises(ValueError, match="at most 2 columns"):
        cap.add_column_geometry(400, 400, 300, 300)


def test_top_bars_are_selected():
    design = PileCapDesign(two_columns(75), 30, 500)
    required = design.area_of_steel_reqd_X_dir()["top_area_required_per_m"]
    bars = design.reinforcement_provision_flexure_X_dir_Top()
    assert bars["area_provided"] >= required > 0
    assert "c/c top" in bars["status"]
    assert "FAIL" in design.reinforcement_provision_flexure_X_dir_Top(required - 10)["status"]
    # the area entered for the top steel should not change the bottom steel
    assert "c/c bottom" in design.reinforcement_provision_flexure_X_dir()["status"]


def test_no_top_bars_without_top_tension():
    top = PileCapDesign(close_columns(), 30, 500).reinforcement_provision_flexure_Y_dir_Top()
    assert top["area_provided"] == 0
    assert "No top reinforcement" in top["status"]


def wide_cap(loads=(1000, 1000)):
    """
    Function to create two columns 400mm apart on a wide cap, with the piles far from them.
    """
    cap = PileCapAnalysis(8000, 6000)
    cap.set_pile_positions([(400, 400), (7600, 400), (400, 5600), (7600, 5600)], 450)
    cap.foundation_loads(900, consider_self_weight=False)
    for x, load in zip((3600, 4400), loads):
        cap.column_axial_loads(load, column_index=cap.add_column_geometry(x, 3000, 400, 400))
    return PileCapDesign(cap, 30, 500)


def test_punching_of_two_close_columns_by_hand():
    a = 0.45
    # the two columns act as one 1200 x 400mm area and no pile is inside the perimeter
    design = wide_cap()
    d = (design.dx + design.dy) / 2
    perimeter = 2 * (1.2 + 0.4) + 2 * math.pi * a
    expected = 1.15 * 1.35 * 2000 / (perimeter * d * 1000)
    assert design._group_punching(a, (1.35, 1.5, 1.5)) == pytest.approx(expected, rel=0.001)
    assert design.punching_shear_check_critical()["critical_column"] == "Both columns"

    # on a small cap the perimeter running to two edges of the cap is shorter
    design = PileCapDesign(close_columns(), 30, 500)
    d = (design.dx + design.dy) / 2
    perimeter = (1.2 + 1.4) + (0.4 + 1.0) + math.pi * a / 2
    expected = 1.5 * 1.35 * 2000 / (perimeter * d * 1000)
    assert design._group_punching(a, (1.35, 1.5, 1.5)) == pytest.approx(expected, rel=0.001)


def test_two_columns_with_a_tiny_gap_agree_with_one_long_column():
    pair = PileCapDesign(close_columns(1799.5, 2200.5), 30, 500)
    cap = PileCapAnalysis(4000, 2400)
    cap.set_pile_positions([(x, y) for y in (400, 2000) for x in (400, 2000, 3600)], 450)
    cap.foundation_loads(900, consider_self_weight=False)
    cap.add_column_geometry(2000, 1200, 801, 400)
    cap.column_axial_loads(2000)
    one = PileCapDesign(cap, 30, 500)
    for a in (0.2, 0.4, 0.7, 1.2):
        assert pair._group_punching(a, (1.35, 0, 0)) == pytest.approx(
            one._column_punching(a, cap.columns[0], (1.35, 0, 0)), rel=0.001)


def test_unequal_columns_increase_the_punching_stress():
    a, factors = 0.45, (1.35, 0, 0)
    design = wide_cap((200, 1800))
    d = (design.dx + design.dy) / 2
    # the heavier column causes a moment about the middle of the two columns, expression 6.51.
    # k is 0.8 for a side ratio of 3 and W1 is from expression 6.41
    force, moment = 1.35 * 2000, 1.35 * 1600 * 0.4
    perimeter = 2 * (1.2 + 0.4) + 2 * math.pi * a
    w1 = 1.2**2 / 2 + 1.2 * 0.4 + 2 * 0.4 * a + 4 * a**2 + math.pi * a * 1.2
    expected = (force / perimeter + 0.8 * moment / w1) / (d * 1000)
    assert design._group_punching(a, factors) == pytest.approx(expected, rel=0.001)
    assert expected > wide_cap()._group_punching(a, factors)


def test_columns_far_apart_are_checked_separately():
    design = PileCapDesign(close_columns(400, 3600), 30, 500)
    assert design._punching_check(0.5)[2] != "Both columns"


def test_perimeter_around_columns_that_are_not_in_line():
    design = PileCapDesign(close_columns(1600, 2400, 900, 1500), 30, 500)
    # two short sides at each end and the two slanted sides between the columns
    outline = 4 * 0.4 + 2 * math.hypot(0.8, 0.6)
    assert design._group_perimeter(0.3)[0] == pytest.approx(outline + 2 * math.pi * 0.3, rel=1e-6)
    in_line = PileCapDesign(close_columns(), 30, 500)
    _, moment_x, moment_y = in_line._group_perimeter(0.3)
    column = (1.4, 2.6, 1.0, 1.4)
    assert (moment_x, moment_y) == pytest.approx(
        punching_perimeter_moduli(column, 0.3, 4, 2.4), rel=0.001)


def test_bottom_steel_alone_does_not_help_shear_between_two_columns():
    layout = PileCapAnalysis.standard_layout(6, 450, 3, 150)
    cap = PileCapAnalysis(layout["foundation_length"], layout["foundation_width"])
    cap.set_pile_positions(layout["pile_positions"], 450, 75)
    cap.foundation_loads(1100, 25)
    for x, permanent, imposed in ((625, 1040, 390), (2825, 1170, 520)):
        cap.column_axial_loads(
            permanent, imposed, column_index=cap.add_column_geometry(x, 1050, 400, 400))
    design = PileCapDesign(cap, 30, 500, 50, 20, 20)
    before = design.tranverse_shear_check_Xdir()
    assert "FAIL" in before["status"]
    design.reinforcement_provision_flexure_X_dir(5000)
    assert design.tranverse_shear_check_Xdir() == before
    # the piles between the columns cause tension at the top, so the top steel is also needed
    design.reinforcement_provision_flexure_X_dir_Top(5000)
    after = design.tranverse_shear_check_Xdir()
    assert after["design_shear_resistance"] > before["design_shear_resistance"]
    assert "PASS" in after["status"]


def test_top_steel_does_not_change_the_shear_check_of_a_single_column(four_piles):
    before = four_piles.tranverse_shear_check_Xdir()
    four_piles.reinforcement_provision_flexure_X_dir_Top(6000)
    assert four_piles.tranverse_shear_check_Xdir() == before
