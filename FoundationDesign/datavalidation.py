"""Module to aid with data validation of inputs"""

import math


def assert_positive_number(n, name):
    """Assert that an input is a finite, nonnegative number."""
    assert_number(n, name)
    if n < 0:
        raise ValueError(f"The value for '{name}' should be >= 0, not {n}")


def assert_strictly_positive_number(n, name):
    """Assert that an input is finite and strictly greater than zero."""
    assert_number(n, name)
    if n <= 0:
        raise ValueError(f"The value for '{name}' should be > 0, not {n}")


def assert_number(n, name):
    """Assert that an input is a number."""
    if type(n) not in [int, float]:
        raise ValueError(
            f"The value for '{name}' should be an integer or a float, not a {type(n)}."
        )
    if type(n) is float and not math.isfinite(n):
        raise ValueError(f"The value for '{name}' should be finite, not {n}.")


def assert_nonnegative_finite_number(n, name):
    """Assert that an input is a finite number greater than or equal to zero."""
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
    """Validate column extents and, when supplied, a positive gap to another column.

    Dimensions, positions, and foundation bounds are in millimetres. The other
    column geometry, when present, is ``(length, width, x_position, y_position)``
    in metres, matching the combined-footing object's stored representation.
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
    """Assert that a sequence has the specified length."""
    if len(l) != num:
        raise ValueError(f"The length of '{name}' should be {num} not {len(l)}.")


def assert_list_contents(l, content, name):
    """Assert that every item in a sequence belongs to the allowed values."""
    for a in l:
        if a not in content:
            raise ValueError(
                f"The variable '{name}', must be a tuple or"
                + f" list containing only items in {content} not {a}."
            )


def assert_contents(var, content, name):
    """Assert that a variable is within a specific subset of available values"""

    var = [var]
    for a in var:
        if a not in content:
            raise ValueError(
                f"The variable '{name}', must only have a"
                + f" value that is specified in {content} not '{a}'."
            )


def assert_input_limit(l, num, name):
    """Assert that a numeric value is greater than or equal to a minimum."""
    if l < num:
        raise ValueError(f"The value of '{name}' should be greater than {num} not {l}.")


def assert_maximum_input_limit(l, num, name):
    """Assert that a numeric value is less than or equal to a maximum."""
    if l > num:
        raise ValueError(f"The value of '{name}' should be less than {num} not {l}.")


def assert_input_range(name, value, range_of_values):
    """Assert that a value is one of the allowed values."""
    if value not in range_of_values:
        raise ValueError(
            f"The value for '{name}' should be in the range of {range_of_values} not {value}mm"
        )
