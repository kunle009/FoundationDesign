# Changelog

## 0.2.2 - 2026-12-31

This release corrects the one-way shear check for combined footings. If you entered your own
reinforcement for a combined footing in an earlier version, please run the design again.

### Fixes

- The one-way shear check now uses the reinforcement on the side of the footing that is in
  tension. Between two columns this is usually the top steel. Before, the bottom steel was
  always used, so entering a lot of bottom steel could make a footing pass when it should
  fail.
- The top steel you enter with `reinforcement_prov_flexure_X_dir_TOP` or
  `reinforcement_prov_flexure_Y_dir_Top` is now used in the shear check too.

Pad foundations are not affected.

### What's new

- There is now a usage guide in the documentation and a list of the references used to
  develop the library.
- The example notebooks now describe each problem in full.

## 0.2.1 - 2026-12-31

This release gives every plot in the library a new look and fixes a few plotting
mistakes. Your design results stay the same as in 0.2.0.

### What's new

- All pad and combined footing plots now share one cleaner style, with the columns
  shaded and the key values labelled.
- Plots now use kN·m, kN and kN/m, so you no longer have to convert from N·m and N.
- The README now shows pad foundations and combined footings side by side, with an
  example of each.

### Fixes

- The base pressure plot now shows each pressure at the correct corner. If you used this
  plot for an eccentric footing in an earlier version, please plot it again. The
  calculated pressures and the bearing check were always correct.
- Pad footing moment plots now label the column face that governs the design. Before,
  they always labelled the right face, even when the left one had the larger moment.
- Pad footing shear plots no longer lose their labels when the column is close to an edge.
- `plot_optimized_geometry(show_plot=False)` now always returns the figure.

### Before you upgrade

If your code reads values directly from the moment or shear figures, they are now in kN·m
and kN instead of N·m and N. The `get_design_...` methods haven't changed.

## 0.2.0 - 2026-12-30

This release corrects several design checks, so the same input can give different
results from 0.1.3, and some footings that passed may now fail. Re-check designs
made with earlier versions.

### Punching shear

- Take the soil pressure under the control perimeter from the linear base pressure.
  It was previously read at the wrong position.
- Use the effective depth d, not 2d, in the combined footing stress at 2d, which
  was half as large as it should be.
- Include the column itself in the area inside the combined footing perimeter.
- Rework how column moments are added: they are counted once, moments of opposite
  sign no longer cancel, each column uses its own moments, and the coefficient k
  and W1 follow the direction of each moment.
- Subtract the soil pressure under the column and apply the stress factor β at the
  column face.
- Use only the part of the perimeter inside the footing, for its length, area and W1.
- Combined footing checks near the left or bottom edge return a result instead of
  `None`.
- Added checks for the governing perimeter between 0.25d and 2d:
  `punching_shear_check_critical`, `col_1_punching_shear_check_critical` and
  `col_2_punching_shear_check_critical`.
- `update_punching_shear_stress_factor` accepts 0 (calculated) or any value of at
  least 1. Other values raise `ValueError` instead of being ignored.

### Other design checks

- The bearing check fails when any base pressure is negative (uplift).
- Sliding also checks Design Approach 1 Combination 2, allows for uplift from
  imposed and wind loads, and uses `characteristics_friction_angle`.
- Minimum area calculations return the first size that works without uplift, accept
  decimal bearing capacities, and raise `ValueError` when no size works. Heavy loads
  could previously return a far too large area.
- Combined footing bending and shear include column moments and horizontal loads.
- Pad design moments use the larger value of the two column faces.
- Pad ULS moments in the y direction use the imposed load factor for imposed
  moments.
- Y-direction transverse shear, and combined footing Y-direction reinforcement, use
  the Y-direction effective depth.
- A steel area entered by the user is compared with the required area, reported as
  PASS or FAIL, and used in the shear checks (bottom steel in combined footings).
- Transverse shear limits fck to 50 N/mm² (UK National Annex).
- Reinforcement selection supports fyk up to 600 N/mm² and raises `ValueError` above
  that.
- A section too small for its design moment raises a clear `ValueError`.
- The combined footing compression reinforcement warning for top steel is no longer
  overwritten.
- Pad Y-direction reinforcement messages show the footing width.

### Performance

- Solved beam models are reused until the footing changes, which makes repeated
  design checks much faster.

### Documentation and tests

- All functions and methods follow the NumPy docstring format, checked by a test, and
  Sphinx now renders that format.
- Corrected load combinations, directions and limit states in several docstrings.
- Added regression tests, including hand calculations from pull request #6.

### Credits

Thanks to Mikhail Nezhinsky ([@Nezhinskiy](https://github.com/Nezhinskiy)) for
finding and fixing the punching shear errors in
[#6](https://github.com/kunle009/FoundationDesign/pull/6), and for the hand
calculations that identified the errors in how column moments were added.

## 0.1.3 - 2026-12-26

### Compatibility

- Dropped Python 3.8 and 3.9 support. Python 3.10 is now the minimum supported
  version.
- Expanded continuous integration coverage through Python 3.15.

### Validation and analysis fixes

- Reject NaN and infinite numeric inputs before they can enter foundation
  calculations, while continuing to allow zero vertical loads.
- Raise a clear error when eccentricity is requested with zero total vertical
  force.
- Validate that column footprints remain inside footing edges. Combined footing
  columns must also leave a positive gap.
- Validate inputs before updating object state, so failed updates do not leave
  partially changed analysis objects.

### Documentation and packaging

- Corrected unit descriptions and expanded parameter and return-value
  documentation.
- Made setup metadata read README and requirements files relative to `setup.py`.
- Normalized the distribution name to lowercase so PyPI accepts the generated
  release filenames.
- Removed the obsolete draft-PDF GitHub Actions workflow.
- Updated package metadata, README, and Sphinx release version to 0.1.3.

### Tests

- Added coverage for finite numeric validation, footprint boundaries, combined
  column spacing, zero-load eccentricity, and failed-update state preservation.
- Updated test dependencies to use the package's runtime requirements and test
  against Python 3.10 through 3.15.
