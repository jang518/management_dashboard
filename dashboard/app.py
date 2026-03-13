"""Dash application entry point for the management dashboard."""

from __future__ import annotations

from pathlib import Path
from datetime import date
import sys
from typing import Any

import pandas as pd
from dash import Dash, Input, Output, dash_table, dcc, html

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from src.charts import (
    build_monthly_operating_profit_trend_chart,
    build_monthly_revenue_trend_chart,
    build_target_achievement_chart,
    build_team_operating_profit_chart,
    build_team_revenue_chart,
    build_team_revenue_contribution_chart,
)
from src.kpi_calculation import calculate_kpis
from src.load_data import DEFAULT_EXCEL_PATH, load_workbook_sheets
from src.transform_data import (
    MONTH_COLUMNS,
    build_filter_options,
    build_target_comparison,
    build_team_metric_summary_from_monthly,
    normalize_workbook,
)


def load_dashboard_context() -> dict[str, Any]:
    """Load and normalize the workbook once for app-level reuse."""

    workbook = load_workbook_sheets(DEFAULT_EXCEL_PATH)
    normalized_workbook = normalize_workbook(workbook)
    filter_options = build_filter_options(normalized_workbook)
    return {
        "workbook": normalized_workbook,
        "filter_options": filter_options,
    }


APP_CONTEXT = load_dashboard_context()
CURRENT_DATE = date.today()
CURRENT_MONTH_NUMBER = min(CURRENT_DATE.month, len(MONTH_COLUMNS))
CURRENT_MONTH_LABEL = MONTH_COLUMNS[CURRENT_MONTH_NUMBER - 1]
KPI_META = {
    "총매출": {"kind": "currency", "description": "기준: 팀별실적 시트 매출 누적"},
    "매출이익": {"kind": "currency", "description": "매출 - 매입"},
    "영업이익": {"kind": "currency", "description": "영업이익 우선, 없으면 경상이익 사용"},
    "목표달성률": {"kind": "percent", "description": "실제 매출 / 연간 목표"},
    "매출이익률": {"kind": "percent", "description": "매출이익 / 매출"},
    "영업이익률": {"kind": "percent", "description": "영업이익 / 매출"},
    "비용률": {"kind": "percent", "description": "(직접 비용 + 간접 비용) / 매출"},
    "전월 대비 증감률": {"kind": "percent", "description": "선택 기준월과 직전월 비교"},
}
CHART_META = {
    "팀별 매출 비교": "기준: 팀별실적 시트 매출 컬럼 누적",
    "팀별 영업이익/경상이익 비교": "기준: 영업이익 우선, 없으면 경상이익 사용",
    "월별 매출 추이": "계산: 월 컬럼 합산 기준",
    "월별 영업이익 추이": "기준: 월별 영업이익 우선, 없으면 경상이익 합산",
    "팀별 매출 기여도": "계산: 팀 매출 / 전체 팀 매출",
    "팀별 목표 달성률": "계산: 실제 매출 / 목표",
}


def create_app() -> Dash:
    """Create and configure the Dash app instance."""

    app = Dash(__name__, assets_folder=str(PROJECT_ROOT / "static"))
    initial_state = build_dashboard_state()

    app.layout = html.Div(
        className="dashboard-shell",
        children=[
            html.Header(
                className="dashboard-header",
                children=[
                    html.Div(
                        className="hero-copy",
                        children=[
                            html.P("경영 대시보드", className="eyebrow"),
                            html.H1("Excel 기반 경영 대시보드", className="page-title"),
                            html.P(
                                f"기본 데이터 경로: {DEFAULT_EXCEL_PATH}",
                                className="page-description",
                            ),
                            html.P(id="filter-summary", className="filter-summary", children=initial_state["summary_text"]),
                            html.P(id="progress-summary", className="progress-summary", children=initial_state["progress_text"]),
                        ],
                    ),
                    html.Div(
                        className="filter-panel",
                        children=[
                            html.Div(
                                className="filter-field",
                                children=[
                                    html.Label("연도", htmlFor="year-filter"),
                                    dcc.Dropdown(
                                        id="year-filter",
                                        options=APP_CONTEXT["filter_options"]["year"],
                                        value="2026",
                                        clearable=False,
                                    ),
                                ],
                            ),
                            html.Div(
                                className="filter-field",
                                children=[
                                    html.Label("팀", htmlFor="team-filter"),
                                    dcc.Dropdown(
                                        id="team-filter",
                                        options=APP_CONTEXT["filter_options"]["team"],
                                        placeholder="전체 팀",
                                        value=None,
                                        clearable=True,
                                    ),
                                ],
                            ),
                            html.Div(
                                className="filter-field",
                                children=[
                                    html.Label("월", htmlFor="month-filter"),
                                    dcc.Dropdown(
                                        id="month-filter",
                                        options=APP_CONTEXT["filter_options"]["month"],
                                        placeholder="전체 월",
                                        value=None,
                                        clearable=True,
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            html.Section(id="kpi-grid-top", className="kpi-grid", children=initial_state["top_kpis"]),
            html.Section(id="kpi-grid-bottom", className="kpi-grid", children=initial_state["bottom_kpis"]),
            html.Section(
                className="chart-grid chart-grid-two",
                children=[
                    _build_chart_card(
                        "팀별 매출 비교",
                        "team-revenue-chart",
                        initial_state["team_revenue_figure"],
                    ),
                    _build_chart_card(
                        "팀별 영업이익/경상이익 비교",
                        "team-operating-profit-chart",
                        initial_state["team_operating_profit_figure"],
                    ),
                    _build_chart_card(
                        "월별 매출 추이",
                        "monthly-revenue-chart",
                        initial_state["monthly_revenue_figure"],
                    ),
                    _build_chart_card(
                        "월별 영업이익 추이",
                        "monthly-operating-profit-chart",
                        initial_state["monthly_operating_profit_figure"],
                    ),
                    _build_chart_card(
                        "팀별 매출 기여도",
                        "team-revenue-contribution-chart",
                        initial_state["team_revenue_contribution_figure"],
                    ),
                    _build_chart_card(
                        "팀별 목표 달성률",
                        "target-achievement-chart",
                        initial_state["target_achievement_figure"],
                    ),
                ],
            ),
            html.Section(
                className="table-card",
                children=[
                    html.Div(
                        className="section-heading",
                        children=[
                            html.H2("팀 상세 테이블"),
                            html.P("팀별실적과 목표 시트를 기준으로 정리한 상세 수치입니다."),
                        ],
                    ),
                    dash_table.DataTable(
                        id="team-detail-table",
                        columns=initial_state["table_columns"],
                        data=initial_state["table_data"],
                        page_size=10,
                        style_table={"overflowX": "auto"},
                        style_cell={"padding": "10px 12px", "textAlign": "right"},
                        style_header={"fontWeight": "700", "backgroundColor": "#edf4ff"},
                        style_data_conditional=[
                            {"if": {"column_id": "팀명"}, "textAlign": "left"},
                            {
                                "if": {"column_id": "진행률"},
                                "color": "#15803d",
                            },
                        ],
                    ),
                ],
            ),
        ],
    )

    register_callbacks(app)
    return app


def register_callbacks(app: Dash) -> None:
    """Register filter-driven dashboard callbacks."""

    @app.callback(
        Output("filter-summary", "children"),
        Output("progress-summary", "children"),
        Output("kpi-grid-top", "children"),
        Output("kpi-grid-bottom", "children"),
        Output("team-revenue-chart", "figure"),
        Output("team-operating-profit-chart", "figure"),
        Output("monthly-revenue-chart", "figure"),
        Output("monthly-operating-profit-chart", "figure"),
        Output("team-revenue-contribution-chart", "figure"),
        Output("target-achievement-chart", "figure"),
        Output("team-detail-table", "columns"),
        Output("team-detail-table", "data"),
        Input("year-filter", "value"),
        Input("team-filter", "value"),
        Input("month-filter", "value"),
    )
    def update_dashboard(year_value: str | None, team_value: str | None, month_value: str | None):
        _ = year_value
        state = build_dashboard_state(team_value=team_value, month_value=month_value)
        return (
            state["summary_text"],
            state["progress_text"],
            state["top_kpis"],
            state["bottom_kpis"],
            state["team_revenue_figure"],
            state["team_operating_profit_figure"],
            state["monthly_revenue_figure"],
            state["monthly_operating_profit_figure"],
            state["team_revenue_contribution_figure"],
            state["target_achievement_figure"],
            state["table_columns"],
            state["table_data"],
        )


def build_dashboard_state(
    *,
    team_value: str | None = None,
    month_value: str | None = None,
) -> dict[str, Any]:
    """Build the rendered dashboard state for a given filter selection."""

    datasets = _filter_datasets(team_value=team_value, month_value=month_value)
    kpis = calculate_kpis(datasets["kpi_workbook"])
    table_frame = _build_table_frame(datasets["display_team_summary"], datasets["display_target_comparison"])

    return {
        "summary_text": _build_summary_text(team_value, month_value),
        "progress_text": _build_progress_text(datasets["display_target_comparison"], team_value),
        "top_kpis": [
            _build_kpi_card("총매출", kpis["total_revenue"], tone="neutral"),
            _build_kpi_card("매출이익", kpis["gross_profit"], tone="good"),
            _build_kpi_card("영업이익", kpis["operating_profit"], tone=_profit_tone(kpis["operating_profit"])),
            _build_kpi_card(
                "목표달성률",
                kpis["target_achievement_pct"],
                tone=_target_tone(kpis["target_achievement_pct"]),
            ),
        ],
        "bottom_kpis": [
            _build_kpi_card("매출이익률", kpis["gross_margin"], tone=_margin_tone(kpis["gross_margin"])),
            _build_kpi_card(
                "영업이익률",
                kpis["operating_margin"],
                tone=_margin_tone(kpis["operating_margin"]),
            ),
            _build_kpi_card("비용률", kpis["expense_ratio"], tone=_expense_tone(kpis["expense_ratio"])),
            _build_kpi_card("전월 대비 증감률", kpis["mom_growth"], tone=_profit_tone(kpis["mom_growth"])),
        ],
        "team_revenue_figure": build_team_revenue_chart(datasets["display_team_summary"]),
        "team_operating_profit_figure": build_team_operating_profit_chart(datasets["display_team_summary"]),
        "monthly_revenue_figure": build_monthly_revenue_trend_chart(
            datasets["display_team_monthly"],
            selected_month=month_value,
        ),
        "monthly_operating_profit_figure": build_monthly_operating_profit_trend_chart(
            datasets["display_team_monthly"],
            selected_month=month_value,
        ),
        "team_revenue_contribution_figure": build_team_revenue_contribution_chart(datasets["display_team_summary"]),
        "target_achievement_figure": build_target_achievement_chart(datasets["display_target_comparison"]),
        "table_columns": _build_table_columns(table_frame, month_value),
        "table_data": _build_table_data(table_frame, month_value),
    }


def _filter_datasets(*, team_value: str | None, month_value: str | None) -> dict[str, pd.DataFrame | dict[str, object]]:
    workbook = APP_CONTEXT["workbook"]
    team_monthly = workbook["team_monthly"].copy()
    target_summary = workbook["target_summary"].copy()

    if team_value:
        team_monthly = team_monthly[team_monthly["팀명"] == team_value].copy()
        target_summary = target_summary[target_summary["팀명"].apply(lambda value: _target_matches_team(value, team_value))].copy()

    effective_month_number = MONTH_COLUMNS.index(month_value) + 1 if month_value else CURRENT_MONTH_NUMBER
    kpi_team_monthly = team_monthly.copy()
    kpi_team_monthly = kpi_team_monthly[kpi_team_monthly["월번호"] <= effective_month_number].copy()

    if kpi_team_monthly.empty:
        display_team_summary = _empty_team_summary()
    else:
        display_team_summary = build_team_metric_summary_from_monthly(
            kpi_team_monthly,
            up_to_month_number=effective_month_number,
        )

    target_comparison = build_target_comparison(display_team_summary, target_summary) if not target_summary.empty else _empty_target_comparison()

    kpi_workbook = {
        "team_summary": display_team_summary,
        "team_monthly": kpi_team_monthly,
        "target_comparison": target_comparison,
    }
    return {
        "display_team_summary": display_team_summary,
        "display_team_monthly": team_monthly,
        "display_target_comparison": target_comparison,
        "kpi_workbook": kpi_workbook,
    }


def _build_summary_text(team_value: str | None, month_value: str | None) -> str:
    team_text = team_value if team_value else "전체 팀"
    if month_value:
        month_text = f"{month_value} 누적"
    else:
        month_text = f"{CURRENT_MONTH_LABEL} 누적"
    if month_value:
        return f"기준: 2026년 / {team_text} / {month_text}. 목표 데이터는 연간 목표 기준으로 비교합니다."
    return f"기준: 2026년 {CURRENT_DATE.month}월 {CURRENT_DATE.day}일 현재 / {team_text} / {month_text}. 목표는 연간 기준입니다."


def _build_progress_text(target_comparison: pd.DataFrame, team_value: str | None) -> str:
    if target_comparison.empty:
        return "목표 비교 대상이 없습니다. `목표` 시트의 팀 매핑을 확인하세요."

    if team_value:
        row = target_comparison.iloc[0]
        scope_note = ""
        if row["팀명"] != team_value:
            scope_note = f"선택 팀은 `{row['팀명']}` 통합 목표 기준으로 비교합니다. "
        if row["목표대비부족액"] > 0:
            return (
                f"{scope_note}{row['팀명']} 현재 달성률 {_format_percent(row['진행률'])}, "
                f"목표대비 부족액 {_format_currency(row['목표대비부족액'])}"
            )
        return (
            f"{scope_note}{row['팀명']} 현재 달성률 {_format_percent(row['진행률'])}, "
            f"목표대비 초과액 {_format_currency(row['목표대비초과액'])}"
        )

    largest_gap = target_comparison.sort_values("목표대비부족액", ascending=False).iloc[0]
    total_gap = target_comparison["목표대비부족액"].sum()
    return (
        f"전체 기준 가장 부족한 팀은 {largest_gap['팀명']}이며 "
        f"부족액은 {_format_currency(largest_gap['목표대비부족액'])}입니다. "
        f"전체 잔여 목표액은 {_format_currency(total_gap)}입니다."
    )


def _build_kpi_card(title: str, value: object, *, tone: str) -> html.Div:
    meta = KPI_META[title]
    return html.Div(
        className=f"kpi-card tone-{tone}",
        children=[
            html.P(title, className="kpi-title"),
            html.H3(_format_kpi_value(value, kind=meta["kind"]), className="kpi-value"),
            html.P(meta["description"], className="kpi-description"),
            html.Div(className="kpi-accent"),
        ],
    )


def _build_chart_card(title: str, graph_id: str, figure) -> html.Div:
    return html.Div(
        className="chart-card",
        children=[
            html.Div(
                className="section-heading",
                children=[
                    html.H2(title),
                    html.P(CHART_META[title], className="chart-description"),
                ],
            ),
            dcc.Graph(id=graph_id, figure=figure, config={"displayModeBar": False}),
        ],
    )


def _build_table_columns(dataframe: pd.DataFrame, month_value: str | None) -> list[dict[str, str]]:
    preferred_columns = [
        "팀명",
        "매출",
        "매입",
        "매출이익",
        "직접 비용",
        "간접 비용",
        "총비용",
        "영업이익",
        "진행률",
        "목표대비부족액",
        "목표대비초과액",
    ]
    columns = [column for column in preferred_columns if column in dataframe.columns]
    return [{"name": column, "id": column} for column in columns]


def _build_table_frame(team_summary: pd.DataFrame, target_comparison: pd.DataFrame) -> pd.DataFrame:
    if team_summary.empty:
        return team_summary.copy()

    table_frame = team_summary.copy()
    table_frame["진행률"] = table_frame["팀명"].map(lambda team_name: _lookup_target_value(target_comparison, team_name, "진행률"))
    table_frame["목표대비부족액"] = table_frame["팀명"].map(
        lambda team_name: _lookup_target_value(target_comparison, team_name, "목표대비부족액")
    )
    table_frame["목표대비초과액"] = table_frame["팀명"].map(
        lambda team_name: _lookup_target_value(target_comparison, team_name, "목표대비초과액")
    )
    return table_frame


def _build_table_data(
    table_frame: pd.DataFrame,
    month_value: str | None,
) -> list[dict[str, object]]:
    if table_frame.empty:
        return []

    visible_columns = [column["id"] for column in _build_table_columns(table_frame, month_value)]
    table_frame = table_frame.loc[:, visible_columns].copy()

    for column in table_frame.columns:
        if column == "팀명":
            continue
        if column == "진행률":
            table_frame[column] = table_frame[column].map(_format_percent)
            continue
        table_frame[column] = table_frame[column].map(_format_currency)
    return table_frame.to_dict("records")


def _lookup_target_value(target_comparison: pd.DataFrame, team_name: str, column: str) -> float | None:
    for _, row in target_comparison.iterrows():
        target_team = row["팀명"]
        if target_team == team_name:
            return row[column]
        if "+" in target_team and team_name in [token.strip() for token in target_team.split("+")]:
            return row[column]
        if "+" not in target_team and team_name.startswith(target_team):
            return row[column]
    return None


def _empty_team_summary() -> pd.DataFrame:
    columns = ["팀명", "매출", "매입", "매출이익", "직접 비용", "간접 비용", "영업이익", "경상이익", "총비용"]
    return pd.DataFrame(columns=columns)


def _empty_target_comparison() -> pd.DataFrame:
    columns = ["팀명", "실적매출", "Total", "목표달성률", "진행률", "목표대비부족액", "목표대비초과액", "목표대비차이"]
    return pd.DataFrame(columns=columns)


def _format_kpi_value(value: object, *, kind: str = "currency") -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "-"
    if kind == "percent":
        return _format_percent(value)
    if isinstance(value, (int, float)):
        return _format_currency(value)
    return str(value)


def _format_currency(value: object) -> str:
    numeric = _as_numeric(value)
    if numeric is None:
        return "-"
    return f"{numeric:,.0f}원"


def _format_percent(value: object) -> str:
    numeric = _as_numeric(value)
    if numeric is None:
        return "-"
    return f"{numeric * 100:.1f}%"


def _profit_tone(value: object) -> str:
    numeric = _as_numeric(value)
    if numeric is None:
        return "neutral"
    return "good" if numeric >= 0 else "bad"


def _target_tone(value: object) -> str:
    numeric = _as_numeric(value)
    if numeric is None:
        return "neutral"
    return "good" if numeric >= 1 else "bad"


def _margin_tone(value: object) -> str:
    numeric = _as_numeric(value)
    if numeric is None:
        return "neutral"
    return "good" if numeric >= 0 else "bad"


def _expense_tone(value: object) -> str:
    numeric = _as_numeric(value)
    if numeric is None:
        return "neutral"
    return "good" if numeric <= 0.4 else "bad"


def _as_numeric(value: object) -> float | None:
    if value is None:
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(numeric):
        return None
    return numeric


def _target_matches_team(team_label: str, selected_team: str) -> bool:
    if team_label == selected_team:
        return True
    if "+" not in team_label and selected_team.startswith(team_label):
        return True
    return selected_team in [token.strip() for token in team_label.split("+")]


app = create_app()


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
