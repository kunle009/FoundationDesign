"""
Default plot style of the library, shared by every foundation type.
"""

import plotly.graph_objects as go

INK, LINE, FILL = "#1f2933", "#1d4e89", "rgba(29,78,137,0.12)"
COLUMN, LOAD = "#9aa5b1", "#b45309"


def _title(title, unit="", columns=()):
    """
    Returns the plot title in the library style.

    Parameters
    ----------
    title : str
        Title of the plot.
    unit : str, default ""
        Unit of the plotted values.
    columns : sequence, default ()
        Shaded columns, mentioned in the title if there are any.

    Returns
    -------
    dict
        Plotly title settings.
    """
    text = f"<b>{title}</b>" + (f" ({unit})" if unit else "")
    if columns:
        text += " · shaded: column" + ("s" if len(columns) > 1 else "")
    return dict(text=text, x=0.02, font=dict(size=14))


def _apply_layout(fig, title, height):
    """
    Applies the fonts, margins and background shared by every plot.

    Parameters
    ----------
    fig : plotly.graph_objs.Figure
        Figure to update.
    title : dict
        Title settings from ``_title``.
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
    Shades the columns over the height of the plot. Overlapping columns are shaded once.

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


def style_plot(fig, title, unit, columns=(), below=False, member="footing"):
    """
    Converts a finished beam plot from newtons to kilonewtons and restyles it.

    Parameters
    ----------
    fig : plotly.graph_objs.Figure
        Bending moment or shear force figure in N.m or N from the IndeterminateBeam package.
    title : str
        Title of the plot.
    unit : str
        Unit shown after conversion, "kN.m" or "kN".
    columns : sequence of (left_face, right_face), default ()
        Column faces in m, shaded on the plot.
    below : bool, default False
        If True positive values are drawn downwards.
    member : str, default "footing"
        Name of the foundation on the distance axis.

    Returns
    -------
    plotly.graph_objs.Figure
        New styled figure. The original figure is not changed.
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
    limits = [low - 0.15 * height, high + 0.15 * height]
    previous, level, inner = None, 0, None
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
            drop = 30
            if side > 0:
                inner = x, y
            elif inner and x - inner[0] < 0.55 * length and (y >= 0) == (inner[1] >= 0):
                # this label faces the one from the column before it, so set it further out
                drop = 66
            tail = dict(ax=70 * side, ay=-drop if (y >= 0) != below else drop)
            # make room for the label beyond the point
            room = (drop + 35) / 240 * height
            if y < 0:
                limits[0] = min(limits[0], y - room)
            else:
                limits[1] = max(limits[1], y + room)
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
        title=f"Distance along {member} (m)",
        showspikes=True,
        hoverformat=".3f",
        spikemode="across",
        spikesnap="cursor",
        spikethickness=1,
        spikecolor=INK,
        range=[xs[0], xs[-1]],
    )
    out.update_yaxes(
        range=limits[::-1] if below else limits,
        zeroline=True,
        zerolinewidth=1.5,
        zerolinecolor=INK,
        nticks=5,
    )
    return out


def plan_plot(
    title,
    length,
    width,
    columns,
    corner_values=None,
    unit="",
    piles=(),
    pile_diameter=0,
    member="footing",
):
    """
    Draws the plan of a footing or pile cap with its columns and piles.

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
        Values shown at the bottom left, top left, bottom right and top right corners.
    unit : str, default ""
        Unit of the corner values.
    piles : sequence of (x, y), default ()
        Pile centres in m, numbered in this order.
    pile_diameter : float, default 0
        Pile diameter in m.
    member : str, default "footing"
        Name of the foundation.

    Returns
    -------
    plotly.graph_objs.Figure
        Plan of the foundation.
    """
    fig = go.Figure()
    shapes = [(member.capitalize(), length / 2, width / 2, length, width), *columns]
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
    radius = pile_diameter / 2
    for number, (x, y) in enumerate(piles, start=1):
        fig.add_shape(
            type="circle",
            x0=x - radius,
            x1=x + radius,
            y0=y - radius,
            y1=y + radius,
            line=dict(color=LINE, width=1.5, dash="dash"),
            fillcolor="rgba(0,0,0,0)",
            opacity=1,
        )
        fig.add_annotation(x=x, y=y, text=str(number), showarrow=False)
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


def loading_plot(beam, title, length, columns=(), piles=(), member="footing"):
    """
    Draws the loads acting on a foundation. The loads are not drawn to a common scale.

    Parameters
    ----------
    beam : indeterminatebeam.Beam
        Beam model with loads in N and m, without the pile reactions.
    title : str
        Title of the plot.
    length : float
        Length of the footing along the plot in m.
    columns : sequence of (left_face, right_face), default ()
        Column faces in m, shaded on the plot.
    piles : sequence of (position, reaction), default ()
        Position in m and reaction in kN of each pile. Tension is negative.
    member : str, default "footing"
        Name of the foundation on the distance axis.

    Returns
    -------
    plotly.graph_objs.Figure
        Loading diagram with values in kN/m, kN and kN.m.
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
    rows = {}
    for x, reaction in piles:
        rows.setdefault(round(x, 3), []).append(reaction)
    for x, reactions in rows.items():
        total = sum(reactions)
        # a pile in compression pushes the cap up, a pile in tension pulls it down
        tail, head = (-0.9, 0) if total >= 0 else (0, -0.9)
        fig.add_annotation(
            x=x,
            y=head,
            ax=x,
            ay=tail,
            axref="x",
            ayref="y",
            text="",
            showarrow=True,
            arrowhead=2,
            arrowwidth=2,
            arrowcolor=LINE,
        )
        count = f"{len(reactions)} pile" + ("s" if len(reactions) > 1 else "")
        fig.add_annotation(
            x=x,
            y=-0.92,
            text=f"<b>{total:.1f} kN</b><br>{count}",
            showarrow=False,
            yanchor="top",
            font=dict(color=LINE),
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
        title=f"Distance along {member} (m)", range=[-0.03 * length, 1.03 * length]
    )
    fig.update_yaxes(visible=False, range=[-1.4, 1.8 if points else 0.9])
    return fig


def _draw_distributed_load(fig, load, length, columns):
    """
    Draws one distributed load, above the footing if it acts downwards and below if upwards.

    Parameters
    ----------
    fig : plotly.graph_objs.Figure
        Figure to update.
    load : indeterminatebeam load
        Uniform or linearly varying load in N/m.
    length : float
        Length of the footing along the plot in m.
    columns : sequence of (left_face, right_face)
        Column faces in m, kept clear of the label of a uniform load.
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
