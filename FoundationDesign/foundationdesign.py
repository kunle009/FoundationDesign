"""
Main module that contains the main class for Pad foundation analysis
and auxiliary class for pad foundation design.
"""

# Standard library imports
import math

# Third Party Imports
import numpy as np
from indeterminatebeam import Beam, Support, TrapezoidalLoadV, DistributedLoadV

# Local Application Imports
from FoundationDesign.datavalidation import (
    assert_input_limit,
    assert_number,
    assert_nonnegative_finite_number,
    assert_strictly_positive_number,
    assert_maximum_input_limit,
    assert_input_range,
    validate_column_footprint,
)
from FoundationDesign.concretedesignfunc import (
    punching_perimeter,
    punching_perimeter_moduli,
    punching_face_perimeter,
    punching_shear_resistance,
    punching_shear_stress,
    soil_pressure_relief,
    bending_reinforcement,
    minimum_steel,
    shear_stress_check_1d,
    reinforcement_provision,
    provided_steel_status,
)
from foundation_utils.plot_style import loading_plot, plan_plot, style_plot


class PadFoundation:
    """
    Represents a rectangular or square pad foundation that can take permanent,variable and wind loads.

    This class serves as the main class that helps analyse the foundation to get the forces needed to design the
    foundation against.

    Attributes
    ----------
    uls_strength_factor_permanent : int or float, default 1.35
        Strength factor that is used to estimate permanent loads at ultimate limit state. This value is according to
        the STR combination. In this code, the equation to estimate uls loads has been taken according to (Exp. (6.10)) of
        the Eurocode 1. To access better economy in design,this attribute can be changed and set according to
        equations (6.10a) or (6.10b) from the Eurocode.
    uls_strength_factor_imposed : int or float, default 1.5
        Strength factor that is used to estimate imposed loads at ultimate limit state. This value is according to
        the STR combination. In this code, the equation to estimate uls loads has been taken according to (Exp. (6.10)) of
        the Eurocode 1.To access better economy in design,this attribute can be changed and set according to
        equations (6.10a) or (6.10b) from the Eurocode.
    uls_strength_factor_imposed_unfavourable : int or float, default 0
        Strength factor that is used to estimate unfavourable imposed loads at ultimate limit state for example wind loads.
        This value is according to the STR combination. In this code, the equation to estimate uls loads has been
        taken according to (Exp. (6.10)) of the Eurocode 1.To access better economy in design, this attribute can be
        changed and set according to equations (6.10a) or (6.10b) from the Eurocode.

    Methods
    -------
    area_of_foundation()
        Calculates the area of the foundation.
    plot_geometry()
        Plots the geometry of the foundation, showing the column position relative to the pad base.
    foundation_loads(foundation_thickness=300, soil_depth_abv_foundation=500, soil_unit_weight=18, concrete_unit_weight=24)
        Calculates the total load on the foundation due to surcharge loads and self weight of the pad base itself.
    column_axial_loads(permanent_axial_load=0, imposed_axial_load=0, wind_axial_load=0)
        Accepts the column axial loads the foundation is being subjected to, in form of permanent,
        imposed and wind axial loads.
    column_horizontal_loads_xdir(permanent_horizontal_load_xdir=0, imposed_horizontal_load_xdir=0, wind_horizontal_load_xdir=0)
        Accepts the column horizontal loads along the X direction. This comprises of permanent,imposed and wind horizontal loads.
    column_horizontal_loads_ydir(permanent_horizontal_load_ydir=0, imposed_horizontal_load_ydir=0, wind_horizontal_load_ydir=0)
        Accepts the column horizontal loads along the Y direction. This comprises of permanent,imposed and wind horizontal loads.
    column_moments_xdir(permanent_moment_xdir=0, imposed_moment_xdir=0, wind_moments_xdir=0):
        Accepts the column moments along the X direction. This comprises of permanent,imposed and wind moments
    column_moments_ydir(permanent_moment_ydir=0, imposed_moment_ydir=0, wind_moments_ydir=0):
        Accepts the column moments along the Y direction. This comprises of permanent,imposed and wind moments
    total_force_X_dir_sls()
        Calculates the total force on the foundation in the x direction using the serviceability limit state combination.
    total_force_Y_dir_sls()
        Calculates the total force on the foundation in the y direction using the serviceability limit state combination.
    total_force_Z_dir_sls()
        Calculates the total force on the foundation in the z direction using the serviceability limit state combination.
    total_moments_X_direction_sls()
        Calculates the total moments on the foundation in the X direction using the serviceability limit state combination.
    total_moments_Y_direction_sls()
        Calculates the total moments on the foundation in the Y direction using the serviceability limit state combination.
    eccentricity_X_direction_sls()
        Calculates the foundation eccentricity in the X direction using the serviceability limit state combination.
    eccentricity_Y_direction_sls()
        Calculates the foundation eccentricity in the Y direction using the serviceability limit state combination.
    pad_base_pressures_sls()
        Calculates the pad foundation pressures at the four corners of the foundation using the serviceability limit state
        combination.
    bearing_pressure_check_sls()
        Checks that calculated foundation pressure does not exceed the allowable bearing pressure supplied at serviceability
        limit state.
    plot_base_pressures_sls()
        Plots the foundation pressures at each corners of the foundation using the serviceability limit state combination.
    total_force_X_dir_uls()
        Calculates the total force on the foundation in the x direction using the ultimate limit state combination.
    total_force_Y_dir_uls()
        Calculates the total force on the foundation in the y direction using the ultimate limit state combination.
    total_force_Z_dir_uls()
        Calculates the total force on the foundation in the z direction using the ultimate limit state combination.
    total_moments_X_direction_uls()
        Calculates the total moments on the foundation in the X direction using the ultimate limit state combination.
    total_moments_Y_direction_uls()
        Calculates the total moments on the foundation in the Y direction using the ultimate limit state combination.
    eccentricity_X_direction_uls()
        Calculates the foundation eccentricity in the X direction using the ultimate limit state combination.
    eccentricity_Y_direction_uls()
        Calculates the foundation eccentricity in the Y direction using the ultimate limit state combination.
    pad_base_pressures_uls()
        Calculates the pad foundation pressures at the four corners of the foundation using the ultimate limit state
        combination.
    base_pressure_rate_of_change_X()
        Calculates the rate of change of the base pressure at each meter of the foundation length using Ultimate Limit State
        combination.
    base_pressure_rate_of_change_Y()
        Calculates the rate of change of the base pressure at each meter of the foundation width using Ultimate Limit State
        combination.
    """

    uls_strength_factor_permanent = 1.35
    uls_strength_factor_imposed = 1.5
    uls_strength_factor_imposed_unfavourable = 0

    def __init__(
        self,
        foundation_length: float,
        foundation_width: float,
        column_length: float,
        column_width: float,
        col_pos_xdir: float,
        col_pos_ydir: float,
        soil_bearing_capacity=150,
    ):
        """

        Initializes a pad foundation object.

        Parameters
        ----------
        foundation_length : float
            Length of the foundation. The length of the foundation is along the x axis (default unit mm). Must be positive
            and should not be less than 800mm
        foundation_width : float
            Width of the foundation. The width of the foundation is along the y axis (default unit mm). Must be positive
            and should not be less than 800mm
        column_length : float
            Length of the column. The length of the column is along the x axis (default unit mm). Must be positive
            and should not be less than 100mm
        column_width : float
            Width of the column. The width of the column is along the y axis (default unit mm). Must be positive
            and should not be less than 100mm
        col_pos_xdir : float
            The position of the column along the length of the foundation in the x axis. This is used to model eccentric foundations
            i.e a situation where the column is not placed centrally on the foundation. If the column is at the centre of the
            foundation then this value should be equal to the foundation length divided by two. Else the distance should be specified.
            (default unit mm). The whole column must be on the foundation.
        col_pos_ydir : float
            The position of the column along the width of the foundation in the y axis. This is used to model eccentric foundations
            i.e a situation where the column is not placed centrally on the foundation. If the column is at the centre of the
            foundation then this value should be equal to the foundation width divided by two. Else the distance should be specified.
            (default unit mm). The whole column must be on the foundation.
        soil_bearing_capacity : float, default 150
            Represents the presumed bearing capacity of the foundation.(default unit kN/m2) The assumption here is
            that previous geotechnical calculations must have been done to ascertain the soil bearing capacity.
        """
        # data validation for inputs
        assert_strictly_positive_number(foundation_length, "foundation_length")
        assert_strictly_positive_number(foundation_width, "foundation_width")
        assert_strictly_positive_number(column_length, "column_length")
        assert_strictly_positive_number(column_width, "column_width")
        assert_strictly_positive_number(col_pos_xdir, "col_pos_xdir")
        assert_strictly_positive_number(col_pos_ydir, "col_pos_ydir")
        assert_strictly_positive_number(soil_bearing_capacity, "soil_bearing_capacity")
        # data validation for inputs
        assert_input_limit(foundation_length, 800, "foundation length")
        assert_input_limit(foundation_width, 800, "foundation width")
        assert_input_limit(column_length, 100, "column length")
        assert_input_limit(column_width, 100, "column width")
        validate_column_footprint(
            column_length,
            column_width,
            col_pos_xdir,
            col_pos_ydir,
            foundation_length,
            foundation_width,
        )

        self.foundation_length = foundation_length / 1000
        self.foundation_width = foundation_width / 1000
        self.column_length = column_length / 1000
        self.column_width = column_width / 1000
        self.soil_bearing_capacity = soil_bearing_capacity
        self.foundation_thickness = 0
        self.soil_depth_abv_foundation = 0
        self.soil_unit_weight = 18
        self.concrete_unit_weight = 24
        self.permanent_axial_load = 0
        self.permanent_horizontal_load_xdir = 0
        self.permanent_horizontal_load_ydir = 0
        self.permanent_moment_xdir = 0
        self.permanent_moment_ydir = 0
        self.imposed_axial_load = 0
        self.imposed_horizontal_load_xdir = 0
        self.imposed_horizontal_load_ydir = 0
        self.imposed_moment_xdir = 0
        self.imposed_moment_ydir = 0
        self.wind_axial_load = 0
        self.wind_horizontal_load_xdir = 0
        self.wind_horizontal_load_ydir = 0
        self.wind_moments_xdir = 0
        self.wind_moments_ydir = 0
        self.col_pos_xdir = col_pos_xdir / 1000
        self.col_pos_ydir = col_pos_ydir / 1000

    def area_of_foundation(self) -> float:
        """
        Calculates the area of the foundation.

        Returns
        -------
        float
            The area of the foundation in m^2.
        """
        return self.foundation_length * self.foundation_width

    def plot_geometry(self, show_plot=True):
        """
        Plots the geometry of the foundation, showing the column position relative to the pad base.

        Parameters
        ----------
        show_plot : bool, default True
            If True, the plot is shown. If False, the plot is returned instead, so that it can be
            edited or saved.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The plot, if show_plot is set to False.
        """
        fig = plan_plot(
            "Footing plan",
            self.foundation_length,
            self.foundation_width,
            [
                (
                    "Column",
                    self.col_pos_xdir,
                    self.col_pos_ydir,
                    self.column_length,
                    self.column_width,
                )
            ],
        )
        if show_plot:
            fig.show()
        else:
            return fig

    def foundation_loads(
        self,
        foundation_thickness: float = 300,
        soil_depth_abv_foundation: float = 500,
        soil_unit_weight: float = 18,
        concrete_unit_weight: float = 24,
    ):
        """
        Calculates the foundation self weight, which includes the weight of the soil above the
        foundation (surcharge load) and also the self weight of the concrete base.

        Parameters
        ----------
        foundation_thickness : float
            Represents the depth of the foundation. (default unit mm). The default value is 300mm
        soil_depth_abv_foundation : float, default 500
            Represents the depth of soil above the foundation is added to the self weight of the footing to arrive at the
            foundation own loads.(default unit mm). The default value is 500mm, If this value should not be included in the
            calculations, then this parameter should be explicitly set to zero
        soil_unit_weight : float, default 18
            The unit weight of the soil. The default value is 18kN/m^3. (default unit kN/m^3).
        concrete_unit_weight : float, default 24
            The unit weight of the concrete. The default value is 24kN/m^3. (default unit kN/m^3).

        Returns
        -------
        list of float
            The foundation self weight and the soil weight in kN/m2.
        """
        assert_nonnegative_finite_number(foundation_thickness, "foundation_thickness")
        assert_nonnegative_finite_number(
            soil_depth_abv_foundation, "soil_depth_abv_foundation"
        )
        assert_nonnegative_finite_number(soil_unit_weight, "soil_unit_weight")
        assert_nonnegative_finite_number(concrete_unit_weight, "concrete_unit_weight")

        # data validation for inputs
        assert_input_limit(soil_unit_weight, 18, "Soil Unit Weight")
        assert_input_limit(concrete_unit_weight, 24, "Concrete Unit Weight")

        self.foundation_thickness = foundation_thickness / 1000
        self.soil_depth_abv_foundation = soil_depth_abv_foundation / 1000
        self.soil_unit_weight = soil_unit_weight
        self.concrete_unit_weight = concrete_unit_weight

        foundation_self_weight = self.foundation_thickness * self.concrete_unit_weight
        soil_weight = self.soil_depth_abv_foundation * self.soil_unit_weight
        x = round(foundation_self_weight, 3), round(soil_weight, 3)
        return list(x)

    def column_axial_loads(
        self, permanent_axial_load=0, imposed_axial_load=0, wind_axial_load=0
    ):
        """
        Accepts the column axial loads the foundation is being subjected to, in form of permanent,
        imposed and wind axial loads.

        Parameters
        ----------
        permanent_axial_load : float, default 0
            Represents the permanent axial load. Downward forces are positive. Negative for uplift.
            (default unit = kN).
        imposed_axial_load : float, default 0
            Represents the imposed axial load. Downward forces are positive. Negative for uplift.
            (default unit = kN).
        wind_axial_load : float, default 0
            Represents the wind axial load. Downward forces are positive. Negative for uplift.
            (default unit = kN).
        """
        # data validation for inputs
        assert_number(permanent_axial_load, "Permanent Axial Loads")
        assert_number(imposed_axial_load, "Imposed Axial Loads")
        assert_number(wind_axial_load, "Wind Axial Loads")
        self.permanent_axial_load = permanent_axial_load
        self.imposed_axial_load = imposed_axial_load
        self.wind_axial_load = wind_axial_load

    def column_horizontal_loads_xdir(
        self,
        permanent_horizontal_load_xdir=0,
        imposed_horizontal_load_xdir=0,
        wind_horizontal_load_xdir=0,
    ):
        """
        Accepts the column horizontal loads along the X direction. This comprises of permanent,
        imposed and wind horizontal loads.

        Parameters
        ----------
        permanent_horizontal_load_xdir : float, default 0
            Represents permanent horizontal loads acting in the x direction at the base of the column.
            Positive loads act from left to right while negative loads act from right to left. (default unit = kN)
        imposed_horizontal_load_xdir : float, default 0
            Represents imposed horizontal loads acting in the x direction at the base of the column.
            Positive loads act from left to right while negative loads act from right to left. (default unit = kN)
        wind_horizontal_load_xdir : float, default 0
            Represents wind horizontal loads acting in the x direction at the base of the column.
            Positive loads act from left to right while negative loads act from right to left. (default unit = kN)
        """

        # data validation for inputs
        assert_number(
            permanent_horizontal_load_xdir, "Permanent Horizontal loads in X direction"
        )
        assert_number(
            imposed_horizontal_load_xdir, "Imposed Horizontal loads in X direction"
        )
        assert_number(wind_horizontal_load_xdir, "Wind Horizontal loads in X direction")
        self.permanent_horizontal_load_xdir = permanent_horizontal_load_xdir
        self.imposed_horizontal_load_xdir = imposed_horizontal_load_xdir
        self.wind_horizontal_load_xdir = wind_horizontal_load_xdir

    def column_horizontal_loads_ydir(
        self,
        permanent_horizontal_load_ydir=0,
        imposed_horizontal_load_ydir=0,
        wind_horizontal_load_ydir=0,
    ):
        """
        Accepts the column horizontal loads along the Y direction. This comprises of permanent,
        imposed and wind horizontal loads.

        Parameters
        ----------
        permanent_horizontal_load_ydir : float, default 0
            Represents permanent horizontal loads acting in the y direction at the base of the column.
            Positive loads act from bottom to top while negative loads act from top to bottom. (default unit = kN)
        imposed_horizontal_load_ydir : float, default 0
            Represents imposed horizontal loads acting in the y direction at the base of the column.
            Positive loads act from bottom to top while negative loads act from top to bottom. (default unit = kN)
        wind_horizontal_load_ydir : float, default 0
            Represents wind horizontal loads acting in the y direction at the base of the column.
            Positive loads act from bottom to top while negative loads act from top to bottom. (default unit = kN)
        """
        # data validation for inputs
        assert_number(
            permanent_horizontal_load_ydir, "Permanent Horizontal loads in Y direction"
        )
        assert_number(
            imposed_horizontal_load_ydir, "Imposed Horizontal loads in Y direction"
        )
        assert_number(wind_horizontal_load_ydir, "Wind Horizontal loads in Y direction")
        self.permanent_horizontal_load_ydir = permanent_horizontal_load_ydir
        self.imposed_horizontal_load_ydir = imposed_horizontal_load_ydir
        self.wind_horizontal_load_ydir = wind_horizontal_load_ydir

    def column_moments_xdir(
        self, permanent_moment_xdir=0, imposed_moment_xdir=0, wind_moments_xdir=0
    ):
        """
        Accepts the column moments along the X direction. This comprises of permanent,imposed and wind moments

        Parameters
        ----------
        permanent_moment_xdir : float, default 0
            Represents permanent moments in the x direction acting about the y axis. Positive moments act from
            left to right while negative moments acts from right to left (default unit = kNm).
        imposed_moment_xdir : float, default 0
            Represents imposed moments in the x direction acting about the y axis. Positive moments act from
            left to right while negative moments acts from right to left (default unit = kNm).
        wind_moments_xdir : float, default 0
            Represents wind moments in the x direction acting about the y axis. Positive moments act from
            left to right while negative moments acts from right to left (default unit = kNm).
        """
        # data validation for inputs
        assert_number(permanent_moment_xdir, "Permanent moments in X direction")
        assert_number(imposed_moment_xdir, "Imposed moments in X direction")
        assert_number(wind_moments_xdir, "Wind moments in X direction")
        self.permanent_moment_xdir = permanent_moment_xdir
        self.imposed_moment_xdir = imposed_moment_xdir
        self.wind_moments_xdir = wind_moments_xdir

    def column_moments_ydir(
        self, permanent_moment_ydir=0, imposed_moment_ydir=0, wind_moments_ydir=0
    ):
        """
        Accepts the column moments along the Y direction. This comprises of permanent,imposed and wind moments

        Parameters
        ----------
        permanent_moment_ydir : float, default 0
            Represents permanent moments in the y axis direction acting about the x axis. Positive moments act from
            bottom to top while negative moments acts from top to bottom (default unit = kNm).
        imposed_moment_ydir : float, default 0
            Represents imposed moments in the y direction acting about the x axis. Positive moments act from
            bottom to top while negative moments acts from top to bottom (default unit = kNm).
        wind_moments_ydir : float, default 0
            Represents wind moments in the y direction acting about the x axis. Positive moments act from
            bottom to top while negative moments acts from top to bottom (default unit = kNm).
        """
        # data validation for inputs
        assert_number(permanent_moment_ydir, "Permanent moments in Y direction")
        assert_number(imposed_moment_ydir, "Imposed moments in Y direction")
        assert_number(wind_moments_ydir, "Wind moments in Y direction")
        self.permanent_moment_ydir = permanent_moment_ydir
        self.imposed_moment_ydir = imposed_moment_ydir
        self.wind_moments_ydir = wind_moments_ydir

    def total_force_X_dir_sls(self):
        """
        Calculates the total force on the foundation in the x direction using the serviceability limit state combination
        of 1.0gk + 1.0qk + 1.0wk

        Returns
        -------
        float
            sum of permanent,imposed and wind horizontal loads in x direction in kN
        """
        return (
            self.permanent_horizontal_load_xdir
            + self.imposed_horizontal_load_xdir
            + self.wind_horizontal_load_xdir
        )

    def total_force_Y_dir_sls(self):
        """
        Calculates the total force on the foundation in the y direction using the serviceability limit state combination
        of 1.0gk + 1.0qk + 1.0wk

        Returns
        -------
        float
            sum of permanent,imposed and wind horizontal loads in y direction in kN
        """
        return (
            self.permanent_horizontal_load_ydir
            + self.imposed_horizontal_load_ydir
            + self.wind_horizontal_load_ydir
        )

    def total_force_Z_dir_sls(self):
        """
        Calculates the total axial force at serviceability limit states of 1.0gk + 1.0qk + 1.0wk.
        The foundation loads are converted to kN and added to the total axial loads from permanent,imposed and wind loads.

        Returns
        -------
        float
            sum of permanent,imposed and wind axial loads including foundation loads in kN
        """
        fdn_loads = self.foundation_loads(
            self.foundation_thickness * 1000,
            self.soil_depth_abv_foundation * 1000,
            self.soil_unit_weight,
            self.concrete_unit_weight,
        )
        return (
            self.permanent_axial_load
            + self.imposed_axial_load
            + self.wind_axial_load
            + (self.area_of_foundation() * (fdn_loads[0] + fdn_loads[1]))
        )

    def total_moments_X_direction_sls(self):
        """
        Calculates the total moments on the foundation in the X direction using the serviceability limit state combination.

        Returns
        -------
        float
            total moments on the foundation in kNm.
        """
        fdn_loads = self.foundation_loads(
            self.foundation_thickness * 1000,
            self.soil_depth_abv_foundation * 1000,
            self.soil_unit_weight,
            self.concrete_unit_weight,
        )
        Mdx = (
            (
                self.area_of_foundation()
                * (fdn_loads[0] + fdn_loads[1])
                * (self.foundation_length / 2)
            )
            + (self.permanent_axial_load * self.col_pos_xdir)
            + self.permanent_moment_xdir
            + (self.permanent_horizontal_load_xdir * self.foundation_thickness)
            + (self.imposed_axial_load * self.col_pos_xdir)
            + self.imposed_moment_xdir
            + (self.imposed_horizontal_load_xdir * self.foundation_thickness)
            + (self.wind_axial_load * self.col_pos_xdir)
            + self.wind_moments_xdir
            + (self.wind_horizontal_load_xdir * self.foundation_thickness)
        )
        return round(Mdx, 3)

    def total_moments_Y_direction_sls(self):
        """
        Calculates the total moments on the foundation in the Y direction using the serviceability limit state combination.

        Returns
        -------
        float
            total moments on the foundation in kNm.
        """
        fdn_loads = self.foundation_loads(
            self.foundation_thickness * 1000,
            self.soil_depth_abv_foundation * 1000,
            self.soil_unit_weight,
            self.concrete_unit_weight,
        )
        Mdy = (
            self.area_of_foundation()
            * (fdn_loads[0] + fdn_loads[1])
            * self.foundation_width
            / 2
            + self.permanent_axial_load * self.col_pos_ydir
            + self.permanent_moment_ydir
            + self.permanent_horizontal_load_ydir * self.foundation_thickness
            + self.imposed_axial_load * self.col_pos_ydir
            + self.imposed_moment_ydir
            + self.imposed_horizontal_load_ydir * self.foundation_thickness
            + self.wind_axial_load * self.col_pos_ydir
            + self.wind_moments_ydir
            + self.wind_horizontal_load_ydir * self.foundation_thickness
        )
        return round(Mdy, 3)

    def eccentricity_X_direction_sls(self):
        """
        Calculates the foundation eccentricity in the X direction using the serviceability limit state combination.

        Returns
        -------
        float
            the eccentricity of the foundation in x direction units are in mm.

        Raises
        ------
        ValueError
            If the total vertical force is zero.
        """
        total_vertical_force = self.total_force_Z_dir_sls()
        if total_vertical_force == 0:
            raise ValueError(
                "Eccentricity is undefined when total vertical force is zero."
            )
        ex = (self.total_moments_X_direction_sls() / total_vertical_force) - (
            self.foundation_length / 2
        )
        return round(1000 * ex)

    def eccentricity_Y_direction_sls(self):
        """
        Calculates the foundation eccentricity in the Y direction using the serviceability limit state combination.

        Returns
        -------
        float
            the eccentricity of the foundation in y direction units are in mm.

        Raises
        ------
        ValueError
            If the total vertical force is zero.
        """
        total_vertical_force = self.total_force_Z_dir_sls()
        if total_vertical_force == 0:
            raise ValueError(
                "Eccentricity is undefined when total vertical force is zero."
            )
        ey = (self.total_moments_Y_direction_sls() / total_vertical_force) - (
            self.foundation_width / 2
        )
        return round(1000 * ey)

    def minimum_area_required(self):
        """
        Calculates the minimum area of base required.

        This is done by increasing the size of a square base in steps of 50mm until the pressure is
        within the soil bearing capacity and there is no uplift.

        Returns
        -------
        float
            Minimum Area required in m2.

        Raises
        ------
        ValueError
            If no square base up to 20.45m wide is large enough.
        """

        for x, y in zip(np.arange(1, 20.5, 0.05), np.arange(1, 20.5, 0.05)):
            x = np.round(x, 3)
            y = np.round(y, 3)
            fdn_loads = self.foundation_loads(
                self.foundation_thickness * 1000,
                self.soil_depth_abv_foundation * 1000,
                self.soil_unit_weight,
                self.concrete_unit_weight,
            )
            total_force_Z_direction = (
                self.permanent_axial_load
                + self.imposed_axial_load
                + self.wind_axial_load
                + ((x * y) * (fdn_loads[0] + fdn_loads[1]))
            )
            Mdx = (
                (x * y * (fdn_loads[0] + fdn_loads[1]) * (x / 2))
                + (self.permanent_axial_load * x / 2)
                + self.permanent_moment_xdir
                + (self.permanent_horizontal_load_xdir * self.foundation_thickness)
                + (self.imposed_axial_load * x / 2)
                + self.imposed_moment_xdir
                + (self.imposed_horizontal_load_xdir * self.foundation_thickness)
                + (self.wind_axial_load * x / 2)
                + self.wind_moments_xdir
                + (self.wind_horizontal_load_xdir * self.foundation_thickness)
            )
            Mdy = (
                (x * y * (fdn_loads[0] + fdn_loads[1]) * y / 2)
                + self.permanent_axial_load * y / 2
                + self.permanent_moment_ydir
                + self.permanent_horizontal_load_ydir * self.foundation_thickness
                + self.imposed_axial_load * y / 2
                + self.imposed_moment_ydir
                + self.imposed_horizontal_load_ydir * self.foundation_thickness
                + self.wind_axial_load * y / 2
                + self.wind_moments_ydir
                + self.wind_horizontal_load_ydir * self.foundation_thickness
            )
            ex = Mdx / total_force_Z_direction - x / 2
            ey = Mdy / total_force_Z_direction - y / 2
            variation = 6 * abs(ex) / x + 6 * abs(ey) / y
            maximum_pressure = total_force_Z_direction * (1 + variation) / (x * y)
            # first size within the bearing capacity and without uplift
            if maximum_pressure <= self.soil_bearing_capacity and variation <= 1:
                break
        else:
            raise ValueError(
                f"No square base up to {x}m satisfies the soil bearing capacity."
            )
        minimum_area = x * y
        return round(minimum_area, 3)

    def pad_base_pressures_sls(self):
        """
        Calculates the pad foundation pressures at the four corners of the foundation using the serviceability limit state
        combination.

        Returns
        -------
        q1 : float
            base pressure at sls located at the bottom left corner of the pad foundation in kN/m2
        q2 : float
            base pressure at sls located at the top left corner of the pad foundation in kN/m2
        q3 : float
            base pressure at sls located at the bottom right corner of the pad foundation in kN/m2
        q4 : float
            base pressure at sls located at the top right corner of the pad foundation in kN/m2
        """
        q1 = self.total_force_Z_dir_sls() * (
            (
                1
                - (
                    6
                    * (
                        self.eccentricity_X_direction_sls()
                        / (self.foundation_length * 1000)
                    )
                )
                - (
                    6
                    * (
                        self.eccentricity_Y_direction_sls()
                        / (self.foundation_width * 1000)
                    )
                )
            )
            / self.area_of_foundation()
        )
        q2 = self.total_force_Z_dir_sls() * (
            (
                1
                - (
                    6
                    * (
                        self.eccentricity_X_direction_sls()
                        / (self.foundation_length * 1000)
                    )
                )
                + (
                    6
                    * (
                        self.eccentricity_Y_direction_sls()
                        / (self.foundation_width * 1000)
                    )
                )
            )
            / self.area_of_foundation()
        )
        q3 = self.total_force_Z_dir_sls() * (
            (
                1
                + (
                    6
                    * (
                        self.eccentricity_X_direction_sls()
                        / (self.foundation_length * 1000)
                    )
                )
                - (
                    6
                    * (
                        self.eccentricity_Y_direction_sls()
                        / (self.foundation_width * 1000)
                    )
                )
            )
            / self.area_of_foundation()
        )
        q4 = self.total_force_Z_dir_sls() * (
            (
                1
                + (
                    6
                    * (
                        self.eccentricity_X_direction_sls()
                        / (self.foundation_length * 1000)
                    )
                )
                + (
                    6
                    * (
                        self.eccentricity_Y_direction_sls()
                        / (self.foundation_width * 1000)
                    )
                )
            )
            / self.area_of_foundation()
        )
        q1 = round(q1, 3)
        q2 = round(q2, 3)
        q3 = round(q3, 3)
        q4 = round(q4, 3)
        return q1, q2, q3, q4

    def bearing_pressure_check_sls(self):
        """
        Checks that calculated foundation pressure does not exceed the allowable bearing pressure supplied at serviceability
        limit state.

        Returns
        -------
        dict
            The minimum and maximum pressure on the foundation, with a status showing if the bearing
            capacity is exceeded or not.
        """
        minimum_pad_pressure = min(self.pad_base_pressures_sls())
        maximum_pad_pressure = max(self.pad_base_pressures_sls())
        if minimum_pad_pressure < 0:
            status = "Fail - Negative base pressure: part of the base lifts off, so the linear pressures are not valid"
        elif maximum_pad_pressure <= self.soil_bearing_capacity:
            status = "PASS - Presumed bearing capacity exceeds design base pressure"
        else:
            status = "Fail - Presumed bearing capacity lesser than design base pressure"
        return {
            "minimum_pad_pressure": minimum_pad_pressure,
            "maximum_pad_pressure": maximum_pad_pressure,
            "status": status,
        }

    def plot_base_pressures_sls(self, show_plot=True):
        """
        Plots the foundation pressures at each corners of the foundation using the serviceability limit state combination.

        Parameters
        ----------
        show_plot : bool, default True
            If True, the plot is shown. If False, the plot is returned instead, so that it can be
            edited or saved.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The plot, if show_plot is set to False.
        """
        fig = plan_plot(
            "Base pressure at SLS",
            self.foundation_length,
            self.foundation_width,
            [
                (
                    "Column",
                    self.col_pos_xdir,
                    self.col_pos_ydir,
                    self.column_length,
                    self.column_width,
                )
            ],
            corner_values=self.pad_base_pressures_sls(),
            unit="kN/m²",
        )
        if show_plot:
            fig.show()
        else:
            return fig

    def total_force_X_dir_uls(self):
        """
        Calculates the total force on the foundation in the x direction using the ultimate limit state combination
        of 1.35gk + 1.5qk + 1.5wk.

        Returns
        -------
        float
            sum of permanent,imposed and wind horizontal loads in x direction in kN
        """
        total = (
            (self.uls_strength_factor_permanent * self.permanent_horizontal_load_xdir)
            + (self.imposed_horizontal_load_xdir * self.uls_strength_factor_imposed)
            + (self.wind_horizontal_load_xdir * self.uls_strength_factor_imposed)
        )
        return round(total, 3)

    def total_force_Y_dir_uls(self):
        """
        Calculates the total force on the foundation in the y direction using the ultimate limit state combination
        of 1.35gk + 1.5qk + 1.5wk.

        Returns
        -------
        float
            sum of permanent,imposed and wind horizontal loads in y direction in kN
        """
        total = (
            (self.uls_strength_factor_permanent * self.permanent_horizontal_load_ydir)
            + (self.imposed_horizontal_load_ydir * self.uls_strength_factor_imposed)
            + (self.wind_horizontal_load_ydir * self.uls_strength_factor_imposed)
        )
        return round(total, 3)

    def total_force_Z_dir_uls(self):
        """
        Calculates the total axial force at ultimate limit states of 1.35gk + 1.5qk + 1.5wk
        The foundation loads are converted to kN and added to the total axial loads from permanent,imposed and wind loads.

        Returns
        -------
        float
            sum of permanent,imposed and wind axial loads including foundation loads in kN
        """
        fdn_loads = self.foundation_loads(
            self.foundation_thickness * 1000,
            self.soil_depth_abv_foundation * 1000,
            self.soil_unit_weight,
            self.concrete_unit_weight,
        )
        total = (
            (self.uls_strength_factor_imposed * self.imposed_axial_load)
            + (self.uls_strength_factor_imposed * self.wind_axial_load)
            + self.uls_strength_factor_permanent
            * (
                (self.permanent_axial_load)
                + (self.area_of_foundation() * (fdn_loads[0] + fdn_loads[1]))
            )
        )
        return round(total, 3)

    def total_moments_X_direction_uls(self):
        """
        Calculates the total moments on the foundation in the X direction using the ultimate limit state combination.

        Returns
        -------
        float
            total moments on the foundation in kNm.
        """
        fdn_loads = self.foundation_loads(
            self.foundation_thickness * 1000,
            self.soil_depth_abv_foundation * 1000,
            self.soil_unit_weight,
            self.concrete_unit_weight,
        )

        Mdx = (
            self.uls_strength_factor_permanent
            * (
                self.area_of_foundation()
                * (fdn_loads[0] + fdn_loads[1])
                * self.foundation_length
                / 2
                + (self.permanent_axial_load * self.col_pos_xdir)
            )
            + self.uls_strength_factor_permanent * (self.permanent_moment_xdir)
            + self.uls_strength_factor_imposed
            * self.imposed_axial_load
            * self.col_pos_xdir
            + self.uls_strength_factor_imposed * self.imposed_moment_xdir
            + self.uls_strength_factor_imposed
            * self.wind_axial_load
            * self.col_pos_xdir
            + self.uls_strength_factor_imposed * self.wind_moments_xdir
            + (
                self.uls_strength_factor_permanent * self.permanent_horizontal_load_xdir
                + self.uls_strength_factor_imposed * self.imposed_horizontal_load_xdir
                + self.uls_strength_factor_imposed * self.wind_horizontal_load_xdir
            )
            * self.foundation_thickness
        )
        return round(Mdx, 3)

    def total_moments_Y_direction_uls(self):
        """
        Calculates the total moments on the foundation in the Y direction using the ultimate limit state combination.

        Returns
        -------
        float
            total moments on the foundation in kNm.
        """
        fdn_loads = self.foundation_loads(
            self.foundation_thickness * 1000,
            self.soil_depth_abv_foundation * 1000,
            self.soil_unit_weight,
            self.concrete_unit_weight,
        )

        Mdy = (
            self.uls_strength_factor_permanent
            * (
                self.area_of_foundation()
                * (fdn_loads[0] + fdn_loads[1])
                * self.foundation_width
                / 2
                + (self.permanent_axial_load * self.col_pos_ydir)
            )
            + self.uls_strength_factor_permanent * self.permanent_moment_ydir
            + self.uls_strength_factor_imposed
            * self.imposed_axial_load
            * self.col_pos_ydir
            + self.uls_strength_factor_imposed * self.imposed_moment_ydir
            + self.uls_strength_factor_imposed
            * self.wind_axial_load
            * self.col_pos_ydir
            + self.uls_strength_factor_imposed * self.wind_moments_ydir
            + (
                self.uls_strength_factor_permanent * self.permanent_horizontal_load_ydir
                + self.uls_strength_factor_imposed * self.imposed_horizontal_load_ydir
                + self.uls_strength_factor_imposed * self.wind_horizontal_load_ydir
            )
            * self.foundation_thickness
        )
        return round(Mdy, 3)

    def eccentricity_X_direction_uls(self):
        """
        Calculates the foundation eccentricity in the X direction using the ultimate limit state combination.

        Returns
        -------
        float
            the eccentricity of the foundation in x direction units are in mm.

        Raises
        ------
        ValueError
            If the total vertical force is zero.
        """
        total_vertical_force = self.total_force_Z_dir_uls()
        if total_vertical_force == 0:
            raise ValueError(
                "Eccentricity is undefined when total vertical force is zero."
            )
        ex = (self.total_moments_X_direction_uls() / total_vertical_force) - (
            self.foundation_length / 2
        )
        return round(ex * 1000, 3)

    def eccentricity_Y_direction_uls(self):
        """
        Calculates the foundation eccentricity in the Y direction using the ultimate limit state combination.

        Returns
        -------
        float
            the eccentricity of the foundation in y direction units are in mm.

        Raises
        ------
        ValueError
            If the total vertical force is zero.
        """
        total_vertical_force = self.total_force_Z_dir_uls()
        if total_vertical_force == 0:
            raise ValueError(
                "Eccentricity is undefined when total vertical force is zero."
            )
        ey = (self.total_moments_Y_direction_uls() / total_vertical_force) - (
            self.foundation_width / 2
        )
        return round(ey * 1000, 3)

    def pad_base_pressures_uls(self):
        """
        Calculates the pad foundation pressures at the four corners of the foundation using the ultimate limit state
        combination.

        Returns
        -------
        q1 : float
            base pressure at uls located at the bottom left corner of the pad foundation in kN/m2
        q2 : float
            base pressure at uls located at the top left corner of the pad foundation in kN/m2
        q3 : float
            base pressure at uls located at the bottom right corner of the pad foundation in kN/m2
        q4 : float
            base pressure at uls located at the top right corner of the pad foundation in kN/m2
        """
        q1 = self.total_force_Z_dir_uls() * (
            (
                1
                - (
                    6
                    * (
                        self.eccentricity_X_direction_uls()
                        / (self.foundation_length * 1000)
                    )
                )
                - (
                    6
                    * (
                        self.eccentricity_Y_direction_uls()
                        / (self.foundation_width * 1000)
                    )
                )
            )
            / self.area_of_foundation()
        )
        q2 = self.total_force_Z_dir_uls() * (
            (
                1
                - (
                    6
                    * (
                        self.eccentricity_X_direction_uls()
                        / (self.foundation_length * 1000)
                    )
                )
                + (
                    6
                    * (
                        self.eccentricity_Y_direction_uls()
                        / (self.foundation_width * 1000)
                    )
                )
            )
            / self.area_of_foundation()
        )
        q3 = self.total_force_Z_dir_uls() * (
            (
                1
                + (
                    6
                    * (
                        self.eccentricity_X_direction_uls()
                        / (self.foundation_length * 1000)
                    )
                )
                - (
                    6
                    * (
                        self.eccentricity_Y_direction_uls()
                        / (self.foundation_width * 1000)
                    )
                )
            )
            / self.area_of_foundation()
        )
        q4 = self.total_force_Z_dir_uls() * (
            (
                1
                + (
                    6
                    * (
                        self.eccentricity_X_direction_uls()
                        / (self.foundation_length * 1000)
                    )
                )
                + (
                    6
                    * (
                        self.eccentricity_Y_direction_uls()
                        / (self.foundation_width * 1000)
                    )
                )
            )
            / self.area_of_foundation()
        )
        q1 = round(q1, 3)
        q2 = round(q2, 3)
        q3 = round(q3, 3)
        q4 = round(q4, 3)
        return q1, q2, q3, q4

    def base_pressure_rate_of_change_X(self):
        """
        Calculates the rate of change of the base pressure at each meter of the foundation length using Ultimate Limit
        State combination.This would be used for analysing the shear and bending moment diagram along X direction.

        Returns
        -------
        left_hand_base_reaction : float
            The base reaction at the left hand side of the foundation along x direction in kN/m
        right_hand_base_reaction : float
            The base reaction at the right hand side of the foundation along x direction in kN/m
        """
        left_hand_base_reaction = (
            (self.pad_base_pressures_uls()[0] + self.pad_base_pressures_uls()[1])
            * self.foundation_width
            / 2
        )
        right_hand_base_reaction = (
            (self.pad_base_pressures_uls()[2] + self.pad_base_pressures_uls()[3])
            * self.foundation_width
            / 2
        )
        left_hand_base_reaction = round(left_hand_base_reaction, 3)
        right_hand_base_reaction = round(right_hand_base_reaction, 3)
        return left_hand_base_reaction, right_hand_base_reaction

    def base_pressure_rate_of_change_Y(self):
        """
        Calculates the rate of change of the base pressure at each meter of the foundation width using Ultimate Limit
        State combination.This would be used for analysing the shear and bending moment diagram along Y direction.

        Returns
        -------
        bottom_edge_base_reaction : float
            The base reaction at the bottom edge of the foundation along y direction in kN/m
        top_edge_base_reaction : float
            The base reaction at the top edge of the foundation along y direction in kN/m
        """
        top_edge_base_reaction = (
            (self.pad_base_pressures_uls()[3] + self.pad_base_pressures_uls()[1])
            * self.foundation_length
            / 2
        )
        bottom_edge_base_reaction = (
            (self.pad_base_pressures_uls()[0] + self.pad_base_pressures_uls()[2])
            * self.foundation_length
            / 2
        )
        top_edge_base_reaction = round(top_edge_base_reaction, 3)
        bottom_edge_base_reaction = round(bottom_edge_base_reaction, 3)
        return bottom_edge_base_reaction, top_edge_base_reaction


class padFoundationDesign(PadFoundation):
    """
    Auxiliary class that inherits from the padfoundation class. This class helps to design the foundation.
    The main class should be created before this design class can be called.

    Methods
    -------
    __loading_diagrams_X_dir()
        Creates an analysis model for the foundation that would then be analysed to get the design forces along the x direction.
    __loading_diagrams_Y_dir()
        Creates an analysis model for the foundation that would then be analysed to get the design forces along the y direction.
    plot_foundation_loading_X()
        Shows the load acting on the foundation in the X direction this consists of the soil loads and concrete own load acting as a udl
        over the foundation length and a soil pressure acting underneath the foundation along the foundation length
    plot_foundation_loading_Y()
        Shows the load acting on the foundation in the Y direction this consists of the soil loads and concrete own load acting as a udl
        over the foundation length and a soil pressure acting underneath the foundation along the foundation width
    plot_bending_moment_X()
        Plots the foundation bending moment diagram along Y direction showing the design moment at the face of the column
    plot_bending_moment_Y()
        Plots the foundation bending moment diagram along Y direction showing the design moment at the face of the column
    plot_shear_force_X()
        Plots the foundation shear force diagram along Y direction showing the design shear force at a distance 1d from the column face
    plot_shear_force_Y()
        Plots the foundation shear force diagram along Y direction showing the design shear force at a distance 1d from the column face
    get_design_moment_X()
        Outputs the design bending moments of the foundation along the x direction at the face of the column
    get_design_moment_Y()
        Outputs the design bending moments of the foundation along the y direction at the face of the column
    get_design_shear_force_X()
        Outputs the design shear force of the foundation, at a distance 1D from the face of the column along the X direction
    get_design_shear_force_Y()
        Outputs the design shear force of the foundation, at a distance 1D from the face of the column along the Y direction
    area_of_steel_reqd_X_dir()
        Calculates the area of steel required along the x direction of the foundation
    __reinforcement_calculations_X_dir()
        Calculates the reinforcement to provide along the x direction of the foundation
    reinforcement_provision_flexure_X_dir ()
        Calculates the area of steel to be provided along the x direction of the foundation
    area_of_steel_reqd_Y_dir()
        Calculates the area of steel required along the y direction of the foundation
    __reinforcement_calculations_Y_dir()
        Calculates the reinforcements to be provided along the y direction of the foundation
    reinforcement_provision_flexure_Y_dir ()
        Calculates the area of steel to be provided along the y direction of the foundation
    tranverse_shear_check_Xdir()
        Checks the adequacy of the shear stress at a distance equal to d from the column face along the X direction
    tranverse_shear_check_Ydir()
        Checks the adequacy of the shear stress at a distance equal to d from the column face along the Y direction
    __punching_shear()
        Calculates Maximum shear resistance and design punching shear resistance at critical locations
    update_punching_shear_stress_factor()
        Updates the punching shear stress factor as per guidelines in clause 6.4.3(6) of the eurocode 2
    punching_shear_column_face()
        Calculates the punching shear at the column face and checks its adequacy
    punching_shear_check_1d()
        Calculates the punching shear at a distance 1d from the column face and checks its adequacy
    punching_shear_check_critical()
        Checks the punching shear between 0.25d and 2d from the column face and returns the most
        critical one
    punching_shear_check_2d()
        Calculates the punching shear at a distance 2d from the column face and checks its adequacy
    """

    characteristics_friction_angle = 20

    def __init__(
        self,
        PadFoundation,
        fck: float = 25,
        fyk: float = 460,
        concrete_cover: float = 30,
        bar_diameterX: int = 16,
        bar_diameterY: int = 16,
    ):
        """
        Auxiliary class that initializes pad foundation object for design

        Parameters
        ----------
        PadFoundation : PadFoundation
            The pad foundation that has been analysed and is to be designed.
        fck : float, default 25
            Characteristic compressive cylinder strength in N/mm2. Accepted range of values [16,20,25,30,32,35,37,40,45,55]
        fyk : float, default 460
            Characteristic yield strength of reinforcement in N/mm2
        concrete_cover : float, default 30
            Nominal cover to foundation in mm
        bar_diameterX : int, default 16
            Assumed bar diameter of the foundation in the x direction in mm. Accepted range of values [8,10,12,16,20,25,32,40]
        bar_diameterY : int, default 16
            Assumed bar diameter of the foundation in the y direction in mm Accepted range of values [8,10,12,16,20,25,32,40]
        """
        self.PadFoundation = PadFoundation
        self.fck = fck
        self.fyk = fyk
        self.bar_diameterX = bar_diameterX
        self.concrete_cover = concrete_cover
        self.bar_diameterY = bar_diameterY
        self.dx = (
            (self.PadFoundation.foundation_thickness * 1000)
            - concrete_cover
            - (bar_diameterX / 2)
        ) / 1000
        self.dy = (
            (self.PadFoundation.foundation_thickness * 1000)
            - concrete_cover
            - (bar_diameterY / 2)
            - bar_diameterX
        ) / 1000
        self.beta = 0

        # data validation for inputs
        assert_input_range("Fck", fck, [16, 20, 25, 30, 32, 35, 37, 40, 45, 55])
        assert_strictly_positive_number(fyk, "fyk")
        assert_strictly_positive_number(concrete_cover, "concrete cover")
        assert_input_range(
            "bar_diameterX", bar_diameterX, [8, 10, 12, 16, 20, 25, 32, 40]
        )
        assert_input_range(
            "bar_diameterY", bar_diameterY, [8, 10, 12, 16, 20, 25, 32, 40]
        )

    def __loading_diagrams_X_dir(self):
        """
        Creates an analysis model for the foundation that would then be analysed to get the design forces along the x direction.

        Returns
        -------
        Object
            foundation loading diagram in the x direction wrapped around the beam class of the IndeterminateBeam package.
        """
        foundation = Beam(self.PadFoundation.foundation_length)
        a = Support(self.PadFoundation.col_pos_xdir, fixed=(1, 1, 1))
        foundation.add_supports(a)
        left_load = self.PadFoundation.base_pressure_rate_of_change_X()[0] * 1000
        right_load = self.PadFoundation.base_pressure_rate_of_change_X()[1] * 1000
        fdn_loads = self.foundation_loads(
            self.PadFoundation.foundation_thickness * 1000,
            self.PadFoundation.soil_depth_abv_foundation * 1000,
            self.PadFoundation.soil_unit_weight,
            self.PadFoundation.concrete_unit_weight,
        )
        udl = (
            (sum(fdn_loads)) * self.PadFoundation.foundation_width * 1000
        ) * self.PadFoundation.uls_strength_factor_permanent
        if left_load != right_load:
            foundation_load1 = TrapezoidalLoadV(
                force=(left_load, right_load),
                span=(0, self.PadFoundation.foundation_length),
            )
        else:
            foundation_load1 = DistributedLoadV(
                left_load, span=(0, self.PadFoundation.foundation_length)
            )
        foundation_load2 = DistributedLoadV(
            -udl, span=(0, self.PadFoundation.foundation_length)
        )
        foundation.add_loads(foundation_load1, foundation_load2)
        return foundation

    def __loading_diagrams_Y_dir(self):
        """
        Creates an analysis model for the foundation that would then be analysed to get the design forces along the y direction.

        Returns
        -------
        Object
            foundation loading diagram in the y direction wrapped around the beam class of the IndeterminateBeam package.
        """
        foundation = Beam(self.PadFoundation.foundation_width)
        a = Support(self.PadFoundation.col_pos_ydir, fixed=(1, 1, 1))
        foundation.add_supports(a)
        left_load = self.PadFoundation.base_pressure_rate_of_change_Y()[0] * 1000
        right_load = self.PadFoundation.base_pressure_rate_of_change_Y()[1] * 1000
        fdn_loads = self.foundation_loads(
            self.PadFoundation.foundation_thickness * 1000,
            self.PadFoundation.soil_depth_abv_foundation * 1000,
            self.PadFoundation.soil_unit_weight,
            self.PadFoundation.concrete_unit_weight,
        )
        udl = (
            (sum(fdn_loads)) * self.PadFoundation.foundation_length * 1000
        ) * self.PadFoundation.uls_strength_factor_permanent
        if left_load != right_load:
            foundation_load1 = TrapezoidalLoadV(
                force=(left_load, right_load),
                span=(0, self.PadFoundation.foundation_width),
            )
        else:
            foundation_load1 = DistributedLoadV(
                left_load, span=(0, self.PadFoundation.foundation_width)
            )
        foundation_load2 = DistributedLoadV(
            -udl, span=(0, self.PadFoundation.foundation_width)
        )
        foundation.add_loads(foundation_load1, foundation_load2)
        return foundation

    def __analysed_beam(self, direction):
        """
        Analyses the beam model of the foundation and returns it. The analysis is only repeated if
        the footing has changed, this helps to save time.

        Parameters
        ----------
        direction : str
            The direction to be analysed, "X" or "Y".

        Returns
        -------
        Beam
            The analysed beam, wrapped around the beam class of the IndeterminateBeam package.
        """
        base = self.PadFoundation
        state = (
            base.uls_strength_factor_permanent,
            base.uls_strength_factor_imposed,
            repr(sorted(vars(base).items())),
        )
        cache = self.__dict__.setdefault("_beam_cache", {})
        if direction not in cache or cache[direction][0] != state:
            if direction == "X":
                beam = self.__loading_diagrams_X_dir()
            else:
                beam = self.__loading_diagrams_Y_dir()
            beam.analyse()
            cache[direction] = (state, beam)
        return cache[direction][1]

    def plot_foundation_loading_X(self, show_plot=True):
        """
        Shows the load acting on the foundation in the X direction this consists of the soil loads and concrete
        own load acting as a udl over the foundation length and a soil pressure acting underneath the foundation
        along the foundation length.

        Parameters
        ----------
        show_plot : bool, default True
            If True, the plot is shown. If False, the plot is returned instead, so that it can be
            edited or saved.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The plot, if show_plot is set to False.
        """
        centre = self.PadFoundation.col_pos_xdir
        half = self.PadFoundation.column_length / 2
        fig = loading_plot(
            self.__loading_diagrams_X_dir(),
            "Loading, X direction",
            self.PadFoundation.foundation_length,
            columns=[(centre - half, centre + half)],
        )
        if show_plot:
            fig.show()
        else:
            return fig

    def plot_foundation_loading_Y(self, show_plot=True):
        """
        Shows the load acting on the foundation in the Y direction this consists of the soil loads and concrete
        own load acting as a udl over the foundation width and a soil pressure acting underneath the foundation
        along the foundation width.

        Parameters
        ----------
        show_plot : bool, default True
            If True, the plot is shown. If False, the plot is returned instead, so that it can be
            edited or saved.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The plot, if show_plot is set to False.
        """
        centre = self.PadFoundation.col_pos_ydir
        half = self.PadFoundation.column_width / 2
        fig = loading_plot(
            self.__loading_diagrams_Y_dir(),
            "Loading, Y direction",
            self.PadFoundation.foundation_width,
            columns=[(centre - half, centre + half)],
        )
        if show_plot:
            fig.show()
        else:
            return fig

    def plot_bending_moment_X(self, show_plot=True):
        """
        Plots the foundation bending moment diagram along X direction showing the design moment at the face of the column.

        Parameters
        ----------
        show_plot : bool, default True
            If True, the plot is shown. If False, the plot is returned instead, so that it can be
            edited or saved.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The plot, if show_plot is set to False.
        """
        foundation = self.__loading_diagrams_X_dir()
        foundation.analyse()
        centre = self.PadFoundation.col_pos_xdir
        half = self.PadFoundation.column_length / 2
        # label the column face with the larger moment, as used in the design
        face = max(
            (centre + half, centre - half),
            key=lambda x: round(foundation.get_bending_moment(x), 3),
        )
        foundation.add_query_points(face)
        fig = style_plot(
            foundation.plot_bending_moment(),
            "Bending moment, X direction",
            "kN.m",
            columns=[(centre - half, centre + half)],
            below=True,
        )
        if show_plot:
            fig.show()
        else:
            return fig

    def plot_bending_moment_Y(self, show_plot=True):
        """
        Plot the foundation bending moment diagram along Y direction showing the design moment at the face of the column

        Parameters
        ----------
        show_plot : bool, default True
            If True, the plot is shown. If False, the plot is returned instead, so that it can be
            edited or saved.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The plot, if show_plot is set to False.
        """
        foundation = self.__loading_diagrams_Y_dir()
        foundation.analyse()
        centre = self.PadFoundation.col_pos_ydir
        half = self.PadFoundation.column_width / 2
        # label the column face with the larger moment, as used in the design
        face = max(
            (centre + half, centre - half),
            key=lambda x: round(foundation.get_bending_moment(x), 3),
        )
        foundation.add_query_points(face)
        fig = style_plot(
            foundation.plot_bending_moment(),
            "Bending moment, Y direction",
            "kN.m",
            columns=[(centre - half, centre + half)],
            below=True,
        )
        if show_plot:
            fig.show()
        else:
            return fig

    def plot_shear_force_X(self, show_plot=True):
        """
        Plots the foundation shear force diagram along X direction showing the design shear force at a distance 1d
        from the column face.

        Parameters
        ----------
        show_plot : bool, default True
            If True, the plot is shown. If False, the plot is returned instead, so that it can be
            edited or saved.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The plot, if show_plot is set to False.
        """
        foundation = self.__loading_diagrams_X_dir()
        foundation.analyse()
        centre = self.PadFoundation.col_pos_xdir
        half = self.PadFoundation.column_length / 2
        sections = (centre - half - self.dx, centre + half + self.dx)
        foundation.add_query_points(
            *[x for x in sections if 0 < x < self.PadFoundation.foundation_length]
        )
        fig = style_plot(
            foundation.plot_shear_force(),
            "Shear force, X direction",
            "kN",
            columns=[(centre - half, centre + half)],
        )
        if show_plot:
            fig.show()
        else:
            return fig

    def plot_shear_force_Y(self, show_plot=True):
        """
        Plots the foundation shear force diagram along Y direction showing the design shear force at a distance 1d
        from the column face.

        Parameters
        ----------
        show_plot : bool, default True
            If True, the plot is shown. If False, the plot is returned instead, so that it can be
            edited or saved.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The plot, if show_plot is set to False.
        """
        foundation = self.__loading_diagrams_Y_dir()
        foundation.analyse()
        centre = self.PadFoundation.col_pos_ydir
        half = self.PadFoundation.column_width / 2
        sections = (centre - half - self.dy, centre + half + self.dy)
        foundation.add_query_points(
            *[x for x in sections if 0 < x < self.PadFoundation.foundation_width]
        )
        fig = style_plot(
            foundation.plot_shear_force(),
            "Shear force, Y direction",
            "kN",
            columns=[(centre - half, centre + half)],
        )
        if show_plot:
            fig.show()
        else:
            return fig

    def get_design_moment_X(self):
        """
        Outputs the design bending moments of the foundation along the x direction at the face of the column.

        Returns
        -------
        float
            design bending moment in x direction (default unit - kNm)
        """
        foundation = self.__analysed_beam("X")
        half = self.PadFoundation.column_length / 2
        faces = [
            self.PadFoundation.col_pos_xdir - half,
            self.PadFoundation.col_pos_xdir + half,
        ]
        design_bm = max(foundation.get_bending_moment(*faces)) / 1000
        return round(design_bm, 3)

    def get_design_moment_Y(self):
        """
        Outputs the design bending moments of the foundation along the y direction at the face of the column.

        Returns
        -------
        float
            design bending moment in y direction (default unit - kNm)
        """
        foundation = self.__analysed_beam("Y")
        half = self.PadFoundation.column_width / 2
        faces = [
            self.PadFoundation.col_pos_ydir - half,
            self.PadFoundation.col_pos_ydir + half,
        ]
        design_bm = max(foundation.get_bending_moment(*faces)) / 1000
        return round(design_bm, 3)

    def get_design_shear_force_X(self):
        """
        Outputs the design shear force of the foundation, at a distance 1D from the face of the column
        along the X direction.

        Returns
        -------
        float
            design shear force in x direction (default unit - kN)
        """
        foundation = self.__analysed_beam("X")
        x1 = self.PadFoundation.col_pos_xdir - (
            self.PadFoundation.column_length / 2 + self.dx
        )
        x2 = (
            self.PadFoundation.col_pos_xdir
            + self.PadFoundation.column_length / 2
            + self.dx
        )
        shearforces = foundation.get_shear_force(x1, x2)
        design_sf = [x / 1000 for x in shearforces]
        design_shear_force = [abs(round(x, 3)) for x in design_sf]
        return max(design_shear_force)

    def get_design_shear_force_Y(self):
        """
        Outputs the design shear force of the foundation, at a distance 1D from the face of the column
        along the Y direction.

        Returns
        -------
        float
            design shear force in y direction (default unit - kN)
        """
        foundation = self.__analysed_beam("Y")
        y1 = self.PadFoundation.col_pos_ydir - (
            self.PadFoundation.column_width / 2 + self.dy
        )
        y2 = (
            self.PadFoundation.col_pos_ydir
            + self.PadFoundation.column_width / 2
            + self.dy
        )
        shearforces = foundation.get_shear_force(y1, y2)
        design_sfy = [x / 1000 for x in shearforces]
        design_shear_force_y = [abs(round(x, 3)) for x in design_sfy]
        return max(design_shear_force_y)

    def area_of_steel_reqd_X_dir(self):
        """
        Calculates the area of steel required along the x direction of the foundation

        Returns
        -------
        dict
            Area of steel required in the x direction (default unit mm2/m), with a status that shows
            if compression reinforcement is required.
        """
        Med = self.get_design_moment_X()
        area_of_steel_required_calc = bending_reinforcement(
            Med, self.dx, self.fck, self.fyk, self.PadFoundation.foundation_width * 1000
        )
        compression_status = area_of_steel_required_calc["compression_status"]
        area_of_steel_required_calc = area_of_steel_required_calc["area_of_steel"]

        area_of_steel_required = max(
            area_of_steel_required_calc,
            minimum_steel(
                self.fck, self.fyk, self.PadFoundation.foundation_width * 1000, self.dx
            ),
        )
        area_required_per_m = (
            area_of_steel_required / self.PadFoundation.foundation_width
        )
        return {
            "area_required_per_m": round(area_required_per_m),
            "compression_status": compression_status,
        }

    def __reinforcement_calculations_X_dir(self):
        """
        Calculates the reinforcements to be provided along the x direction of the foundation

        Returns
        -------
        list
            Reinforcement provision: steel class, steel diameter, spacing and area provided.
        """
        # In developing the web front end version of this code there would be a combobox that includes the bar diameters and equivalent reinforcement
        # spacing this would give power to the user to enable the user chose the steel that he founds appropriate tp satisfy the reinforcement requirement
        # but for now i have coded a function to automatically select area of reinforcement based on the area of steel required initially calculated
        as_required = self.area_of_steel_reqd_X_dir()["area_required_per_m"]
        result = reinforcement_provision(as_required, self.fyk)
        if getattr(self, "_as_override_x", None) is not None:
            result[3] = self._as_override_x
        return result

    def reinforcement_provision_flexure_X_dir(self, area_of_steel_provided=None):
        """
        Calculates the area of steel to be provided along the x direction of the foundation

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Area of steel the user wants to provide (default unit mm2/m). This is checked against
            the area of steel required and it is also used for the shear checks. If it is not given,
            the bars are selected automatically.

        Returns
        -------
        dict
            The steel class, bar diameter, bar spacing and area provided, with a status showing if
            the area provided is enough.
        """
        # In developing the web front end version of this code there would be a combobox that includes the bar diameters and equivalent reinforcement
        # spacing, this would give power to the user to enable the user chose the steel that he founds appropriate tp satisfy the reinforcement requirement,
        # but for now i have coded a function to automatically select area of reinforcement based on the area of steel required initially calculated
        steel_bars = self.__reinforcement_calculations_X_dir()
        steel_label = steel_bars[0]
        bar_dia = steel_bars[1]
        bar_spacing = steel_bars[2]
        area_provided = steel_bars[3]

        if area_of_steel_provided is not None:
            try:
                user_provided_area = float(area_of_steel_provided)
                area_provided = user_provided_area
                self._as_override_x = user_provided_area
            except ValueError:
                print(
                    "Invalid input for user-provided area. Using the default calculated area."
                )

        user_area = getattr(self, "_as_override_x", None)
        status = f"Provide {steel_label}{bar_dia} bars spaced at {bar_spacing}mm c/c bottom. The area provided is {area_provided}mm\u00b2/m parallel to the {self.PadFoundation.foundation_length}m side"
        if user_area is not None:
            status = provided_steel_status(
                user_area, self.area_of_steel_reqd_X_dir()["area_required_per_m"]
            )
        return {
            "steel_label": steel_label,
            "bar_diameter": bar_dia,
            "bar_spacing": bar_spacing,
            "area_provided": area_provided,
            "status": status,
        }

    def area_of_steel_reqd_Y_dir(self):
        """
        Calculates the area of steel required along the y direction of the foundation

        Returns
        -------
        dict
            Area of steel required in the y direction (default unit mm2/m), with a status that shows
            if compression reinforcement is required.
        """
        Med = self.get_design_moment_Y()

        area_of_steel_required_calc = bending_reinforcement(
            Med,
            self.dy,
            self.fck,
            self.fyk,
            self.PadFoundation.foundation_length * 1000,
        )
        compression_status = area_of_steel_required_calc["compression_status"]
        area_of_steel_required_calc = area_of_steel_required_calc["area_of_steel"]
        area_of_steel_required = max(
            area_of_steel_required_calc,
            minimum_steel(
                self.fck, self.fyk, self.PadFoundation.foundation_length * 1000, self.dy
            ),
        )
        area_required_per_m = (
            area_of_steel_required / self.PadFoundation.foundation_length
        )
        return {
            "area_required_per_m": round(area_required_per_m),
            "compression_status": compression_status,
        }

    def __reinforcement_calculations_Y_dir(self):
        """
        Calculates the reinforcements to be provided along the y direction of the foundation

        Returns
        -------
        list
            Reinforcement provision: steel class, steel diameter, spacing and area provided.
        """
        # In developing the web front end version of this code there would be a combobox that includes the bar diameters and equivalent reinforcement
        # spacing this would give power to the user to enable the user chose the steel that he founds appropriate tp satisfy the reinforcement requirement
        # but for now i have coded a function to automatically select area of reinforcement based on the area of steel required initially calculated
        as_required = self.area_of_steel_reqd_Y_dir()["area_required_per_m"]
        result = reinforcement_provision(as_required, self.fyk)
        if getattr(self, "_as_override_y", None) is not None:
            result[3] = self._as_override_y
        return result

    def reinforcement_provision_flexure_Y_dir(self, area_of_steel_provided=None):
        """
        Calculates the area of steel to be provided along the y direction of the foundation

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Area of steel the user wants to provide (default unit mm2/m). This is checked against
            the area of steel required and it is also used for the shear checks. If it is not given,
            the bars are selected automatically.

        Returns
        -------
        dict
            The steel class, bar diameter, bar spacing and area provided, with a status showing if
            the area provided is enough.
        """
        # In developing the web front end version of this code there would be a combobox that includes the bar diameters and equivalent reinforcement
        # spacing this would give power to the user to enable the user chose the steel that he founds appropriate tp satisfy the reinforcement requirement
        # but for now i have coded a function to automatically select area of reinforcement based on the area of steel required initially calculated
        steel_bars = self.__reinforcement_calculations_Y_dir()
        steel_label = steel_bars[0]
        bar_dia = steel_bars[1]
        bar_spacing = steel_bars[2]
        area_provided = steel_bars[3]
        if area_of_steel_provided is not None:
            try:
                user_provided_area = float(area_of_steel_provided)
                area_provided = user_provided_area
                self._as_override_y = user_provided_area
            except ValueError:
                print(
                    "Invalid input for user-provided area. Using the default calculated area."
                )
        user_area = getattr(self, "_as_override_y", None)
        status = f"Provide {steel_label}{bar_dia} bars spaced at {bar_spacing}mm c/c bottom. The area provided is {area_provided}mm\u00b2/m parallel to the {self.PadFoundation.foundation_width}m side"
        if user_area is not None:
            status = provided_steel_status(
                user_area, self.area_of_steel_reqd_Y_dir()["area_required_per_m"]
            )
        return {
            "steel_label": steel_label,
            "bar_diameter": bar_dia,
            "bar_spacing": bar_spacing,
            "area_provided": area_provided,
            "status": status,
        }

    def tranverse_shear_check_Xdir(self):
        """
        Checks the adequacy of the shear stress at a distance equal to d from the column face along the X direction

        Returns
        -------
        dict
            The design shear resistance, with a status that compares it with the design shear force
            for the x direction.
        """
        design_shear_force = self.get_design_shear_force_X()
        px = round(
            (self.__reinforcement_calculations_X_dir()[3]) / (1000 * self.dx * 1000), 5
        )
        vrd_c = shear_stress_check_1d(self.dx * 1000, px, self.fck)
        Vrd_c = round(
            (vrd_c * self.PadFoundation.foundation_width * 1000 * self.dx * 1000)
            / 1000,
            3,
        )
        if Vrd_c > design_shear_force:
            status = f"The design shear resistance of {Vrd_c}kN exceeds the design shear force of {design_shear_force}kN - PASS!!!"
        elif Vrd_c < design_shear_force:
            status = f"The design shear resistance of {Vrd_c}kN is less than design shear force of {design_shear_force}kN - FAIL!!!, INCREASE DEPTH"
        return {"design_shear_resistance": Vrd_c, "status": status}

    def tranverse_shear_check_Ydir(self):
        """
        Checks the adequacy of the shear stress at a distance equal to d from the column face along the Y direction.

        Returns
        -------
        dict
            The design shear resistance, with a status that compares it with the design shear force
            for the y direction.
        """
        design_shear_force = self.get_design_shear_force_Y()
        py = round(
            (self.__reinforcement_calculations_Y_dir()[3]) / (1000 * self.dy * 1000), 5
        )
        vrd_c = shear_stress_check_1d(self.dy * 1000, py, self.fck)
        Vrd_c = round(
            (vrd_c * self.PadFoundation.foundation_length * 1000 * self.dy * 1000)
            / 1000,
            3,
        )
        if Vrd_c > design_shear_force:
            status = f"The design shear resistance of {round(Vrd_c, 3)}kN exceeds the design shear force of {design_shear_force}kN - PASS!!!"
        elif Vrd_c < design_shear_force:
            status = f"The design shear resistance of {round(Vrd_c, 3)}kN is less than design shear force of {design_shear_force}kN - FAIL!!!, INCREASE DEPTH"
        return {"design_shear_resistance": Vrd_c, "status": status}

    def __punching_shear(self):
        """
        Calculates Maximum shear resistance and design punching shear resistance at critical locations.

        Returns
        -------
        list of float
            The maximum punching shear resistance according to cl.6.4.5(3), the design punching
            shear resistance according to exp.6.47 and the design punching shear resistance at 1d
            according to exp.6.50 of the Eurocode 2, all in N/mm2.
        """
        average_depth = np.average([self.dy, self.dx])
        px = round(
            (self.__reinforcement_calculations_X_dir()[3]) / (1000 * self.dx * 1000), 5
        )
        py = round(
            (self.__reinforcement_calculations_Y_dir()[3]) / (1000 * self.dy * 1000), 5
        )
        p1 = min(math.sqrt(px * py), 0.02)
        critical_punching = punching_shear_resistance(self.fck, average_depth, p1)
        return [(round(x, 3)) for x in critical_punching]

    def _column_outline(self):
        """
        Calculates the position of the four faces of the column on the foundation.

        Returns
        -------
        tuple of float
            The left, right, bottom and top face of the column (x1, x2, y1, y2) in m.
        """
        pad = self.PadFoundation
        return (
            pad.col_pos_xdir - pad.column_length / 2,
            pad.col_pos_xdir + pad.column_length / 2,
            pad.col_pos_ydir - pad.column_width / 2,
            pad.col_pos_ydir + pad.column_width / 2,
        )

    def _perimeter_moduli(self, a):
        """
        Calculates W1 of the control perimeter. This is used to estimate how much the column moments
        increase the punching shear stress.

        Parameters
        ----------
        a : float
            Distance from the column face in m.

        Returns
        -------
        tuple of float
            W1 in m^2 for eccentricity in x and in y.
        """
        pad = self.PadFoundation
        return punching_perimeter_moduli(
            self._column_outline(), a, pad.foundation_length, pad.foundation_width
        )

    def _soil_relief(self, a):
        """
        Calculates the upward force from the soil inside the control perimeter. This force reduces
        the punching shear force on the foundation.

        Parameters
        ----------
        a : float
            Distance from the column face in m.

        Returns
        -------
        float
            The upward soil force in kN.
        """
        pad = self.PadFoundation
        return soil_pressure_relief(
            self._column_outline(),
            a,
            pad.foundation_length,
            pad.foundation_width,
            pad.total_force_Z_dir_uls(),
            pad.eccentricity_X_direction_uls() / 1000,
            pad.eccentricity_Y_direction_uls() / 1000,
            pad.uls_strength_factor_permanent
            * (
                pad.foundation_thickness * pad.concrete_unit_weight
                + pad.soil_depth_abv_foundation * pad.soil_unit_weight
            ),
        )

    def update_punching_shear_stress_factor(self, beta: float = 0):
        """
        Updates the punching shear stress factor as per guidelines in clause 6.4.3(6) of the eurocode 2

        Parameters
        ----------
        beta : float, default 0
            Punching shear stress factor according to (fig 6.21N). This is used to override the
            program's calculated punching shear stress factor. If it is left as 0, beta is
            calculated from the column moments using expression 6.51 of the design code. The value
            should not be less than 1, e.g 1.15 for internal columns, 1.4 for edge columns and 1.5
            for corner columns.

        Returns
        -------
        float
            value for punching stress factor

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

    def punching_shear_column_face(self):
        """
        Calculates the punching shear at the column face and checks its adequacy.

        Returns
        -------
        dict
            The design punching shear stress and the maximum punching shear resistance in N/mm2,
            with a status showing if the check passes or fails.
        """
        column_perimeter = 2 * (
            self.PadFoundation.column_length + self.PadFoundation.column_width
        )
        design_punching_shear_force = (
            self.PadFoundation.uls_strength_factor_permanent
            * self.PadFoundation.permanent_axial_load
        ) + (
            self.PadFoundation.uls_strength_factor_imposed
            * (
                self.PadFoundation.imposed_axial_load
                + self.PadFoundation.wind_axial_load
            )
        )
        average_depth = np.average([self.dy, self.dx])
        pad = self.PadFoundation
        outline = self._column_outline()
        punching_shear_stress_value = punching_shear_stress(
            design_punching_shear_force - self._soil_relief(0),
            punching_face_perimeter(
                outline, pad.foundation_length, pad.foundation_width, average_depth
            ),
            average_depth,
            0,
            pad.column_length,
            pad.column_width,
            pad.uls_strength_factor_permanent * pad.permanent_moment_xdir
            + pad.uls_strength_factor_imposed
            * (pad.imposed_moment_xdir + pad.wind_moments_xdir),
            pad.uls_strength_factor_permanent * pad.permanent_moment_ydir
            + pad.uls_strength_factor_imposed
            * (pad.imposed_moment_ydir + pad.wind_moments_ydir),
            self.beta,
            self._perimeter_moduli(0),
        )[0]
        vrd_max = self.__punching_shear()[0]
        if vrd_max >= punching_shear_stress_value:
            status = f"The maximum punching shear resistance of {round(vrd_max, 3)}N/mm\u00b2 exceeds the design punching shear stress of {round(punching_shear_stress_value, 3)}N/mm\u00b2 - PASS!!!"
        elif vrd_max < punching_shear_stress_value:
            status = f"The maximum punching shear resistance of {round(vrd_max, 3)}N/mm\u00b2 is less than the design punching shear stress of {round(punching_shear_stress_value, 3)}N/mm\u00b2 - FAIL!!!"
        return {
            "design_punching_shear_stress": punching_shear_stress_value,
            "maximum_punching_shear_resistance": vrd_max,
            "status": status,
        }

    def punching_shear_check_1d(self):
        """
        Calculates the punching shear at a distance 1d from the column face and checks its adequacy.

        Returns
        -------
        dict
            The punching shear resistance and the design punching shear stress in N/mm2, with a
            status showing if the check passes or fails.
        """
        c1 = self.PadFoundation.column_length
        c2 = self.PadFoundation.column_width
        average_depth = np.average([self.dy, self.dx])
        perimeter_length = punching_perimeter(
            self._column_outline(),
            average_depth,
            self.PadFoundation.foundation_length,
            self.PadFoundation.foundation_width,
        )
        column_axial_load = (
            (
                self.PadFoundation.uls_strength_factor_permanent
                * self.PadFoundation.permanent_axial_load
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.imposed_axial_load
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.wind_axial_load
            )
        )
        design_punching_shear_force = column_axial_load - self._soil_relief(
            average_depth
        )
        column_ult_moment_Xdir = (
            (
                self.PadFoundation.uls_strength_factor_permanent
                * self.PadFoundation.permanent_moment_xdir
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.imposed_moment_xdir
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.wind_moments_xdir
            )
        )
        column_ult_moment_Ydir = (
            (
                self.PadFoundation.uls_strength_factor_permanent
                * self.PadFoundation.permanent_moment_ydir
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.imposed_moment_ydir
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.wind_moments_ydir
            )
        )
        ved_design = punching_shear_stress(
            design_punching_shear_force,
            perimeter_length,
            average_depth,
            average_depth,
            c1,
            c2,
            column_ult_moment_Xdir,
            column_ult_moment_Ydir,
            self.beta,
            self._perimeter_moduli(average_depth),
        )[0]
        if self.__punching_shear()[2] > ved_design:
            status = f"The maximum punching shear resistance of {round(self.__punching_shear()[2], 3)}N/mm\u00b2 exceeds the design punching shear stress of {round(ved_design, 3)}N/mm\u00b2 - PASS!!!"
        elif self.__punching_shear()[2] < ved_design:
            status = f"The maximum punching shear resistance of {round(self.__punching_shear()[2], 3)}N/mm\u00b2 is less than the design punching shear stress of {round(ved_design, 3)}N/mm\u00b2 - FAIL!!!"
        return {
            "punching_shear_stress": round(self.__punching_shear()[2], 3),
            "ved_design": ved_design,
            "status": status,
        }

    def punching_shear_check_2d(self):
        """
        Calculates the punching shear at a distance 2d from the column face and checks its adequacy.

        Returns
        -------
        dict
            The punching shear resistance and the design punching shear stress in N/mm2, with a
            status showing if the check passes or fails.
        """
        c1 = self.PadFoundation.column_length
        c2 = self.PadFoundation.column_width
        average_depth = np.average([self.dy, self.dx])
        perimeter_length = punching_perimeter(
            self._column_outline(),
            2 * average_depth,
            self.PadFoundation.foundation_length,
            self.PadFoundation.foundation_width,
        )
        column_axial_load = (
            (
                self.PadFoundation.uls_strength_factor_permanent
                * self.PadFoundation.permanent_axial_load
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.imposed_axial_load
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.wind_axial_load
            )
        )
        design_punching_shear_force = column_axial_load - self._soil_relief(
            2 * average_depth
        )
        column_ult_moment_Xdir = (
            (
                self.PadFoundation.uls_strength_factor_permanent
                * self.PadFoundation.permanent_moment_xdir
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.imposed_moment_xdir
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.wind_moments_xdir
            )
        )
        column_ult_moment_Ydir = (
            (
                self.PadFoundation.uls_strength_factor_permanent
                * self.PadFoundation.permanent_moment_ydir
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.imposed_moment_ydir
            )
            + (
                self.PadFoundation.uls_strength_factor_imposed
                * self.PadFoundation.wind_moments_ydir
            )
        )
        ved_design = punching_shear_stress(
            design_punching_shear_force,
            perimeter_length,
            average_depth,
            2 * average_depth,
            c1,
            c2,
            column_ult_moment_Xdir,
            column_ult_moment_Ydir,
            self.beta,
            self._perimeter_moduli(2 * average_depth),
        )[0]
        if self.__punching_shear()[1] > ved_design:
            status = f"The maximum punching shear resistance of {round(self.__punching_shear()[1], 3)}N/mm\u00b2 exceeds the design punching shear stress of {round(ved_design, 3)}N/mm\u00b2 - PASS!!!"
        elif self.__punching_shear()[1] < ved_design:
            status = f"The maximum punching shear resistance of {round(self.__punching_shear()[1], 3)}N/mm\u00b2 is less than the design punching shear stress of {round(ved_design, 3)}N/mm\u00b2 - FAIL!!!"
        return {
            "design_punching_shear_stress": ved_design,
            "shear_resistance_max": self.__punching_shear()[1],
            "status": status,
        }

    def punching_shear_check_critical(self):
        """
        Calculates the punching shear at different distances between 0.25d and 2d from the column
        face and returns the most critical one, according to clause 6.4.4(2) of the Eurocode 2.

        Returns
        -------
        dict
            The distance of the critical perimeter from the column face in m, the design punching
            shear stress and the punching shear resistance in N/mm2, with a status showing if the
            check passes or fails.
        """
        pad = self.PadFoundation
        average_depth = np.average([self.dy, self.dx])
        factors = [
            pad.uls_strength_factor_permanent,
            pad.uls_strength_factor_imposed,
            pad.uls_strength_factor_imposed,
        ]
        axial = np.dot(
            factors,
            [pad.permanent_axial_load, pad.imposed_axial_load, pad.wind_axial_load],
        )
        moment_x = np.dot(
            factors,
            [pad.permanent_moment_xdir, pad.imposed_moment_xdir, pad.wind_moments_xdir],
        )
        moment_y = np.dot(
            factors,
            [pad.permanent_moment_ydir, pad.imposed_moment_ydir, pad.wind_moments_ydir],
        )
        vrd_c = self.__punching_shear()[1]
        results = []
        for a in np.linspace(0.25, 2, 36) * average_depth:
            perimeter = punching_perimeter(
                self._column_outline(),
                a,
                pad.foundation_length,
                pad.foundation_width,
            )
            if perimeter <= 0:
                continue
            ved = punching_shear_stress(
                axial - self._soil_relief(a),
                perimeter,
                average_depth,
                a,
                pad.column_length,
                pad.column_width,
                moment_x,
                moment_y,
                self.beta,
                self._perimeter_moduli(a),
            )[0]
            vrd = min(vrd_c * 2 * average_depth / a, self.__punching_shear()[0])
            results.append((ved / vrd, float(a), ved, float(vrd)))
        utilisation, a, ved, vrd = max(results)
        return {
            "distance_from_column_face": round(a, 3),
            "ved_design": ved,
            "punching_shear_resistance": round(vrd, 3),
            "status": "PASS!!!" if utilisation <= 1 else "FAIL!!!",
        }

    def sliding_resistance_check(self):
        """
        Calculates the sliding resistance of the foundation due to horizontal loads based on equations contained in clause 6.5.3 of the
        Eurocode 7.

        Returns
        -------
        dict
            The friction angle, the allowable sliding resistance of the foundation and the actual
            horizontal load acting on the foundation in kN, with a status showing if the check
            passes or fails.
        """
        force_x_direction = (
            self.PadFoundation.uls_strength_factor_permanent
            * self.PadFoundation.permanent_horizontal_load_xdir
            + self.PadFoundation.uls_strength_factor_imposed
            * self.PadFoundation.imposed_horizontal_load_xdir
            + self.PadFoundation.uls_strength_factor_imposed
            * self.PadFoundation.wind_horizontal_load_xdir
        )
        force_y_direction = (
            self.PadFoundation.uls_strength_factor_permanent
            * self.PadFoundation.permanent_horizontal_load_ydir
            + self.PadFoundation.uls_strength_factor_imposed
            * self.PadFoundation.imposed_horizontal_load_ydir
            + self.PadFoundation.uls_strength_factor_imposed
            * self.PadFoundation.wind_horizontal_load_ydir
        )
        fdn_loads = self.foundation_loads(
            self.PadFoundation.foundation_thickness * 1000,
            self.PadFoundation.soil_depth_abv_foundation * 1000,
            self.PadFoundation.soil_unit_weight,
            self.PadFoundation.concrete_unit_weight,
        )
        force_z_direction = (
            self.PadFoundation.area_of_foundation() * (fdn_loads[0] + fdn_loads[1])
        ) + self.PadFoundation.permanent_axial_load
        # Variable uplift (negative axial load) reduces the sliding resistance;
        # downward variable load is favourable and is ignored.
        uplift = min(self.PadFoundation.imposed_axial_load, 0) + min(
            self.PadFoundation.wind_axial_load, 0
        )
        force_z_1 = max(
            force_z_direction + self.PadFoundation.uls_strength_factor_imposed * uplift,
            0,
        )
        force_z_2 = max(force_z_direction + 1.3 * uplift, 0)
        fdn_horizontal_force = ((force_x_direction**2) + (force_y_direction**2)) ** 0.5
        x = math.tan(math.radians(self.characteristics_friction_angle)) / 1
        design_friction_angle = round(math.atan(x), 3)
        sliding_resistance = round(force_z_1 * math.tan(design_friction_angle), 3)
        # Design Approach 1, Combination 2 (A2 + M2): report it if it governs
        force_x_2 = self.PadFoundation.permanent_horizontal_load_xdir + 1.3 * (
            self.PadFoundation.imposed_horizontal_load_xdir
            + self.PadFoundation.wind_horizontal_load_xdir
        )
        force_y_2 = self.PadFoundation.permanent_horizontal_load_ydir + 1.3 * (
            self.PadFoundation.imposed_horizontal_load_ydir
            + self.PadFoundation.wind_horizontal_load_ydir
        )
        horizontal_force_2 = ((force_x_2**2) + (force_y_2**2)) ** 0.5
        friction_angle_2 = round(math.atan(x / 1.25), 3)
        resistance_2 = round(force_z_2 * math.tan(friction_angle_2), 3)
        if (
            horizontal_force_2 * sliding_resistance
            > fdn_horizontal_force * resistance_2
        ):
            fdn_horizontal_force = horizontal_force_2
            design_friction_angle = friction_angle_2
            sliding_resistance = resistance_2
        if sliding_resistance >= fdn_horizontal_force:
            status = f" The allowable sliding resistance {round(sliding_resistance)}kN is greater than the actual horizontal loads {round(fdn_horizontal_force)}kN Status - PASS!!!"
        elif sliding_resistance < fdn_horizontal_force:
            status = f" The allowable sliding resistance {round(sliding_resistance)}kN is lesser than the actual horizontal loads {round(fdn_horizontal_force)}kN Status - FAIL!!!"
        return {
            "design_friction_angle": design_friction_angle,
            "sliding_resistance": sliding_resistance,
            "foundation_horizontal_force": fdn_horizontal_force,
            "status": status,
        }


if __name__ == "__main__":
    fdn = PadFoundation(
        foundation_length=2400,
        foundation_width=2400,
        column_length=400,
        column_width=400,
        col_pos_xdir=1250,
        col_pos_ydir=1250,
        soil_bearing_capacity=200,
    )
    fdn.foundation_loads(
        foundation_thickness=650,
        soil_depth_abv_foundation=0,
        soil_unit_weight=18,
        concrete_unit_weight=24,
    )
    fdn.column_axial_loads(10000, 3000, 2300)
    print(fdn.bearing_pressure_check_sls())
    fdn_design = padFoundationDesign(
        fdn, fck=30, fyk=500, concrete_cover=40, bar_diameterX=16, bar_diameterY=16
    )
    print(fdn_design.area_of_steel_reqd_X_dir())
    # print(fdn_design.reinforcement_provision_flexure_X_dir())
    # fdn_design.sliding_resistance_check()
    # fdn_design.plot_foundation_loading_Y(show_plot=False)
