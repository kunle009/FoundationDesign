"""Module to aid with data validation of inputs"""

import math


def assert_positive_number(n, name):
    """
    Assert that an input is a positive number. Zero is also accepted.

    Parameters
    ----------
    n : int or float
        Value to check.
    name : str
        Name of the input, used in the error message.

    Raises
    ------
    ValueError
        If the value is not a finite number, or is negative.
    """
    assert_number(n, name)
    if n < 0:
        raise ValueError(f"The value for '{name}' should be >= 0, not {n}")


def assert_strictly_positive_number(n, name):
    """
    Assert that an input is a strictly positive number. Zero is not accepted.

    Parameters
    ----------
    n : int or float
        Value to check.
    name : str
        Name of the input, used in the error message.

    Raises
    ------
    ValueError
        If the value is not a finite number greater than zero.
    """
    assert_number(n, name)
    if n <= 0:
        raise ValueError(f"The value for '{name}' should be > 0, not {n}")


def assert_number(n, name):
    """
    Assert that an input is a finite number.

    Parameters
    ----------
    n : int or float
        Value to check.
    name : str
        Name of the input, used in the error message.

    Raises
    ------
    ValueError
        If the value is not an integer or a finite float.
    """
    if type(n) not in [int, float]:
        raise ValueError(
            f"The value for '{name}' should be an integer or a float, not a {type(n)}."
        )
    if type(n) is float and not math.isfinite(n):
        raise ValueError(f"The value for '{name}' should be finite, not {n}.")


def assert_nonnegative_finite_number(n, name):
    """
    Assert that an input is not a negative number. Zero is accepted.

    Parameters
    ----------
    n : int or float
        Value to check.
    name : str
        Name of the input, used in the error message.

    Raises
    ------
    ValueError
        If the value is not a finite number, or is negative.
    """
    assert_number(n, name)
    if n < 0:
        raise ValueError(f"The value for '{name}' should be finite and >= 0, not {n}.")


def validate_column_footprint(
    column_length,
    column_width,
    col_pos_xdir,
    col_pos_ydir,
    foundation_length,
    foundation_width,
    other_column_geometry=None,
):
    """
    Assert that the whole column is on the foundation. If there is another column, it also checks
    that the two columns do not touch each other.

    Parameters
    ----------
    column_length : float
        Column size along x in mm.
    column_width : float
        Column size along y in mm.
    col_pos_xdir : float
        Column centre position along x in mm.
    col_pos_ydir : float
        Column centre position along y in mm.
    foundation_length : float
        Foundation size along x in mm.
    foundation_width : float
        Foundation size along y in mm.
    other_column_geometry : list, optional
        Length, width, x position and y position of the other column in m.

    Raises
    ------
    ValueError
        If the column is not fully on the foundation or does not leave a gap to the other
        column.
    """
    if not (
        column_length / 2
        <= col_pos_xdir
        <= foundation_length - column_length / 2
    ):
        raise ValueError("The column footprint must fit within the foundation length.")
    if not (
        column_width / 2
        <= col_pos_ydir
        <= foundation_width - column_width / 2
    ):
        raise ValueError("The column footprint must fit within the foundation width.")

    if other_column_geometry:
        other_length, _, other_x_position, _ = other_column_geometry
        candidate_left = col_pos_xdir - column_length / 2
        candidate_right = col_pos_xdir + column_length / 2
        other_left = other_x_position * 1000 - other_length * 500
        other_right = other_x_position * 1000 + other_length * 500
        if not (candidate_right < other_left or other_right < candidate_left):
            raise ValueError(
                "Combined footing column footprints must have a positive gap "
                "along the foundation length."
            )


def assert_length(l, num, name):
    """
    Assert that a tuple or list is of a specific length.

    Parameters
    ----------
    l : sequence
        Sequence to check.
    num : int
        Required length.
    name : str
        Name of the input, used in the error message.

    Raises
    ------
    ValueError
        If the length is different.
    """
    if len(l) != num:
        raise ValueError(f"The length of '{name}' should be {num} not {len(l)}.")


def assert_list_contents(l, content, name):
    """
    Assert that a tuple or list contains only specific items.

    Parameters
    ----------
    l : sequence
        Items to check.
    content : sequence
        Allowed values.
    name : str
        Name of the input, used in the error message.

    Raises
    ------
    ValueError
        If an item is not an allowed value.
    """
    for a in l:
        if a not in content:
            raise ValueError(
                f"The variable '{name}', must be a tuple or"
                + f" list containing only items in {content} not {a}."
            )


def assert_contents(var, content, name):
    """
    Assert that a variable is within a specific subset of available values

    Parameters
    ----------
    var : object
        Value to check.
    content : sequence
        Allowed values.
    name : str
        Name of the input, used in the error message.

    Raises
    ------
    ValueError
        If the value is not an allowed value.
    """

    var = [var]
    for a in var:
        if a not in content:
            raise ValueError(
                f"The variable '{name}', must only have a"
                + f" value that is specified in {content} not '{a}'."
            )


def assert_input_limit(l, num, name):
    """
    Assert that an input is not less than the minimum value.

    Parameters
    ----------
    l : int or float
        Value to check.
    num : int or float
        Minimum allowed value.
    name : str
        Name of the input, used in the error message.

    Raises
    ------
    ValueError
        If the value is below the minimum.
    """
    if l < num:
        raise ValueError(f"The value of '{name}' should be greater than {num} not {l}.")


def assert_maximum_input_limit(l, num, name):
    """
    Assert that an input is not more than the maximum value.

    Parameters
    ----------
    l : int or float
        Value to check.
    num : int or float
        Maximum allowed value.
    name : str
        Name of the input, used in the error message.

    Raises
    ------
    ValueError
        If the value is above the maximum.
    """
    if l > num:
        raise ValueError(f"The value of '{name}' should be less than {num} not {l}.")


def assert_input_range(name, value, range_of_values):
    """
    Assert that a value is one of the allowed values.

    Parameters
    ----------
    name : str
        Name of the input, used in the error message.
    value : int or float
        Value to check.
    range_of_values : sequence
        Allowed values.

    Raises
    ------
    ValueError
        If the value is not an allowed value.
    """
    if value not in range_of_values:
        raise ValueError(
            f"The value for '{name}' should be in the range of {range_of_values} not {value}mm"
        )
