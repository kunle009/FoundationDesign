"""Check that every plot uses the library style and agrees with the design values."""

import pytest

from FoundationDesign import (
    CombinedFootingAnalysis,
    CombinedFootingDesign,
    PadFoundation,
    padFoundationDesign,
)


def assert_library_style(fig):
    assert fig.layout.font.family == "Arial"
    assert fig.layout.title.text.startswith("<b>")


def pad(col_pos_xdir):
    footing = PadFoundation(3600, 3000, 450, 300, col_pos_xdir, 1500, 150)
    footing.foundation_loads(550, 0, 18, 24)
    footing.column_axial_loads(permanent_axial_load=770, imposed_axial_load=330)
    return padFoundationDesign(
        footing, fck=30, fyk=500, concrete_cover=30, bar_diameterX=16, bar_diameterY=16
    )


def combined(column_2_y=1150):
    footing = CombinedFootingAnalysis(4600, 2300, 300)
    footing.update_column_1_geometry(300, 300, 550, 1150)
    footing.update_column_2_geometry(400, 400, 3550, column_2_y)
    footing.foundation_loads(850, 0, 18, 24)
    footing.update_column_1_axial_loads(1000, 200)
    footing.update_column_2_axial_loads(1400, 300)
    footing.update_column_2_moments_xdir(60, 20)
    return CombinedFootingDesign(
        footing, fck=35, fyk=500, concrete_cover=40, bar_diameterX=20, bar_diameterY=16
    )


@pytest.fixture(
    scope="module",
    params=[(pad, 400), (pad, 2300), (combined, 1150), (combined, 1300)],
    ids=lambda case: f"{case[0].__name__}-{case[1]}",
)
def design(request):
    build, position = request.param
    return build(position)


@pytest.mark.parametrize("direction", "XY")
def test_moment_and_shear_plots_show_the_design_values(design, direction):
    moment = getattr(design, f"get_design_moment_{direction}")()
    # combined footings return the negative and the positive moment
    moment = moment[1] if isinstance(moment, list) else moment
    shear = getattr(design, f"get_design_shear_force_{direction}")()
    for name, unit, expected in (
        ("bending_moment", "kN.m", moment),
        ("shear_force", "kN", shear),
    ):
        fig = getattr(design, f"plot_{name}_{direction}")(show_plot=False)
        assert_library_style(fig)
        labels = fig.layout.annotations
        assert all(f" {unit}</b>" in label.text for label in labels)
        largest = max(
            label.y if name == "bending_moment" else abs(label.y) for label in labels
        )
        assert largest == pytest.approx(expected, abs=0.01)


def test_plans_and_loading_plots_use_the_same_style(design):
    base = getattr(design, "PadFoundation", None) or design.CombinedFootingAnalysis
    assert_library_style(design.plot_foundation_loading_X(show_plot=False))
    assert_library_style(design.plot_foundation_loading_Y(show_plot=False))
    assert_library_style(base.plot_geometry(show_plot=False))


def test_loading_plot_shows_both_end_pressures_and_the_column_loads():
    design = combined()
    text = " ".join(
        note.text for note in design.plot_foundation_loading_X(False).layout.annotations
    )
    ends = design.CombinedFootingAnalysis.base_pressure_rate_of_change_X()
    assert ends[0] != ends[1]
    for value in ends:
        assert f"<b>{value:.1f} kN/m</b>" in text
    # 1.35 x 1000 + 1.5 x 200, 1.35 x 1400 + 1.5 x 300 and 1.35 x 60 + 1.5 x 20
    for label in ("1650.0 kN", "2340.0 kN", "111.0 kN.m clockwise"):
        assert label in text


def test_base_pressures_are_shown_at_the_right_corners():
    footing = pad(1800).PadFoundation
    footing.column_moments_xdir(permanent_moment_xdir=78)
    footing.column_moments_ydir(permanent_moment_ydir=40)
    bottom_left, top_left, bottom_right, top_right = footing.pad_base_pressures_sls()
    assert bottom_left < top_left < bottom_right < top_right
    notes = footing.plot_base_pressures_sls(show_plot=False).layout.annotations
    shown = {(note.x, note.y): note.text for note in notes}
    assert shown[0, 0] == f"<b>{bottom_left:.1f}</b>"
    assert shown[0, 3] == f"<b>{top_left:.1f}</b>"
    assert shown[3.6, 0] == f"<b>{bottom_right:.1f}</b>"
    assert shown[3.6, 3] == f"<b>{top_right:.1f}</b>"
