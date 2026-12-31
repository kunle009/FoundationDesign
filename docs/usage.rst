.. _usage:

===========
Usage guide
===========

This guide continues from the examples in the
`README <https://github.com/kunle009/FoundationDesign#examples>`_, where ``footing`` and
``design`` are a pad foundation and its design.

Units
-----

Enter dimensions, positions, cover and bar diameters in mm, forces in kN and moments in kNm.
Bearing capacity is in kN/m², unit weights are in kN/m³, and concrete and steel strengths are
in N/mm².

Column positions are measured from the bottom left corner of the foundation.

Foundation loads
----------------

The weights of the concrete and of the soil above the foundation are calculated from their
depths. The default unit weights are 18 kN/m³ for soil and 24 kN/m³ for concrete::

    footing.foundation_loads(
        foundation_thickness=650,
        soil_depth_abv_foundation=0,
        soil_unit_weight=18,
        concrete_unit_weight=24,
    )

Column loads
------------

Enter unfactored axial loads, horizontal loads and moments as permanent, imposed and wind
values. Any value that you leave out is zero::

    footing.column_axial_loads(permanent_axial_load=800, imposed_axial_load=300)
    footing.column_horizontal_loads_xdir(permanent_horizontal_load_xdir=20)
    footing.column_moments_xdir(permanent_moment_xdir=30, wind_moments_xdir=15)

For combined footings, the methods are named after each column, for example
``update_column_1_axial_loads`` and ``update_column_2_moments_xdir``.

Shear checks
------------

One-way shear is checked in both directions::

    design.tranverse_shear_check_Xdir()
    design.tranverse_shear_check_Ydir()

Punching shear is checked at the column face, at d and 2d from it, and at the governing
perimeter between 0.25d and 2d::

    design.punching_shear_column_face()
    design.punching_shear_check_1d()
    design.punching_shear_check_2d()
    design.punching_shear_check_critical()

Combined footings have the same punching checks for each column, starting with ``col_1_`` or
``col_2_``.

The stress factor β is calculated from the column moments. To use a fixed value instead,
such as 1.4 for an edge column or 1.5 for a corner column, set it before the checks. Passing
0 returns to the calculated value::

    design.update_punching_shear_stress_factor(1.5)

Plots
-----

Every plot method displays the figure. Pass ``show_plot=False`` to get the Plotly figure
instead, for example to save it or add it to a report::

    figure = design.plot_bending_moment_X(show_plot=False)

The plots use kN and kN.m and shade the columns. Moment plots mark the values at the column
faces, and shear plots mark them at a distance d from the faces.

What is not covered
-------------------

Settlement, crack widths and bar anchorage are not checked. The bearing pressure is compared
with the bearing capacity that you enter.
