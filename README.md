# FoundationDesign

[![PyPi](https://img.shields.io/pypi/v/FoundationDesign.svg)](https://pypi.org/project/FoundationDesign/)
![PyPI - License](https://img.shields.io/pypi/l/FoundationDesign)
[![Downloads](https://static.pepy.tech/badge/foundationdesign)](https://pepy.tech/project/foundationdesign)
[![Downloads](https://static.pepy.tech/badge/foundationdesign/month)](https://pepy.tech/project/foundationdesign)
![PyPI - Python Version](https://img.shields.io/pypi/pyversions/FoundationDesign)
[![build & test](https://github.com/kunle009/FoundationDesign/actions/workflows/build-and-test.yml/badge.svg?branch=main)](https://github.com/kunle009/FoundationDesign/actions/workflows/build-and-test.yml)
[![Documentation Status](https://readthedocs.org/projects/foundationdesign/badge/?version=latest)](https://foundationdesign.readthedocs.io/en/latest/?badge=latest)
[![Webapp](https://img.shields.io/website?url=https%3A%2F%2Ffoundationcalcs.com)](https://foundationcalcs.com)

The [FoundationCalcs](https://foundationcalcs.com) web app is available in beta, with [pad foundation](https://foundationcalcs.com/pad_foundation_calculator) and [combined footing](https://foundationcalcs.com/combined_pad_foundation_calculator) calculators.

---

FoundationDesign is an open-source Python package for analysing and designing
foundations using Eurocode 2. It currently supports pad foundations, combined
footings and pile caps.

The package uses NumPy, Plotly, and IndeterminateBeam. See the
[documentation](https://foundationdesign.readthedocs.io/) and the notebooks in
the `examples` folder for worked examples.

Worked examples include [concentric pad foundations](https://colab.research.google.com/github/kunle009/FoundationDesign/blob/main/examples/Concentric_Footing_Example.ipynb), [eccentric pad foundations](https://colab.research.google.com/github/kunle009/FoundationDesign/blob/main/examples/Eccentric_Footing_Example.ipynb), and [combined footings](https://colab.research.google.com/github/kunle009/FoundationDesign/blob/main/examples/Combined_Footing_Mosley_bungey.ipynb). More examples are in the [documentation](https://foundationdesign.readthedocs.io/en/latest/examples.html).

## Supported foundations and features

The package supports concentric and eccentric pad foundations, combined
footings and pile caps. Typical tasks include assigning foundation and column loads, checking
bearing pressure and required area, plotting force diagrams, and checking
reinforcement, transverse shear, punching shear, and sliding.

| | Pad foundation | Combined footing | Pile cap |
|---|---|---|---|
| **Layout** | ![Pad foundation layout](https://github.com/kunle009/FoundationDesign/blob/main/assets/pad_layout.png?raw=true) | ![Combined footing layout](https://github.com/kunle009/FoundationDesign/blob/main/assets/combined_layout.png?raw=true) | ![Pile cap layout](https://github.com/kunle009/FoundationDesign/blob/main/assets/pile_cap_layout.png?raw=true) |
| **Bending moment** | ![Pad foundation bending moment](https://github.com/kunle009/FoundationDesign/blob/main/assets/pad_bending_moment.png?raw=true) | ![Combined footing bending moment](https://github.com/kunle009/FoundationDesign/blob/main/assets/combined_bending_moment.png?raw=true) | ![Pile cap bending moment](https://github.com/kunle009/FoundationDesign/blob/main/assets/pile_cap_bending_moment.png?raw=true) |
| **Shear force** | ![Pad foundation shear force](https://github.com/kunle009/FoundationDesign/blob/main/assets/pad_shear_force.png?raw=true) | ![Combined footing shear force](https://github.com/kunle009/FoundationDesign/blob/main/assets/combined_shear_force.png?raw=true) | ![Pile cap shear force](https://github.com/kunle009/FoundationDesign/blob/main/assets/pile_cap_shear_force.png?raw=true) |

These plots come from the three examples below. The marked values are the moments at the
column faces, and the shear forces at a distance d from them, or at the column faces for
pile caps.

## Units

Foundation and column dimensions and positions are in mm. Applied forces are in
kN, moments in kNm, soil bearing capacity in kN/m², unit weights in kN/m³, and
concrete and reinforcement strengths in N/mm². Foundation self-weight and soil
surcharge are returned as load intensities in kN/m².

## Installation

Install the package with:

```bash
python -m pip install Foundationdesign
```

FoundationDesign 0.2.1 requires Python 3.10 or newer. CI tests Python 3.10
through 3.15. Pip installs the package's runtime dependencies automatically.

## Creating a Pad Foundation

```python
from FoundationDesign import PadFoundation, padFoundationDesign

footing = PadFoundation(
    foundation_length=2500,
    foundation_width=2500,
    column_length=400,
    column_width=400,
    col_pos_xdir=1250,
    col_pos_ydir=1250,
    soil_bearing_capacity=200,  # kN/m²
)
footing.foundation_loads(foundation_thickness=650, soil_depth_abv_foundation=0)
footing.column_axial_loads(permanent_axial_load=800, imposed_axial_load=300)

design = padFoundationDesign(
    footing, fck=30, fyk=500, concrete_cover=40,
    bar_diameterX=16, bar_diameterY=16,
)
print(design.reinforcement_provision_flexure_X_dir())
print(design.punching_shear_column_face()["status"])
```

## Creating a Combined Footing

```python
from FoundationDesign import CombinedFootingAnalysis, CombinedFootingDesign

combined_footing = CombinedFootingAnalysis(
    foundation_length=4600,
    foundation_width=2300,
    soil_bearing_capacity=300,  # kN/m²
)
combined_footing.update_column_1_geometry(
    column_length=300, column_width=300, col_pos_xdir=540, col_pos_ydir=1150
)
combined_footing.update_column_2_geometry(
    column_length=400, column_width=400, col_pos_xdir=3540, col_pos_ydir=1150
)
combined_footing.foundation_loads(foundation_thickness=850, soil_depth_abv_foundation=0)
combined_footing.update_column_1_axial_loads(
    permanent_axial_load=1000, imposed_axial_load=200
)
combined_footing.update_column_2_axial_loads(
    permanent_axial_load=1400, imposed_axial_load=300
)

combined_design = CombinedFootingDesign(
    combined_footing, fck=30, fyk=500, concrete_cover=40,
    bar_diameterX=16, bar_diameterY=16,
)
print(combined_design.reinforcement_prov_flexure_X_dir_Bottom()["status"])
print(combined_design.col_2_punching_shear_column_face()["status"])
```

## Assigning Foundation Loads

Soil surcharge and concrete self-weight are calculated from the foundation
thickness and soil depth in mm. Soil and concrete unit weights are in kN/m³;
their defaults are 18 and 24 kN/m³ respectively.

    footing.foundation_loads(foundation_thickness=650, soil_depth_abv_foundation=0, soil_unit_weight=18, concrete_unit_weight=24)

## Assigning Column Loads

Axial loads, horizontal loads in x and y direction, moments in x and y direction
can all be added to the pad foundation for permanent,imposed and wind load cases.

    footing.column_axial_loads(permanent_axial_load=800, imposed_axial_load=300)

## Designing a pad foundation

The quick-start example above creates a `padFoundationDesign` object from the
`PadFoundation` analysis object. Design inputs include concrete strength
(`fck`, N/mm²), reinforcement yield strength (`fyk`, N/mm²), concrete cover
(mm), and assumed bar diameters (`bar_diameterX` and `bar_diameterY`, mm).

## Checking punching shear

Punching shear can be checked at the column face, at 1d and 2d, and at the
governing perimeter between them.

    design.punching_shear_check_1d()
    design.punching_shear_check_2d()
    design.punching_shear_check_critical()

The stress factor β is calculated from the column moments. To use a fixed value
instead, such as 1.4 for an edge column or 1.5 for a corner column, set it before
running the checks. Passing 0 returns to the calculated value.

    design.update_punching_shear_stress_factor(1.5)

Results can differ from versions before 0.2.0. See the
[changelog](https://github.com/kunle009/FoundationDesign/blob/main/CHANGELOG.md).

## Plotting Foundation forces

Plotting methods such as `plot_bending_moment_X()` show foundation actions
along the relevant axis. Plot methods display the figure by default; pass
`show_plot=False` to return the Plotly figure instead. All plots share one style, with
moments in kN.m, forces in kN and the columns shaded.

    footing.plot_geometry()
    design.plot_foundation_loading_X()
    design.plot_bending_moment_X()
    design.plot_shear_force_X()

Combined footings have the same methods, for example:

    combined_footing.plot_geometry()
    combined_design.plot_bending_moment_X()

Pile caps do too, except that the loading diagram, which also shows the pile reactions,
is `plot_pilecap_loading_X()`:

    cap.plot_geometry()
    cap_design.plot_pilecap_loading_X()

## Pile cap design

Pile caps are designed by bending theory: a rigid cap shares the loads between the piles,
and the cap is designed as a beam loaded by the pile reactions. Caps with 2 and 4 to 10
piles are supported, with one or two columns.

```python
from FoundationDesign import PileCapAnalysis, PileCapDesign

layout = PileCapAnalysis.standard_layout(
    pile_count=4, pile_diameter=450, spacing_ratio=3, edge_distance=150
)
cap = PileCapAnalysis(layout["foundation_length"], layout["foundation_width"])
cap.set_pile_positions(layout["pile_positions"], pile_diameter=450, pile_embedment=75)
cap.add_column_geometry(x=1050, y=1050, length=500, width=500)
cap.column_axial_loads(permanent_axial_load=1200, imposed_axial_load=500)
cap.column_moments_xdir(permanent_moment_xdir=60)
cap.surcharge_loads(permanent_surcharge_load=4, imposed_surcharge_load=5)
cap.foundation_loads(foundation_thickness=1000, concrete_unit_weight=25)
cap.pile_capacities(allowable_compression=1000, allowable_tension=200, allowable_shear=60)

cap_design = PileCapDesign(
    cap, fck=30, fyk=500, concrete_cover=50, bar_diameterX=25, bar_diameterY=25
)
print(cap_design.pile_axial_capacity_check())
print(cap_design.get_design_moment_X())
print(cap_design.reinforcement_provision_flexure_X_dir()["status"])
print(cap_design.tranverse_shear_check_Xdir()["status"])
print(cap_design.punching_shear_check_critical()["status"])
print(cap_design.pile_punching_shear_check_1d()["status"])
print(cap_design.corner_pile_shear_check())
```

The member design allows for piles being up to 75 mm out of position. Change this with
`pile_tolerance` in `set_pile_positions`. The plots show the piles in their intended
positions, so the design moment can be larger than the value marked on the plot. As for pads, `column_moments_xdir` bends the
cap along x.

Strut and tie models, pile geotechnical capacity, anchorage and crack widths are not
covered. See the
[four-pile](https://github.com/kunle009/FoundationDesign/blob/main/examples/Concentric_Pile_Cap_Example.ipynb),
[two-pile](https://github.com/kunle009/FoundationDesign/blob/main/examples/Two_Pile_Cap_Example.ipynb) and
[two-column](https://github.com/kunle009/FoundationDesign/blob/main/examples/Two_Column_Pile_Cap_Example.ipynb) example notebooks.

## Future Works

Planned work for the Python package includes:

- Raft, strip, and strap footing design.
- PDF report generation from the Python package.

## Contributing

The guidelines for contributing are specified [here](https://github.com/kunle009/FoundationDesign/blob/main/CONTRIBUTING.md).

## Support

The guidelines for support are specified [here](https://github.com/kunle009/FoundationDesign/blob/main/SUPPORT.md).

## License

[![PyPI - License](https://img.shields.io/pypi/l/FoundationDesign)](https://github.com/kunle009/FoundationDesign/blob/main/LICENSE)

Copyright (c) 2022, Kunle Yusuf
