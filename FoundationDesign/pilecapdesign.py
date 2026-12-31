"""Pile cap analysis and design by bending theory to Eurocode 2 and the UK National Annex.

Geometry is entered in mm and loads in kN and kNm. Pile loads assume a rigid cap. Strut and
tie models, pile geotechnical capacity, anchorage and crack widths are not covered.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from collections.abc import Sequence

import numpy as np
from indeterminatebeam import Beam, DistributedLoadV, PointLoad, PointTorque, Support

from FoundationDesign.concretedesignfunc import (
    bending_reinforcement,
    minimum_steel,
    provided_steel_status,
    punching_area,
    punching_face_perimeter,
    punching_perimeter,
    punching_perimeter_moduli,
    punching_shear_resistance,
    punching_shear_stress,
    reinforcement_provision,
    shear_stress_check_1d,
)
from FoundationDesign.datavalidation import (
    assert_input_range,
    assert_nonnegative_finite_number,
    assert_number,
    assert_strictly_positive_number,
)
from foundation_utils.plot_style import loading_plot, plan_plot, style_plot

PILE_COUNTS = (2, 4, 5, 6, 7, 8, 9, 10)
MAXIMUM_COLUMNS = 2


@dataclass(frozen=True)
class ColumnLoad:
    """Column centre, footprint (mm), and characteristic axial loads (kN).

    Horizontal forces are in kN and applied moments are in kNm. Load case
    components are stored separately as permanent, imposed, and wind values.
    """

    x: float
    y: float
    permanent: float = 0.0
    imposed: float = 0.0
    wind: float = 0.0
    length: float = 300.0
    width: float = 300.0
    permanent_horizontal_x: float = 0.0
    imposed_horizontal_x: float = 0.0
    wind_horizontal_x: float = 0.0
    permanent_horizontal_y: float = 0.0
    imposed_horizontal_y: float = 0.0
    wind_horizontal_y: float = 0.0
    permanent_moment_x: float = 0.0
    imposed_moment_x: float = 0.0
    wind_moment_x: float = 0.0
    permanent_moment_y: float = 0.0
    imposed_moment_y: float = 0.0
    wind_moment_y: float = 0.0


class PileCapAnalysis:
    """
    Analyse a pile cap with one or two columns.

    Create the cap from its plan size, then enter the piles, columns and loads with
    ``set_pile_positions``, ``add_column_geometry``, ``foundation_loads``,
    ``surcharge_loads`` and the column load methods.
    """

    uls_strength_factor_permanent = 1.35
    uls_strength_factor_imposed = 1.5

    @staticmethod
    def standard_layout(pile_count: int, pile_diameter: float,
                        spacing_ratio: float = 2.5, edge_distance: float = 150):
        """
        Returns a centred standard pile arrangement and the required cap size.

        Parameters
        ----------
        pile_count : int
            Number of piles. Supported presets are 2, 4, 5, 6, 7, 8, 9, and 10.
        pile_diameter : float
            Circular pile diameter in mm.
        spacing_ratio : float, default 2.5
            Target minimum centre-to-centre distance divided by pile diameter.
            The ratio is a layout input; its suitability must be confirmed for
            the selected pile type, installation method, and governing standard.
        edge_distance : float, default 150
            Clear distance from the outer pile face to the cap edge, in mm.

        Returns
        -------
        dict
            ``pile_positions`` as lower-left-origin ``(x, y)`` coordinates in
            mm, the generated ``foundation_length`` and ``foundation_width``
            in mm, and the target ``pile_spacing`` and ``edge_distance`` in mm.

        Raises
        ------
        ValueError
            If the pile count is not supported.

        Notes
        -----
        The 2-pile preset is a centered pair along x. Four piles form a square;
        five piles form four corner piles plus a central pile; six, eight, and
        ten piles form centered 2-row grids; seven piles form a regular
        six-pile ring plus a central pile; and nine piles form a 3-by-3 grid.
        For the five-pile preset, the square pitch is increased so the center
        to corner distance equals the requested target spacing. All generated
        points include the pile radius and clear edge distance in the cap plan.
        """
        if pile_count not in PILE_COUNTS:
            raise ValueError(f"Pile count must be one of {PILE_COUNTS}.")
        assert_strictly_positive_number(pile_diameter, "pile_diameter")
        assert_strictly_positive_number(spacing_ratio, "spacing_ratio")
        assert_nonnegative_finite_number(edge_distance, "edge_distance")
        spacing = pile_diameter * spacing_ratio

        if pile_count == 2:
            local = [(-spacing / 2, 0), (spacing / 2, 0)]
        elif pile_count == 4:
            local = [(x * spacing / 2, y * spacing / 2)
                     for x, y in ((-1, -1), (1, -1), (-1, 1), (1, 1))]
        elif pile_count == 5:
            pitch = spacing * math.sqrt(2)
            local = [(0, 0)] + [(x * pitch / 2, y * pitch / 2)
                                for x, y in ((-1, -1), (1, -1), (-1, 1), (1, 1))]
        elif pile_count == 7:
            local = [(0, 0)] + [
                (spacing * math.cos(math.radians(60 * i)),
                 spacing * math.sin(math.radians(60 * i))) for i in range(6)
            ]
        else:
            rows, columns = {6: (2, 3), 8: (2, 4), 9: (3, 3), 10: (2, 5)}[pile_count]
            local = [((column - (columns - 1) / 2) * spacing,
                      (row - (rows - 1) / 2) * spacing)
                     for row in range(rows) for column in range(columns)]

        radius_plus_edge = pile_diameter / 2 + edge_distance
        length = max(x for x, _ in local) - min(x for x, _ in local) + 2 * radius_plus_edge
        width = max(y for _, y in local) - min(y for _, y in local) + 2 * radius_plus_edge
        positions = [(round(x - min(px for px, _ in local) + radius_plus_edge, 6),
                      round(y - min(py for _, py in local) + radius_plus_edge, 6))
                     for x, y in local]
        return {
            "pile_positions": positions,
            "foundation_length": round(length, 6),
            "foundation_width": round(width, 6),
            "pile_spacing": spacing,
            "edge_distance": edge_distance,
        }

    def __init__(self, foundation_length: float, foundation_width: float):
        """
        Creates an empty pile cap model from its plan dimensions.

        Parameters
        ----------
        foundation_length : float
            Cap length along the x direction in mm.
        foundation_width : float
            Cap width along the y direction in mm.
        """
        assert_strictly_positive_number(foundation_length, "foundation_length")
        assert_strictly_positive_number(foundation_width, "foundation_width")
        self.foundation_length = foundation_length / 1000
        self.foundation_width = foundation_width / 1000
        self.pile_positions = ()
        self.columns = []
        self.foundation_thickness = 0.0
        self.concrete_unit_weight = 24.0
        self.consider_self_weight = True
        self.soil_depth_abv_foundation = 0.0
        self.soil_unit_weight = 18.0
        self.permanent_surcharge_pressure = 0.0
        self.imposed_surcharge_pressure = 0.0
        self.pile_diameter = 0.0
        self.pile_embedment = 0.0
        self.pile_tolerance = 75.0
        self.pile_allowable_compression = None
        self.pile_allowable_tension = None
        self.pile_allowable_shear = None
        self.pile_allowable_compression_c2 = None
        self.pile_allowable_tension_c2 = None
        self.pile_allowable_shear_c2 = None
        self.beta = 0.0

    def area_of_foundation(self):
        """
        Calculates the plan area of the pile cap.

        Returns
        -------
        float
            Area in m2.
        """
        return self.foundation_length * self.foundation_width

    def set_pile_positions(
        self,
        pile_positions: Sequence[Sequence[float]],
        pile_diameter: float = 0,
        pile_embedment: float = 0,
        pile_tolerance: float = 75,
    ):
        """
        Sets the pile centre coordinates and pile dimensions.

        Parameters
        ----------
        pile_positions : sequence of (x, y) pairs
            Pile centres in mm, measured from the lower-left cap corner. Supported pile
            counts are 2, 4, 5, 6, 7, 8, 9 and 10.
        pile_diameter : float, default 0
            Pile diameter in mm.
        pile_embedment : float, default 0
            Embedment of the pile into the cap in mm.
        pile_tolerance : float, default 75
            Allowance for piles installed out of position in mm. It is used in the member
            design, not in the pile reactions.

        Raises
        ------
        ValueError
            If the pile count is not supported, or a pile lies outside the cap.
        """
        if len(pile_positions) not in PILE_COUNTS:
            raise ValueError(f"Pile count must be one of {PILE_COUNTS}.")
        assert_nonnegative_finite_number(pile_diameter, "pile_diameter")
        assert_nonnegative_finite_number(pile_embedment, "pile_embedment")
        assert_nonnegative_finite_number(pile_tolerance, "pile_tolerance")
        radius = pile_diameter / 2000
        positions = []
        for x, y in pile_positions:
            assert_nonnegative_finite_number(x, "pile x")
            assert_nonnegative_finite_number(y, "pile y")
            x, y = x / 1000, y / 1000
            if not (
                radius - 1e-9 <= x <= self.foundation_length - radius + 1e-9
                and radius - 1e-9 <= y <= self.foundation_width - radius + 1e-9
            ):
                raise ValueError("Each pile must lie within the pile cap plan.")
            positions.append((x, y))
        self.pile_positions = tuple(positions)
        self.pile_diameter = pile_diameter
        self.pile_embedment = pile_embedment
        self.pile_tolerance = pile_tolerance

    def pile_capacities(
        self,
        allowable_compression=None,
        allowable_tension=None,
        allowable_shear=None,
        allowable_compression_c2=None,
        allowable_tension_c2=None,
        allowable_shear_c2=None,
    ):
        """
        Sets the allowable loads of each pile. Values left as ``None`` are not checked.

        Parameters
        ----------
        allowable_compression : float, optional
            Allowable compression for Design Approach 1 Combination 1 in kN.
        allowable_tension : float, optional
            Allowable tension for Combination 1 in kN.
        allowable_shear : float, optional
            Allowable lateral load for Combination 1 in kN.
        allowable_compression_c2 : float, optional
            Allowable compression for Combination 2 in kN.
        allowable_tension_c2 : float, optional
            Allowable tension for Combination 2 in kN.
        allowable_shear_c2 : float, optional
            Allowable lateral load for Combination 2 in kN.
        """
        capacities = {
            "pile_allowable_compression": allowable_compression,
            "pile_allowable_tension": allowable_tension,
            "pile_allowable_shear": allowable_shear,
            "pile_allowable_compression_c2": allowable_compression_c2,
            "pile_allowable_tension_c2": allowable_tension_c2,
            "pile_allowable_shear_c2": allowable_shear_c2,
        }
        for name, value in capacities.items():
            if value is not None:
                assert_strictly_positive_number(value, name)
        self.__dict__.update(capacities)

    def foundation_loads(
        self,
        foundation_thickness: float = 0,
        concrete_unit_weight: float = 24,
        consider_self_weight: bool = True,
        soil_depth_abv_foundation: float = 0,
        soil_unit_weight: float = 18,
    ):
        """
        Sets the cap thickness and the soil above it, and calculates their weight.

        Parameters
        ----------
        foundation_thickness : float, default 0
            Overall thickness of the cap in mm.
        concrete_unit_weight : float, default 24
            Unit weight of concrete in kN/m3.
        consider_self_weight : bool, default True
            Include the weight of the cap in the analysis.
        soil_depth_abv_foundation : float, default 0
            Depth of soil above the cap in mm.
        soil_unit_weight : float, default 18
            Unit weight of the soil in kN/m3.

        Returns
        -------
        dict
            ``foundation_self_weight`` and ``total_permanent_area_load`` in kN. The total
            includes the soil and any permanent surcharge already entered.
        """
        assert_nonnegative_finite_number(foundation_thickness, "foundation_thickness")
        assert_nonnegative_finite_number(concrete_unit_weight, "concrete_unit_weight")
        assert_nonnegative_finite_number(
            soil_depth_abv_foundation, "soil_depth_abv_foundation"
        )
        assert_nonnegative_finite_number(soil_unit_weight, "soil_unit_weight")
        self.foundation_thickness = foundation_thickness / 1000
        self.concrete_unit_weight = concrete_unit_weight
        self.consider_self_weight = bool(consider_self_weight)
        self.soil_depth_abv_foundation = soil_depth_abv_foundation / 1000
        self.soil_unit_weight = soil_unit_weight
        cap, surface = self._area_pressures((1, 0, 0))
        self_weight = cap * self.area_of_foundation()
        return {
            "foundation_self_weight": round(self_weight, 3),
            "total_permanent_area_load": round(
                self_weight + surface * self.loaded_surface_area(), 3
            ),
        }

    def permanent_surcharge_load(self):
        """
        Calculates the total permanent surcharge on the cap.

        Returns
        -------
        float
            Permanent surcharge in kN.
        """
        return self.permanent_surcharge_pressure * self.loaded_surface_area()

    def imposed_surcharge_load(self):
        """
        Calculates the total imposed surcharge on the cap.

        Returns
        -------
        float
            Imposed surcharge in kN.
        """
        return self.imposed_surcharge_pressure * self.loaded_surface_area()

    def loaded_surface_area(self):
        """
        Calculates the cap surface area outside the columns.

        Returns
        -------
        float
            Area in m2.

        Raises
        ------
        ValueError
            If the columns are larger than the cap.
        """
        area = self.area_of_foundation() - sum(
            c.length * c.width / 1e6 for c in self.columns
        )
        if area < -1e-9:
            raise ValueError("Column footprints cannot exceed the pile cap plan area.")
        return max(area, 0.0)

    def surcharge_loads(
        self, permanent_surcharge_load: float = 0, imposed_surcharge_load: float = 0
    ):
        """
        Sets the surcharge pressures, applied to the cap surface outside the columns.

        Parameters
        ----------
        permanent_surcharge_load : float, default 0
            Permanent surcharge in kN/m2.
        imposed_surcharge_load : float, default 0
            Imposed surcharge in kN/m2.

        Returns
        -------
        dict
            ``loaded_surface_area`` in m2, and the total permanent and imposed surcharge
            in kN.
        """
        assert_nonnegative_finite_number(
            permanent_surcharge_load, "permanent_surcharge_load"
        )
        assert_nonnegative_finite_number(
            imposed_surcharge_load, "imposed_surcharge_load"
        )
        self.permanent_surcharge_pressure = permanent_surcharge_load
        self.imposed_surcharge_pressure = imposed_surcharge_load
        return {
            "loaded_surface_area": round(self.loaded_surface_area(), 6),
            "permanent_surcharge_load": round(self.permanent_surcharge_load(), 3),
            "imposed_surcharge_load": round(self.imposed_surcharge_load(), 3),
        }

    def add_column_geometry(
        self, x: float, y: float, length: float = 300, width: float = 300
    ):
        """
        Adds a column to the cap. A cap can have one or two columns.

        Parameters
        ----------
        x : float
            Column centre along x from the lower-left cap corner in mm.
        y : float
            Column centre along y from the lower-left cap corner in mm.
        length : float, default 300
            Column size along x in mm.
        width : float, default 300
            Column size along y in mm.

        Returns
        -------
        int
            Column index, starting at 1, used by the column load methods.

        Raises
        ------
        ValueError
            If the column does not fit inside the cap, if it overlaps or touches the other
            column, or if the cap already has two columns.
        """
        assert_nonnegative_finite_number(x, "column x")
        assert_nonnegative_finite_number(y, "column y")
        assert_strictly_positive_number(length, "column length")
        assert_strictly_positive_number(width, "column width")
        if (
            x < length / 2
            or x > self.foundation_length * 1000 - length / 2
            or y < width / 2
            or y > self.foundation_width * 1000 - width / 2
        ):
            raise ValueError("Each column footprint must fit within the pile cap plan.")
        if len(self.columns) >= MAXIMUM_COLUMNS:
            raise ValueError(f"A pile cap can have at most {MAXIMUM_COLUMNS} columns.")
        new_column = ColumnLoad(x=x, y=y, length=length, width=width)
        for column in self.columns:
            if self._column_gap(column, new_column) <= 1e-9:
                raise ValueError(
                    "The columns overlap or touch. There must be a gap between them."
                )
        self.columns.append(new_column)
        return len(self.columns)

    @staticmethod
    def _column_gap(first, second):
        """
        Calculates the shortest clear distance between two columns.

        Parameters
        ----------
        first : ColumnLoad
            The first column.
        second : ColumnLoad
            The second column.

        Returns
        -------
        float
            The clear distance in m. This is zero if the columns overlap or touch.
        """
        gap_x = abs(first.x - second.x) - (first.length + second.length) / 2
        gap_y = abs(first.y - second.y) - (first.width + second.width) / 2
        return math.hypot(max(gap_x, 0), max(gap_y, 0)) / 1000

    def _update_column(self, column_index, **actions):
        """
        Stores load values on one column.

        Parameters
        ----------
        column_index : int
            Column index, starting at 1.
        **actions : float
            ``ColumnLoad`` fields to update.

        Raises
        ------
        ValueError
            If the column does not exist.
        """
        if (
            not isinstance(column_index, int)
            or not 1 <= column_index <= len(self.columns)
        ):
            raise ValueError(
                "column_index must identify an existing column (starting at 1)."
            )
        for name, value in actions.items():
            assert_number(value, name)
        self.columns[column_index - 1] = replace(
            self.columns[column_index - 1], **actions
        )

    def column_axial_loads(
        self,
        permanent_axial_load=0,
        imposed_axial_load=0,
        wind_axial_load=0,
        column_index=1,
    ):
        """
        Sets the axial loads of a column. Downward loads are positive.

        Parameters
        ----------
        permanent_axial_load : float, default 0
            Permanent axial load in kN.
        imposed_axial_load : float, default 0
            Imposed axial load in kN.
        wind_axial_load : float, default 0
            Wind axial load in kN.
        column_index : int, default 1
            Column index returned by ``add_column_geometry``.
        """
        self._update_column(
            column_index,
            permanent=permanent_axial_load,
            imposed=imposed_axial_load,
            wind=wind_axial_load,
        )

    def column_horizontal_loads_xdir(
        self,
        permanent_horizontal_load_xdir=0,
        imposed_horizontal_load_xdir=0,
        wind_horizontal_load_xdir=0,
        column_index=1,
    ):
        """
        Sets the horizontal loads of a column along the x direction.

        Parameters
        ----------
        permanent_horizontal_load_xdir : float, default 0
            Permanent horizontal load in kN.
        imposed_horizontal_load_xdir : float, default 0
            Imposed horizontal load in kN.
        wind_horizontal_load_xdir : float, default 0
            Wind horizontal load in kN.
        column_index : int, default 1
            Column index returned by ``add_column_geometry``.
        """
        self._update_column(
            column_index,
            permanent_horizontal_x=permanent_horizontal_load_xdir,
            imposed_horizontal_x=imposed_horizontal_load_xdir,
            wind_horizontal_x=wind_horizontal_load_xdir,
        )

    def column_horizontal_loads_ydir(
        self,
        permanent_horizontal_load_ydir=0,
        imposed_horizontal_load_ydir=0,
        wind_horizontal_load_ydir=0,
        column_index=1,
    ):
        """
        Sets the horizontal loads of a column along the y direction.

        Parameters
        ----------
        permanent_horizontal_load_ydir : float, default 0
            Permanent horizontal load in kN.
        imposed_horizontal_load_ydir : float, default 0
            Imposed horizontal load in kN.
        wind_horizontal_load_ydir : float, default 0
            Wind horizontal load in kN.
        column_index : int, default 1
            Column index returned by ``add_column_geometry``.
        """
        self._update_column(
            column_index,
            permanent_horizontal_y=permanent_horizontal_load_ydir,
            imposed_horizontal_y=imposed_horizontal_load_ydir,
            wind_horizontal_y=wind_horizontal_load_ydir,
        )

    def column_moments_xdir(
        self,
        permanent_moment_xdir=0,
        imposed_moment_xdir=0,
        wind_moments_xdir=0,
        column_index=1,
    ):
        """
        Sets the moments of a column along the x direction, as for pad foundations.

        A positive moment adds compression to piles with larger x coordinates.

        Parameters
        ----------
        permanent_moment_xdir : float, default 0
            Permanent moment in kNm.
        imposed_moment_xdir : float, default 0
            Imposed moment in kNm.
        wind_moments_xdir : float, default 0
            Wind moment in kNm.
        column_index : int, default 1
            Column index returned by ``add_column_geometry``.

        Notes
        -----
        This moment acts about the y axis.
        """
        self._update_column(
            column_index,
            permanent_moment_x=permanent_moment_xdir,
            imposed_moment_x=imposed_moment_xdir,
            wind_moment_x=wind_moments_xdir,
        )

    def column_moments_ydir(
        self,
        permanent_moment_ydir=0,
        imposed_moment_ydir=0,
        wind_moments_ydir=0,
        column_index=1,
    ):
        """
        Sets the moments of a column along the y direction, as for pad foundations.

        A positive moment adds compression to piles with larger y coordinates.

        Parameters
        ----------
        permanent_moment_ydir : float, default 0
            Permanent moment in kNm.
        imposed_moment_ydir : float, default 0
            Imposed moment in kNm.
        wind_moments_ydir : float, default 0
            Wind moment in kNm.
        column_index : int, default 1
            Column index returned by ``add_column_geometry``.
        """
        self._update_column(
            column_index,
            permanent_moment_y=permanent_moment_ydir,
            imposed_moment_y=imposed_moment_ydir,
            wind_moment_y=wind_moments_ydir,
        )

    def _validate_analysis_setup(self):
        """
        Checks that the piles and at least one column have been entered.

        Raises
        ------
        ValueError
            If the piles or columns are missing.
        """
        if not self.pile_positions:
            raise ValueError("Set pile positions before running pile cap analysis.")
        if not self.columns:
            raise ValueError("Add at least one column before running pile cap analysis.")

    def _uls_factors(self):
        """
        Returns the ULS factors on all loads, as used for pads and combined footings.

        Returns
        -------
        tuple of float
            Permanent, imposed and wind load factors.
        """
        imposed = self.uls_strength_factor_imposed
        return (self.uls_strength_factor_permanent, imposed, imposed)

    def _uls_combinations(self):
        """
        Returns the ULS combinations used in design.

        Variable loads are left out where they are favourable, for example a surcharge that
        reduces the shear, and the permanent load is also taken as 1.0 to find pile tension.

        Returns
        -------
        list of tuple of float
            Permanent, imposed and wind load factors of each combination.
        """
        permanent, imposed, wind = self._uls_factors()
        return [
            (permanent, imposed, wind),
            (permanent, imposed, 0),
            (permanent, 0, wind),
            (permanent, 0, 0),
            (1.0, 0, wind),
        ]

    def _column_actions(self, column, factors):
        """
        Calculates the factored loads of one column.

        Parameters
        ----------
        column : ColumnLoad
            Column with characteristic loads.
        factors : tuple of float
            Permanent, imposed and wind load factors.

        Returns
        -------
        tuple of float
            Axial load in kN, horizontal loads along x and y in kN, and moments along x
            and y in kNm.
        """
        return tuple(
            sum(
                factor * getattr(column, case + action)
                for factor, case in zip(factors, ("permanent", "imposed", "wind"))
            )
            for action in ("", "_horizontal_x", "_horizontal_y", "_moment_x", "_moment_y")
        )

    def _area_pressures(self, factors):
        """
        Calculates the factored pressures on the cap.

        Parameters
        ----------
        factors : tuple of float
            Permanent, imposed and wind load factors.

        Returns
        -------
        tuple of float
            Cap self weight, and soil plus surcharge acting outside the columns, in kN/m2.
        """
        cap = self.foundation_thickness * self.concrete_unit_weight
        surface = (
            self.permanent_surcharge_pressure
            + self.soil_depth_abv_foundation * self.soil_unit_weight
        )
        return (
            factors[0] * cap if self.consider_self_weight else 0.0,
            factors[0] * surface + factors[1] * self.imposed_surcharge_pressure,
        )

    def _pile_reactions(self, factors):
        """
        Shares the factored loads between the piles, assuming the cap is rigid.

        Each pile carries N / n + Mx x / sum(x2) + My y / sum(y2) about the pile group centroid. The
        moments include the horizontal loads acting at the top of the cap.

        Parameters
        ----------
        factors : tuple of float
            Permanent, imposed and wind load factors.

        Returns
        -------
        list of float
            Pile loads in kN in the order of ``pile_positions``. Tension is negative.

        Raises
        ------
        ValueError
            If the piles are in one line and cannot resist the moment across it.
        """
        self._validate_analysis_setup()
        count = len(self.pile_positions)
        cx = sum(x for x, _ in self.pile_positions) / count
        cy = sum(y for _, y in self.pile_positions) / count
        sum_x2 = sum((x - cx) ** 2 for x, _ in self.pile_positions)
        sum_y2 = sum((y - cy) ** 2 for _, y in self.pile_positions)
        cap, surface = self._area_pressures(factors)
        total = (cap + surface) * self.area_of_foundation()
        mx = total * (self.foundation_length / 2 - cx)
        my = total * (self.foundation_width / 2 - cy)
        for column in self.columns:
            axial, hx, hy, moment_x, moment_y = self._column_actions(column, factors)
            axial -= surface * column.length * column.width / 1e6
            total += axial
            mx += axial * (column.x / 1000 - cx) + moment_x + hx * self.foundation_thickness
            my += axial * (column.y / 1000 - cy) + moment_y + hy * self.foundation_thickness
        for inertia, moment, axis in ((sum_x2, mx, "x"), (sum_y2, my, "y")):
            if inertia <= 1e-9 and abs(moment) > 1e-6:
                raise ValueError(
                    f"The piles are in one line and cannot resist the moment along {axis}."
                )
        return [
            total / count
            + (mx * (x - cx) / sum_x2 if sum_x2 > 1e-9 else 0.0)
            + (my * (y - cy) / sum_y2 if sum_y2 > 1e-9 else 0.0)
            for x, y in self.pile_positions
        ]

    def _axis_data(self, axis, factors):
        """
        Collects the loads on the full width of the cap along one direction.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".
        factors : tuple of float
            Permanent, imposed and wind load factors.

        Returns
        -------
        tuple
            Span in m, width in m, piles as (position, upward load), and columns as
            (position, size, downward load, moment), in m, kN and kNm. The surcharge is
            taken over the whole cap, so its value over a column is deducted from the
            column load.

        Raises
        ------
        ValueError
            If ``axis`` is not "X" or "Y".
        """
        axis = str(axis).upper()
        if axis not in ("X", "Y"):
            raise ValueError("axis must be 'X' or 'Y'.")
        along_x = axis == "X"
        surface = self._area_pressures(factors)[1]
        piles = [
            (x if along_x else y, load)
            for (x, y), load in zip(self.pile_positions, self._pile_reactions(factors))
        ]
        columns = []
        for column in self.columns:
            axial, hx, hy, moment_x, moment_y = self._column_actions(column, factors)
            columns.append(
                (
                    (column.x if along_x else column.y) / 1000,
                    (column.length if along_x else column.width) / 1000,
                    axial - surface * column.length * column.width / 1e6,
                    (moment_x + hx * self.foundation_thickness)
                    if along_x
                    else (moment_y + hy * self.foundation_thickness),
                )
            )
        length, width = self.foundation_length, self.foundation_width
        return (length, width, piles, columns) if along_x else (width, length, piles, columns)

    def _beam(self, axis, include_piles=True):
        """
        Builds the beam model for the full width of the cap in one direction.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".
        include_piles : bool, default True
            If False the pile reactions are left out and the beam is not analysed, for
            the loading diagram.

        Returns
        -------
        Beam
            Beam object of the IndeterminateBeam package.
        """
        factors = self._uls_factors()
        length, width, piles, columns = self._axis_data(axis, factors)
        beam = Beam(length)
        # Column loads and pile reactions are in equilibrium, so this single support
        # only holds the model and carries no load.
        beam.add_supports(Support(columns[0][0], (1, 1, 1)))
        loads = []
        if include_piles:
            loads += [PointLoad(-load * 1000, x, angle=-90) for x, load in piles if load]
        for x, _, load, moment in columns:
            if load:
                loads.append(PointLoad(load * 1000, x, angle=-90))
            if moment:
                loads.append(PointTorque(-moment * 1000, x))
        udl = sum(self._area_pressures(factors)) * width
        if udl:
            loads.append(DistributedLoadV(-udl * 1000, span=(0, length)))
        if loads:
            beam.add_loads(*loads)
        if include_piles:
            beam.analyse()
        return beam

    def get_design_moment(self, axis: str):
        """
        Calculates the largest hogging and sagging moments along the cap.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".

        Returns
        -------
        list of float
            Absolute minimum and maximum bending moments in kNm.
        """
        beam = self._beam(axis)
        return [
            round(abs(beam.get_bending_moment(return_min=True)) / 1000, 3),
            round(abs(beam.get_bending_moment(return_max=True)) / 1000, 3),
        ]

    def get_design_moment_X(self):
        """
        Calculates the largest hogging and sagging moments along x.

        Returns
        -------
        list of float
            Absolute minimum and maximum bending moments in kNm.
        """
        return self.get_design_moment("X")

    def get_design_moment_Y(self):
        """
        Calculates the largest hogging and sagging moments along y.

        Returns
        -------
        list of float
            Absolute minimum and maximum bending moments in kNm.
        """
        return self.get_design_moment("Y")

    def get_design_shear_force(self, axis: str):
        """
        Calculates the largest shear force along the cap.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".

        Returns
        -------
        float
            Absolute maximum shear force in kN.
        """
        beam = self._beam(axis)
        return round(abs(beam.get_shear_force(return_absmax=True)) / 1000, 3)

    def get_design_shear_force_X(self):
        """
        Calculates the largest shear force along x.

        Returns
        -------
        float
            Absolute maximum shear force in kN.
        """
        return self.get_design_shear_force("X")

    def get_design_shear_force_Y(self):
        """
        Calculates the largest shear force along y.

        Returns
        -------
        float
            Absolute maximum shear force in kN.
        """
        return self.get_design_shear_force("Y")

    def plot_geometry(self, show_plot=True):
        """
        Plots the pile cap, piles and columns.

        Parameters
        ----------
        show_plot : bool, default True
            If True the figure is displayed, otherwise it is returned.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The figure when ``show_plot`` is False, otherwise None.
        """
        self._validate_analysis_setup()
        fig = plan_plot(
            "Pile cap plan",
            self.foundation_length,
            self.foundation_width,
            [
                (
                    f"Column {number}" if len(self.columns) > 1 else "Column",
                    column.x / 1000,
                    column.y / 1000,
                    column.length / 1000,
                    column.width / 1000,
                )
                for number, column in enumerate(self.columns, start=1)
            ],
            piles=self.pile_positions,
            pile_diameter=self.pile_diameter / 1000,
            member="pile cap",
        )
        if not show_plot:
            return fig
        fig.show()

    def _plot(self, axis, title, show_plot):
        """
        Plots one diagram of the beam model, with values marked at the column faces.

        The values are for the piles in their intended positions with all loads at ULS. The
        design moment and shear also allow for the pile tolerance and the critical shear
        plane, so they can differ from the marked values.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".
        title : str
            "loading", "bending moment" or "shear force".
        show_plot : bool
            Show the figure if true, otherwise return it.

        Returns
        -------
        plotly.graph_objects.Figure or None
            Figure if ``show_plot`` is false.
        """
        axis = str(axis).upper()
        length, _, piles, columns = self._axis_data(axis, self._uls_factors())
        # columns on the same line share their faces
        faces = sorted({(x - size / 2, x + size / 2) for x, size, _, _ in columns})
        heading = f"{title.capitalize()}, {axis} direction"
        if title == "loading":
            fig = loading_plot(
                self._beam(axis, include_piles=False),
                heading,
                length,
                columns=faces,
                piles=piles,
                member="pile cap",
            )
        else:
            beam = self._beam(axis)
            sections = sorted({x for pair in faces for x in pair if 0 < x < length})
            beam.add_query_points(*sections)
            moment = title == "bending moment"
            fig = style_plot(
                beam.plot_bending_moment() if moment else beam.plot_shear_force(),
                heading,
                "kN.m" if moment else "kN",
                columns=faces,
                below=moment,
                member="pile cap",
            )
        if not show_plot:
            return fig
        fig.show()

    def plot_pilecap_loading_X(self, show_plot=True):
        """
        Plots the loading diagram along x.

        Parameters
        ----------
        show_plot : bool, default True
            Show the figure if true, otherwise return it.

        Returns
        -------
        plotly.graph_objects.Figure or None
            Figure if ``show_plot`` is false.
        """
        return self._plot("X", "loading", show_plot)

    def plot_pilecap_loading_Y(self, show_plot=True):
        """
        Plots the loading diagram along y.

        Parameters
        ----------
        show_plot : bool, default True
            Show the figure if true, otherwise return it.

        Returns
        -------
        plotly.graph_objects.Figure or None
            Figure if ``show_plot`` is false.
        """
        return self._plot("Y", "loading", show_plot)

    def plot_bending_moment_X(self, show_plot=True):
        """
        Plots the bending moment diagram along x.

        Parameters
        ----------
        show_plot : bool, default True
            Show the figure if true, otherwise return it.

        Returns
        -------
        plotly.graph_objects.Figure or None
            Figure if ``show_plot`` is false.
        """
        return self._plot("X", "bending moment", show_plot)

    def plot_bending_moment_Y(self, show_plot=True):
        """
        Plots the bending moment diagram along y.

        Parameters
        ----------
        show_plot : bool, default True
            Show the figure if true, otherwise return it.

        Returns
        -------
        plotly.graph_objects.Figure or None
            Figure if ``show_plot`` is false.
        """
        return self._plot("Y", "bending moment", show_plot)

    def plot_shear_force_X(self, show_plot=True):
        """
        Plots the shear force diagram along x.

        Parameters
        ----------
        show_plot : bool, default True
            Show the figure if true, otherwise return it.

        Returns
        -------
        plotly.graph_objects.Figure or None
            Figure if ``show_plot`` is false.
        """
        return self._plot("X", "shear force", show_plot)

    def plot_shear_force_Y(self, show_plot=True):
        """
        Plots the shear force diagram along y.

        Parameters
        ----------
        show_plot : bool, default True
            Show the figure if true, otherwise return it.

        Returns
        -------
        plotly.graph_objects.Figure or None
            Figure if ``show_plot`` is false.
        """
        return self._plot("Y", "shear force", show_plot)


class PileCapDesign(PileCapAnalysis):
    """
    Designs a pile cap by bending theory to Eurocode 2, following ``padFoundationDesign``.

    The cap is designed as a beam across its full width, loaded by the pile reactions.
    Moments are taken at the column faces, allowing for the pile tolerance.
    """

    def __init__(
        self,
        analysis: PileCapAnalysis,
        fck=25,
        fyk=460,
        concrete_cover=30,
        bar_diameterX=16,
        bar_diameterY=16,
    ):
        """
        Sets the materials, cover and bar sizes of the pile cap.

        Parameters
        ----------
        analysis : PileCapAnalysis
            Pile cap with its piles, columns and loads.
        fck : float, default 25
            Characteristic compressive cylinder strength in N/mm2. Accepted range of values
            [16,20,25,30,32,35,37,40,45,55]
        fyk : float, default 460
            Characteristic yield strength of reinforcement in N/mm2.
        concrete_cover : float, default 30
            Cover to the bottom reinforcement, measured from the top of the piles, in mm.
        bar_diameterX : float, default 16
            Assumed bar diameter along x in mm. These bars are the bottom layer.
        bar_diameterY : float, default 16
            Assumed bar diameter along y in mm.

        Raises
        ------
        TypeError
            If ``analysis`` is not a ``PileCapAnalysis``.
        ValueError
            If the cap is too thin for the embedment, cover and bars.
        """
        if not isinstance(analysis, PileCapAnalysis):
            raise TypeError("analysis must be a PileCapAnalysis instance.")
        analysis._validate_analysis_setup()
        assert_input_range("Fck", fck, [16, 20, 25, 30, 32, 35, 37, 40, 45, 55])
        assert_strictly_positive_number(fyk, "fyk")
        assert_strictly_positive_number(concrete_cover, "concrete_cover")
        bars = [8, 10, 12, 16, 20, 25, 32, 40]
        assert_input_range("bar_diameterX", bar_diameterX, bars)
        assert_input_range("bar_diameterY", bar_diameterY, bars)
        self.__dict__.update(analysis.__dict__)
        self.PileCap = analysis
        self.fck, self.fyk = fck, fyk
        self.concrete_cover = concrete_cover
        self.bar_diameterX, self.bar_diameterY = bar_diameterX, bar_diameterY
        depth = self.foundation_thickness * 1000 - self.pile_embedment - concrete_cover
        self.dx = (depth - bar_diameterX / 2) / 1000
        self.dy = (depth - bar_diameterX - bar_diameterY / 2) / 1000
        if min(self.dx, self.dy) <= 0:
            raise ValueError(
                "Cap thickness must exceed pile embedment, cover, and reinforcement depths."
            )
        self._entered_steel = {}

    def _section_forces(self, axis, section, side, factors):
        """
        Calculates the moment and shear at a section from the loads on one side of it.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".
        section : float
            Position of the section in m.
        side : int
            1 to use the loads beyond the section, -1 to use those before it.
        factors : tuple of float
            Permanent, imposed and wind load factors.

        Returns
        -------
        tuple of float
            Moment in kNm (tension at the bottom positive), extra moment from the pile
            tolerance in kNm, and upward shear in kN.
        """
        length, width, piles, columns = self._axis_data(axis, factors)
        tolerance = self.pile_tolerance / 1000
        moment = shear = extra = 0.0
        for x, load in piles:
            distance = side * (x - section)
            # A pile up to one tolerance inside the section may be built beyond it
            if distance + tolerance > 1e-9:
                shear += load
                moment += load * distance
                extra += abs(load) * tolerance
        for x, _, load, column_moment in columns:
            if side * (x - section) > 1e-9:
                shear -= load
                moment -= load * side * (x - section) + side * column_moment
        outstand = length - section if side > 0 else section
        udl = sum(self._area_pressures(factors)) * width
        return moment - udl * outstand**2 / 2, extra, shear - udl * outstand

    def _design_moments(self, axis):
        """
        Finds the largest bottom and top moments at the column faces and between columns.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".

        Returns
        -------
        tuple of float
            Moments with tension at the bottom and at the top of the cap in kNm.
        """
        bottom = top = 0.0
        for factors in self._uls_combinations():
            columns = sorted(self._axis_data(axis, factors)[3])
            faces = [(x - size / 2, x + size / 2) for x, size, _, _ in columns]
            sections = [(left, -1) for left, _ in faces]
            sections += [(right, 1) for _, right in faces]
            for (_, start), (end, _) in zip(faces, faces[1:]):
                sections += [
                    (start + (end - start) * i / 20, side)
                    for i in range(21)
                    for side in (-1, 1)
                    if end > start
                ]
            for section, side in sections:
                moment, extra, _ = self._section_forces(axis, section, side, factors)
                bottom = max(bottom, moment + extra)
                top = max(top, extra - moment)
        return bottom, top

    def get_design_moment_X(self):
        """
        Calculates the design moment along x for the bottom reinforcement.

        Returns
        -------
        float
            Largest moment at the column faces, or between columns, in kNm.
        """
        return round(self._design_moments("X")[0], 3)

    def get_design_moment_Y(self):
        """
        Calculates the design moment along y for the bottom reinforcement.

        Returns
        -------
        float
            Largest moment at the column faces, or between columns, in kNm.
        """
        return round(self._design_moments("Y")[0], 3)

    def _design_shear(self, axis):
        """
        Finds the largest shear at the column faces and at the critical shear planes.

        The critical plane is one fifth of the pile diameter inside the nearest pile. Piles
        within 2d of the column face are reduced by av / 2d, clause 6.2.2(6).

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".

        Returns
        -------
        tuple
            Shear at the column face in kN, then a list with the critical shear in kN on each side
            of the columns and the sides of the cap that are in tension there.
        """
        d = self.dx if axis == "X" else self.dy
        reach = (0.3 * self.pile_diameter - self.pile_tolerance) / 1000
        critical, face_shear = [], 0.0
        for factors in self._uls_combinations():
            length, width, piles, columns = self._axis_data(axis, factors)
            udl = sum(self._area_pressures(factors)) * width
            for x, size, _, _ in columns:
                for side in (-1, 1):
                    face = x + side * size / 2
                    shear = self._section_forces(axis, face, side, factors)[2]
                    face_shear = max(face_shear, abs(shear))
                    beyond = [
                        (max(side * (p - face) - reach, 0.0), load)
                        for p, load in piles
                        if side * (p - face) + self.pile_tolerance / 1000 > 1e-9
                    ]
                    other_columns = any(side * (c[0] - face) > 1e-9 for c in columns)
                    if beyond and not other_columns:
                        outstand = length - face if side > 0 else face
                        plane = min(av for av, _ in beyond)
                        shear = sum(
                            load * min(max(av, 0.5 * d) / (2 * d), 1) if load > 0 else load
                            for av, load in beyond
                        ) - udl * max(outstand - plane, 0.0)
                    # between two columns the tension can move from the bottom to the top
                    sections = [face]
                    if other_columns:
                        end = min(
                            side * (c[0] - face) - c[1] / 2
                            for c in columns
                            if side * (c[0] - face) > 1e-9
                        )
                        sections += [face + side * max(end, 0.0)]
                        sections += [p for p, _ in piles if 0 < side * (p - face) < end]
                    moments = [
                        self._section_forces(axis, section, side, factors)[:2]
                        for section in sections
                    ]
                    tension = set()
                    if any(moment + extra > 1e-6 for moment, extra in moments):
                        tension.add("bottom")
                    if any(extra - moment > 1e-6 for moment, extra in moments):
                        tension.add("top")
                    critical.append((abs(shear), tension or {"bottom"}))
        return face_shear, critical

    def get_design_shear_force_X(self):
        """
        Calculates the design shear along x at the critical shear plane.

        Returns
        -------
        float
            Design shear force in kN.
        """
        return round(max(shear for shear, _ in self._design_shear("X")[1]), 3)

    def get_design_shear_force_Y(self):
        """
        Calculates the design shear along y at the critical shear plane.

        Returns
        -------
        float
            Design shear force in kN.
        """
        return round(max(shear for shear, _ in self._design_shear("Y")[1]), 3)

    def _steel_required(self, axis):
        """
        Calculates the reinforcement required in one direction.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".

        Returns
        -------
        dict
            ``area_required_per_m`` for the bottom steel and ``top_area_required_per_m`` in
            mm2/m, not less than the minimum steel, and ``compression_status``. The top area
            is 0 when there is no tension at the top.
        """
        depth, width = (
            (self.dx, self.foundation_width * 1000)
            if axis == "X"
            else (self.dy, self.foundation_length * 1000)
        )
        minimum = minimum_steel(self.fck, self.fyk, width, depth)
        areas, status = [], None
        for moment in self._design_moments(axis):
            steel = bending_reinforcement(moment, depth, self.fck, self.fyk, width)
            areas.append(max(steel["area_of_steel"], minimum) / (width / 1000))
            status = status or steel["compression_status"]
        has_top_tension = self._design_moments(axis)[1] > 1e-6
        return {
            "area_required_per_m": round(areas[0]),
            "top_area_required_per_m": round(areas[1]) if has_top_tension else 0,
            "compression_status": status,
        }

    def area_of_steel_reqd_X_dir(self):
        """
        Calculates the reinforcement required along x.

        Returns
        -------
        dict
            ``area_required_per_m`` for the bottom steel and ``top_area_required_per_m`` in
            mm2/m, and ``compression_status``.
        """
        return self._steel_required("X")

    def area_of_steel_reqd_Y_dir(self):
        """
        Calculates the reinforcement required along y.

        Returns
        -------
        dict
            ``area_required_per_m`` for the bottom steel and ``top_area_required_per_m`` in
            mm2/m, and ``compression_status``.
        """
        return self._steel_required("Y")

    def _reinforcement_provision(self, axis, area_of_steel_provided=None, face="bottom"):
        """
        Selects the bars, or checks the steel area entered by the user.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".
        area_of_steel_provided : float, optional
            Steel area chosen by the user in mm2/m.
        face : str, default "bottom"
            The side of the cap where the bars are placed, "bottom" or "top".

        Returns
        -------
        dict
            Steel label, bar diameter, spacing in mm, area in mm2/m and status.
        """
        if area_of_steel_provided is not None:
            area = float(area_of_steel_provided)
            assert_strictly_positive_number(area, "area_of_steel_provided")
            self._entered_steel[axis, face] = area
        name = "area_required_per_m" if face == "bottom" else "top_area_required_per_m"
        required = self._steel_required(axis)[name]
        if not required and (axis, face) not in self._entered_steel:
            return {
                "steel_label": None,
                "bar_diameter": None,
                "bar_spacing": None,
                "area_provided": 0,
                "status": f"No {face} reinforcement is required along the {axis.lower()} direction",
            }
        if not required:
            area = self._entered_steel[axis, face]
            return {
                "steel_label": None,
                "bar_diameter": None,
                "bar_spacing": None,
                "area_provided": area,
                "status": provided_steel_status(area, required),
            }
        label, diameter, spacing, area = reinforcement_provision(required, self.fyk)
        side = self.foundation_length if axis == "X" else self.foundation_width
        status = f"Provide {label}{diameter} bars spaced at {spacing}mm c/c {face}. The area provided is {area}mm\u00b2/m parallel to the {side}m side"
        if (axis, face) in self._entered_steel:
            area = self._entered_steel[axis, face]
            status = provided_steel_status(area, required)
        return {
            "steel_label": label,
            "bar_diameter": diameter,
            "bar_spacing": spacing,
            "area_provided": area,
            "status": status,
        }

    def reinforcement_provision_flexure_X_dir(self, area_of_steel_provided=None):
        """
        Calculates the bottom steel to be provided along x.

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Steel area chosen by the user in mm2/m. It is checked against the required area
            and used in the shear checks. By default bars are selected automatically.

        Returns
        -------
        dict
            Steel label, bar diameter, spacing in mm, area in mm2/m and status.
        """
        return self._reinforcement_provision("X", area_of_steel_provided)

    def reinforcement_provision_flexure_X_dir_Top(self, area_of_steel_provided=None):
        """
        Calculates the reinforcement to be provided at the top of the cap along the x direction.
        This is needed when the piles between two columns push the cap upwards.

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Area of steel the user wants to provide (default unit mm2/m). This is checked against
            the area of steel required. If it is not given, the bars are selected automatically.

        Returns
        -------
        dict
            The steel label, bar diameter, bar spacing and area provided, with a status. If there
            is no tension at the top of the cap, the status shows that no top steel is required.
        """
        return self._reinforcement_provision("X", area_of_steel_provided, "top")

    def reinforcement_provision_flexure_Y_dir(self, area_of_steel_provided=None):
        """
        Calculates the bottom steel to be provided along y.

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Steel area chosen by the user in mm2/m. It is checked against the required area
            and used in the shear checks. By default bars are selected automatically.

        Returns
        -------
        dict
            Steel label, bar diameter, spacing in mm, area in mm2/m and status.
        """
        return self._reinforcement_provision("Y", area_of_steel_provided)

    def reinforcement_provision_flexure_Y_dir_Top(self, area_of_steel_provided=None):
        """
        Calculates the reinforcement to be provided at the top of the cap along the y direction.
        This is needed when the piles between two columns push the cap upwards.

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Area of steel the user wants to provide (default unit mm2/m). This is checked against
            the area of steel required. If it is not given, the bars are selected automatically.

        Returns
        -------
        dict
            The steel label, bar diameter, bar spacing and area provided, with a status. If there
            is no tension at the top of the cap, the status shows that no top steel is required.
        """
        return self._reinforcement_provision("Y", area_of_steel_provided, "top")

    @staticmethod
    def _status(name, resistance, demand, unit):
        """
        Writes the status message of a check.

        Parameters
        ----------
        name : str
            Name of the check.
        resistance : float
            Resistance.
        demand : float
            Design value.
        unit : str
            Unit of both values.

        Returns
        -------
        str
            Status message ending in PASS or FAIL.
        """
        if demand <= resistance:
            return f"The {name} resistance of {round(resistance, 3)}{unit} exceeds the design value of {round(demand, 3)}{unit} - PASS!!!"
        return f"The {name} resistance of {round(resistance, 3)}{unit} is less than the design value of {round(demand, 3)}{unit} - FAIL!!!"

    def _transverse_shear(self, axis):
        """
        Checks the one-way shear in one direction.

        The steel on the side of the cap in tension is used. Between two columns, both sides can be
        in tension, and the side with the lower resistance is used.

        Parameters
        ----------
        axis : str
            Direction, "X" or "Y".

        Returns
        -------
        dict
            Design shear and resistance in kN at the critical plane and at the column face,
            and status.
        """
        face_shear, critical = self._design_shear(axis)
        d, width = (
            (self.dx * 1000, self.foundation_width)
            if axis == "X"
            else (self.dy * 1000, self.foundation_length)
        )
        ratios = {
            face: self._reinforcement_provision(axis, face=face)["area_provided"] / (1000 * d)
            for face in ("bottom", "top")
        }
        rho = ratios["bottom"]
        resistances = {
            face: shear_stress_check_1d(d, ratio, self.fck) * width * d
            for face, ratio in ratios.items()
        }
        shear, resistance = max(
            ((force, min(resistances[face] for face in tension)) for force, tension in critical),
            key=lambda check: check[0] / check[1],
        )
        # At the column face vEd = V / (b d), clause 6.2.2(6), against the same limit
        # as punching, 0.5 v fcd.
        maximum = punching_shear_resistance(self.fck, d / 1000, rho)[0] * width * d
        status = self._status("design shear", resistance, shear, "kN")
        if face_shear > maximum:
            status = self._status("maximum shear", maximum, face_shear, "kN")
        return {
            "design_shear_resistance": round(resistance, 3),
            "design_shear_force": round(shear, 3),
            "maximum_shear_resistance": round(maximum, 3),
            "column_face_shear_force": round(face_shear, 3),
            "status": status,
        }

    def tranverse_shear_check_Xdir(self):
        """
        Checks the one-way shear along x.

        Returns
        -------
        dict
            Design shear and resistance in kN at the critical plane and at the column face,
            and status.
        """
        return self._transverse_shear("X")

    def tranverse_shear_check_Ydir(self):
        """
        Checks the one-way shear along y.

        Returns
        -------
        dict
            Design shear and resistance in kN at the critical plane and at the column face,
            and status.
        """
        return self._transverse_shear("Y")

    def update_punching_shear_stress_factor(self, beta: float = 0):
        """
        Updates the punching shear stress factor of the columns, clause 6.4.3.

        Parameters
        ----------
        beta : float, default 0
            Punching shear stress factor. 0 uses the larger of the value for the column
            position (Figure 6.21N) and the value from the column moments (Exp. 6.51). Any
            value of 1 or more is used as given.

        Returns
        -------
        float
            The value passed in.

        Raises
        ------
        ValueError
            If ``beta`` is not a number, or is neither 0 nor at least 1.
        """
        assert_number(beta, "beta")
        if beta != 0 and beta < 1:
            raise ValueError(f"beta should be 0 (automatic) or at least 1, not {beta}")
        self.beta = beta
        return beta

    def _punching_resistance(self):
        """
        Calculates the punching shear resistances.

        Returns
        -------
        tuple of float
            Maximum resistance and vRd,c in N/mm2, and the average effective depth in m.
        """
        d = (self.dx + self.dy) / 2
        rho_x = self._reinforcement_provision("X")["area_provided"] / (1e6 * self.dx)
        rho_y = self._reinforcement_provision("Y")["area_provided"] / (1e6 * self.dy)
        rho = min(math.sqrt(rho_x * rho_y), 0.02)
        maximum, basic, _ = punching_shear_resistance(self.fck, d, rho)
        return maximum, basic, d

    def _control_perimeter(self, column, a):
        """
        Finds the shortest control perimeter around a column, clause 6.4.2(4).

        Perimeters closed around the column, and those running out to one or two cap edges
        as for edge and corner columns, are compared.

        Parameters
        ----------
        column : tuple of float
            Column outline (x1, x2, y1, y2) in m.
        a : float
            Distance from the column face in m.

        Returns
        -------
        tuple of float
            Perimeter in m, area inside it in m2, and beta from Figure 6.21N.
        """
        x1, x2, y1, y2 = column
        length, width = self.foundation_length, self.foundation_width
        cx, cy = x2 - x1, y2 - y1
        ex, ey = min(x1, length - x2), min(y1, width - y2)
        closed = punching_perimeter(column, a, length, width)
        area = punching_area(column, a, (0, length, 0, width))
        corners = a**2 * (1 - math.pi / 4)
        options = [
            (closed, area, 1.15),
            (
                2 * (cx + ex) + cy + math.pi * a,
                (cx + ex + a) * (cy + 2 * a) - 2 * corners,
                1.4,
            ),
            (
                2 * (cy + ey) + cx + math.pi * a,
                (cy + ey + a) * (cx + 2 * a) - 2 * corners,
                1.4,
            ),
            (
                cx + ex + cy + ey + math.pi * a / 2,
                (cx + ex + a) * (cy + ey + a) - corners,
                1.5,
            ),
        ]
        perimeter, area, beta = min(options)
        return perimeter, min(area, length * width), beta

    def _column_punching(self, a, column, factors):
        """
        Calculates the punching stress of one column at one control perimeter.

        Piles wholly reached by the perimeter are deducted from the column load.

        Parameters
        ----------
        a : float
            Distance from the column face in m. 0 is the column face.
        column : ColumnLoad
            Column to be checked.
        factors : tuple of float
            Permanent, imposed and wind load factors.

        Returns
        -------
        float
            Design punching shear stress in N/mm2.
        """
        d = (self.dx + self.dy) / 2
        cx, cy = column.length / 1000, column.width / 1000
        x, y = column.x / 1000, column.y / 1000
        outline = (x - cx / 2, x + cx / 2, y - cy / 2, y + cy / 2)
        size = (self.foundation_length, self.foundation_width)
        if a > 0:
            perimeter, area, beta = self._control_perimeter(outline, a)
        else:
            perimeter, area = punching_face_perimeter(outline, *size, d), cx * cy
            edges = (min(outline[0], size[0] - outline[1]) < 1e-9) + (
                min(outline[2], size[1] - outline[3]) < 1e-9
            )
            beta = (1.15, 1.4, 1.5)[edges]
        axial, _, _, moment_x, moment_y = self._column_actions(column, factors)
        cap, surface = self._area_pressures(factors)
        inside = sum(
            load
            for gap, load in zip(self._pile_gaps(column), self._pile_reactions(factors))
            if max(gap) < a - 1e-9
        )
        force = axial + cap * area + surface * max(area - cx * cy, 0) - inside
        if self.beta:
            beta = self.beta
        elif force > 0 and (moment_x or moment_y):
            closed = punching_perimeter(outline, a, *size)
            beta = max(
                beta,
                punching_shear_stress(
                    force, closed, d, a, cx, cy, moment_x, moment_y, 0,
                    punching_perimeter_moduli(outline, a, *size),
                )[1],
            )
        return punching_shear_stress(force, perimeter, d, a, cx, cy, beta=beta)[0]

    def _pile_gaps(self, column):
        """
        Calculates the distances from a column to the shear plane of each pile.

        The shear plane is one fifth of the pile diameter inside the pile, moved away from
        the column by the pile tolerance.

        Parameters
        ----------
        column : ColumnLoad
            Column to be checked.

        Returns
        -------
        list of tuple of float
            Distances along x and y in m for each pile.
        """
        reach = 0.3 * self.pile_diameter - self.pile_tolerance
        return [
            (
                (abs(x * 1000 - column.x) - column.length / 2 - reach) / 1000,
                (abs(y * 1000 - column.y) - column.width / 2 - reach) / 1000,
            )
            for x, y in self.pile_positions
        ]

    def _group_outline(self):
        """
        Finds the outline that encloses the two columns, as if a string is tied around them.

        Returns
        -------
        list of tuple of float
            The corners (x, y) of the outline in m, going anticlockwise.
        """
        corners = sorted(
            {
                ((c.x + i * c.length / 2) / 1000, (c.y + j * c.width / 2) / 1000)
                for c in self.columns
                for i in (-1, 1)
                for j in (-1, 1)
            }
        )
        outline = []
        for points in (corners, corners[::-1]):
            side = []
            for x, y in points:
                while len(side) > 1:
                    (x1, y1), (x2, y2) = side[-2:]
                    if (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1) > 1e-12:
                        break
                    side.pop()
                side.append((x, y))
            outline += side[:-1]
        return outline

    def _group_pile_gaps(self):
        """
        Calculates the distance from the outline of the two columns to the shear plane of each pile.

        Returns
        -------
        list of float
            Distance in m for each pile. It is negative for the piles between the columns.
        """
        reach = (0.3 * self.pile_diameter - self.pile_tolerance) / 1000
        outline = self._group_outline()
        sides = list(zip(outline, outline[1:] + outline[:1]))
        return [
            max(
                ((x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)) / math.hypot(x2 - x1, y2 - y1)
                for (x1, y1), (x2, y2) in sides
            )
            - reach
            for x, y in self.pile_positions
        ]

    def _group_perimeter(self, a):
        """
        Calculates the length and W1 of the control perimeter around the two columns.
        If the perimeter goes outside the cap, only the part inside the cap is used.

        Parameters
        ----------
        a : float
            Distance from the outline of the two columns in m.

        Returns
        -------
        tuple of float
            The length of the perimeter in m, then W1 in m2 for the x and y directions.
        """
        outline = self._group_outline()
        steps = (np.arange(400) + 0.5) / 400
        xs, ys, lengths = [], [], []
        previous = outline[-1]
        for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1]):
            side = math.hypot(x2 - x1, y2 - y1)
            normal = math.atan2(x1 - x2, y2 - y1)
            before = math.atan2(previous[0] - x1, y1 - previous[1])
            turn = (normal - before) % (2 * math.pi)
            # straight part along the side, then the curved part at its first corner
            xs += [x1 + (x2 - x1) * steps + a * math.cos(normal), x1 + a * np.cos(before + turn * steps)]
            ys += [y1 + (y2 - y1) * steps + a * math.sin(normal), y1 + a * np.sin(before + turn * steps)]
            lengths += [np.full(400, side / 400), np.full(400, a * turn / 400)]
            previous = (x1, y1)
        x, y, length = (np.concatenate(values) for values in (xs, ys, lengths))
        inside = (
            (x > 0) & (x < self.foundation_length) & (y > 0) & (y < self.foundation_width)
        )
        x, y, length = x[inside], y[inside], length[inside]
        total = float(length.sum())
        if not total:
            return 0.0, 0.0, 0.0
        moduli = [
            float((abs(values - (values * length).sum() / total) * length).sum())
            for values in (x, y)
        ]
        return total, *moduli

    def _group_punching(self, a, factors):
        """
        Calculates the punching stress when the two columns punch through the cap together.

        The assumption here is that columns close to each other act as one loaded area. The loads
        of the two columns are added, the piles inside the perimeter are deducted, and the moment
        caused by unequal column loads is included.

        Parameters
        ----------
        a : float
            Distance from the outline of the two columns in m.
        factors : tuple of float
            Permanent, imposed and wind load factors.

        Returns
        -------
        float
            Design punching shear stress in N/mm2.
        """
        d = (self.dx + self.dy) / 2
        outline = self._group_outline()
        x1, y1 = (min(values) for values in zip(*outline))
        x2, y2 = (max(values) for values in zip(*outline))
        cx, cy = x2 - x1, y2 - y1
        perimeter, area, beta = self._control_perimeter((x1, x2, y1, y2), a)
        closed, *moduli = self._group_perimeter(a)
        # columns that are not in line have a shorter outline than the rectangle around them
        saving = 2 * (cx + cy) - sum(
            math.dist(p, q) for p, q in zip(outline, outline[1:] + outline[:1])
        )
        perimeter = min(perimeter - saving, closed)
        cap, surface = self._area_pressures(factors)
        column_area = sum(c.length * c.width / 1e6 for c in self.columns)
        force = cap * area + surface * max(area - column_area, 0)
        moment_x = moment_y = 0.0
        for column in self.columns:
            axial, _, _, column_moment_x, column_moment_y = self._column_actions(column, factors)
            force += axial
            moment_x += column_moment_x + axial * (column.x / 1000 - (x1 + x2) / 2)
            moment_y += column_moment_y + axial * (column.y / 1000 - (y1 + y2) / 2)
        for (x, y), gap, load in zip(
            self.pile_positions, self._group_pile_gaps(), self._pile_reactions(factors)
        ):
            if gap < a - 1e-9:
                force -= load
                moment_x -= load * (x - (x1 + x2) / 2)
                moment_y -= load * (y - (y1 + y2) / 2)
        if self.beta:
            beta = self.beta
        elif force > 0 and closed:
            beta = max(
                beta,
                punching_shear_stress(
                    force, closed, d, a, cx, cy, moment_x, moment_y, 0, moduli
                )[1],
            )
        return punching_shear_stress(force, perimeter, d, a, cx, cy, beta=beta)[0]

    def _punching_check(self, a):
        """
        Finds the largest punching stress of all columns at a distance from the face.

        If the perimeters of two columns meet, the two columns are also checked together.

        Parameters
        ----------
        a : float
            Distance from the column face in m. 0 is the column face.

        Returns
        -------
        tuple
            Design stress and resistance in N/mm2, and the column or columns that govern.
        """
        maximum, basic, d = self._punching_resistance()
        stresses = [
            (self._column_punching(a, column, factors), f"Column {number}")
            for number, column in enumerate(self.columns, start=1)
            for factors in self._uls_combinations()
        ]
        if a > 0 and len(self.columns) == 2 and self._column_gap(*self.columns) <= 2 * a + 1e-9:
            stresses += [
                (self._group_punching(a, factors), "Both columns")
                for factors in self._uls_combinations()
            ]
        stress, location = max(stresses, key=lambda result: result[0])
        return stress, min(basic * 2 * d / a, maximum) if a > 0 else maximum, location

    def punching_shear_column_face(self):
        """
        Checks the punching shear at the column face.

        Returns
        -------
        dict
            Design stress and maximum resistance in N/mm2, and status.
        """
        stress, resistance, _ = self._punching_check(0)
        return {
            "design_punching_shear_stress": stress,
            "maximum_punching_shear_resistance": round(resistance, 3),
            "status": self._status("punching shear", resistance, stress, "N/mm\u00b2"),
        }

    def punching_shear_check_1d(self):
        """
        Checks the punching shear at 1d from the column face.

        Returns
        -------
        dict
            Resistance and design stress in N/mm2, and status.
        """
        stress, resistance, _ = self._punching_check((self.dx + self.dy) / 2)
        return {
            "punching_shear_stress": round(resistance, 3),
            "ved_design": stress,
            "status": self._status("punching shear", resistance, stress, "N/mm\u00b2"),
        }

    def punching_shear_check_2d(self):
        """
        Checks the punching shear at 2d from the column face.

        Returns
        -------
        dict
            Design stress and resistance in N/mm2, and status.
        """
        stress, resistance, _ = self._punching_check(self.dx + self.dy)
        return {
            "design_punching_shear_stress": stress,
            "shear_resistance_max": round(resistance, 3),
            "status": self._status("punching shear", resistance, stress, "N/mm\u00b2"),
        }

    def punching_shear_check_critical(self):
        """
        Finds the governing control perimeter up to 2d from the column faces.

        The stress is highest just before the perimeter reaches a pile, so only the
        distances to the piles, and 2d, need to be checked.

        Returns
        -------
        dict
            Distance from the column face in m, design stress and resistance in N/mm2, the
            column that governs ("Both columns" if the two punch through together), and status.
        """
        limit = self.dx + self.dy
        distances = {
            round(distance, 6)
            for column in self.columns
            for gap in self._pile_gaps(column)
            for distance in gap
            if 0 < round(distance, 6) < limit
        }
        if len(self.columns) == 2:
            # the two columns act together from the distance where their perimeters meet
            distances |= {
                round(distance, 6)
                for distance in (*self._group_pile_gaps(), self._column_gap(*self.columns) / 2)
                if 0 < round(distance, 6) < limit
            }
        results = []
        for a in distances | {limit}:
            stress, resistance, location = self._punching_check(a)
            results.append((stress / resistance, a, stress, resistance, location))
        _, a, stress, resistance, location = max(results)
        return {
            "distance_from_column_face": round(a, 3),
            "ved_design": stress,
            "punching_shear_resistance": round(resistance, 3),
            "critical_column": location,
            "status": self._status("punching shear", resistance, stress, "N/mm\u00b2"),
        }

    def _largest_pile_loads(self):
        """
        Finds the largest load on each pile for the member design.

        Returns
        -------
        list of float
            Largest absolute pile loads in kN.
        """
        cases = [self._pile_reactions(factors) for factors in self._uls_combinations()]
        return [max(abs(load) for load in loads) for loads in zip(*cases)]

    def _pile_edges(self, x, y):
        """
        Calculates the distances from a pile centre to the nearest cap edges.

        Parameters
        ----------
        x : float
            Pile position along x in m.
        y : float
            Pile position along y in m.

        Returns
        -------
        tuple of float
            Distances along x and y in mm.
        """
        return (
            min(x, self.foundation_length - x) * 1000,
            min(y, self.foundation_width - y) * 1000,
        )

    def _require_pile_diameter(self):
        """
        Checks that the pile diameter has been entered.

        Raises
        ------
        ValueError
            If the pile diameter is zero.
        """
        if self.pile_diameter <= 0:
            raise ValueError("pile_diameter is required for the pile checks.")

    def pile_punching_shear_check(self, perimeter_distance=1.0):
        """
        Checks the punching shear of the piles through the cap.

        The shortest of the closed, edge and corner perimeters is used, with edge distances
        reduced by the pile tolerance.

        Parameters
        ----------
        perimeter_distance : float, default 1.0
            Distance from the pile face as a multiple of d, from 0 (pile face) to 2.

        Returns
        -------
        dict
            Design stress and resistance in N/mm2 of the governing pile, and status.

        Raises
        ------
        ValueError
            If the distance is outside 0 to 2.
        """
        self._require_pile_diameter()
        assert_number(perimeter_distance, "perimeter_distance")
        if not 0 <= perimeter_distance <= 2:
            raise ValueError("perimeter_distance should be from 0 to 2.")
        maximum, basic, d = self._punching_resistance()
        radius = self.pile_diameter / 2 + perimeter_distance * d * 1000
        stress = 0.0
        for (x, y), load in zip(self.pile_positions, self._largest_pile_loads()):
            ex, ey = (max(e - self.pile_tolerance, 0) for e in self._pile_edges(x, y))
            perimeter = min(
                2 * math.pi * radius,
                2 * min(ex, ey) + math.pi * radius,
                ex + ey + math.pi * radius / 2,
            )
            stress = max(stress, load / (perimeter * d))
        resistance = maximum
        if perimeter_distance:
            resistance = min(basic * 2 / perimeter_distance, maximum)
        return {
            "design_punching_shear_stress": stress,
            "punching_shear_resistance": round(resistance, 3),
            "status": self._status(
                "pile punching shear", resistance, stress, "N/mm\u00b2"
            ),
        }

    def pile_punching_shear_column_face(self):
        """
        Checks the punching shear at the pile face.

        Returns
        -------
        dict
            Design stress and resistance in N/mm2 of the governing pile, and status.
        """
        return self.pile_punching_shear_check(0)

    def pile_punching_shear_check_1d(self):
        """
        Checks the punching shear at 1d from the pile face.

        Returns
        -------
        dict
            Design stress and resistance in N/mm2 of the governing pile, and status.
        """
        return self.pile_punching_shear_check(1)

    def corner_pile_shear_check(self):
        """
        Checks the shear on a 45 degree section across the pile nearest each cap corner.

        Returns
        -------
        list of dict
            Pile index, design shear and resistance in kN, and status of each corner pile.
            Empty when the piles are in one line, because the section would cross the whole
            cap, which the transverse shear check covers.
        """
        self._require_pile_diameter()
        if any(len(set(axis)) == 1 for axis in zip(*self.pile_positions)):
            return []
        _, basic, d = self._punching_resistance()
        loads = self._largest_pile_loads()
        corners = {
            min(
                range(len(self.pile_positions)),
                key=lambda i: math.dist(self.pile_positions[i], (x, y)),
            )
            for x in (0, self.foundation_length)
            for y in (0, self.foundation_width)
        }
        results = []
        for index in sorted(corners):
            edges = sum(self._pile_edges(*self.pile_positions[index]))
            offset = self.pile_diameter / 2 + d * 1000 - self.pile_tolerance
            # The section cannot be wider than the cap
            side = min(
                edges + offset * math.sqrt(2),
                min(self.foundation_length, self.foundation_width) * 1000,
            )
            resistance = basic * side * math.sqrt(2) * d
            results.append(
                {
                    "pile_index": index + 1,
                    "design_shear_force": round(loads[index], 3),
                    "design_shear_resistance": round(resistance, 3),
                    "status": self._status(
                        "corner pile shear", resistance, loads[index], "kN"
                    ),
                }
            )
        return results

    def pile_axial_loads_uls(self):
        """
        Calculates the pile loads with the ULS factors on all loads.

        Returns
        -------
        list of float
            Pile loads in kN in the order of ``pile_positions``. Tension is negative.
        """
        return [round(load, 3) for load in self._pile_reactions(self._uls_factors())]

    def _pile_combinations(self):
        """
        Lists the load factors and capacities for the pile checks.

        Returns
        -------
        list of tuple
            Combination number, load factors, and the allowable compression, tension and
            shear in kN.
        """
        first = (
            self.pile_allowable_compression,
            self.pile_allowable_tension,
            self.pile_allowable_shear,
        )
        second = (
            self.pile_allowable_compression_c2,
            self.pile_allowable_tension_c2,
            self.pile_allowable_shear_c2,
        )
        return [(1, factors, first) for factors in self._uls_combinations()] + [
            (2, factors, second)
            for factors in ((1, 1.3, 1.3), (1, 1.3, 0), (1, 0, 1.3), (1, 0, 0))
        ]

    def pile_axial_capacity_check(self):
        """
        Checks the compression and tension in each pile for Design Approach 1.

        Combination 2 is checked when its capacities have been entered.

        Returns
        -------
        list of dict
            Governing load, capacity, utilisation, combination and status of each pile.

        Raises
        ------
        ValueError
            If the capacity needed for a pile has not been entered.
        """
        if self.pile_allowable_compression is None:
            raise ValueError("The allowable pile compression is required for this check.")
        results = [None] * len(self.pile_positions)
        for number, factors, (compression, tension, _) in self._pile_combinations():
            if number == 2 and compression is None and tension is None:
                continue
            for i, load in enumerate(self._pile_reactions(factors)):
                allowable = compression if load >= 0 else tension
                kind = "compression" if load >= 0 else "tension"
                if allowable is None:
                    raise ValueError(
                        f"The allowable pile {kind} for combination {number} is required: pile {i + 1} carries {abs(load):.1f}kN."
                    )
                utilisation = abs(load) / allowable
                if results[i] is None or utilisation > results[i]["utilisation"]:
                    results[i] = {
                        "pile_index": i + 1,
                        "design_axial_force": round(load, 3),
                        "allowable_capacity": allowable,
                        "utilisation": utilisation,
                        "combination": number,
                        "status": self._status(
                            f"pile {kind}", allowable, abs(load), "kN"
                        ),
                    }
        for result in results:
            result["utilisation"] = round(result["utilisation"], 3)
        return results

    def pile_shear_capacity_check(self):
        """
        Checks the horizontal load on each pile, shared equally, for Design Approach 1.

        Combination 2 is checked when its capacity has been entered.

        Returns
        -------
        dict
            Governing shear per pile, capacity, utilisation, combination and status.

        Raises
        ------
        ValueError
            If the allowable pile shear has not been entered.
        """
        if self.pile_allowable_shear is None:
            raise ValueError("The allowable pile shear is required for this check.")
        results = []
        for number, factors, (_, _, allowable) in self._pile_combinations():
            if allowable is None:
                continue
            actions = [self._column_actions(c, factors) for c in self.columns]
            shear = math.hypot(sum(a[1] for a in actions), sum(a[2] for a in actions))
            shear /= len(self.pile_positions)
            results.append((shear / allowable, -number, shear, allowable))
        utilisation, number, shear, allowable = max(results)
        return {
            "design_shear_force_per_pile": round(shear, 3),
            "allowable_shear_capacity": allowable,
            "utilisation": round(utilisation, 3),
            "combination": -number,
            "status": self._status("pile shear", allowable, shear, "kN"),
        }
