"""Plotly chart builders for the management dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from src.kpi_calculation import build_monthly_kpi_frame
from src.transform_data import MONTH_COLUMNS

GOOD_COLOR = "#15803d"
BAD_COLOR = "#b91c1c"
NEUTRAL_COLOR = "#2457a6"
LABEL_COLOR = "#1e293b"
SOFT_COLORS = ["#2457a6", "#15803d", "#0f766e", "#c2410c", "#7c3aed", "#b45309"]


def build_team_revenue_chart(team_summary: pd.DataFrame) -> go.Figure:
    """Build a horizontal bar chart for team revenue."""

    data = team_summary.sort_values("매출", ascending=True)
    return _build_horizontal_bar_chart(data, label_column="팀명", value_column="매출", title="팀별 매출 비교")


def build_team_operating_profit_chart(team_summary: pd.DataFrame) -> go.Figure:
    """Build a horizontal bar chart for operating or ordinary profit."""

    metric_column = "영업이익" if not team_summary["영업이익"].eq(0).all() else "경상이익"
    data = team_summary.sort_values(metric_column, ascending=True).copy()
    negative_data = data[data[metric_column] < 0]
    non_negative_data = data[data[metric_column] >= 0]
    figure = go.Figure()

    if not negative_data.empty:
        figure.add_trace(
            go.Bar(
                x=negative_data[metric_column],
                y=negative_data["팀명"],
                orientation="h",
                width=_horizontal_bar_width(len(data)),
                marker_color=BAD_COLOR,
                name="적자(음수)",
                showlegend=True,
                hovertemplate="팀명=%{y}<br>금액=%{x:,.0f}원<extra></extra>",
            )
        )

    if not non_negative_data.empty:
        figure.add_trace(
            go.Bar(
                x=non_negative_data[metric_column],
                y=non_negative_data["팀명"],
                orientation="h",
                width=_horizontal_bar_width(len(data)),
                marker_color=GOOD_COLOR,
                name="흑자(양수)",
                showlegend=True,
                hovertemplate="팀명=%{y}<br>금액=%{x:,.0f}원<extra></extra>",
            )
        )

    min_value = float(data[metric_column].min()) if not data.empty else 0.0
    max_value = float(data[metric_column].max()) if not data.empty else 0.0
    padded_min = min_value - (max(abs(min_value), abs(max_value), 1.0) * 0.34)
    padded_max = max_value + (max(abs(min_value), abs(max_value), 1.0) * 0.34)
    axis_range = (min(padded_min, 0.0), max(padded_max, 0.0))
    zero_tick_values = _build_zero_reference_ticks(axis_range)
    figure.update_xaxes(
        title="금액(원)",
        range=list(axis_range),
        tickmode="array",
        tickvals=zero_tick_values,
        ticktext=[_format_axis_tick(value) for value in zero_tick_values],
        zeroline=True,
        zerolinecolor="#94a3b8",
        zerolinewidth=2,
    )
    figure.add_shape(
        type="line",
        x0=0,
        x1=0,
        y0=0,
        y1=1,
        xref="x",
        yref="paper",
        line={"color": "#94a3b8", "width": 2},
        layer="above",
    )
    _add_auto_bar_labels(figure, data, metric_column=metric_column, axis_range=axis_range)
    return _apply_standard_layout(figure, f"팀별 {metric_column} 비교", num_bars=len(data))


def build_monthly_revenue_trend_chart(
    team_monthly: pd.DataFrame,
    selected_month: str | None = None,
) -> go.Figure:
    """Build a monthly revenue line chart."""

    return _build_monthly_line_chart(
        team_monthly,
        metric_name="매출",
        title="월별 매출 추이",
        color=NEUTRAL_COLOR,
        selected_month=selected_month,
    )


def build_monthly_operating_profit_trend_chart(
    team_monthly: pd.DataFrame,
    selected_month: str | None = None,
) -> go.Figure:
    """Build a monthly operating profit or ordinary profit line chart."""

    metric_name = "영업이익"
    available_metrics = set(team_monthly["구분"].unique().tolist())
    if metric_name not in available_metrics and "경상이익" in available_metrics:
        metric_name = "경상이익"
    return _build_monthly_line_chart(
        team_monthly,
        metric_name=metric_name,
        title=f"월별 {metric_name} 추이",
        color=GOOD_COLOR,
        selected_month=selected_month,
    )


def build_team_revenue_contribution_chart(team_summary: pd.DataFrame) -> go.Figure:
    """Build a donut chart for team revenue contribution."""

    data = team_summary[team_summary["매출"] > 0].copy()
    figure = go.Figure(
        go.Pie(
            labels=data["팀명"],
            values=data["매출"],
            hole=0.58,
            marker={"colors": SOFT_COLORS},
            textinfo="label+percent",
            hovertemplate="팀명=%{label}<br>매출=%{value:,.0f}원<br>비중=%{percent}<extra></extra>",
        )
    )
    figure = _apply_standard_layout(figure, "팀별 매출 기여도")
    figure.update_layout(
        legend={
            "orientation": "v",
            "yanchor": "top",
            "y": 0.92,
            "xanchor": "left",
            "x": 1.02,
        },
        margin={"l": 120, "r": 148, "t": 56, "b": 24},
    )
    return figure


def build_target_achievement_chart(target_comparison: pd.DataFrame) -> go.Figure:
    """Build a team target achievement bar chart."""

    data = target_comparison.sort_values("목표달성률", ascending=False).copy()
    percentages = data["목표달성률"].fillna(0) * 100
    colors = [GOOD_COLOR if value >= 100 else BAD_COLOR for value in percentages]
    num_bars = len(data)
    bar_width = 0.26 if num_bars == 1 else 0.38 if num_bars == 2 else None
    bargap = 0.78 if num_bars == 1 else 0.46 if num_bars == 2 else 0.24

    figure = go.Figure(
        go.Bar(
            x=data["팀명"],
            y=percentages,
            width=bar_width,
            marker_color=colors,
            text=[f"{value:.1f}%" for value in percentages],
            textposition="outside",
            hovertemplate="팀명=%{x}<br>달성률=%{y:.1f}%<extra></extra>",
        )
    )
    y_max = float(percentages.max()) if len(percentages) else 0.0
    y_upper = max(y_max * (1.55 if num_bars == 1 else 1.28), 100.0)
    figure.update_yaxes(title="달성률(%)", range=[0, y_upper])
    figure = _apply_standard_layout(figure, "팀별 목표 달성률")
    figure.update_layout(bargap=bargap)
    return figure


def _build_horizontal_bar_chart(
    data: pd.DataFrame,
    *,
    label_column: str,
    value_column: str,
    title: str,
) -> go.Figure:
    figure = go.Figure(
        go.Bar(
            x=data[value_column],
            y=data[label_column],
            orientation="h",
            width=_horizontal_bar_width(len(data)),
            marker_color=NEUTRAL_COLOR,
            text=[_format_compact_currency(value) for value in data[value_column]],
            textposition="outside",
            textangle=0,
            cliponaxis=False,
            constraintext="none",
            hovertemplate="팀명=%{y}<br>금액=%{x:,.0f}원<extra></extra>",
        )
    )
    figure.update_xaxes(
        title="금액(원)",
        zeroline=True,
        zerolinecolor="#94a3b8",
        zerolinewidth=2,
        showline=True,
        linecolor="#94a3b8",
        linewidth=2,
    )
    return _apply_standard_layout(figure, title, num_bars=len(data))


def _build_monthly_line_chart(
    team_monthly: pd.DataFrame,
    *,
    metric_name: str,
    title: str,
    color: str,
    selected_month: str | None = None,
) -> go.Figure:
    monthly = build_monthly_kpi_frame(team_monthly)
    data = monthly[monthly["구분"] == metric_name].copy()
    if data.empty:
        return _build_empty_chart(title)
    data["월"] = pd.Categorical(data["월"], categories=MONTH_COLUMNS, ordered=True)
    data = data.sort_values("월번호")

    figure = go.Figure(
        go.Scatter(
            x=data["월"],
            y=data["값"],
            mode="lines+markers",
            line={"color": color, "width": 3},
            marker={"size": 8},
            fill="tozeroy",
            fillcolor="rgba(36, 87, 166, 0.08)" if color == NEUTRAL_COLOR else "rgba(21, 128, 61, 0.08)",
            hovertemplate="월=%{x}<br>금액=%{y:,.0f}원<extra></extra>",
        )
    )
    figure.update_yaxes(title="금액(원)")
    figure.update_xaxes(title="월")
    if selected_month and selected_month in data["월"].astype(str).tolist():
        selected_value = data.loc[data["월"].astype(str) == selected_month, "값"].iloc[0]
        figure.add_vline(x=selected_month, line_dash="dash", line_color="#94a3b8")
        figure.add_annotation(
            x=selected_month,
            y=selected_value,
            text=f"{selected_month} 선택",
            showarrow=True,
            arrowhead=2,
            bgcolor="white",
            bordercolor="#cbd5e1",
        )
    return _apply_standard_layout(figure, title)


def _build_empty_chart(title: str) -> go.Figure:
    figure = go.Figure()
    figure.add_annotation(
        text="표시할 데이터가 없습니다.",
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font={"size": 14, "color": "#64748b"},
    )
    return _apply_standard_layout(figure, title)


def _apply_standard_layout(figure: go.Figure, title: str, num_bars: int | None = None) -> go.Figure:
    bargap, top_margin, bottom_margin = _horizontal_bar_layout_density(num_bars)
    figure.update_layout(
        title=title,
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin={"l": 120, "r": 88, "t": top_margin, "b": bottom_margin},
        barmode="overlay",
        bargap=bargap,
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
        xaxis={"showgrid": False},
        yaxis={"showgrid": True, "gridcolor": "#e5e7eb", "automargin": True},
    )
    return figure


def _horizontal_bar_width(num_bars: int) -> float | None:
    if num_bars <= 1:
        return 0.18
    if num_bars == 2:
        return 0.24
    if num_bars <= 4:
        return 0.34
    return None


def _horizontal_bar_layout_density(num_bars: int | None) -> tuple[float, int, int]:
    if num_bars == 1:
        return 0.82, 72, 44
    if num_bars == 2:
        return 0.58, 64, 32
    if num_bars and num_bars <= 4:
        return 0.42, 60, 28
    return 0.28, 56, 24


def _add_auto_bar_labels(
    figure: go.Figure,
    data: pd.DataFrame,
    *,
    metric_column: str,
    axis_range: tuple[float, float],
) -> None:
    x_min, x_max = axis_range
    total_span = max(x_max - x_min, 1.0)
    zero_line = 0.0

    for _, row in data.iterrows():
        team_name = row["팀명"]
        value = float(row[metric_column])
        label = _format_compact_currency(value)
        label_span = _estimate_label_span(label, total_span)
        bar_span = abs(value)
        left_space = max(value - x_min, 0.0)
        right_space = max(x_max - value, 0.0)
        inside_space = max(bar_span - (total_span * 0.025), 0.0)
        preferred_outside = "right" if right_space >= left_space else "left"

        if inside_space >= label_span * 1.15:
            placement = _inside_label_position(value, label_span, total_span)
        elif _outside_space(preferred_outside, left_space, right_space) >= label_span * 1.05:
            placement = _outside_label_position(value, preferred_outside, label_span, total_span)
        else:
            fallback_side = "left" if preferred_outside == "right" else "right"
            if _outside_space(fallback_side, left_space, right_space) >= label_span * 0.95:
                placement = _outside_label_position(value, fallback_side, label_span, total_span)
            else:
                placement = _annotation_label_position(value, zero_line, x_min, x_max, label_span, total_span)

        figure.add_annotation(
            x=placement["x"],
            y=team_name,
            text=label,
            showarrow=False,
            xanchor=placement["xanchor"],
            yanchor="middle",
            align=placement["align"],
            font={"size": 12, "color": LABEL_COLOR},
            bgcolor="rgba(255,255,255,0.72)" if placement["mode"] == "annotation" else "rgba(255,255,255,0)",
            borderpad=1 if placement["mode"] == "annotation" else 0,
        )


def _inside_label_position(value: float, label_span: float, total_span: float) -> dict[str, object]:
    inset = max(total_span * 0.018, label_span * 0.18)
    if value >= 0:
        return {
            "mode": "inside",
            "x": value - inset,
            "xanchor": "right",
            "align": "right",
        }
    return {
        "mode": "inside",
        "x": value + inset,
        "xanchor": "left",
        "align": "left",
    }


def _outside_label_position(
    value: float,
    side: str,
    label_span: float,
    total_span: float,
) -> dict[str, object]:
    offset = max(total_span * 0.02, label_span * 0.24)
    if side == "right":
        return {
            "mode": "outside",
            "x": value + offset,
            "xanchor": "left",
            "align": "left",
        }
    return {
        "mode": "outside",
        "x": value - offset,
        "xanchor": "right",
        "align": "right",
    }


def _annotation_label_position(
    value: float,
    zero_line: float,
    x_min: float,
    x_max: float,
    label_span: float,
    total_span: float,
) -> dict[str, object]:
    left_room = max(zero_line - x_min, 0.0)
    right_room = max(x_max - zero_line, 0.0)
    offset = max(total_span * 0.035, label_span * 0.28)
    if right_room >= left_room:
        return {
            "mode": "annotation",
            "x": min(max(value, zero_line) + offset, x_max - total_span * 0.01),
            "xanchor": "left",
            "align": "left",
        }
    return {
        "mode": "annotation",
        "x": max(min(value, zero_line) - offset, x_min + total_span * 0.01),
        "xanchor": "right",
        "align": "right",
    }


def _outside_space(side: str, left_space: float, right_space: float) -> float:
    return right_space if side == "right" else left_space


def _estimate_label_span(label: str, total_span: float) -> float:
    return max(total_span * (0.012 * len(label)), total_span * 0.06)


def _build_zero_reference_ticks(axis_range: tuple[float, float]) -> list[float]:
    x_min, x_max = axis_range
    if x_min >= 0 or x_max <= 0:
        return _dedupe_tick_values([x_min, 0.0, x_max])

    negative_mid = x_min / 2
    positive_mid = x_max / 2
    return _dedupe_tick_values([x_min, negative_mid, 0.0, positive_mid, x_max])


def _format_axis_tick(value: float) -> str:
    if abs(value) < 1:
        return "0"
    return _format_compact_currency(value)


def _dedupe_tick_values(values: list[float]) -> list[float]:
    ordered: list[float] = []
    for value in values:
        if not any(abs(existing - value) < 1 for existing in ordered):
            ordered.append(value)
    return ordered


def _format_currency(value: float) -> str:
    return f"{value:,.0f}원"


def _format_compact_currency(value: float) -> str:
    abs_value = abs(value)
    if abs_value >= 100_000_000:
        return f"{value / 100_000_000:.1f}억원"
    if abs_value >= 10_000:
        return f"{value / 10_000:.0f}만원"
    return f"{value:,.0f}원"
