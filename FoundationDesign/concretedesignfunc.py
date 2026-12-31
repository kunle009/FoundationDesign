import math
import numpy as np


def shear_check_column_face(column_perimeter: float, fck: float, d: float):
    """
    Function to check the shear at column face. This would be used to ascertain
    the suitability of the initial depth assumed.

    Parameters
    ----------
    column_perimeter : float
        The column perimeter in mm
    fck : float
        Characteristic compressive cylinder strength in N/mm2. Accepted range of values [16,20,25,30,32,35,37,40,45,55]
    d : float
        Depth to tension reinforcement in mm

    Returns
    -------
    float
        Maximum shear resistance in kN
    """
    Vrd_max = (0.5 * column_perimeter * d * (0.6 * (1 - fck / 250)) * fck / 1.5) / 1000
    return Vrd_max


def punching_shear_column_face(d: float, fck: float, column_perimeter: float):
    """
    Function to check the shear at column face.

    Parameters
    ----------
    column_perimeter : float
        The column perimeter in mm
    fck : float
        Characteristic compressive cylinder strength in N/mm2. Accepted range of values [16,20,25,30,32,35,37,40,45,55]
    d : float
        Depth to tension reinforcement in mm

    Returns
    -------
    float
        Maximum shear force in N
    """
    vrd_max = 0.2 * (1 - fck / 250) * fck * column_perimeter * d
    return round(vrd_max, 3)


def bending_reinforcement(
    m: float, depth: float, fck: float, fyk: float, length: float
):
    """
    Function to calculate the area of steel required according to eurocode 2.

    Parameters
    ----------
    m : float
        design bending moment in kNm
    depth : float
        Depth to tension reinforcement in m
    fck : float
        Characteristic compressive cylinder strength in N/mm2. Accepted range of values [16,20,25,30,32,35,37,40,45,55]
    fyk : float
        Characteristic yield strength of reinforcement in N/mm2
    length : float
        Length of the element to be designed in mm

    Returns
    -------
    dict
        Area of steel required in mm2, with a status that shows if compression reinforcement is
        required. The status is None if it is not required.

    Raises
    ------
    ValueError
        If the section is too small for the moment (K above 0.283).
    """
    compression_status = None
    depth = depth * 1000
    k = (m * 10**6) / (fck * length * (depth**2.0))
    if k > 0.167:
        compression_status = "Compression Reinforcement required, design out of scope"
    if 0.882 * k > 0.25:
        raise ValueError(
            f"The section is too small for the design moment (K = {k:.3f}). Increase the depth."
        )
    la = 0.5 + math.sqrt(0.25 - (0.882 * k))
    if la >= 0.95:
        la = 0.95
    area_of_steel = (m * 10**6) / (0.87 * fyk * la * depth)
    return {
        "area_of_steel": round(area_of_steel),
        "compression_status": compression_status,
    }


def minimum_steel(fck: float, fyk: float, bt: float, d: float):
    """
    Function to calculate the minimum area of steel required.

    Parameters
    ----------
    fck : float
        Characteristic compressive cylinder strength in N/mm2. Accepted range of values [16,20,25,30,32,35,37,40,45,55]
    fyk : float
        Characteristic yield strength of reinforcement in N/mm2
    bt : float
        width in mm
    d : float
        Depth to tension reinforcement in m

    Returns
    -------
    float
        Minimum area of steel required in mm2
    """
    d = d * 1000
    as_min = (0.078 * (fck ** (2 / 3)) / fyk) * bt * d
    limiting_as = 0.0013 * bt * d
    minimum_as = max(as_min, limiting_as)
    return round(minimum_as, 0)


def maximum_steel(length: float, d: float):
    """
    Function to calculate the maximum area of steel required.

    Parameters
    ----------
    length : float
        Length in m
    d : float
        Depth to tension reinforcement in m

    Returns
    -------
    float
        Maximum area of steel required in m^2, when ``length`` and ``d`` are in m
    """
    max_area = 0.04 * length * d
    return max_area


def shear_stress_check_1d(d: float, px: float, fck: float):
    """
    Function to determine the rectangular section in shear at a distance equivalent to 1d from the column face.

    Parameters
    ----------
    d : float
        Depth to tension reinforcement in mm
    px : float
        Longitudinal reinforcement ratio unitless
    fck : float
        Characteristic compressive cylinder strength in N/mm2. Accepted range of values [16,20,25,30,32,35,37,40,45,55]

    Returns
    -------
    float
        resistance of members without shear reinforcement in MPa
    """
    fck = min(fck, 50)  # UK NA to 3.1.2(2)P
    k = min((1 + math.sqrt(200 / d)), 2)
    p1 = min(px, 0.02)
    vrd_c = max(
        (0.12 * k * ((100 * p1 * fck) ** (1 / 3))), (0.035 * (k**1.5) * (fck**0.5))
    )
    return round(vrd_c, 3)


def column_punching_coefficient_k(column_ratio: float):
    """
    Function to interpolate the values of k for rectangular loaded areas from table 6.1 of the
    Eurocode 2.

    Parameters
    ----------
    column_ratio : float
        Ratio c1 / c2 of the column sides, from 0.5 to 3.

    Returns
    -------
    float
        Coefficient k from Table 6.1.

    Raises
    ------
    ValueError
        If ``column_ratio`` is outside 0.5 to 3.
    """
    x = np.array([0.5, 1, 2, 3])
    y = np.array([0.45, 0.6, 0.7, 0.8])
    if column_ratio < np.min(x) or column_ratio > np.max(x):
        raise ValueError("column_ratio is outside the valid range for interpolation")
    # Linear interpolation using numpy.interp
    k = np.interp(column_ratio, x, y)
    return k


def reinforcement_provision(assteel, fy):
    """
    Function to select the bar diameter and spacing that would provide the area of steel required.

    Parameters
    ----------
    assteel : float
        Area of steel required calculated in mm2/m
    fy : float
        Characteristic yield strength of reinforcement in N/mm2

    Returns
    -------
    list
        The steel class, bar diameter in mm, bar spacing in mm and area of steel provided in mm2/m.

    Raises
    ------
    ValueError
        If ``fy`` is more than 600 N/mm2.
    """
    if fy <= 250:
        t = "R"
    elif fy > 250 and fy <= 410:
        t = "Y"
    elif fy > 410 and fy <= 460:
        t = "T"
    elif fy > 460 and fy <= 600:
        t = "H"
    else:
        raise ValueError(f"fyk should not exceed 600 N/mm2 (EC2 cl. 3.2.2(3)), not {fy}")
    if assteel <= 402:
        rd = "8mm"
        dia = 8.00
    elif assteel > 402 and assteel <= 628:
        rd = "10mm"
        dia = 10.00
    elif assteel > 628 and assteel <= 905:
        rd = "12mm"
        dia = 12.00
    elif assteel > 905 and assteel <= 1610:
        rd = "16mm"
        dia = 16.00
    elif assteel > 1610 and assteel <= 2510:
        rd = "20mm"
        dia = 20.00
    elif assteel > 2510 and assteel <= 3930:
        rd = "25mm"
        dia = 25.00
    elif assteel > 3930 and assteel <= 6430:
        rd = "32mm"
        dia = 32.00
    elif assteel > 6430:
        rd = "40mm"
        dia = 40.00
    area = (math.pi * dia**2) / 4
    v1 = assteel / area
    v = 1000 / v1
    n = int(v / 25) * 25
    if n > 200 and fy <= 250:
        n = 200
    elif n > 250 and fy > 250:
        n = 250
    sv = float(n)
    asteel_provided = round(area * (1000 / sv))
    return [t, rd, sv, asteel_provided]



def provided_steel_status(area_provided: float, area_required: float):
    """
    Function to check if the area of steel provided by the user is enough for the area of steel
    required.

    Parameters
    ----------
    area_provided : float
        Area of steel provided by the user in mm2/m.
    area_required : float
        Area of steel required in mm2/m.

    Returns
    -------
    str
        A message that shows if the area of steel provided passes or fails.
    """
    if area_provided >= area_required:
        return f"The area provided of {area_provided:g}mm\u00b2/m meets the required area of {area_required:g}mm\u00b2/m - PASS!!!"
    return f"The area provided of {area_provided:g}mm\u00b2/m is less than the required area of {area_required:g}mm\u00b2/m - FAIL!!!"


# Punching shear (BS EN 1992-1-1 cl. 6.4 and UK National Annex).
def _punching_region(column: tuple, a: float, bounds: tuple):
    """
    Function to calculate the area around the column up to a distance a from the column face, and
    the first moments of that area. Any part outside the bounds is not included.

    Parameters
    ----------
    column : tuple
        Column outline (x1, x2, y1, y2) in m.
    a : float
        Distance from the column face in m.
    bounds : tuple
        Rectangle (xmin, xmax, ymin, ymax) in m.

    Returns
    -------
    tuple of float
        Area in m^2, then its first moments about the lines x = 0 and y = 0 in m^3.
    """
    x1, x2, y1, y2 = column
    xmin, xmax, ymin, ymax = bounds
    area = moment_x = moment_y = 0.0
    for low, high in ((x1 - a, x1), (x1, x2), (x2, x2 + a)):
        low, high = max(low, xmin), min(high, xmax)
        if high <= low:
            continue
        step = (high - low) / 2000
        x = low + step * (np.arange(2000) + 0.5)
        dx = np.maximum(np.maximum(x1 - x, x - x2), 0.0)
        h = np.sqrt(np.maximum(a**2 - dx**2, 0.0))
        top, bottom = np.minimum(y2 + h, ymax), np.maximum(y1 - h, ymin)
        height = np.maximum(top - bottom, 0.0)
        area += float(np.sum(height) * step)
        moment_x += float(np.sum(height * x) * step)
        moment_y += float(np.sum(height * (top + bottom) / 2) * step)
    return area, moment_x, moment_y


def punching_area(column: tuple, a: float, bounds: tuple):
    """
    Function to calculate the area around the column up to a distance a from the column face,
    including the column itself. Any part outside the bounds is not included.

    Parameters
    ----------
    column : tuple
        Column outline (x1, x2, y1, y2) in m.
    a : float
        Distance from the column face in m.
    bounds : tuple
        Rectangle (xmin, xmax, ymin, ymax) in m.

    Returns
    -------
    float
        Area in m^2.
    """
    return _punching_region(column, a, bounds)[0]


def _perimeter_segments(column: tuple, a: float, length: float, width: float):
    """
    Function to divide the control perimeter into short segments. Only the segments inside the
    footing are returned.

    Parameters
    ----------
    column : tuple
        Column outline (x1, x2, y1, y2) in m.
    a : float
        Distance from the column face in m.
    length : float
        Footing length in m.
    width : float
        Footing width in m.

    Returns
    -------
    tuple of numpy.ndarray
        Midpoints x, midpoints y and lengths of the segments in m.
    """
    x1, x2, y1, y2 = column
    t = np.linspace(0, 1, 4001)
    pieces = [
        (x1 + t * (x2 - x1), np.full_like(t, y1 - a)),
        (np.full_like(t, x2 + a), y1 + t * (y2 - y1)),
        (x1 + t * (x2 - x1), np.full_like(t, y2 + a)),
        (np.full_like(t, x1 - a), y1 + t * (y2 - y1)),
    ]
    for cx, cy, first in ((x2, y1, -0.5), (x2, y2, 0.0), (x1, y2, 0.5), (x1, y1, 1.0)):
        angle = math.pi * (first + 0.5 * t)
        pieces.append((cx + a * np.cos(angle), cy + a * np.sin(angle)))
    segments = []
    for x, y in pieces:
        xm, ym = (x[:-1] + x[1:]) / 2, (y[:-1] + y[1:]) / 2
        inside = (xm > 1e-9) & (xm < length - 1e-9) & (ym > 1e-9) & (ym < width - 1e-9)
        dl = np.hypot(np.diff(x), np.diff(y))
        segments.append((xm[inside], ym[inside], dl[inside]))
    return tuple(np.concatenate(values) for values in zip(*segments))


def punching_perimeter(column: tuple, a: float, length: float, width: float):
    """
    Function to calculate the length of the control perimeter. If the perimeter goes outside the
    footing, only the part inside the footing is counted.

    Parameters
    ----------
    column : tuple
        Column outline (x1, x2, y1, y2) in m.
    a : float
        Distance from the column face in m.
    length : float
        Footing length in m.
    width : float
        Footing width in m.

    Returns
    -------
    float
        Perimeter length in m.
    """
    return float(np.sum(_perimeter_segments(column, a, length, width)[2]))


def punching_perimeter_moduli(column: tuple, a: float, length: float, width: float):
    """
    Function to calculate W1 of the control perimeter according to expression 6.40 of the Eurocode
    2.

    Only the part of the perimeter inside the footing is used, and W1 is taken about the centroid of
    that part. If the whole perimeter is inside the footing, the answer is the same as expression
    6.41.

    Parameters
    ----------
    column : tuple
        Column outline (x1, x2, y1, y2) in m.
    a : float
        Distance from the column face in m.
    length : float
        Footing length in m.
    width : float
        Footing width in m.

    Returns
    -------
    tuple of float
        W1 in m^2 for eccentricity in x and in y.
    """
    x, y, dl = _perimeter_segments(column, a, length, width)
    total = np.sum(dl)
    if total <= 0:
        return 0.0, 0.0
    return tuple(float(np.sum(np.abs(s - np.sum(s * dl) / total) * dl)) for s in (x, y))


def punching_face_perimeter(column: tuple, length: float, width: float, d: float):
    """
    Function to calculate the perimeter u0 at the column face according to clause 6.4.5(3) of the
    Eurocode 2. This covers internal, edge and corner columns.

    Parameters
    ----------
    column : tuple
        Column outline (x1, x2, y1, y2) in m.
    length : float
        Footing length in m.
    width : float
        Footing width in m.
    d : float
        Effective depth in m.

    Returns
    -------
    float
        Perimeter u0 in m.
    """
    x1, x2, y1, y2 = column
    cx, cy = x2 - x1, y2 - y1
    edge_x = x1 <= 1e-9 or x2 >= length - 1e-9
    edge_y = y1 <= 1e-9 or y2 >= width - 1e-9
    if edge_x and edge_y:
        return min(3 * d, cx + cy)
    if edge_x:
        return min(cy + 3 * d, cy + 2 * cx)
    if edge_y:
        return min(cx + 3 * d, cx + 2 * cy)
    return 2 * (cx + cy)


def punching_shear_resistance(fck: float, d: float, rho: float):
    """
    Function to calculate the punching shear resistance according to eurocode 2.

    The resistance at a distance a from the column face is vRd,c * 2d / a, according to expression
    6.50.

    Parameters
    ----------
    fck : float
        Characteristic compressive cylinder strength in N/mm2, limited to 50 (UK NA to
        3.1.2(2)P).
    d : float
        Effective depth in m.
    rho : float
        Longitudinal reinforcement ratio.

    Returns
    -------
    list of float
        The maximum punching shear resistance at the column face, the design punching shear
        resistance vRd,c, and the punching shear resistance at 1d, all in N/mm2.
    """
    fck = min(fck, 50)  # UK NA to 3.1.2(2)P
    vrd_max = 0.5 * 0.6 * (1 - fck / 250) * 0.85 * fck / 1.5
    k = min(1 + math.sqrt(0.2 / d), 2)
    vrd_c = max(
        0.12 * k * (100 * min(rho, 0.02) * fck) ** (1 / 3),
        0.035 * k**1.5 * fck**0.5,
    )
    return [vrd_max, vrd_c, 2 * vrd_c]


def punching_shear_stress(
    shear_force: float,
    perimeter: float,
    d: float,
    a: float,
    column_length: float,
    column_width: float,
    moment_xdir: float = 0,
    moment_ydir: float = 0,
    beta: float = 0,
    moduli: tuple = None,
):
    """
    Function to calculate the design punching shear stress on a control perimeter.

    Parameters
    ----------
    shear_force : float
        Design shear force in kN. The upward soil force or pile reactions inside the perimeter
        should already be removed from it.
    perimeter : float
        Length of the control perimeter in m.
    d : float
        Effective depth in m.
    a : float
        Distance of the control perimeter from the column face in m.
    column_length : float
        Column size in the x direction in m.
    column_width : float
        Column size in the y direction in m.
    moment_xdir : float, default 0
        Design column moment in the x direction in kNm.
    moment_ydir : float, default 0
        Design column moment in the y direction in kNm.
    beta : float, default 0
        Punching shear stress factor. If it is left as 0, it is calculated using expression 6.51,
        and the effect of the moments in the two directions are added together.
    moduli : tuple, optional
        W1 in m2 for the x and y directions, gotten from punching_perimeter_moduli. This should be
        given if part of the perimeter is outside the footing. If it is not given, expression 6.41
        is used, which is for a complete perimeter.

    Returns
    -------
    tuple
        The design punching shear stress in N/mm2 and the value of beta used.
    """
    if perimeter <= 0 or shear_force <= 0:
        return 0.0, 1.0
    if not beta:
        moment_force = 0.0
        for axis, (moment, c1, c2) in enumerate(
            (
                (moment_xdir, column_length, column_width),
                (moment_ydir, column_width, column_length),
            )
        ):
            k = column_punching_coefficient_k(min(max(c1 / c2, 0.5), 3))
            if moduli is None:
                w = c1**2 / 2 + c1 * c2 + 2 * c2 * a + 4 * a**2 + math.pi * a * c1
            else:
                w = moduli[axis]
            moment_force += k * abs(moment) * perimeter / w
        beta = 1 + moment_force / shear_force
    return float(beta * shear_force / (perimeter * d) / 1000), float(beta)


def soil_pressure_relief(
    column: tuple,
    a: float,
    length: float,
    width: float,
    total_force: float,
    ex: float,
    ey: float,
    self_weight: float,
):
    """
    Function to calculate the upward force from the soil inside the control perimeter. This force
    reduces the punching shear force on the footing.

    The assumption here is that the soil pressure varies linearly under the footing (BS EN 1997-1
    clause 6.8), which is the same assumption used for the bending moment and shear force.

    Parameters
    ----------
    column : tuple
        Column outline (x1, x2, y1, y2) in m.
    a : float
        Distance from the column face in m.
    length : float
        Footing length in m.
    width : float
        Footing width in m.
    total_force : float
        Factored vertical force on the base in kN.
    ex : float
        Eccentricity of the base reaction in x in m.
    ey : float
        Eccentricity of the base reaction in y in m.
    self_weight : float
        Factored footing plus soil load in kN/m^2.

    Returns
    -------
    float
        The upward soil force in kN. This is never less than zero.

    Raises
    ------
    ValueError
        If the footing size is not positive or the resultant lies outside the footing.
    """
    if length <= 0 or width <= 0:
        raise ValueError("Footing length and width must be positive")
    if 2 * abs(ex) >= length or 2 * abs(ey) >= width:
        raise ValueError("The resultant lies outside the footing")

    area, moment_x, moment_y = _punching_region(column, a, (0.0, length, 0.0, width))
    # integral of q = F/A * (1 + 12 ex (x - L/2) / L^2 + 12 ey (y - B/2) / B^2)
    soil_force = (
        total_force
        / (length * width)
        * (
            area
            + 12 * ex / length**2 * (moment_x - area * length / 2)
            + 12 * ey / width**2 * (moment_y - area * width / 2)
        )
    )
    return max(float(soil_force - self_weight * area), 0.0)
