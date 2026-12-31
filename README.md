# FoundationDesign

[![PyPi](https://img.shields.io/pypi/v/FoundationDesign.svg)](https://pypi.org/project/FoundationDesign/)
![PyPI - License](https://img.shields.io/pypi/l/FoundationDesign)
[![Downloads](https://static.pepy.tech/badge/foundationdesign)](https://pepy.tech/project/foundationdesign)
[![Downloads](https://static.pepy.tech/badge/foundationdesign/month)](https://pepy.tech/project/foundationdesign)
![PyPI - Python Version](https://img.shields.io/pypi/pyversions/FoundationDesign)
[![build & test](https://github.com/kunle009/FoundationDesign/actions/workflows/build-and-test.yml/badge.svg?branch=main)](https://github.com/kunle009/FoundationDesign/actions/workflows/build-and-test.yml)
[![Documentation Status](https://readthedocs.org/projects/foundationdesign/badge/?version=latest)](https://foundationdesign.readthedocs.io/en/latest/?badge=latest)
[![Webapp](https://img.shields.io/website?url=https%3A%2F%2Ffoundationcalcs.com)](https://foundationcalcs.com)

FoundationDesign is an open-source Python package for designing pad foundations and combined
footings to Eurocode 2, with the UK National Annex. Prefer not to write code? Use the free
[FoundationCalcs](https://foundationcalcs.com) web app, now in beta, for
[pad foundations](https://foundationcalcs.com/pad_foundation_calculator) and
[combined footings](https://foundationcalcs.com/combined_pad_foundation_calculator).

| | Pad foundation | Combined footing |
|---|---|---|
| **Layout** | ![Pad foundation layout](https://github.com/kunle009/FoundationDesign/blob/main/assets/pad_layout.png?raw=true) | ![Combined footing layout](https://github.com/kunle009/FoundationDesign/blob/main/assets/combined_layout.png?raw=true) |
| **Bending moment** | ![Pad foundation bending moment](https://github.com/kunle009/FoundationDesign/blob/main/assets/pad_bending_moment.png?raw=true) | ![Combined footing bending moment](https://github.com/kunle009/FoundationDesign/blob/main/assets/combined_bending_moment.png?raw=true) |
| **Shear force** | ![Pad foundation shear force](https://github.com/kunle009/FoundationDesign/blob/main/assets/pad_shear_force.png?raw=true) | ![Combined footing shear force](https://github.com/kunle009/FoundationDesign/blob/main/assets/combined_shear_force.png?raw=true) |

The plots come from the two examples below.

## Installation

```bash
python -m pip install FoundationDesign
```

FoundationDesign needs Python 3.10 or newer.

## Examples

### Pad foundation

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
print(design.reinforcement_provision_flexure_X_dir()["status"])
print(design.punching_shear_column_face()["status"])
```

### Combined footing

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

### Plots

Both foundation types have the same plot methods, along x and y. Each one displays the
figure, or returns it if you pass `show_plot=False`.

```python
footing.plot_geometry()
design.plot_foundation_loading_X()
design.plot_bending_moment_X()
design.plot_shear_force_X()
```

The [usage guide](https://foundationdesign.readthedocs.io/en/latest/usage.html) covers units, column moments, horizontal and wind loads,
and the punching shear options.

## What it checks

| | Pad foundation | Combined footing |
|---|---|---|
| Columns | One, central or eccentric | Two |
| Loads | Axial, horizontal and moment | Axial, horizontal and moment |
| Bearing pressure | Yes | Yes |
| Minimum base area | Yes | Yes |
| Best column positions | – | Yes |
| Bending reinforcement | Bottom | Top and bottom |
| One-way shear | Yes | Yes |
| Punching shear | Yes | Yes, for each column |
| Sliding | Yes | – |

Punching shear is checked at the column face, at d and 2d from it, and at the governing
perimeter in between.

## Try it and learn more

You can test the library on the [FoundationCalcs](https://foundationcalcs.com) website without
installing anything. The worked examples also run in your browser:
[concentric pad](https://colab.research.google.com/github/kunle009/FoundationDesign/blob/main/examples/Concentric_Footing_Example.ipynb),
[eccentric pad](https://colab.research.google.com/github/kunle009/FoundationDesign/blob/main/examples/Eccentric_Footing_Example.ipynb) and
[combined footing](https://colab.research.google.com/github/kunle009/FoundationDesign/blob/main/examples/Combined_Footing_Mosley_bungey.ipynb).

The [documentation](https://foundationdesign.readthedocs.io/en/latest/) has the units, a usage guide and the full reference. The standards, guides
and textbooks behind the calculations are listed in [REFERENCES.md](https://github.com/kunle009/FoundationDesign/blob/main/REFERENCES.md), and changes
between versions are in the [changelog](https://github.com/kunle009/FoundationDesign/blob/main/CHANGELOG.md).

## Roadmap

- Pile caps, in development
- Raft, strip and strap footings
- PDF reports from the Python package

## Contributing and support

See the [contributing guidelines](https://github.com/kunle009/FoundationDesign/blob/main/.github/CONTRIBUTING.md), or
[how to get support](https://github.com/kunle009/FoundationDesign/blob/main/.github/SUPPORT.md).

## License

[![PyPI - License](https://img.shields.io/pypi/l/FoundationDesign)](https://github.com/kunle009/FoundationDesign/blob/main/LICENSE)

Copyright (c) 2022, Kunle Yusuf
