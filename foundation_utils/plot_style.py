"""
Module that contains the plot style used for all the foundation plots in the library.
"""

import plotly.graph_objects as go

INK, LINE, FILL = "#1f2933", "#1d4e89", "rgba(29,78,137,0.12)"
COLUMN, LOAD = "#9aa5b1", "#b45309"


def _title(title, unit="", columns=()):
    """
    Function to write the title of a plot. The unit is added in brackets, and the title also shows
    if the columns are shaded.

    Parameters
    ----------
    title : str
        Title of the plot.
    unit : str, default ""
        Unit of the plotted values.
    columns : sequence, default ()
        The columns shaded on the plot.

    Returns
    -------
    dict
        The title settings used by plotly.
    """
    text = f"<b>{title}</b>" + (f" ({unit})" if unit else "")
    if columns:
        text += " · shaded: column" + ("s" if len(columns) > 1 else "")
    return dict(text=text, x=0.02, font=dict(size=14))


def _apply_layout(fig, title, height):
    """
    Function to set the font, margins and background of a plot, so that all the plots look the same.

    Parameters
    ----------
    fig : plotly.graph_objs.Figure
        Figure to update.
    title : dict
        The title settings gotten from the _title function.
    height : int
        Height of the figure in pixels.
    """
    fig.update_layout(
        template="simple_white",
        hovermode="x",
        dragmode=False,
        width=700,
        height=height,
        showlegend=False,
        margin=dict(l=70, r=30, t=45, b=50),
        font=dict(family="Arial", size=12, color=INK),
        title=title,
    )


def _shade_columns(fig, columns):
    """
    Function to shade the position of the columns on a plot. If two columns overlap, they are shaded
    as one.

    Parameters
    ----------
    fig : plotly.graph_objs.Figure
        Figure to update.
    columns : sequence of (left_face, right_face)
        Column faces in m.
    """
    merged = []
    for left, right in sorted(columns):
        if merged and left <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], right)
        else:
            merged.append([left, right])
    for left, right in merged:
        fig.add_vrect(
            x0=left, x1=right, fillcolor=COLUMN, opacity=0.25, line_width=0, layer="below"
        )


def style_plot(fig, title, unit, columns=(), below=False):
    """
    Function to change a bending moment or shear force plot from N to kN and apply the plot style of
    the library.

    Parameters
    ----------
    fig : plotly.graph_objs.Figure
        The bending moment (N.m) or shear force (N) plot gotten from the IndeterminateBeam package.
    title : str
        Title of the plot.
    unit : str
        The unit to show on the plot, "kN.m" or "kN".
    columns : sequence of (left_face, right_face), default ()
        Column faces in m, shaded on the plot.
    below : bool, default False
        If True, positive values are drawn downwards.

    Returns
    -------
    plotly.graph_objs.Figure
        A new plot in the style of the library. The original plot is not changed.
    """
    xs = list(fig.data[0].x)
    ys = [None if v is None else v / 1000 for v in fig.data[0].y]
    out = go.Figure(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            fill="tozeroy",
            line=dict(color=LINE, width=2),
            fillcolor=FILL,
            hovertemplate="%{x:.3f} m<br>%{y:.1f} " + unit + "<extra></extra>",
        )
    )
    _shade_columns(out, columns)
    start, length = xs[0], xs[-1] - xs[0]
    centres = [sum(faces) / 2 for faces in columns] or [start + length / 2]
    low, high = min(0, *ys), max(0, *ys)
    height = high - low or 1
    previous, level = None, 0
    for note in sorted(fig.layout.annotations, key=lambda note: note.x):
        x, y = note.x, note.y / 1000
        # labels sit on the outer side of the nearest column
        side = -1 if x < min(centres, key=lambda centre: abs(centre - x)) else 1
        position = (x - start) / length
        near_edge = position < 0.2 if side < 0 else position > 0.8
        if near_edge:
            # no room at the side, so use the empty space across the zero line
            close = previous is not None and x - previous < 0.2 * length
            previous, level = x, (1 - level if close else 0)
            offset = (0.12 + 0.2 * level) * height
            tail = dict(ax=0, ay=-offset if y >= 0 else offset, ayref="y")
        else:
            tail = dict(ax=70 * side, ay=-30 if (y >= 0) != below else 30)
        out.add_shape(
            type="line", x0=x, x1=x, y0=0, y1=y, line=dict(color=INK, width=1, dash="dot")
        )
        out.add_trace(
            go.Scatter(
                x=[x],
                y=[y],
                mode="markers",
                hoverinfo="skip",
                marker=dict(size=9, color="white", line=dict(color=INK, width=2)),
            )
        )
        out.add_annotation(
            x=x,
            y=y,
            text=f"<b>{y:.1f} {unit}</b><br>at {x:.3f} m",
            showarrow=True,
            arrowhead=2,
            arrowwidth=1.2,
            arrowcolor=INK,
            standoff=6,
            bgcolor="white",
            **tail,
        )
    _apply_layout(out, _title(title, unit, columns), 300)
    out.update_xaxes(
        title="Distance along footing (m)",
        showspikes=True,
        hoverformat=".3f",
        spikemode="across",
        spikesnap="cursor",
        spikethickness=1,
        spikecolor=INK,
        range=[xs[0], xs[-1]],
    )
    limits = [low - 0.15 * height, high + 0.15 * height]
    out.update_yaxes(
        range=limits[::-1] if below else limits,
        zeroline=True,
        zerolinewidth=1.5,
        zerolinecolor=INK,
        nticks=5,
    )
    return out


def plan_plot(title, length, width, columns, corner_values=None, unit=""):
    """
    Function to plot the plan of a footing, showing the position of the columns on it.

    Parameters
    ----------
    title : str
        Title of the plot.
    length : float
        Footing length along x in m.
    width : float
        Footing width along y in m.
    columns : sequence of (name, x, y, column_length, column_width)
        Name, centre and size of each column in m.
    corner_values : sequence of float, optional
        The values to show at the bottom left, top left, bottom right and top right corners, for
        example the base pressures.
    unit : str, default ""
        Unit of the corner values.

    Returns
    -------
    plotly.graph_objs.Figure
        Plan of the footing.
    """
    fig = go.Figure()
    shapes = [("Footing", length / 2, width / 2, length, width), *columns]
    for i, (name, x, y, size_x, size_y) in enumerate(shapes):
        left, right = x - size_x / 2, x + size_x / 2
        bottom, top = y - size_y / 2, y + size_y / 2
        fig.add_trace(
            go.Scatter(
                x=[left, right, right, left, left],
                y=[bottom, bottom, top, top, bottom],
                name=name.upper(),
                mode="lines",
                fill="toself",
                line=dict(color=INK if i else LINE, width=1.5 if i else 2),
                fillcolor="rgba(154,165,177,0.5)" if i else FILL,
                hovertemplate="%{x:.3f} m, %{y:.3f} m<extra>" + name + "</extra>",
            )
        )
        if i:
            fig.add_annotation(
                x=x, y=top, text=f"<b>{name}</b>", showarrow=False, yanchor="bottom"
            )
    corners = [(0, 0), (0, width), (length, 0), (length, width)]
    for (x, y), value in zip(corners, corner_values or ()):
        fig.add_trace(
            go.Scatter(
                x=[x],
                y=[y],
                mode="markers",
                hoverinfo="skip",
                marker=dict(size=9, color="white", line=dict(color=INK, width=2)),
            )
        )
        fig.add_annotation(
            x=x,
            y=y,
            text=f"<b>{value:.1f}</b>",
            showarrow=False,
            yshift=16 if y else -16,
        )
    _apply_layout(fig, _title(title, unit), 500)
    fig.update_layout(hovermode="closest")
    margin = 0.12 * max(length, width)
    fig.update_xaxes(title="X (m)", range=[-margin, length + margin], constrain="domain")
    fig.update_yaxes(
        title="Y (m)",
        range=[-margin, width + margin],
        scaleanchor="x",
        constrain="domain",
    )
    return fig


def loading_plot(beam, title, length, columns=()):
    """
    Function to plot the loads acting on a footing. The size of the arrows is only for illustration,
    the loads are not drawn to the same scale.

    Parameters
    ----------
    beam : indeterminatebeam.Beam
        The beam model of the footing. The loads are in N and the lengths are in m.
    title : str
        Title of the plot.
    length : float
        Length of the footing along the plot in m.
    columns : sequence of (left_face, right_face), default ()
        Column faces in m, shaded on the plot.

    Returns
    -------
    plotly.graph_objs.Figure
        The loading diagram, with the values in kN/m, kN and kN.m.
    """
    fig = go.Figure()
    _shade_columns(fig, columns)
    points, moments = {}, {}
    for load in beam._loads:
        if hasattr(load, "span"):
            _draw_distributed_load(fig, load, length, columns)
        elif hasattr(load, "angle"):
            points.setdefault(load.position, []).append(load.force / 1000)
        elif load.force:
            moments[load.position] = moments.get(load.position, 0) + load.force / 1000

    positions = sorted({*points, *moments})
    for i, x in enumerate(positions):
        # labels of columns that are close together are set apart
        anchor = "center"
        if i + 1 < len(positions) and positions[i + 1] - x < 0.25 * length:
            anchor = "right"
        elif i and x - positions[i - 1] < 0.25 * length:
            anchor = "left"
        lines = []
        if x in points:
            lines.append(f"<b>{' + '.join(f'{p:.1f}' for p in points[x])} kN</b>")
        if round(moments.get(x, 0), 3):
            turn = "anticlockwise" if moments[x] > 0 else "clockwise"
            lines.append(f"{abs(moments[x]):.1f} kN.m {turn}")
        if lines:
            fig.add_annotation(
                x=x,
                y=0,
                ax=x,
                ay=1.05,
                axref="x",
                ayref="y",
                text="<br>".join(lines),
                showarrow=True,
                arrowhead=2,
                arrowwidth=2,
                arrowcolor=LOAD,
                font=dict(color=LOAD),
                xanchor=anchor,
                yanchor="bottom",
                bgcolor="white",
            )
    fig.add_trace(
        go.Scatter(
            x=[0, length],
            y=[0, 0],
            mode="lines",
            line=dict(color=INK, width=4),
            hoverinfo="skip",
        )
    )
    _apply_layout(fig, _title(title, columns=columns), 320)
    fig.update_xaxes(
        title="Distance along footing (m)", range=[-0.03 * length, 1.03 * length]
    )
    fig.update_yaxes(visible=False, range=[-1.4, 1.8 if points else 0.9])
    return fig


def _draw_distributed_load(fig, load, length, columns):
    """
    Function to draw a distributed load. Loads acting downwards are drawn above the footing while
    loads acting upwards are drawn below it.

    Parameters
    ----------
    fig : plotly.graph_objs.Figure
        Figure to update.
    load : indeterminatebeam load
        The uniform or trapezoidal load to be drawn in N/m.
    length : float
        Length of the footing along the plot in m.
    columns : sequence of (left_face, right_face)
        Column faces in m. This is used to place the label of a uniform load where it does not touch
        the columns.
    """
    if isinstance(getattr(load, "force", None), tuple):
        start, end = (float(force) / 1000 for force in load.force)
    else:
        # the expression is zero at the end of the span, so read it at the middle
        x = next(iter(load.expr.free_symbols))
        start = end = float(load.expr.subs(x, length / 2)) / 1000
    largest = max(abs(start), abs(end))
    if largest == 0:
        return
    down = start + end < 0
    # downward loads are drawn 0.45 high, soil pressure up to 0.9
    scale = (-0.45 if down else -0.9) / largest
    top = [start * scale, end * scale]
    fig.add_trace(
        go.Scatter(
            x=[0, 0, length, length],
            y=[0, top[0], top[1], 0],
            mode="lines",
            fill="toself",
            line=dict(color=COLUMN if down else LINE, width=1.5),
            fillcolor="rgba(154,165,177,0.25)" if down else FILL,
            hoverinfo="skip",
        )
    )
    for i in range(13):
        position = length * i / 12
        height = top[0] + (top[1] - top[0]) * i / 12
        if abs(height) > 0.12:
            fig.add_annotation(
                x=position,
                y=0,
                ax=position,
                ay=height,
                axref="x",
                ayref="y",
                text="",
                showarrow=True,
                arrowhead=2,
                arrowwidth=1,
                arrowcolor=COLUMN if down else LINE,
            )
    if round(start, 1) == round(end, 1):
        # label the widest clear length between the columns and the footing ends
        edges = [0, *sorted(sum(faces) / 2 for faces in columns), length]
        left, right = max(zip(edges, edges[1:]), key=lambda gap: gap[1] - gap[0])
        labels = [((left + right) / 2, top[0], start, "center")]
    else:
        labels = [(0, top[0], start, "left"), (length, top[1], end, "right")]
    for position, height, value, anchor in labels:
        fig.add_annotation(
            x=position,
            y=height,
            text=f"<b>{abs(value) if down else value:.1f} kN/m</b>",
            showarrow=False,
            xanchor=anchor,
            yanchor="bottom" if down else "top",
            # keep the label of a sloping load clear of its edge
            yshift=0 if anchor == "center" else -6,
        )
