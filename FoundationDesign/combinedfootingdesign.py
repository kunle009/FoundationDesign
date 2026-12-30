"""
Main module that contains the main class for Combined footing foundation analysis
and auxiliary class for combined footing design.
"""

# Standard library imports
import math
import operator

# Third Party Imports
import numpy as np
import plotly.graph_objs as go
from indeterminatebeam import (
    Beam,
    Support,
    TrapezoidalLoadV,
    DistributedLoadV,
    PointLoad,
    PointTorque,
)

# Local Application Imports
from FoundationDesign.datavalidation import (
    assert_input_limit,
    assert_number,
    assert_nonnegative_finite_number,
    assert_strictly_positive_number,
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


class CombinedFootingAnalysis:
    """
    Represents a rectangular or square combined footing that can take permanent, variable, and wind
    loads.

    This class serves as the main class that helps analyse the foundation to get the forces needed
    to design the foundation against.

    Attributes
    ----------
    uls_strength_factor_permanent : int or float, default 1.35
        Strength factor that is used to estimate permanent loads at ultimate limit state. This value
        is according to the STR combination. In this code, the equation to estimate uls loads has
        been taken according to (Exp. (6.10)) of the Eurocode 1. To access better economy in design,
        this attribute can be changed and set according to equations (6.10a) or (6.10b) from the
        Eurocode.
    uls_strength_factor_imposed : int or float, default 1.5
        Strength factor that is used to estimate imposed loads at ultimate limit state.
        This value is according to the STR combination. In this code, the equation to estimate
        uls loads has been taken according to (Exp. (6.10)) of the Eurocode 1.To access better
        economy in design,this attribute can be changed and set according to equations (6.10a)
        or (6.10b) from the Eurocode.
    uls_strength_factor_imposed_unfavourable : int or float, default 0
        Strength factor that is used to estimate unfavourable imposed loads at ultimate limit
        state for example wind loads. This value is according to the STR combination.
        In this code, the equation to estimate uls loads has been taken according to
        (Exp. (6.10)) of the Eurocode 1.To access better economy in design, this attribute
        can be changed and set according to equations (6.10a) or (6.10b) from the Eurocode.
    """

    uls_strength_factor_permanent = 1.35
    uls_strength_factor_imposed = 1.5
    uls_strength_factor_imposed_unfavourable = 0

    def __init__(
        self,
        foundation_length: float,
        foundation_width: float,
        soil_bearing_capacity: float = 150,
        spacing_btwn_columns: float = 1500,
    ):
        """
        Initializes a combined footing foundation object.

        Parameters
        ----------
        foundation_length : float
            Length of the foundation. The length of the foundation is along the x axis
            (default unit mm). Must be positive and should not be less than 800mm.
        foundation_width : float
            Width of the foundation. The width of the foundation is along the y axis
            (default unit mm). Must be positive and should not be less than 800mm.
        soil_bearing_capacity : float, optional
            Represents the presumed bearing capacity of the foundation.
            (default unit kN/m2) The assumption here is that previous geotechnical calculations
            must have been done to ascertain the soil bearing capacity.
        spacing_btwn_columns : float, optional
            Represents the distance between the two columns along the x directions, by default
            1500mm.
        """
        self.foundation_length = foundation_length / 1000
        self.foundation_width = foundation_width / 1000
        self.soil_bearing_capacity = soil_bearing_capacity
        self.spacing_btwn_columns = spacing_btwn_columns / 1000

        # data validation for inputs
        assert_strictly_positive_number(foundation_length, "foundation_length")
        assert_strictly_positive_number(foundation_width, "foundation_width")
        assert_strictly_positive_number(soil_bearing_capacity, "soil_bearing_capacity")
        # data validation for inputs
        assert_input_limit(foundation_length, 800, "foundation length")
        assert_input_limit(foundation_width, 800, "foundation width")

        self.foundation_length = foundation_length / 1000
        self.foundation_width = foundation_width / 1000
        self.column_length = 100
        self.column_width = 100
        self.soil_bearing_capacity = soil_bearing_capacity
        self.foundation_thickness = 0
        self.soil_depth_abv_foundation = 0
        self.soil_unit_weight = 18
        self.concrete_unit_weight = 24
        self.consider_self_weight = True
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
        self.col_pos_xdir = foundation_length / 2
        self.col_pos_ydir = foundation_width / 2
        self.column_1_geometry = []
        self.column_2_geometry = []
        self.column_1_axial_loads = [0, 0, 0]
        self.column_1_horizontal_loads_xdir = [0, 0, 0]
        self.column_1_horizontal_loads_ydir = [0, 0, 0]
        self.column_1_moments_xdir = [0, 0, 0]
        self.column_1_moments_ydir = [0, 0, 0]
        self.column_2_axial_loads = [0, 0, 0]
        self.column_2_horizontal_loads_xdir = [0, 0, 0]
        self.column_2_horizontal_loads_ydir = [0, 0, 0]
        self.column_2_moments_xdir = [0, 0, 0]
        self.column_2_moments_ydir = [0, 0, 0]

    def update_column_1_geometry(
        self,
        column_length: float,
        column_width: float,
        col_pos_xdir: float,
        col_pos_ydir: float,
    ):
        """
        Updates the geometry of the first column.

        Parameters
        ----------
        column_length : float
            Length of the column. The length of the column is along the x axis (default unit mm).
            Must be positive and should not be less than 100mm.
        column_width : float
            Width of the column. The width of the column is along the y axis (default unit mm).
            Must be positive and should not be less than 100mm.
        col_pos_xdir : float
            The position of the column along the length of the foundation in the x axis. This is
            used to model eccentric foundations i.e a situation where the column is not placed
            centrally on the foundation. If the column is at the centre of the foundation then
            this value should be equal to the foundation length divided by two.
            Else the distance should be specified. (default unit mm). The full column footprint
            must remain within the foundation and leave a positive gap from the other column.
        col_pos_ydir : float
            The position of the column along the width of the foundation in the y axis.
            This is used to model eccentric foundations i.e a situation where the column
            is not placed centrally on the foundation. If the column is at the centre of the
            foundation then this value should be equal to the foundation width divided by two.
            Else the distance should be specified. (default unit mm). The full column footprint
            must remain within the foundation.
        """

        assert_strictly_positive_number(column_length, "column_length")
        assert_strictly_positive_number(column_width, "column_width")
        assert_strictly_positive_number(col_pos_xdir, "col_pos_xdir")
        assert_strictly_positive_number(col_pos_ydir, "col_pos_ydir")
        assert_input_limit(column_length, 100, "column length")
        assert_input_limit(column_width, 100, "column width")
        validate_column_footprint(
            column_length,
            column_width,
            col_pos_xdir,
            col_pos_ydir,
            self.foundation_length * 1000,
            self.foundation_width * 1000,
            self.column_2_geometry[:4] or None,
        )
        self.column_length = column_length / 1000
        self.column_width = column_width / 1000
        self.col_pos_xdir = col_pos_xdir / 1000
        self.col_pos_ydir = col_pos_ydir / 1000

        self.column_1_geometry[:] = (
            self.column_length,
            self.column_width,
            self.col_pos_xdir,
            self.col_pos_ydir,
        )

    def update_column_2_geometry(
        self,
        column_length: float,
        column_width: float,
        col_pos_xdir: float,
        col_pos_ydir: float,
    ):
        """
        Updates the geometry of the second column.

        Parameters
        ----------
        column_length : float
            Length of the column. The length of the column is along the x axis (default unit mm).
            Must be positive and should not be less than 100mm
        column_width : float
            Width of the column. The width of the column is along the y axis (default unit mm).
            Must be positive and should not be less than 100mm
        col_pos_xdir : float
            The position of the column along the length of the foundation in the x axis.
            This is used to model eccentric foundations i.e a situation where the column is not
            placed centrally on the foundation. If the column is at the centre of the foundation
            then this value should be equal to the foundation length divided by two.
            Else the distance should be specified. (default unit mm). The full column footprint
            must remain within the foundation and leave a positive gap from the other column.
        col_pos_ydir : float
            The position of the column along the width of the foundation in the y axis.
            This is used to model eccentric foundations i.e a situation where the column is not
            placed centrally on the foundation. If the column is at the centre of the foundation
            then this value should be equal to the foundation width divided by two.
            Else the distance should be specified. (default unit mm). The full column footprint
            must remain within the foundation.
        """

        assert_strictly_positive_number(column_length, "column_length")
        assert_strictly_positive_number(column_width, "column_width")
        assert_strictly_positive_number(col_pos_xdir, "col_pos_xdir")
        assert_strictly_positive_number(col_pos_ydir, "col_pos_ydir")

        assert_input_limit(column_length, 100, "column length")
        assert_input_limit(column_width, 100, "column width")
        validate_column_footprint(
            column_length,
            column_width,
            col_pos_xdir,
            col_pos_ydir,
            self.foundation_length * 1000,
            self.foundation_width * 1000,
            self.column_1_geometry[:4] or None,
        )
        self.column_length = column_length / 1000
        self.column_width = column_width / 1000
        self.col_pos_xdir = col_pos_xdir / 1000
        self.col_pos_ydir = col_pos_ydir / 1000

        self.column_2_geometry[:] = (
            self.column_length,
            self.column_width,
            self.col_pos_xdir,
            self.col_pos_ydir,
        )

    def update_column_1_axial_loads(
        self,
        permanent_axial_load: float = 0,
        imposed_axial_load: float = 0,
        wind_axial_load: float = 0,
    ):
        """
        Updates the axial loads for the first column including permanent, imposed and wind
        axial loads.

        Parameters
        ----------
        permanent_axial_load : float, optional
            Represents the permanent axial load. Downward forces are positive. Negative for uplift.
            (default unit = kN)., by default 0kN
        imposed_axial_load : float, optional
            Represents the imposed axial load. Downward forces are positive. Negative for uplift.
            (default unit = kN), by default 0kN
        wind_axial_load : float, optional
            Represents the wind axial load. Downward forces are positive. Negative for uplift.
            (default unit = kN), by default 0kN
        """
        # data validation for inputs
        assert_number(permanent_axial_load, "Permanent Axial Loads")
        assert_number(imposed_axial_load, "Imposed Axial Loads")
        assert_number(wind_axial_load, "Wind Axial Loads")
        self.permanent_axial_load = permanent_axial_load
        self.imposed_axial_load = imposed_axial_load
        self.wind_axial_load = wind_axial_load

        self.column_1_axial_loads.clear()
        self.column_1_axial_loads.extend(
            (permanent_axial_load, imposed_axial_load, wind_axial_load)
        )

    def update_column_1_horizontal_loads_xdir(
        self,
        permanent_horizontal_load_xdir: float = 0,
        imposed_horizontal_load_xdir: float = 0,
        wind_horizontal_load_xdir: float = 0,
    ):
        """
        Updates the column horizontal loads for the first column along the X direction.
        This comprises of permanent,imposed and wind horizontal loads.

        Parameters
        ----------
        permanent_horizontal_load_xdir : float, optional
            Represents permanent horizontal loads acting in the x direction at the base of
            the column.Positive loads act from left to right while negative loads act
            from right to left.(default unit = kN), by default 0
        imposed_horizontal_load_xdir : float, optional
            Represents imposed horizontal loads acting in the x direction at the base of
            the column.Positive loads act from left to right while negative loads act
            from right to left.(default unit = kN), by default 0
        wind_horizontal_load_xdir : float, optional
            Represents wind horizontal loads acting in the x direction at the base of the column.
            Positive loads act from left to right while negative loads act from right to
            left.(default unit = kN), by default 0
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

        self.column_1_horizontal_loads_xdir.clear()
        self.column_1_horizontal_loads_xdir.extend(
            (
                permanent_horizontal_load_xdir,
                imposed_horizontal_load_xdir,
                wind_horizontal_load_xdir,
            )
        )

    def update_column_1_horizontal_loads_ydir(
        self,
        permanent_horizontal_load_ydir: float = 0,
        imposed_horizontal_load_ydir: float = 0,
        wind_horizontal_load_ydir: float = 0,
    ):
        """
        Updates the column horizontal loads for the first column along the Y direction.
        This comprises of permanent,imposed and wind horizontal loads.

        Parameters
        ----------
        permanent_horizontal_load_ydir : float, optional
            Represents permanent horizontal loads acting in the y direction at the base of the column.
            Positive loads act from bottom to top while negative loads act from top to bottom.
            (default unit = kN), by default 0
        imposed_horizontal_load_ydir : float, optional
            Represents imposed horizontal loads acting in the y direction at the base of the column.
            Positive loads act from bottom to top while negative loads act from top to bottom.
            (default unit = kN), by default 0
        wind_horizontal_load_ydir : float, optional
            Represents wind horizontal loads acting in the y direction at the base of the column.
            Positive loads act from bottom to top while negative loads act from top to bottom.
            (default unit = kN), by default 0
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

        self.column_1_horizontal_loads_ydir.clear()
        self.column_1_horizontal_loads_ydir.extend(
            (
                permanent_horizontal_load_ydir,
                imposed_horizontal_load_ydir,
                wind_horizontal_load_ydir,
            )
        )

    def update_column_1_moments_xdir(
        self,
        permanent_moment_xdir: float = 0,
        imposed_moment_xdir: float = 0,
        wind_moments_xdir: float = 0,
    ):
        """
        Updates the first column moments along the X direction. This comprises of permanent,
        imposed and wind moments

        Parameters
        ----------
        permanent_moment_xdir : float, optional
            Represents permanent moments in the x direction acting about the y axis.
            Positive moments act from left to right while negative moments acts from right to
            left (default unit = kNm), by default 0
        imposed_moment_xdir : float, optional
            Represents imposed moments in the x direction acting about the y axis.
            Positive moments act from left to right while negative moments acts from right to
            left (default unit = kNm), by default 0
        wind_moments_xdir : float, optional
            Represents wind moments in the x direction acting about the y axis.
            Positive moments act from left to right while negative moments acts from right to
            left (default unit = kNm), by default 0
        """
        # data validation for inputs
        assert_number(permanent_moment_xdir, "Permanent moments in X direction")
        assert_number(imposed_moment_xdir, "Imposed moments in X direction")
        assert_number(wind_moments_xdir, "Wind moments in X direction")
        self.permanent_moment_xdir = permanent_moment_xdir
        self.imposed_moment_xdir = imposed_moment_xdir
        self.wind_moments_xdir = wind_moments_xdir

        self.column_1_moments_xdir.clear()
        self.column_1_moments_xdir.extend(
            (permanent_moment_xdir, imposed_moment_xdir, wind_moments_xdir)
        )

    def update_column_1_moments_ydir(
        self,
        permanent_moment_ydir: float = 0,
        imposed_moment_ydir: float = 0,
        wind_moments_ydir: float = 0,
    ):
        """
        Updates the column moments along the Y direction. This comprises of permanent,imposed and
        wind moments for the first column.

        Parameters
        ----------
        permanent_moment_ydir : float, optional
            Represents permanent moments in the y axis direction acting about the x axis.
            Positive moments act from
            bottom to top while negative moments acts from top to bottom (default unit = kNm).,
            by default 0
        imposed_moment_ydir : float, optional
            Represents imposed moments in the y direction acting about the x axis. Positive moments act
            from bottom to top while negative moments acts from top to bottom (default unit = kNm),
            by default 0
        wind_moments_ydir : float, optional
            Represents wind moments in the y direction acting about the x axis. Positive moments act from
            bottom to top while negative moments acts from top to bottom (default unit = kNm),
            by default 0
        """
        # data validation for inputs
        assert_number(permanent_moment_ydir, "Permanent moments in Y direction")
        assert_number(imposed_moment_ydir, "Imposed moments in Y direction")
        assert_number(wind_moments_ydir, "Wind moments in Y direction")
        self.permanent_moment_ydir = permanent_moment_ydir
        self.imposed_moment_ydir = imposed_moment_ydir
        self.wind_moments_ydir = wind_moments_ydir

        self.column_1_moments_ydir.clear()
        self.column_1_moments_ydir.extend(
            (permanent_moment_ydir, imposed_moment_ydir, wind_moments_ydir)
        )

    def update_column_2_axial_loads(
        self,
        permanent_axial_load: float = 0,
        imposed_axial_load: float = 0,
        wind_axial_load: float = 0,
    ):
        """
        Updates the axial loads for the second column including permanent, imposed and wind axial loads.

        Parameters
        ----------
        permanent_axial_load : float, optional
            Represents the permanent axial load. Downward forces are positive. Negative for uplift.
            (default unit = kN)., by default 0kN
        imposed_axial_load : float, optional
            Represents the imposed axial load. Downward forces are positive. Negative for uplift.
            (default unit = kN), by default 0kN
        wind_axial_load : float, optional
            Represents the wind axial load. Downward forces are positive. Negative for uplift.
            (default unit = kN), by default 0kN
        """
        # data validation for inputs
        assert_number(permanent_axial_load, "Permanent Axial Loads")
        assert_number(imposed_axial_load, "Imposed Axial Loads")
        assert_number(wind_axial_load, "Wind Axial Loads")
        self.permanent_axial_load = permanent_axial_load
        self.imposed_axial_load = imposed_axial_load
        self.wind_axial_load = wind_axial_load

        self.column_2_axial_loads.clear()
        self.column_2_axial_loads.extend(
            (permanent_axial_load, imposed_axial_load, wind_axial_load)
        )

    def update_column_2_horizontal_loads_xdir(
        self,
        permanent_horizontal_load_xdir: float = 0,
        imposed_horizontal_load_xdir: float = 0,
        wind_horizontal_load_xdir: float = 0,
    ):
        """
        Updates the column horizontal loads for the second column along the X direction.
        This comprises of permanent, imposed and wind horizontal loads.

        Parameters
        ----------
        permanent_horizontal_load_xdir : float, optional
            Represents permanent horizontal loads acting in the x direction at the base of the column.
            Positive loads act from left to right while negative loads act from right to left.
            (default unit = kN), by default 0
        imposed_horizontal_load_xdir : float, optional
            Represents imposed horizontal loads acting in the x direction at the base of the column.
            Positive loads act from left to right while negative loads act from right to left.
            (default unit = kN), by default 0
        wind_horizontal_load_xdir : float, optional
            Represents wind horizontal loads acting in the x direction at the base of the column.
            Positive loads act from left to right while negative loads act from right to left.
            (default unit = kN), by default 0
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

        self.column_2_horizontal_loads_xdir.clear()
        self.column_2_horizontal_loads_xdir.extend(
            (
                permanent_horizontal_load_xdir,
                imposed_horizontal_load_xdir,
                wind_horizontal_load_xdir,
            )
        )

    def update_column_2_horizontal_loads_ydir(
        self,
        permanent_horizontal_load_ydir: float = 0,
        imposed_horizontal_load_ydir: float = 0,
        wind_horizontal_load_ydir: float = 0,
    ):
        """
        Updates the column horizontal loads for the second column along the Y direction.
        This comprises of permanent,imposed and wind horizontal loads.

        Parameters
        ----------
        permanent_horizontal_load_ydir : float, optional
            Represents permanent horizontal loads acting in the y direction at the base of the column.
            Positive loads act from bottom to top while negative loads act from top to bottom.
            (default unit = kN), by default 0
        imposed_horizontal_load_ydir : float, optional
            Represents imposed horizontal loads acting in the y direction at the base of the column.
            Positive loads act from bottom to top while negative loads act from top to bottom.
            (default unit = kN), by default 0
        wind_horizontal_load_ydir : float, optional
            Represents wind horizontal loads acting in the y direction at the base of the column.
            Positive loads act from bottom to top while negative loads act from top to bottom.
            (default unit = kN), by default 0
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

        self.column_2_horizontal_loads_ydir.clear()
        self.column_2_horizontal_loads_ydir.extend(
            (
                permanent_horizontal_load_ydir,
                imposed_horizontal_load_ydir,
                wind_horizontal_load_ydir,
            )
        )

    def update_column_2_moments_xdir(
        self,
        permanent_moment_xdir: float = 0,
        imposed_moment_xdir: float = 0,
        wind_moments_xdir: float = 0,
    ):
        """
        Updates the second column moments along the X direction. This comprises permanent,
        imposed and wind moments

        Parameters
        ----------
        permanent_moment_xdir : float, optional
            Represents permanent moments in the x direction acting about the y axis.
            Positive moments act from left to right while negative moments acts from right to left
            (default unit = kNm), by default 0
        imposed_moment_xdir : float, optional
            Represents imposed moments in the x direction acting about the y axis.
            Positive moments act from left to right while negative moments acts from right to left
            (default unit = kNm), by default 0
        wind_moments_xdir : float, optional
            Represents wind moments in the x direction acting about the y axis.
            Positive moments act from left to right while negative moments acts from right to left
            (default unit = kNm), by default 0
        """
        # data validation for inputs
        assert_number(permanent_moment_xdir, "Permanent moments in X direction")
        assert_number(imposed_moment_xdir, "Imposed moments in X direction")
        assert_number(wind_moments_xdir, "Wind moments in X direction")
        self.permanent_moment_xdir = permanent_moment_xdir
        self.imposed_moment_xdir = imposed_moment_xdir
        self.wind_moments_xdir = wind_moments_xdir

        self.column_2_moments_xdir.clear()
        self.column_2_moments_xdir.extend(
            (permanent_moment_xdir, imposed_moment_xdir, wind_moments_xdir)
        )

    def update_column_2_moments_ydir(
        self,
        permanent_moment_ydir: float = 0,
        imposed_moment_ydir: float = 0,
        wind_moments_ydir: float = 0,
    ):
        """
        Updates the column moments along the Y direction. This comprises of permanent,imposed and
        wind moments for the second column.

        Parameters
        ----------
        permanent_moment_ydir : float, optional
            Represents permanent moments in the y axis direction acting about the x axis.
            Positive moments act from bottom to top while negative moments acts from top to bottom
            (default unit = kNm)., by default 0
        imposed_moment_ydir : float, optional
            Represents imposed moments in the y direction acting about the x axis.
            Positive moments act from bottom to top while negative moments acts from top to bottom
            (default unit = kNm), by default 0
        wind_moments_ydir : float, optional
            Represents wind moments in the y direction acting about the x axis.
            Positive moments act from bottom to top while negative moments acts from top to bottom
            (default unit = kNm), by default 0
        """
        # data validation for inputs
        assert_number(permanent_moment_ydir, "Permanent moments in Y direction")
        assert_number(imposed_moment_ydir, "Imposed moments in Y direction")
        assert_number(wind_moments_ydir, "Wind moments in Y direction")
        self.permanent_moment_ydir = permanent_moment_ydir
        self.imposed_moment_ydir = imposed_moment_ydir
        self.wind_moments_ydir = wind_moments_ydir

        self.column_2_moments_ydir.clear()
        self.column_2_moments_ydir.extend(
            (permanent_moment_ydir, imposed_moment_ydir, wind_moments_ydir)
        )

    def foundation_loads(
        self,
        foundation_thickness: float = 300,
        soil_depth_abv_foundation: float = 500,
        soil_unit_weight: float = 18,
        concrete_unit_weight: float = 24,
        consider_self_weight: bool = True,
    ):
        """
        Calculates the foundation and soil surcharge load intensities per unit area.

        Parameters
        ----------
        foundation_thickness : float, optional
            Represents the depth of the foundation. (default unit mm), by default 300mm
        soil_depth_abv_foundation : float, optional
            Represents the depth of soil above the foundation is added to the self weight of the
            footing to arrive at the foundation own loads.(default unit mm). The default value is
            500mm, If this value should not be included in the calculations, then this parameter
            should be explicitly set to zero, by default 500mm
        soil_unit_weight : float, optional
            Soil unit weight in kN/m^3. The default value is 18 kN/m^3.
        concrete_unit_weight : float, optional
            Concrete unit weight in kN/m^3. The default value is 24 kN/m^3.
        consider_self_weight : bool, optional
            If true, include concrete self-weight intensity in the returned values.

        Returns
        -------
        list of float
            Two load intensities in kN/m^2: concrete self-weight intensity first
            (zero when ``consider_self_weight`` is false), followed by the soil
            surcharge intensity.
        """
        assert_nonnegative_finite_number(foundation_thickness, "foundation_thickness")
        assert_nonnegative_finite_number(
            soil_depth_abv_foundation, "soil_depth_abv_foundation"
        )
        assert_nonnegative_finite_number(soil_unit_weight, "soil_unit_weight")
        assert_nonnegative_finite_number(concrete_unit_weight, "concrete_unit_weight")

        # data validation for inputs
        assert_input_limit(soil_unit_weight, 18, "Soil Unit Weight")
        assert_input_limit(concrete_unit_weight, 0, "Concrete Unit Weight")

        self.foundation_thickness = foundation_thickness / 1000
        self.soil_depth_abv_foundation = soil_depth_abv_foundation / 1000
        self.soil_unit_weight = soil_unit_weight
        self.concrete_unit_weight = concrete_unit_weight
        self.consider_self_weight = consider_self_weight

        if self.consider_self_weight:
            foundation_self_weight = (
                self.foundation_thickness * self.concrete_unit_weight
            )
            soil_weight = self.soil_depth_abv_foundation * self.soil_unit_weight
            foundation_loads = round(foundation_self_weight, 3), round(soil_weight, 3)
            return list(foundation_loads)
        else:
            foundation_self_weight = (
                self.foundation_thickness * self.concrete_unit_weight
            )
            soil_weight = self.soil_depth_abv_foundation * self.soil_unit_weight
            foundation_loads = 0.00, round(soil_weight, 3)
            return list(foundation_loads)

    def plot_geometry(self, show_plot=True):
        """
        Plots the footing and both column footprints.

        Parameters
        ----------
        show_plot : bool, default True
            If True the figure is displayed, otherwise it is returned.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The figure when ``show_plot`` is False, otherwise None.
        """
        fig_plan = go.Figure()
        y = [0, 0, self.foundation_width, self.foundation_width, 0]
        x = [0, self.foundation_length, self.foundation_length, 0, 0]

        x_col_1 = [
            self.column_1_geometry[2] - self.column_1_geometry[0] / 2,
            self.column_1_geometry[2] + self.column_1_geometry[0] / 2,
            self.column_1_geometry[2] + self.column_1_geometry[0] / 2,
            self.column_1_geometry[2] - self.column_1_geometry[0] / 2,
            self.column_1_geometry[2] - self.column_1_geometry[0] / 2,
        ]
        y_col_1 = [
            self.column_1_geometry[3] - self.column_1_geometry[1] / 2,
            self.column_1_geometry[3] - self.column_1_geometry[1] / 2,
            self.column_1_geometry[3] + self.column_1_geometry[1] / 2,
            self.column_1_geometry[3] + self.column_1_geometry[1] / 2,
            self.column_1_geometry[3] - self.column_1_geometry[1] / 2,
        ]

        x_col_2 = [
            self.column_2_geometry[2] - self.column_2_geometry[0] / 2,
            self.column_2_geometry[2] + self.column_2_geometry[0] / 2,
            self.column_2_geometry[2] + self.column_2_geometry[0] / 2,
            self.column_2_geometry[2] - self.column_2_geometry[0] / 2,
            self.column_2_geometry[2] - self.column_2_geometry[0] / 2,
        ]
        y_col_2 = [
            self.column_2_geometry[3] - self.column_2_geometry[1] / 2,
            self.column_2_geometry[3] - self.column_2_geometry[1] / 2,
            self.column_2_geometry[3] + self.column_2_geometry[1] / 2,
            self.column_2_geometry[3] + self.column_2_geometry[1] / 2,
            self.column_2_geometry[3] - self.column_2_geometry[1] / 2,
        ]
        fig_plan.add_trace(
            go.Scatter(
                x=x, y=y, name="FOOTING", mode="lines", line=dict(color="red", width=3)
            )
        )
        fig_plan.add_trace(
            go.Scatter(
                x=x_col_1,
                y=y_col_1,
                name="COLUMN 1",
                mode="lines",
                line=dict(color="purple", width=2),
            )
        )
        fig_plan.add_trace(
            go.Scatter(
                x=x_col_2,
                y=y_col_2,
                name="COLUMN 2",
                mode="lines",
                line=dict(color="black", width=2),
            )
        )
        fig_plan.update_layout(
            title_text="FOOTING PLAN", width=500, height=500, showlegend=True
        )
        if show_plot:
            fig_plan.show()
        else:
            return fig_plan

    def area_of_foundation(self):
        """
        Calculates the area of the foundation.

        Returns
        -------
        float
            The area of the foundation in m^2.
        """
        return self.foundation_length * self.foundation_width

    def total_force_X_dir_sls(self):
        """
        Calculates the total force on the foundation in the x direction using the serviceability
        limit state combination of 1.0gk + 1.0qk + 1.0wk

        Returns
        -------
        float
            sum of permanent,imposed and wind horizontal loads in x direction in kN
        """
        return sum(
            self.column_1_horizontal_loads_xdir + self.column_2_horizontal_loads_xdir
        )

    def total_force_Y_dir_sls(self):
        """
        Calculates the total force on the foundation in the y direction using the serviceability
        limit state combination of 1.0gk + 1.0qk + 1.0wk

        Returns
        -------
        float
            sum of permanent,imposed and wind horizontal loads in y direction in kN
        """
        return sum(
            self.column_1_horizontal_loads_ydir + self.column_2_horizontal_loads_ydir
        )

    def total_force_Z_dir_sls(self):
        """
        Calculates the total axial force at serviceability limit states of 1.0gk + 1.0qk + 1.0wk.
        The foundation loads are converted to kN and added to the total axial loads from permanent,
        imposed and wind loads.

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
            self.consider_self_weight,
        )
        return sum(self.column_1_axial_loads + self.column_2_axial_loads) + (
            self.area_of_foundation() * (fdn_loads[0] + fdn_loads[1])
        )

    def total_moments_X_direction_sls(self):
        """
        Calculates the total moments on the foundation in the X direction using the serviceability
        limit state combination.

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
            self.consider_self_weight,
        )
        Mdx_column_1 = (
            (
                self.area_of_foundation()
                * (fdn_loads[0] + fdn_loads[1])
                * (self.foundation_length / 2)
            )
            + (self.column_1_axial_loads[0] * self.column_1_geometry[2])
            + self.column_1_moments_xdir[0]
            + (self.column_1_horizontal_loads_xdir[0] * self.foundation_thickness)
            + (self.column_1_axial_loads[1] * self.column_1_geometry[2])
            + self.column_1_moments_xdir[1]
            + (self.column_1_horizontal_loads_xdir[1] * self.foundation_thickness)
            + (self.column_1_axial_loads[2] * self.column_1_geometry[2])
            + self.column_1_moments_xdir[2]
            + (self.column_1_horizontal_loads_xdir[2] * self.foundation_thickness)
        )

        Mdx_column_2 = (
            (self.column_2_axial_loads[0] * self.column_2_geometry[2])
            + self.column_2_moments_xdir[0]
            + (self.column_2_horizontal_loads_xdir[0] * self.foundation_thickness)
            + (self.column_2_axial_loads[1] * self.column_2_geometry[2])
            + self.column_2_moments_xdir[1]
            + (self.column_2_horizontal_loads_xdir[1] * self.foundation_thickness)
            + (self.column_2_axial_loads[2] * self.column_2_geometry[2])
            + self.column_2_moments_xdir[2]
            + (self.column_2_horizontal_loads_xdir[2] * self.foundation_thickness)
        )

        Mdx = Mdx_column_1 + Mdx_column_2

        return round(Mdx, 3)

    def total_moments_Y_direction_sls(self):
        """
        Calculates the total moments on the foundation in the Y direction using the
        serviceability limit state combination.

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
            self.consider_self_weight,
        )
        Mdy_column_1 = (
            (
                self.area_of_foundation()
                * (fdn_loads[0] + fdn_loads[1])
                * (self.foundation_width / 2)
            )
            + (self.column_1_axial_loads[0] * self.column_1_geometry[3])
            + self.column_1_moments_ydir[0]
            + (self.column_1_horizontal_loads_ydir[0] * self.foundation_thickness)
            + (self.column_1_axial_loads[1] * self.column_1_geometry[3])
            + self.column_1_moments_ydir[1]
            + (self.column_1_horizontal_loads_ydir[1] * self.foundation_thickness)
            + (self.column_1_axial_loads[2] * self.column_1_geometry[3])
            + self.column_1_moments_ydir[2]
            + (self.column_1_horizontal_loads_ydir[2] * self.foundation_thickness)
        )

        Mdy_column_2 = (
            (self.column_2_axial_loads[0] * self.column_2_geometry[3])
            + self.column_2_moments_ydir[0]
            + (self.column_2_horizontal_loads_ydir[0] * self.foundation_thickness)
            + (self.column_2_axial_loads[1] * self.column_2_geometry[3])
            + self.column_2_moments_ydir[1]
            + (self.column_2_horizontal_loads_ydir[1] * self.foundation_thickness)
            + (self.column_2_axial_loads[2] * self.column_2_geometry[3])
            + self.column_2_moments_ydir[2]
            + (self.column_2_horizontal_loads_ydir[2] * self.foundation_thickness)
        )

        Mdy = Mdy_column_1 + Mdy_column_2
        return round(Mdy, 3)

    def eccentricity_X_direction_sls(self):
        """
        Calculates the foundation eccentricity in the X direction using the serviceability
        limit state combination.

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
        Calculates the foundation eccentricity in the Y direction using the serviceability
        limit state combination.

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

    def pad_base_pressures_sls(self):
        """
        Calculates the combined footing foundation pressures at the four corners of the foundation
        using the serviceability limit state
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
        Checks that calculated foundation pressure does not exceed the allowable bearing pressure
        supplied at serviceability
        limit state.

        Returns
        -------
        dict
            Dictionary containing calculated result values and a status message.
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

    def minimum_area_required_wt_moment(self):
        """
        Calculates the minimum area of base required taking into account the moments
        imposed on the foundation. Should be used as a rough estimate not a definitive guide.

        The smallest square base, in 50mm steps, that keeps the pressure within the soil bearing
        capacity without uplift is used.

        Returns
        -------
        float
            Minimum Area required in m2.

        Raises
        ------
        ValueError
            If no square base up to 40.45m wide is large enough.
        """
        for x, y in zip(np.arange(1, 40.5, 0.05), np.arange(1, 40.5, 0.05)):
            x = np.round(x, 3)
            y = np.round(y, 3)
            col1_pos_xdir = (x - self.spacing_btwn_columns) / 2
            col2_pos_xdir = col1_pos_xdir + self.spacing_btwn_columns
            fdn_loads = self.foundation_loads(
                self.foundation_thickness * 1000,
                self.soil_depth_abv_foundation * 1000,
                self.soil_unit_weight,
                self.concrete_unit_weight,
                self.consider_self_weight,
            )
            total_force_Z_direction = sum(
                self.column_1_axial_loads + self.column_2_axial_loads
            ) + ((x * y) * (fdn_loads[0] + fdn_loads[1]))
            Mdx = (
                (x * y * (fdn_loads[0] + fdn_loads[1]) * (x / 2))
                + (self.column_1_axial_loads[0] * col1_pos_xdir)
                + self.column_1_moments_xdir[0]
                + (self.column_1_horizontal_loads_xdir[0] * self.foundation_thickness)
                + (self.column_1_axial_loads[1] * col1_pos_xdir)
                + self.column_1_moments_xdir[1]
                + (self.column_1_horizontal_loads_xdir[1] * self.foundation_thickness)
                + (self.column_1_axial_loads[2] * col1_pos_xdir)
                + self.column_1_moments_xdir[2]
                + (self.column_1_horizontal_loads_xdir[2] * self.foundation_thickness)
                + (self.column_2_axial_loads[0] * col2_pos_xdir)
                + self.column_2_moments_xdir[0]
                + (self.column_2_horizontal_loads_xdir[0] * self.foundation_thickness)
                + (self.column_2_axial_loads[1] * col2_pos_xdir)
                + self.column_2_moments_xdir[1]
                + (self.column_2_horizontal_loads_xdir[1] * self.foundation_thickness)
                + (self.column_2_axial_loads[2] * col2_pos_xdir)
                + self.column_2_moments_xdir[2]
                + (self.column_2_horizontal_loads_xdir[2] * self.foundation_thickness)
            )

            Mdy = (
                (x * y * (fdn_loads[0] + fdn_loads[1]) * (y / 2))
                + (self.column_1_axial_loads[0] * y / 2)
                + self.column_1_moments_ydir[0]
                + (self.column_1_horizontal_loads_ydir[0] * self.foundation_thickness)
                + (self.column_1_axial_loads[1] * y / 2)
                + self.column_1_moments_ydir[1]
                + (self.column_1_horizontal_loads_ydir[1] * self.foundation_thickness)
                + (self.column_1_axial_loads[2] * y / 2)
                + self.column_1_moments_ydir[2]
                + (self.column_1_horizontal_loads_ydir[2] * self.foundation_thickness)
                + (self.column_2_axial_loads[0] * y / 2)
                + self.column_2_moments_ydir[0]
                + (self.column_2_horizontal_loads_ydir[0] * self.foundation_thickness)
                + (self.column_2_axial_loads[1] * y / 2)
                + self.column_2_moments_ydir[1]
                + (self.column_2_horizontal_loads_ydir[1] * self.foundation_thickness)
                + (self.column_2_axial_loads[2] * y / 2)
                + self.column_2_moments_ydir[2]
                + (self.column_2_horizontal_loads_ydir[2] * self.foundation_thickness)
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

    def minimum_area_required(self):
        """
        Calculates the minimum area required for the foundation without considering imposed moments.

        Returns
        -------
        float
            Minimum area in m2.
        """
        fdn_loads = self.foundation_loads(
            self.foundation_thickness * 1000,
            self.soil_depth_abv_foundation * 1000,
            self.soil_unit_weight,
            self.concrete_unit_weight,
            self.consider_self_weight,
        )
        total_force_Z_direction = sum(
            self.column_1_axial_loads + self.column_2_axial_loads
        )
        total_soil = sum(fdn_loads)
        min_area = total_force_Z_direction / (self.soil_bearing_capacity - total_soil)
        return round(min_area, 3)

    def foundation_geometry_optimizer(self):
        """
        Calculates a foundation geometry suggestion based on the input loads. This is intended to help
        the user reduce the amount of design base pressure by suggesting the best possible geometry.
        The user can choose to accept or reject this suggestion.

        Returns
        -------
        list of float or str
            Suggested column-centre positions in metres, ordered as column 1 x,
            column 2 x, and shared y. Returns an explanatory string if no
            geometry can be found.
        """
        try:
            x = self.foundation_length
            y = self.foundation_width
            step = 0.005
            column_1_length = self.column_1_geometry[0]
            column_1_width = self.column_1_geometry[1]
            column_2_length = self.column_2_geometry[0]
            column_2_width = self.column_2_geometry[1]
            center_spacing = max(
                self.spacing_btwn_columns,
                (column_1_length + column_2_length) / 2 + step,
            )
            col1_pos_xdir = np.arange(
                column_1_length / 2,
                x - center_spacing - column_2_length / 2,
                step,
            )
            col2_pos_xdir = col1_pos_xdir + center_spacing
            col_x1 = col1_pos_xdir.size
            col_x2 = col2_pos_xdir.size
            column_positions = list(map(list, zip(col1_pos_xdir, col2_pos_xdir)))
            min_column_y = max(column_1_width, column_2_width) / 2
            column_positions_ydir = np.arange(min_column_y, y - min_column_y, step)
            col_y = column_positions_ydir.size
            ex_keys = []
            ey_keys = []
            for i, j in zip(range(0, col_x1), range(0, col_x2)):
                fdn_loads = self.foundation_loads(
                    self.foundation_thickness * 1000,
                    self.soil_depth_abv_foundation * 1000,
                    self.soil_unit_weight,
                    self.concrete_unit_weight,
                    self.consider_self_weight,
                )
                total_force_Z_direction = sum(
                    self.column_1_axial_loads + self.column_2_axial_loads
                ) + ((x * y) * (fdn_loads[0] + fdn_loads[1]))
                Mdx = (
                    (x * y * (fdn_loads[0] + fdn_loads[1]) * (x / 2))
                    + (self.column_1_axial_loads[0] * col1_pos_xdir[i])
                    + self.column_1_moments_xdir[0]
                    + (
                        self.column_1_horizontal_loads_xdir[0]
                        * self.foundation_thickness
                    )
                    + (self.column_1_axial_loads[1] * col1_pos_xdir[i])
                    + self.column_1_moments_xdir[1]
                    + (
                        self.column_1_horizontal_loads_xdir[1]
                        * self.foundation_thickness
                    )
                    + (self.column_1_axial_loads[2] * col1_pos_xdir[i])
                    + self.column_1_moments_xdir[2]
                    + (
                        self.column_1_horizontal_loads_xdir[2]
                        * self.foundation_thickness
                    )
                    + (self.column_2_axial_loads[0] * col2_pos_xdir[j])
                    + self.column_2_moments_xdir[0]
                    + (
                        self.column_2_horizontal_loads_xdir[0]
                        * self.foundation_thickness
                    )
                    + (self.column_2_axial_loads[1] * col2_pos_xdir[j])
                    + self.column_2_moments_xdir[1]
                    + (
                        self.column_2_horizontal_loads_xdir[1]
                        * self.foundation_thickness
                    )
                    + (self.column_2_axial_loads[2] * col2_pos_xdir[j])
                    + self.column_2_moments_xdir[2]
                    + (
                        self.column_2_horizontal_loads_xdir[2]
                        * self.foundation_thickness
                    )
                )
                ex = (Mdx / total_force_Z_direction - x / 2) * 1000
                ex_keys.append(ex)
            column_positions_dicts = {
                k: v for (k, v) in zip(ex_keys, column_positions) if k < 0
            }
            new_positions_x = list(
                max(column_positions_dicts.items(), key=operator.itemgetter(1))[1]
            )

            for i in range(0, col_y):
                fdn_loads = self.foundation_loads(
                    self.foundation_thickness * 1000,
                    self.soil_depth_abv_foundation * 1000,
                    self.soil_unit_weight,
                    self.concrete_unit_weight,
                    self.consider_self_weight,
                )
                Mdy = (
                    (x * y * (fdn_loads[0] + fdn_loads[1]) * (y / 2))
                    + (self.column_1_axial_loads[0] * column_positions_ydir[i])
                    + self.column_1_moments_ydir[0]
                    + (
                        self.column_1_horizontal_loads_ydir[0]
                        * self.foundation_thickness
                    )
                    + (self.column_1_axial_loads[1] * column_positions_ydir[i])
                    + self.column_1_moments_ydir[1]
                    + (
                        self.column_1_horizontal_loads_ydir[1]
                        * self.foundation_thickness
                    )
                    + (self.column_1_axial_loads[2] * column_positions_ydir[i])
                    + self.column_1_moments_ydir[2]
                    + (
                        self.column_1_horizontal_loads_ydir[2]
                        * self.foundation_thickness
                    )
                    + (self.column_2_axial_loads[0] * column_positions_ydir[i])
                    + self.column_2_moments_ydir[0]
                    + (
                        self.column_2_horizontal_loads_ydir[0]
                        * self.foundation_thickness
                    )
                    + (self.column_2_axial_loads[1] * column_positions_ydir[i])
                    + self.column_2_moments_ydir[1]
                    + (
                        self.column_2_horizontal_loads_ydir[1]
                        * self.foundation_thickness
                    )
                    + (self.column_2_axial_loads[2] * column_positions_ydir[i])
                    + self.column_2_moments_ydir[2]
                    + (
                        self.column_2_horizontal_loads_ydir[2]
                        * self.foundation_thickness
                    )
                )
                ey = (Mdy / total_force_Z_direction - y / 2) * 1000
                ey_keys.append(ey)
            column_positions_y_dicts = {
                k: v for (k, v) in zip(ey_keys, column_positions_ydir) if k < 0
            }
            new_positions_y = [
                max(column_positions_y_dicts.items(), key=operator.itemgetter(1))[1]
            ]
            new_col_positions = new_positions_x + new_positions_y
            formatted_col_positions = list(np.around(np.array(new_col_positions), 4))
            return formatted_col_positions
        except ValueError:
            foundation_geometry_optimizer_status = (
                "The geometry cannot be optimized by this algorithm."
            )
            return foundation_geometry_optimizer_status

    def plot_optimized_geometry(self, show_plot=True):
        """
        Plots the optimized geometry.

        Parameters
        ----------
        show_plot : bool, default True
            If True the figure is displayed, otherwise it is returned.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The figure when ``show_plot`` is False, otherwise None.
        """
        try:
            col1_pos_xdir = self.foundation_geometry_optimizer()[0]
            col2_pos_xdir = self.foundation_geometry_optimizer()[1]
            col12_pos_ydir = self.foundation_geometry_optimizer()[2]

            fig_plan = go.Figure()
            y = [0, 0, self.foundation_width, self.foundation_width, 0]
            x = [0, self.foundation_length, self.foundation_length, 0, 0]

            x_col_1 = [
                col1_pos_xdir - self.column_1_geometry[0] / 2,
                col1_pos_xdir + self.column_1_geometry[0] / 2,
                col1_pos_xdir + self.column_1_geometry[0] / 2,
                col1_pos_xdir - self.column_1_geometry[0] / 2,
                col1_pos_xdir - self.column_1_geometry[0] / 2,
            ]
            y_col_1 = [
                col12_pos_ydir - self.column_1_geometry[1] / 2,
                col12_pos_ydir - self.column_1_geometry[1] / 2,
                col12_pos_ydir + self.column_1_geometry[1] / 2,
                col12_pos_ydir + self.column_1_geometry[1] / 2,
                col12_pos_ydir - self.column_1_geometry[1] / 2,
            ]
            x_col_2 = [
                col2_pos_xdir - self.column_2_geometry[0] / 2,
                col2_pos_xdir + self.column_2_geometry[0] / 2,
                col2_pos_xdir + self.column_2_geometry[0] / 2,
                col2_pos_xdir - self.column_2_geometry[0] / 2,
                col2_pos_xdir - self.column_2_geometry[0] / 2,
            ]
            y_col_2 = [
                col12_pos_ydir - self.column_2_geometry[1] / 2,
                col12_pos_ydir - self.column_2_geometry[1] / 2,
                col12_pos_ydir + self.column_2_geometry[1] / 2,
                col12_pos_ydir + self.column_2_geometry[1] / 2,
                col12_pos_ydir - self.column_2_geometry[1] / 2,
            ]

            fig_plan.add_trace(
                go.Scatter(
                    x=x,
                    y=y,
                    name="FOOTING",
                    mode="lines",
                    line=dict(color="red", width=3),
                )
            )
            fig_plan.add_trace(
                go.Scatter(
                    x=x_col_1,
                    y=y_col_1,
                    name="COLUMN 1",
                    mode="lines",
                    line=dict(color="purple", width=2),
                )
            )
            fig_plan.add_trace(
                go.Scatter(
                    x=x_col_2,
                    y=y_col_2,
                    name="COLUMN 2",
                    mode="lines",
                    line=dict(color="black", width=2),
                )
            )
            fig_plan.update_layout(
                title_text="FOOTING PLAN", width=500, height=500, showlegend=True
            )
            if show_plot:
                fig_plan.show()
            else:
                return fig_plan
        except ValueError:
            return self.plot_geometry()

    def total_force_X_dir_uls(self):
        """
        Calculates the total force on the foundation in the x direction using the ultimate limit
        state combination of 1.35gk + 1.5qk + 1.5wk.

        Returns
        -------
        float
            sum of permanent,imposed and wind horizontal loads in x direction in kN
        """
        partial_factor_set = [
            self.uls_strength_factor_permanent,
            self.uls_strength_factor_imposed,
            self.uls_strength_factor_imposed,
        ]
        load_sum = [
            sum(loads)
            for loads in zip(
                self.column_1_horizontal_loads_xdir, self.column_2_horizontal_loads_xdir
            )
        ]
        total_loads = np.sum(np.multiply(partial_factor_set, load_sum))
        return total_loads

    def total_force_Y_dir_uls(self):
        """
        Calculates the total force on the foundation in the y direction using the ultimate limit
        state combination of 1.35gk + 1.5qk + 1.5wk.

        Returns
        -------
        float
            sum of permanent,imposed and wind horizontal loads in y direction in kN
        """
        partial_factor_set = [
            self.uls_strength_factor_permanent,
            self.uls_strength_factor_imposed,
            self.uls_strength_factor_imposed,
        ]
        load_sum = [
            sum(loads)
            for loads in zip(
                self.column_1_horizontal_loads_ydir, self.column_2_horizontal_loads_ydir
            )
        ]
        total_loads = np.sum(np.multiply(partial_factor_set, load_sum))
        return total_loads

    def total_force_Z_dir_uls(self):
        """
        Calculates the total axial force at ultimate limit states of 1.35gk + 1.5qk + 1.5wk
        The foundation loads are converted to kN and added to the total axial loads from permanent,
        imposed and wind loads.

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
            self.consider_self_weight,
        )
        foundation_loads = [sum(fdn_loads) * self.area_of_foundation(), 0, 0]
        partial_factor_set = [
            self.uls_strength_factor_permanent,
            self.uls_strength_factor_imposed,
            self.uls_strength_factor_imposed,
        ]
        load_sum = [
            sum(loads)
            for loads in zip(
                self.column_1_axial_loads, self.column_2_axial_loads, foundation_loads
            )
        ]
        total_loads = np.sum(np.multiply(partial_factor_set, load_sum))
        return total_loads

    def total_axial_force_uls(self):
        """
        Calculates the total axial force at ultimate limit states of 1.35gk + 1.5qk + 1.5wk
        The foundation loads are converted to kN and added to the total axial loads from permanent,
        imposed and wind loads for the individual columns.

        Returns
        -------
        list
            Factored axial loads for columns 1 and 2, in kN.
        """
        partial_factor_set = [
            self.uls_strength_factor_permanent,
            self.uls_strength_factor_imposed,
            self.uls_strength_factor_imposed,
        ]
        load_sum_col1 = np.sum(
            np.multiply(partial_factor_set, self.column_1_axial_loads)
        )
        load_sum_col2 = np.sum(
            np.multiply(partial_factor_set, self.column_2_axial_loads)
        )
        return [load_sum_col1, load_sum_col2]

    def total_moments_X_direction_uls(self):
        """
        Calculates the total moments on the foundation in the X direction using the ultimate
        limit state combination.

        Returns
        -------
        float
            Total moments on the foundation in kNm.
        """
        fdn_loads = self.foundation_loads(
            self.foundation_thickness * 1000,
            self.soil_depth_abv_foundation * 1000,
            self.soil_unit_weight,
            self.concrete_unit_weight,
            self.consider_self_weight,
        )
        Mdx_column_1 = (
            self.uls_strength_factor_permanent
            * (
                self.area_of_foundation()
                * (fdn_loads[0] + fdn_loads[1])
                * (self.foundation_length / 2)
            )
            + self.uls_strength_factor_permanent
            * (self.column_1_axial_loads[0] * self.column_1_geometry[2])
            + (self.uls_strength_factor_permanent * self.column_1_moments_xdir[0])
            + self.uls_strength_factor_permanent
            * (self.column_1_horizontal_loads_xdir[0] * self.foundation_thickness)
            + self.uls_strength_factor_imposed
            * (self.column_1_axial_loads[1] * self.column_1_geometry[2])
            + (self.uls_strength_factor_imposed * self.column_1_moments_xdir[1])
            + self.uls_strength_factor_imposed
            * (self.column_1_horizontal_loads_xdir[1] * self.foundation_thickness)
            + self.uls_strength_factor_imposed
            * (self.column_1_axial_loads[2] * self.column_1_geometry[2])
            + (self.uls_strength_factor_imposed * self.column_1_moments_xdir[2])
            + self.uls_strength_factor_imposed
            * (self.column_1_horizontal_loads_xdir[2] * self.foundation_thickness)
        )

        Mdx_column_2 = (
            self.uls_strength_factor_permanent
            * (self.column_2_axial_loads[0] * self.column_2_geometry[2])
            + (self.uls_strength_factor_permanent * self.column_2_moments_xdir[0])
            + self.uls_strength_factor_permanent
            * (self.column_2_horizontal_loads_xdir[0] * self.foundation_thickness)
            + self.uls_strength_factor_imposed
            * (self.column_2_axial_loads[1] * self.column_2_geometry[2])
            + (self.uls_strength_factor_imposed * self.column_2_moments_xdir[1])
            + self.uls_strength_factor_imposed
            * (self.column_2_horizontal_loads_xdir[1] * self.foundation_thickness)
            + self.uls_strength_factor_imposed
            * (self.column_2_axial_loads[2] * self.column_2_geometry[2])
            + (self.uls_strength_factor_imposed * self.column_2_moments_xdir[2])
            + self.uls_strength_factor_imposed
            * (self.column_2_horizontal_loads_xdir[2] * self.foundation_thickness)
        )
        Mdx = Mdx_column_1 + Mdx_column_2
        return round(Mdx, 3)

    def total_moments_Y_direction_uls(self):
        """
        Calculates the total moments on the foundation in the Y direction using the ultimate
        limit state combination.

        Returns
        -------
        float
            Total moments on the foundation in kNm.
        """
        fdn_loads = self.foundation_loads(
            self.foundation_thickness * 1000,
            self.soil_depth_abv_foundation * 1000,
            self.soil_unit_weight,
            self.concrete_unit_weight,
            self.consider_self_weight,
        )
        Mdy_column_1 = (
            self.uls_strength_factor_permanent
            * (
                self.area_of_foundation()
                * (fdn_loads[0] + fdn_loads[1])
                * (self.foundation_width / 2)
            )
            + self.uls_strength_factor_permanent
            * (self.column_1_axial_loads[0] * self.column_1_geometry[3])
            + (self.uls_strength_factor_permanent * self.column_1_moments_ydir[0])
            + self.uls_strength_factor_permanent
            * (self.column_1_horizontal_loads_ydir[0] * self.foundation_thickness)
            + self.uls_strength_factor_imposed
            * (self.column_1_axial_loads[1] * self.column_1_geometry[3])
            + (self.uls_strength_factor_imposed * self.column_1_moments_ydir[1])
            + self.uls_strength_factor_imposed
            * (self.column_1_horizontal_loads_ydir[1] * self.foundation_thickness)
            + self.uls_strength_factor_imposed
            * (self.column_1_axial_loads[2] * self.column_1_geometry[3])
            + (self.uls_strength_factor_imposed * self.column_1_moments_ydir[2])
            + self.uls_strength_factor_imposed
            * (self.column_1_horizontal_loads_ydir[2] * self.foundation_thickness)
        )

        Mdy_column_2 = (
            self.uls_strength_factor_permanent
            * (self.column_2_axial_loads[0] * self.column_2_geometry[3])
            + (self.uls_strength_factor_permanent * self.column_2_moments_ydir[0])
            + self.uls_strength_factor_permanent
            * (self.column_2_horizontal_loads_ydir[0] * self.foundation_thickness)
            + self.uls_strength_factor_imposed
            * (self.column_2_axial_loads[1] * self.column_2_geometry[3])
            + (self.uls_strength_factor_imposed * self.column_2_moments_ydir[1])
            + self.uls_strength_factor_imposed
            * (self.column_2_horizontal_loads_ydir[1] * self.foundation_thickness)
            + self.uls_strength_factor_imposed
            * (self.column_2_axial_loads[2] * self.column_2_geometry[3])
            + (self.uls_strength_factor_imposed * self.column_2_moments_ydir[2])
            + self.uls_strength_factor_imposed
            * (self.column_2_horizontal_loads_ydir[2] * self.foundation_thickness)
        )

        Mdy = Mdy_column_1 + Mdy_column_2
        return round(Mdy, 3)

    def eccentricity_X_direction_uls(self):
        """
        Calculates the foundation eccentricity in the X direction using the ultimate
        limit state combination.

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
        Calculates the foundation eccentricity in the Y direction using the ultimate
        limit state combination.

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
        Calculates the combined footing foundation pressures at the four corners of the foundation
        using the ultimate limit state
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
        Calculates the rate of change of the base pressure at each meter of the foundation
        length using Ultimate Limit State combination.This would be used for analysing the shear
        and bending moment diagram along X direction.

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
        Calculates the rate of change of the base pressure at each meter of the foundation width
        using Ultimate Limit State combination.This would be used for analysing the shear and bending
        moment diagram along Y direction.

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


class CombinedFootingDesign(CombinedFootingAnalysis):
    """
    Auxiliary class that inherits from the CombinedFootingAnalysis class. This class helps to
    design the foundation.The main class should be created before this design class can be called.

    Parameters
    ----------
    CombinedFootingAnalysis : Class
        Class representing the analysis of the combined foundation.

    """

    characteristics_friction_angle = 20

    def __init__(
        self,
        CombinedFootingAnalysis,
        fck: float = 25,
        fyk: float = 460,
        concrete_cover: float = 30,
        bar_diameterX: int = 16,
        bar_diameterY: int = 16,
    ):
        """
        Auxiliary class that initializes a combined footing design.

        Parameters
        ----------
        CombinedFootingAnalysis : Class
            An initialized combined footing analysis object.
        fck : float, default 25
            Characteristic compressive cylinder strength in N/mm2.
            Accepted range of values [16,20,25,30,32,35,37,40,45,55]
        fyk : float, default 460
            Characteristic yield strength of reinforcement in N/mm2
        concrete_cover : float, default 30
            Nominal cover to foundation in mm
        bar_diameterX : int, default 16
            Assumed bar diameter of the foundation in the x direction in mm.
            Accepted range of values [8,10,12,16,20,25,32,40]
        bar_diameterY : int, default 16
            Assumed bar diameter of the foundation in the y direction in mm.
            Accepted range of values [8,10,12,16,20,25,32,40]
        """
        self.CombinedFootingAnalysis = CombinedFootingAnalysis
        self.fck = fck
        self.fyk = fyk
        self.bar_diameterX = bar_diameterX
        self.concrete_cover = concrete_cover
        self.bar_diameterY = bar_diameterY
        self.dx = (
            (self.CombinedFootingAnalysis.foundation_thickness * 1000)
            - concrete_cover
            - (bar_diameterX / 2)
        ) / 1000
        self.dy = (
            (self.CombinedFootingAnalysis.foundation_thickness * 1000)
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

    def __column_torques(self, direction, position):
        """
        Converts the design column moments, plus horizontal load times thickness, to beam torques.

        Parameters
        ----------
        direction : str
            Load direction, "x" or "y".
        position : int
            Index of the column position in the column geometry list, 2 for x and 3 for y.

        Returns
        -------
        list of PointTorque
            One torque for each column.
        """
        base = self.CombinedFootingAnalysis
        factors = [
            base.uls_strength_factor_permanent,
            base.uls_strength_factor_imposed,
            base.uls_strength_factor_imposed,
        ]
        torques = []
        for number in (1, 2):
            moment = np.dot(
                factors, getattr(base, f"column_{number}_moments_{direction}dir")
            ) + base.foundation_thickness * np.dot(
                factors,
                getattr(base, f"column_{number}_horizontal_loads_{direction}dir"),
            )
            geometry = getattr(base, f"column_{number}_geometry")
            # PointTorque is anticlockwise positive, hence the minus sign
            torques.append(PointTorque(-float(moment) * 1000, geometry[position]))
        return torques

    def __loading_diagrams_X_dir(self):
        """
        Creates an analysis model for the foundation that would then be analysed to get the
        design forces along the x direction.

        Returns
        -------
        Object
            foundation loading diagram in the x direction wrapped around the beam
            class of the IndeterminateBeam package.
        """
        foundation = Beam(self.CombinedFootingAnalysis.foundation_length)
        # Column loads, column moments and soil pressure are in equilibrium, so this
        # single support only holds the model and carries no load.
        support_a = Support(
            self.CombinedFootingAnalysis.column_1_geometry[2], (1, 1, 1)
        )
        foundation.add_supports(support_a)
        left_load = (
            self.CombinedFootingAnalysis.base_pressure_rate_of_change_X()[0] * 1000
        )
        right_load = (
            self.CombinedFootingAnalysis.base_pressure_rate_of_change_X()[1] * 1000
        )
        fdn_loads = self.foundation_loads(
            self.CombinedFootingAnalysis.foundation_thickness * 1000,
            self.CombinedFootingAnalysis.soil_depth_abv_foundation * 1000,
            self.CombinedFootingAnalysis.soil_unit_weight,
            self.CombinedFootingAnalysis.concrete_unit_weight,
            self.CombinedFootingAnalysis.consider_self_weight,
        )
        udl = (
            (sum(fdn_loads)) * self.CombinedFootingAnalysis.foundation_width * 1000
        ) * self.CombinedFootingAnalysis.uls_strength_factor_permanent
        p1 = self.CombinedFootingAnalysis.total_axial_force_uls()[0] * 1000
        p2 = self.CombinedFootingAnalysis.total_axial_force_uls()[1] * 1000
        point_load_1 = PointLoad(
            force=p1.item(),
            coord=self.CombinedFootingAnalysis.column_1_geometry[2],
            angle=-90,
        )
        point_load_2 = PointLoad(
            force=p2.item(),
            coord=self.CombinedFootingAnalysis.column_2_geometry[2],
            angle=-90,
        )
        if left_load != right_load:
            foundation_load1 = TrapezoidalLoadV(
                force=(left_load, right_load),
                span=(0, self.CombinedFootingAnalysis.foundation_length),
            )
        else:
            foundation_load1 = DistributedLoadV(
                left_load, span=(0, self.CombinedFootingAnalysis.foundation_length)
            )
        if sum(fdn_loads) != 0.00:
            foundation_load2 = DistributedLoadV(
                -udl, span=(0, self.CombinedFootingAnalysis.foundation_length)
            )
            foundation.add_loads(
                foundation_load1, foundation_load2, point_load_1, point_load_2
            )
        elif sum(fdn_loads) == 0.00:
            foundation.add_loads(foundation_load1, point_load_1, point_load_2)
        foundation.add_loads(*self.__column_torques("x", 2))
        return foundation

    def __loading_diagrams_Y_dir(self):
        """
        Creates an analysis model for the foundation that would then be analysed to get
        the design forces along the y direction.

        Returns
        -------
        Object
            foundation loading diagram in the y direction wrapped around the beam class
            of the IndeterminateBeam package.
        """
        foundation = Beam(self.CombinedFootingAnalysis.foundation_width)
        # Column loads, column moments and soil pressure are in equilibrium, so this
        # single support only holds the model and carries no load.
        support_a = Support(
            self.CombinedFootingAnalysis.column_1_geometry[3], (1, 1, 1)
        )
        foundation.add_supports(support_a)
        left_load = (
            self.CombinedFootingAnalysis.base_pressure_rate_of_change_Y()[0] * 1000
        )
        right_load = (
            self.CombinedFootingAnalysis.base_pressure_rate_of_change_Y()[1] * 1000
        )
        fdn_loads = self.foundation_loads(
            self.CombinedFootingAnalysis.foundation_thickness * 1000,
            self.CombinedFootingAnalysis.soil_depth_abv_foundation * 1000,
            self.CombinedFootingAnalysis.soil_unit_weight,
            self.CombinedFootingAnalysis.concrete_unit_weight,
            self.CombinedFootingAnalysis.consider_self_weight,
        )
        p1 = self.CombinedFootingAnalysis.total_axial_force_uls()[0] * 1000
        p2 = self.CombinedFootingAnalysis.total_axial_force_uls()[1] * 1000
        point_load_1 = PointLoad(
            force=p1.item(),
            coord=self.CombinedFootingAnalysis.column_1_geometry[3],
            angle=-90,
        )
        point_load_2 = PointLoad(
            force=p2.item(),
            coord=self.CombinedFootingAnalysis.column_2_geometry[3],
            angle=-90,
        )
        udl = (
            (sum(fdn_loads)) * self.CombinedFootingAnalysis.foundation_length * 1000
        ) * self.CombinedFootingAnalysis.uls_strength_factor_permanent
        if left_load != right_load:
            foundation_load1 = TrapezoidalLoadV(
                force=(left_load, right_load),
                span=(0, self.CombinedFootingAnalysis.foundation_width),
            )
        else:
            foundation_load1 = DistributedLoadV(
                left_load, span=(0, self.CombinedFootingAnalysis.foundation_width)
            )
        if sum(fdn_loads) != 0.00:
            foundation_load2 = DistributedLoadV(
                -udl, span=(0, self.CombinedFootingAnalysis.foundation_width)
            )
            foundation.add_loads(
                foundation_load1, foundation_load2, point_load_1, point_load_2
            )
        elif sum(fdn_loads) == 0.00:
            foundation.add_loads(foundation_load1, point_load_1, point_load_2)
        foundation.add_loads(*self.__column_torques("y", 3))
        return foundation

    def __analysed_beam(self, direction):
        """
        Returns the analysed beam model, solving it again only when the footing changes.

        Parameters
        ----------
        direction : str
            Direction of the beam model, "X" or "Y".

        Returns
        -------
        Beam
            Analysed beam object of the IndeterminateBeam package.
        """
        base = self.CombinedFootingAnalysis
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
        Shows the load acting on the foundation in the X direction this consists
        of the soil loads and concrete own load acting as a udl over the foundation
        length and a soil pressure acting underneath the foundation along the
        foundation length.

        Parameters
        ----------
        show_plot : bool, default True
            If True the figure is displayed, otherwise it is returned.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The figure when ``show_plot`` is False, otherwise None.
        """
        foundationx = self.__loading_diagrams_X_dir()
        fig = foundationx.plot_beam_diagram()
        fig.layout.title.text = "Foundation schematic (length)"
        fig.layout.xaxis.title.text = "Foundation length"
        if show_plot:
            fig.show()
        else:
            return fig

    def plot_foundation_loading_Y(self, show_plot=True):
        """
        Shows the load acting on the foundation in the Y direction this consists of the soil
        loads and concrete own load acting as a udl over the foundation width and a soil
        pressure acting underneath the foundation along the foundation width.

        Parameters
        ----------
        show_plot : bool, default True
            If True the figure is displayed, otherwise it is returned.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The figure when ``show_plot`` is False, otherwise None.
        """
        foundationy = self.__loading_diagrams_Y_dir()
        fig = foundationy.plot_beam_diagram()
        fig.layout.title.text = "Foundation schematic (width)"
        fig.layout.xaxis.title.text = "Foundation width"
        if show_plot:
            fig.show()
        else:
            return fig

    def plot_bending_moment_X(self, show_plot=True):
        """
        Plots the foundation bending moment diagram along X direction showing the design
        moment at the face of the column.

        Parameters
        ----------
        show_plot : bool, default True
            If True the figure is displayed, otherwise it is returned.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The figure when ``show_plot`` is False, otherwise None.
        """
        foundation = self.__loading_diagrams_X_dir()
        foundation.analyse()
        point_1 = (
            self.CombinedFootingAnalysis.column_1_geometry[2]
            - self.CombinedFootingAnalysis.column_1_geometry[0] / 2
        )
        point_2 = (
            self.CombinedFootingAnalysis.column_1_geometry[2]
            + self.CombinedFootingAnalysis.column_1_geometry[0] / 2
        )
        point_3 = (
            self.CombinedFootingAnalysis.column_2_geometry[2]
            - self.CombinedFootingAnalysis.column_2_geometry[0] / 2
        )
        point_4 = (
            self.CombinedFootingAnalysis.column_2_geometry[2]
            + self.CombinedFootingAnalysis.column_2_geometry[0] / 2
        )
        foundation.add_query_points(point_1, point_2, point_3, point_4)
        fig1 = foundation.plot_bending_moment(reverse_y=True)
        fig1.layout.xaxis.title.text = "Foundation length"
        if show_plot:
            fig1.show()
        else:
            return fig1

    def plot_bending_moment_Y(self, show_plot=True):
        """
        Plot the foundation bending moment diagram along Y direction showing the design moment
        at the face of the column

        Parameters
        ----------
        show_plot : bool, default True
            If True the figure is displayed, otherwise it is returned.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The figure when ``show_plot`` is False, otherwise None.
        """
        foundation = self.__loading_diagrams_Y_dir()
        foundation.analyse()
        column_1_pos_ydir = self.CombinedFootingAnalysis.column_1_geometry[3]
        column_2_pos_ydir = self.CombinedFootingAnalysis.column_2_geometry[3]
        if column_1_pos_ydir == column_2_pos_ydir:
            point_1 = (
                self.CombinedFootingAnalysis.column_1_geometry[3]
                - self.CombinedFootingAnalysis.column_1_geometry[1] / 2
            )
            point_2 = (
                self.CombinedFootingAnalysis.column_1_geometry[3]
                + self.CombinedFootingAnalysis.column_1_geometry[1] / 2
            )
            foundation.add_query_points(point_1, point_2)
        elif column_1_pos_ydir != column_2_pos_ydir:
            point_1 = (
                self.CombinedFootingAnalysis.column_1_geometry[3]
                - self.CombinedFootingAnalysis.column_1_geometry[1] / 2
            )
            point_2 = (
                self.CombinedFootingAnalysis.column_1_geometry[3]
                + self.CombinedFootingAnalysis.column_1_geometry[1] / 2
            )
            point_3 = (
                self.CombinedFootingAnalysis.column_2_geometry[3]
                - self.CombinedFootingAnalysis.column_2_geometry[1] / 2
            )
            point_4 = (
                self.CombinedFootingAnalysis.column_2_geometry[3]
                + self.CombinedFootingAnalysis.column_2_geometry[1] / 2
            )
            foundation.add_query_points(point_1, point_2, point_3, point_4)
        fig2 = foundation.plot_bending_moment(reverse_y=True)
        fig2.layout.xaxis.title.text = "Foundation width"
        if show_plot:
            fig2.show()
        else:
            return fig2

    def plot_shear_force_X(self, show_plot=True):
        """
        Plots the foundation shear force diagram along X direction showing the design
        shear force at a distance 1d from the column face.

        Parameters
        ----------
        show_plot : bool, default True
            If True the figure is displayed, otherwise it is returned.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The figure when ``show_plot`` is False, otherwise None.
        """
        foundation = self.__loading_diagrams_X_dir()
        foundation.analyse()
        x1 = self.CombinedFootingAnalysis.column_1_geometry[2] - (
            self.CombinedFootingAnalysis.column_1_geometry[0] / 2 + self.dx
        )
        x2 = self.CombinedFootingAnalysis.column_1_geometry[2] + (
            self.CombinedFootingAnalysis.column_1_geometry[0] / 2 + self.dx
        )
        x3 = self.CombinedFootingAnalysis.column_2_geometry[2] - (
            self.CombinedFootingAnalysis.column_2_geometry[0] / 2 + self.dx
        )
        x4 = self.CombinedFootingAnalysis.column_2_geometry[2] + (
            self.CombinedFootingAnalysis.column_2_geometry[0] / 2 + self.dx
        )
        query_point_list = [x1, x2, x3, x4]
        filtered_query_point_list = [
            query_point for query_point in query_point_list if query_point > 0
        ]
        foundation.add_query_points(*filtered_query_point_list)
        fig1 = foundation.plot_shear_force()
        fig1.layout.xaxis.title.text = "Foundation length"
        if show_plot:
            fig1.show()
        else:
            return fig1

    def plot_shear_force_Y(self, show_plot=True):
        """
        Plots the foundation shear force diagram along Y direction showing the design
        shear force at a distance 1d from the column face.

        Parameters
        ----------
        show_plot : bool, default True
            If True the figure is displayed, otherwise it is returned.

        Returns
        -------
        plotly.graph_objs.Figure or None
            The figure when ``show_plot`` is False, otherwise None.
        """
        foundation = self.__loading_diagrams_Y_dir()
        foundation.analyse()
        column_1_pos_ydir = self.CombinedFootingAnalysis.column_1_geometry[3]
        column_2_pos_ydir = self.CombinedFootingAnalysis.column_2_geometry[3]
        if column_1_pos_ydir == column_2_pos_ydir:
            y1 = self.CombinedFootingAnalysis.column_1_geometry[3] - (
                self.CombinedFootingAnalysis.column_1_geometry[1] / 2 + self.dy
            )
            y2 = self.CombinedFootingAnalysis.column_1_geometry[3] + (
                self.CombinedFootingAnalysis.column_1_geometry[1] / 2 + self.dy
            )
            query_point_list = [y1, y2]
            filtered_query_point_list = [
                query_point for query_point in query_point_list if query_point > 0
            ]
            foundation.add_query_points(*filtered_query_point_list)
        elif column_1_pos_ydir != column_2_pos_ydir:
            y1 = self.CombinedFootingAnalysis.column_1_geometry[3] - (
                self.CombinedFootingAnalysis.column_1_geometry[1] / 2 + self.dy
            )
            y2 = self.CombinedFootingAnalysis.column_1_geometry[3] + (
                self.CombinedFootingAnalysis.column_1_geometry[1] / 2 + self.dy
            )
            y3 = self.CombinedFootingAnalysis.column_2_geometry[3] - (
                self.CombinedFootingAnalysis.column_2_geometry[1] / 2 + self.dy
            )
            y4 = self.CombinedFootingAnalysis.column_2_geometry[3] + (
                self.CombinedFootingAnalysis.column_2_geometry[1] / 2 + self.dy
            )
            query_point_list = [y1, y2, y3, y4]
            filtered_query_point_list = [
                query_point for query_point in query_point_list if query_point > 0
            ]
            foundation.add_query_points(*filtered_query_point_list)
        fig1 = foundation.plot_shear_force()
        fig1.layout.xaxis.title.text = "Foundation Width"
        if show_plot:
            fig1.show()
        else:
            return fig1

    def get_design_moment_X(self):
        """
        Outputs the design bending moments of the foundation along the x direction at
        the face of the column.

        Returns
        -------
        list of float
            Negative and positive design bending moments in kN m, in that order.
        """
        foundation = self.__analysed_beam("X")
        point_1 = (
            self.CombinedFootingAnalysis.column_1_geometry[2]
            - self.CombinedFootingAnalysis.column_1_geometry[0] / 2
        )
        point_2 = (
            self.CombinedFootingAnalysis.column_1_geometry[2]
            + self.CombinedFootingAnalysis.column_1_geometry[0] / 2
        )
        point_3 = (
            self.CombinedFootingAnalysis.column_2_geometry[2]
            - self.CombinedFootingAnalysis.column_2_geometry[0] / 2
        )
        point_4 = (
            self.CombinedFootingAnalysis.column_2_geometry[2]
            + self.CombinedFootingAnalysis.column_2_geometry[0] / 2
        )
        design_bm_positive = (
            max(foundation.get_bending_moment(*[point_1, point_2, point_3, point_4]))
            / 1000
        )
        design_bm_negative = foundation.get_bending_moment(return_min=True) / 1000
        return [abs(round(bm, 3)) for bm in [design_bm_negative, design_bm_positive]]

    def get_design_moment_Y(self):
        """
        Outputs the design bending moments of the foundation along the y
        direction at the face of the column.

        Returns
        -------
        list of float
            Negative and positive design bending moments in kN m, in that order.
        """
        foundation = self.__analysed_beam("Y")
        column_1_pos_ydir = self.CombinedFootingAnalysis.column_1_geometry[3]
        column_2_pos_ydir = self.CombinedFootingAnalysis.column_2_geometry[3]
        if column_1_pos_ydir == column_2_pos_ydir:
            point_1 = (
                self.CombinedFootingAnalysis.column_1_geometry[3]
                - self.CombinedFootingAnalysis.column_1_geometry[1] / 2
            )
            point_2 = (
                self.CombinedFootingAnalysis.column_1_geometry[3]
                + self.CombinedFootingAnalysis.column_1_geometry[1] / 2
            )
            design_bm_positive = (
                max(foundation.get_bending_moment(*[point_1, point_2])) / 1000
            )
        elif column_1_pos_ydir != column_2_pos_ydir:
            point_1 = (
                self.CombinedFootingAnalysis.column_1_geometry[3]
                - self.CombinedFootingAnalysis.column_1_geometry[1] / 2
            )
            point_2 = (
                self.CombinedFootingAnalysis.column_1_geometry[3]
                + self.CombinedFootingAnalysis.column_1_geometry[1] / 2
            )
            point_3 = (
                self.CombinedFootingAnalysis.column_2_geometry[3]
                - self.CombinedFootingAnalysis.column_2_geometry[1] / 2
            )
            point_4 = (
                self.CombinedFootingAnalysis.column_2_geometry[3]
                + self.CombinedFootingAnalysis.column_2_geometry[1] / 2
            )
            design_bm_positive = (
                max(
                    foundation.get_bending_moment(*[point_1, point_2, point_3, point_4])
                )
                / 1000
            )
        design_bm_negative = foundation.get_bending_moment(return_min=True) / 1000
        return [abs(round(bm, 3)) for bm in [design_bm_negative, design_bm_positive]]

    def get_design_shear_force_X(self):
        """
        Outputs the design shear force of the foundation, at a distance 1D
        from the face of the column along the X direction.

        Returns
        -------
        float
            design shear force in x direction (default unit - kN)
        """
        foundation = self.__analysed_beam("X")
        x1 = self.CombinedFootingAnalysis.column_1_geometry[2] - (
            self.CombinedFootingAnalysis.column_1_geometry[0] / 2 + self.dx
        )
        x2 = self.CombinedFootingAnalysis.column_1_geometry[2] + (
            self.CombinedFootingAnalysis.column_1_geometry[0] / 2 + self.dx
        )
        x3 = self.CombinedFootingAnalysis.column_2_geometry[2] - (
            self.CombinedFootingAnalysis.column_2_geometry[0] / 2 + self.dx
        )
        x4 = self.CombinedFootingAnalysis.column_2_geometry[2] + (
            self.CombinedFootingAnalysis.column_2_geometry[0] / 2 + self.dx
        )
        query_point_list = [x1, x2, x3, x4]
        filtered_query_point_list = [
            query_point for query_point in query_point_list if query_point > 0
        ]
        shearforces = foundation.get_shear_force(*filtered_query_point_list)
        design_sf = [x / 1000 for x in shearforces]
        design_shear_force = [abs(round(x, 3)) for x in design_sf]
        return max(design_shear_force)

    def get_design_shear_force_Y(self):
        """
        Outputs the design shear force of the foundation, at a distance 1D
        from the face of the column along the Y direction.

        Returns
        -------
        float
            design shear force in y direction (default unit - kN)
        """
        foundation = self.__analysed_beam("Y")
        column_1_pos_ydir = self.CombinedFootingAnalysis.column_1_geometry[3]
        column_2_pos_ydir = self.CombinedFootingAnalysis.column_2_geometry[3]
        if column_1_pos_ydir == column_2_pos_ydir:
            y1 = self.CombinedFootingAnalysis.column_1_geometry[3] - (
                self.CombinedFootingAnalysis.column_1_geometry[1] / 2 + self.dy
            )
            y2 = self.CombinedFootingAnalysis.column_1_geometry[3] + (
                self.CombinedFootingAnalysis.column_1_geometry[1] / 2 + self.dy
            )
            query_point_list = [y1, y2]
            filtered_query_point_list = [
                query_point for query_point in query_point_list if query_point > 0
            ]
            shearforces = foundation.get_shear_force(*filtered_query_point_list)
        elif column_1_pos_ydir != column_2_pos_ydir:
            y1 = self.CombinedFootingAnalysis.column_1_geometry[3] - (
                self.CombinedFootingAnalysis.column_1_geometry[1] / 2 + self.dy
            )
            y2 = self.CombinedFootingAnalysis.column_1_geometry[3] + (
                self.CombinedFootingAnalysis.column_1_geometry[1] / 2 + self.dy
            )
            y3 = self.CombinedFootingAnalysis.column_2_geometry[3] - (
                self.CombinedFootingAnalysis.column_2_geometry[1] / 2 + self.dy
            )
            y4 = self.CombinedFootingAnalysis.column_2_geometry[3] + (
                self.CombinedFootingAnalysis.column_2_geometry[1] / 2 + self.dy
            )
            query_point_list = [y1, y2, y3, y4]
            filtered_query_point_list = [
                query_point for query_point in query_point_list if query_point > 0
            ]
            shearforces = foundation.get_shear_force(*filtered_query_point_list)
        design_sfy = [x / 1000 for x in shearforces]
        design_shear_force_y = [abs(round(x, 3)) for x in design_sfy]
        return max(design_shear_force_y)

    def area_of_steel_reqd_X_dir(self):
        """
        Calculates the area of steel required along the x direction of the foundation

        Returns
        -------
        dict
            Required reinforcement area per metre for the top and bottom steel, in
            that order, and compression-reinforcement status.
        """
        Med = np.array(self.get_design_moment_X())
        area_required_per_m = np.ones(2)
        compression_status = None
        for i in np.arange(0, 2, 1):
            area_of_steel_required_calc = bending_reinforcement(
                Med[i],
                self.dx,
                self.fck,
                self.fyk,
                self.CombinedFootingAnalysis.foundation_width * 1000,
            )
            compression_status = (
                compression_status or area_of_steel_required_calc["compression_status"]
            )
            area_of_steel_required_calc = area_of_steel_required_calc["area_of_steel"]

            area_of_steel_required = max(
                area_of_steel_required_calc,
                minimum_steel(
                    self.fck,
                    self.fyk,
                    self.CombinedFootingAnalysis.foundation_width * 1000,
                    self.dx,
                ),
            )
            area_required_per_m[i] = (
                area_of_steel_required / self.CombinedFootingAnalysis.foundation_width
            )
        return {
            "area_required_per_m": area_required_per_m.round(2),
            "compression_status": compression_status,
        }

    def __reinforcement_calculations_X_dir(self):
        """
        Calculates the reinforcements to be provided along the x direction of the foundation

        Returns
        -------
        list of list
            One ``[steel_class, bar_diameter, spacing, provided_area]`` list for
            the top steel, then one for the bottom steel. Diameters and spacing are in mm; area is in mm^2/m.
        """
        # In developing the web front end version of this code there would be a combobox
        # that includes
        # the bar diameters and equivalent reinforcement
        # spacing this would give power to the user to enable the user chose the steel that he
        # founds
        # appropriate tp satisfy the reinforcement requirement
        # but for now i have coded a function to automatically select area of reinforcement based on
        # the area of steel required initially calculated
        as_required = np.array(self.area_of_steel_reqd_X_dir()["area_required_per_m"])
        result = []
        for i in range(0, 2, 1):
            result.append(reinforcement_provision(as_required[i], self.fyk))
        if getattr(self, "_as_override_x", None) is not None:
            result[1][3] = self._as_override_x
        return result

    def reinforcement_prov_flexure_X_dir_TOP(self, area_of_steel_provided=None):
        """
        Calculates the area of steel to be provided along the x direction of the foundation

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Steel area chosen by the user in mm2/m. It is checked against the required area. By
            default bars are selected automatically.

        Returns
        -------
        dict
            Provided reinforcement details and a status message.
        """
        # In developing the web front end version of this code there would be a combobox that
        # includes the bar diameters and equivalent reinforcement
        # spacing this would give power to the user to enable the user chose the steel that
        # he founds appropriate tp satisfy the reinforcement requirement
        # but for now i have coded a function to automatically select area of reinforcement
        # based on the area of steel required initially calculated
        steel_bars = self.__reinforcement_calculations_X_dir()[0]
        steel_label = steel_bars[0]
        bar_dia = steel_bars[1]
        bar_spacing = steel_bars[2]
        area_provided = steel_bars[3]

        user_area = None
        if area_of_steel_provided is not None:
            try:
                user_provided_area = float(area_of_steel_provided)
                area_provided = user_provided_area
                user_area = user_provided_area
            except ValueError:
                print(
                    "Invalid input for user-provided area. Using the default calculated area."
                )

        status = f"Provide {steel_label}{bar_dia} bars spaced at {bar_spacing}mm c/c TOP.The area provided is {area_provided}mm\u00b2/m parallel to the {self.CombinedFootingAnalysis.foundation_length}m side"
        if user_area is not None:
            status = provided_steel_status(
                user_area, self.area_of_steel_reqd_X_dir()["area_required_per_m"][0]
            )
        return {
            "steel_label": steel_label,
            "bar_diameter": bar_dia,
            "bar_spacing": bar_spacing,
            "area_provided": area_provided,
            "status": status,
        }

    def reinforcement_prov_flexure_X_dir_Bottom(self, area_of_steel_provided=None):
        """
        Calculates the area of steel to be provided along the x direction of the foundation

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Steel area chosen by the user in mm2/m. It is checked against the required area and
            used in the shear checks. By default bars are selected automatically.

        Returns
        -------
        dict
            Dictionary containing calculated result values and a status message.
        """
        # In developing the web front end version of this code there would be a combobox that
        # includes the bar diameters and equivalent reinforcement
        # spacing this would give power to the user to enable the user chose the steel that
        # he founds appropriate tp satisfy the reinforcement requirement
        # but for now i have coded a function to automatically select area of reinforcement
        # based on the area of steel required initially calculated
        steel_bars = self.__reinforcement_calculations_X_dir()[1]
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
        status = f"Provide {steel_label}{bar_dia} bars spaced at {bar_spacing}mm c/c BOTTOM.The area provided is {area_provided}mm\u00b2/m parallel to the {self.CombinedFootingAnalysis.foundation_length}m side"
        if user_area is not None:
            status = provided_steel_status(
                user_area, self.area_of_steel_reqd_X_dir()["area_required_per_m"][1]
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
            Required reinforcement area per metre for the top and bottom steel, in
            that order, and compression-reinforcement status.
        """
        Med = np.array(self.get_design_moment_Y())
        area_required_per_m = np.ones(2)
        compression_status = None
        for i in np.arange(0, 2, 1):
            area_of_steel_required_calc = bending_reinforcement(
                Med[i],
                self.dy,
                self.fck,
                self.fyk,
                self.CombinedFootingAnalysis.foundation_length * 1000,
            )
            compression_status = (
                compression_status or area_of_steel_required_calc["compression_status"]
            )
            area_of_steel_required_calc = area_of_steel_required_calc["area_of_steel"]
            area_of_steel_required = max(
                area_of_steel_required_calc,
                minimum_steel(
                    self.fck,
                    self.fyk,
                    self.CombinedFootingAnalysis.foundation_length * 1000,
                    self.dy,
                ),
            )
            area_required_per_m[i] = (
                area_of_steel_required / self.CombinedFootingAnalysis.foundation_length
            )
        return {
            "area_required_per_m": area_required_per_m.round(2),
            "compression_status": compression_status,
        }

    def __reinforcement_calculations_Y_dir(self):
        """
        Calculates the reinforcements to be provided along the y direction of the foundation

        Returns
        -------
        list of list
            One ``[steel_class, bar_diameter, spacing, provided_area]`` list for
            the top steel, then one for the bottom steel. Diameters and spacing are in mm; area is in mm^2/m.
        """
        # In developing the web front end version of this code there would be a
        # combobox that includes the bar diameters and equivalent reinforcement
        # spacing this would give power to the user to enable the user chose
        # the steel that he founds appropriate tp satisfy the reinforcement requirement
        # but for now i have coded a function to automatically select area
        as_required = np.array(self.area_of_steel_reqd_Y_dir()["area_required_per_m"])
        result = []
        for i in range(0, 2, 1):
            result.append(reinforcement_provision(as_required[i], self.fyk))
        if getattr(self, "_as_override_y", None) is not None:
            result[1][3] = self._as_override_y
        return result

    def reinforcement_prov_flexure_Y_dir_Top(self, area_of_steel_provided=None):
        """
        Calculates the area of steel to be provided along the y direction of the foundation

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Steel area chosen by the user in mm2/m. It is checked against the required area. By
            default bars are selected automatically.

        Returns
        -------
        dict
            Dictionary containing calculated result values and a status message.
        """
        # In developing the web front end version of this code there would be a combobox that
        # includes the bar diameters and equivalent reinforcement
        # spacing this would give power to the user to enable the user chose the steel that
        # he founds appropriate tp satisfy the reinforcement requirement
        # but for now i have coded a function to automatically select area of reinforcement
        # based on the area of steel required initially calculated
        steel_bars = self.__reinforcement_calculations_Y_dir()[0]
        steel_label = steel_bars[0]
        bar_dia = steel_bars[1]
        bar_spacing = steel_bars[2]
        area_provided = steel_bars[3]

        user_area = None
        if area_of_steel_provided is not None:
            try:
                user_provided_area = float(area_of_steel_provided)
                area_provided = user_provided_area
                user_area = user_provided_area
            except ValueError:
                print(
                    "Invalid input for user-provided area. Using the default calculated area."
                )

        status = f"Provide {steel_label}{bar_dia} bars spaced at {bar_spacing}mm c/c TOP. The area provided is {area_provided}mm\u00b2/m parallel to the {self.CombinedFootingAnalysis.foundation_width}m side"
        if user_area is not None:
            status = provided_steel_status(
                user_area, self.area_of_steel_reqd_Y_dir()["area_required_per_m"][0]
            )
        return {
            "steel_label": steel_label,
            "bar_diameter": bar_dia,
            "bar_spacing": bar_spacing,
            "area_provided": area_provided,
            "status": status,
        }

    def reinforcement_prov_flexure_Y_dir_Bottom(self, area_of_steel_provided=None):
        """
        Calculates the area of steel to be provided along the y direction of the foundation

        Parameters
        ----------
        area_of_steel_provided : float, optional
            Steel area chosen by the user in mm2/m. It is checked against the required area and
            used in the shear checks. By default bars are selected automatically.

        Returns
        -------
        dict
            Dictionary containing calculated result values and a status message.
        """
        # In developing the web front end version of this code there would be a combobox that
        # includes the bar diameters and equivalent reinforcement
        # spacing this would give power to the user to enable the user chose the steel that
        # he founds appropriate tp satisfy the reinforcement requirement
        # but for now i have coded a function to automatically select area of reinforcement
        # based on the area of steel required initially calculated
        steel_bars = self.__reinforcement_calculations_Y_dir()[1]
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
        status = f"Provide {steel_label}{bar_dia} bars spaced at {bar_spacing}mm c/c Bottom.The area provided is {area_provided}mm\u00b2/m parallel to the {self.CombinedFootingAnalysis.foundation_width}m side"
        if user_area is not None:
            status = provided_steel_status(
                user_area, self.area_of_steel_reqd_Y_dir()["area_required_per_m"][1]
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
        Checks the adequacy of the shear stress at a distance equal to d from the column face
        along the X direction.

        Returns
        -------
        dict
            Dictionary containing calculated result values and a status message.
        """
        design_shear_force = self.get_design_shear_force_X()
        as_prov_bot = self.__reinforcement_calculations_X_dir()[1]
        px = round((as_prov_bot[3]) / (1000 * self.dx * 1000), 5)
        vrd_c = shear_stress_check_1d(self.dx * 1000, px, self.fck)
        Vrd_c = round(
            (
                vrd_c
                * self.CombinedFootingAnalysis.foundation_width
                * 1000
                * self.dx
                * 1000
            )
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
        Checks the adequacy of the shear stress at a distance equal to d from the column
        face along the Y direction.

        Returns
        -------
        dict
            Dictionary containing calculated result values and a status message.
        """
        design_shear_force = self.get_design_shear_force_Y()
        as_prov_top = self.__reinforcement_calculations_Y_dir()[1]
        py = round((as_prov_top[3]) / (1000 * self.dy * 1000), 5)
        vrd_c = shear_stress_check_1d(self.dy * 1000, py, self.fck)
        Vrd_c = (
            vrd_c
            * self.CombinedFootingAnalysis.foundation_length
            * 1000
            * self.dy
            * 1000
        ) / 1000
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
            Punching shear resistance values in N/mm^2, ordered as maximum
            resistance, basic design resistance, and resistance at 1d.
        """
        average_depth = np.average([self.dy, self.dx])
        bottom_reinforcementx = self.__reinforcement_calculations_X_dir()[1]
        top_reinforcementy = self.__reinforcement_calculations_Y_dir()[1]
        px = round((bottom_reinforcementx[3]) / (1000 * self.dx * 1000), 5)
        py = round((top_reinforcementy[3]) / (1000 * self.dy * 1000), 5)
        p1 = min(math.sqrt(px * py), 0.02)
        critical_punching = punching_shear_resistance(self.fck, average_depth, p1)
        return [(round(x, 3)) for x in critical_punching]

    def _column_outline(self, geometry):
        """
        Returns the column faces in footing coordinates.

        Parameters
        ----------
        geometry : list
            Column length, width, x position and y position in m.

        Returns
        -------
        tuple of float
            Column faces (x1, x2, y1, y2) in m.
        """
        length, width, x, y = geometry[:4]
        return (x - length / 2, x + length / 2, y - width / 2, y + width / 2)

    def _perimeter_moduli(self, geometry, a):
        """
        Calculates W1 of the control perimeter.

        Parameters
        ----------
        geometry : list
            Column length, width, x position and y position in m.
        a : float
            Distance from the column face in m.

        Returns
        -------
        tuple of float
            W1 in m^2 for eccentricity in x and in y.
        """
        base = self.CombinedFootingAnalysis
        return punching_perimeter_moduli(
            self._column_outline(geometry),
            a,
            base.foundation_length,
            base.foundation_width,
        )

    def _soil_relief(self, geometry, a):
        """
        Calculates the net soil force within the control perimeter.

        Parameters
        ----------
        geometry : list
            Column length, width, x position and y position in m.
        a : float
            Distance from the column face in m.

        Returns
        -------
        float
            Net upward soil force in kN.
        """
        base = self.CombinedFootingAnalysis
        fdn_loads = self.foundation_loads(
            base.foundation_thickness * 1000,
            base.soil_depth_abv_foundation * 1000,
            base.soil_unit_weight,
            base.concrete_unit_weight,
            base.consider_self_weight,
        )
        return soil_pressure_relief(
            self._column_outline(geometry),
            a,
            base.foundation_length,
            base.foundation_width,
            base.total_force_Z_dir_uls(),
            base.eccentricity_X_direction_uls() / 1000,
            base.eccentricity_Y_direction_uls() / 1000,
            base.uls_strength_factor_permanent * sum(fdn_loads),
        )

    def _punching_critical(self, geometry, axial_loads, moments_x, moments_y):
        """
        Finds the governing control perimeter between 0.25d and 2d, clause 6.4.4(2).

        Parameters
        ----------
        geometry : list
            Column length, width, x position and y position in m.
        axial_loads : list
            Permanent, imposed and wind axial loads in kN.
        moments_x : list
            Permanent, imposed and wind moments in the x direction in kNm.
        moments_y : list
            Permanent, imposed and wind moments in the y direction in kNm.

        Returns
        -------
        dict
            Distance from the column face in m, design stress and resistance in N/mm2, and
            status.
        """
        base = self.CombinedFootingAnalysis
        average_depth = np.average([self.dy, self.dx])
        factors = [
            base.uls_strength_factor_permanent,
            base.uls_strength_factor_imposed,
            base.uls_strength_factor_imposed,
        ]
        vrd_max, vrd_c = self.__punching_shear()[:2]
        results = []
        for a in np.linspace(0.25, 2, 36) * average_depth:
            perimeter = punching_perimeter(
                self._column_outline(geometry),
                a,
                base.foundation_length,
                base.foundation_width,
            )
            if perimeter <= 0:
                continue
            ved = punching_shear_stress(
                np.dot(factors, axial_loads) - self._soil_relief(geometry, a),
                perimeter,
                average_depth,
                a,
                geometry[0],
                geometry[1],
                np.dot(factors, moments_x),
                np.dot(factors, moments_y),
                self.beta,
                self._perimeter_moduli(geometry, a),
            )[0]
            vrd = min(vrd_c * 2 * average_depth / a, vrd_max)
            results.append((ved / vrd, float(a), ved, float(vrd)))
        utilisation, a, ved, vrd = max(results)
        return {
            "distance_from_column_face": round(a, 3),
            "ved_design": ved,
            "punching_shear_resistance": round(vrd, 3),
            "status": "PASS!!!" if utilisation <= 1 else "FAIL!!!",
        }

    def update_punching_shear_stress_factor(self, beta: float = 0):
        """
        Updates the punching shear stress factor as per guidelines in clause 6.4.3(6) of the eurocode 2

        Parameters
        ----------
        beta : float, default 0
            Punching shear stress factor. 0 calculates it from the column moments (Exp. 6.51).
            Any value of 1 or more is used as given, for example 1.15, 1.4 or 1.5 for internal,
            edge and corner columns (Figure 6.21N).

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

    def col_1_punching_shear_column_face(self):
        """
        Calculates the punching shear at the column face and checks its adequacy.

        Returns
        -------
        dict
            Dictionary containing calculated result values and a status message.
        """
        column_perimeter = 2 * (
            self.CombinedFootingAnalysis.column_1_geometry[0]
            + self.CombinedFootingAnalysis.column_1_geometry[1]
        )
        design_punching_shear_force = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_1_axial_loads[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_axial_loads[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_axial_loads[2]
            )
        )
        average_depth = np.average([self.dy, self.dx])
        base = self.CombinedFootingAnalysis
        factors = [
            base.uls_strength_factor_permanent,
            base.uls_strength_factor_imposed,
            base.uls_strength_factor_imposed,
        ]
        punching_shear_stress_value = punching_shear_stress(
            design_punching_shear_force
            - self._soil_relief(self.CombinedFootingAnalysis.column_1_geometry, 0),
            punching_face_perimeter(
                self._column_outline(self.CombinedFootingAnalysis.column_1_geometry),
                base.foundation_length,
                base.foundation_width,
                average_depth,
            ),
            average_depth,
            0,
            self.CombinedFootingAnalysis.column_1_geometry[0],
            self.CombinedFootingAnalysis.column_1_geometry[1],
            np.dot(factors, base.column_1_moments_xdir),
            np.dot(factors, base.column_1_moments_ydir),
            self.beta,
            self._perimeter_moduli(self.CombinedFootingAnalysis.column_1_geometry, 0),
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

    def col_1_punching_shear_check_1d(self):
        """
        Calculates the punching shear at a distance 1d from the face of column 1 and checks its adequacy.

        Returns
        -------
        dict
            Calculated punching resistance values and status. Where the footing
            edge cuts the perimeter, only the part inside the footing is used.
        """
        average_depth = np.average([self.dy, self.dx])
        c1 = self.CombinedFootingAnalysis.column_1_geometry[0]
        c2 = self.CombinedFootingAnalysis.column_1_geometry[1]
        # average_depth = np.average([self.dy,self.dx])
        perimeter_length = punching_perimeter(
            self._column_outline(self.CombinedFootingAnalysis.column_1_geometry),
            average_depth,
            self.CombinedFootingAnalysis.foundation_length,
            self.CombinedFootingAnalysis.foundation_width,
        )
        column_axial_load = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_1_axial_loads[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_axial_loads[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_axial_loads[2]
            )
        )
        design_punching_shear_force = column_axial_load - self._soil_relief(
            self.CombinedFootingAnalysis.column_1_geometry, average_depth
        )
        column_ult_moment_Xdir = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_1_moments_xdir[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_moments_xdir[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_moments_xdir[2]
            )
        )
        column_ult_moment_Ydir = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_1_moments_ydir[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_moments_ydir[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_moments_ydir[2]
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
            self._perimeter_moduli(
                self.CombinedFootingAnalysis.column_1_geometry, average_depth
            ),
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

    def col_1_punching_shear_check_2d(self):
        """
        Calculates the punching shear at a distance 2d from the face of column 1 and checks its adequacy.

        Returns
        -------
        dict
            Calculated punching resistance values and status. Where the footing
            edge cuts the perimeter, only the part inside the footing is used.
        """
        average_depth = 2 * np.average([self.dy, self.dx])
        c1 = self.CombinedFootingAnalysis.column_1_geometry[0]
        c2 = self.CombinedFootingAnalysis.column_1_geometry[1]
        perimeter_length = punching_perimeter(
            self._column_outline(self.CombinedFootingAnalysis.column_1_geometry),
            average_depth,
            self.CombinedFootingAnalysis.foundation_length,
            self.CombinedFootingAnalysis.foundation_width,
        )
        column_axial_load = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_1_axial_loads[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_axial_loads[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_axial_loads[2]
            )
        )
        design_punching_shear_force = column_axial_load - self._soil_relief(
            self.CombinedFootingAnalysis.column_1_geometry, average_depth
        )
        column_ult_moment_Xdir = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_1_moments_xdir[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_moments_xdir[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_moments_xdir[2]
            )
        )
        column_ult_moment_Ydir = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_1_moments_ydir[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_moments_ydir[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_1_moments_ydir[2]
            )
        )
        ved_design = punching_shear_stress(
            design_punching_shear_force,
            perimeter_length,
            np.average([self.dy, self.dx]),
            average_depth,
            c1,
            c2,
            column_ult_moment_Xdir,
            column_ult_moment_Ydir,
            self.beta,
            self._perimeter_moduli(
                self.CombinedFootingAnalysis.column_1_geometry, average_depth
            ),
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

    def col_2_punching_shear_column_face(self):
        """
        Calculates the punching shear at the face of column 2 and checks its adequacy.

        Returns
        -------
        dict
            Dictionary containing calculated result values and a status message.
        """
        column_perimeter = 2 * (
            self.CombinedFootingAnalysis.column_2_geometry[0]
            + self.CombinedFootingAnalysis.column_2_geometry[1]
        )
        design_punching_shear_force = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_2_axial_loads[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_axial_loads[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_axial_loads[2]
            )
        )
        average_depth = np.average([self.dy, self.dx])
        base = self.CombinedFootingAnalysis
        factors = [
            base.uls_strength_factor_permanent,
            base.uls_strength_factor_imposed,
            base.uls_strength_factor_imposed,
        ]
        punching_shear_stress_value = punching_shear_stress(
            design_punching_shear_force
            - self._soil_relief(self.CombinedFootingAnalysis.column_2_geometry, 0),
            punching_face_perimeter(
                self._column_outline(self.CombinedFootingAnalysis.column_2_geometry),
                base.foundation_length,
                base.foundation_width,
                average_depth,
            ),
            average_depth,
            0,
            self.CombinedFootingAnalysis.column_2_geometry[0],
            self.CombinedFootingAnalysis.column_2_geometry[1],
            np.dot(factors, base.column_2_moments_xdir),
            np.dot(factors, base.column_2_moments_ydir),
            self.beta,
            self._perimeter_moduli(self.CombinedFootingAnalysis.column_2_geometry, 0),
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

    def col_2_punching_shear_check_1d(self):
        """
        Calculates the punching shear at a distance 1d from the face of column 2 and checks its adequacy.

        Returns
        -------
        dict
            Calculated punching resistance values and status. Where the footing
            edge cuts the perimeter, only the part inside the footing is used.
        """
        average_depth = np.average([self.dy, self.dx])
        c1 = self.CombinedFootingAnalysis.column_2_geometry[0]
        c2 = self.CombinedFootingAnalysis.column_2_geometry[1]
        perimeter_length = punching_perimeter(
            self._column_outline(self.CombinedFootingAnalysis.column_2_geometry),
            average_depth,
            self.CombinedFootingAnalysis.foundation_length,
            self.CombinedFootingAnalysis.foundation_width,
        )
        column_axial_load = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_2_axial_loads[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_axial_loads[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_axial_loads[2]
            )
        )
        design_punching_shear_force = column_axial_load - self._soil_relief(
            self.CombinedFootingAnalysis.column_2_geometry, average_depth
        )
        column_ult_moment_Xdir = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_2_moments_xdir[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_moments_xdir[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_moments_xdir[2]
            )
        )
        column_ult_moment_Ydir = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_2_moments_ydir[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_moments_ydir[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_moments_ydir[2]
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
            self._perimeter_moduli(
                self.CombinedFootingAnalysis.column_2_geometry, average_depth
            ),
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

    def col_2_punching_shear_check_2d(self):
        """
        Calculates the punching shear at a distance 2d from the face of column 2 and checks its adequacy.

        Returns
        -------
        dict
            Calculated punching resistance values and status. Where the footing
            edge cuts the perimeter, only the part inside the footing is used.
        """
        average_depth = 2 * np.average([self.dy, self.dx])
        c1 = self.CombinedFootingAnalysis.column_2_geometry[0]
        c2 = self.CombinedFootingAnalysis.column_2_geometry[1]
        perimeter_length = punching_perimeter(
            self._column_outline(self.CombinedFootingAnalysis.column_2_geometry),
            average_depth,
            self.CombinedFootingAnalysis.foundation_length,
            self.CombinedFootingAnalysis.foundation_width,
        )
        column_axial_load = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_2_axial_loads[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_axial_loads[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_axial_loads[2]
            )
        )
        design_punching_shear_force = column_axial_load - self._soil_relief(
            self.CombinedFootingAnalysis.column_2_geometry, average_depth
        )
        column_ult_moment_Xdir = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_2_moments_xdir[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_moments_xdir[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_moments_xdir[2]
            )
        )
        column_ult_moment_Ydir = (
            (
                self.CombinedFootingAnalysis.uls_strength_factor_permanent
                * self.CombinedFootingAnalysis.column_2_moments_ydir[0]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_moments_ydir[1]
            )
            + (
                self.CombinedFootingAnalysis.uls_strength_factor_imposed
                * self.CombinedFootingAnalysis.column_2_moments_ydir[2]
            )
        )
        ved_design = punching_shear_stress(
            design_punching_shear_force,
            perimeter_length,
            np.average([self.dy, self.dx]),
            average_depth,
            c1,
            c2,
            column_ult_moment_Xdir,
            column_ult_moment_Ydir,
            self.beta,
            self._perimeter_moduli(
                self.CombinedFootingAnalysis.column_2_geometry, average_depth
            ),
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

    def col_1_punching_shear_check_critical(self):
        """
        Finds the governing control perimeter between 0.25d and 2d of column 1, clause 6.4.4(2).

        Returns
        -------
        dict
            Distance from the column face in m, design stress and resistance in N/mm2, and
            status.
        """
        base = self.CombinedFootingAnalysis
        return self._punching_critical(
            base.column_1_geometry,
            base.column_1_axial_loads,
            base.column_1_moments_xdir,
            base.column_1_moments_ydir,
        )

    def col_2_punching_shear_check_critical(self):
        """
        Finds the governing control perimeter between 0.25d and 2d of column 2, clause 6.4.4(2).

        Returns
        -------
        dict
            Distance from the column face in m, design stress and resistance in N/mm2, and
            status.
        """
        base = self.CombinedFootingAnalysis
        return self._punching_critical(
            base.column_2_geometry,
            base.column_2_axial_loads,
            base.column_2_moments_xdir,
            base.column_2_moments_ydir,
        )


if __name__ == "__main__":
    comb_footing = CombinedFootingAnalysis(
        foundation_length=4600,
        foundation_width=2300,
        soil_bearing_capacity=300,
        spacing_btwn_columns=3000,
    )
    comb_footing.update_column_1_geometry(
        column_length=300, column_width=300, col_pos_xdir=540, col_pos_ydir=1145
    )
    comb_footing.update_column_2_geometry(
        column_length=400, column_width=400, col_pos_xdir=3540, col_pos_ydir=1145
    )
    # Updating column 1 loads
    comb_footing.update_column_1_axial_loads(
        permanent_axial_load=1000, imposed_axial_load=200
    )
    # Updating column 2 loads
    comb_footing.update_column_2_axial_loads(
        permanent_axial_load=1400, imposed_axial_load=300
    )
    # print(comb_footing.total_moments_Y_direction_sls())
    # comb_footing.update_column_1_moments_ydir(0,0,0)
    # comb_footing.update_column_1_moments_xdir(0,0,0)
    # comb_footing.update_column_2_moments_xdir(0,0,0)
    # comb_footing.update_column_2_moments_ydir(0,0,0)
    # print(comb_footing.pad_base_pressures_sls())
    # Update foundation loads
    comb_footing.foundation_loads(
        foundation_thickness=850,
        soil_depth_abv_foundation=0,
        soil_unit_weight=18,
        concrete_unit_weight=24,
        consider_self_weight=False,
    )
    comb_footing_design = CombinedFootingDesign(
        comb_footing,
        fck=30,
        fyk=500,
        concrete_cover=30,
        bar_diameterX=16,
        bar_diameterY=16,
    )
    # print(comb_footing_design.area_of_steel_reqd_X_dir())
    # print(comb_footing_design.area_of_steel_reqd_Y_dir())
    # print(comb_footing_design.reinforcement_prov_flexure_X_dir_TOP())
    # print(comb_footing_design.reinforcement_prov_flexure_X_dir_Bottom())
    print(comb_footing.pad_base_pressures_sls())
