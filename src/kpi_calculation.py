"""Business KPI calculation helpers."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.transform_data import MONTH_COLUMNS


def calculate_kpis(workbook: dict[str, object]) -> dict[str, Any]:
    """Calculate dashboard KPIs from normalized workbook datasets."""

    team_summary = _require_dataframe(workbook, "team_summary")
    team_monthly = _require_dataframe(workbook, "team_monthly")
    target_comparison = _require_dataframe(workbook, "target_comparison")

    total_revenue = calculate_total_revenue(team_summary)
    gross_profit = calculate_gross_profit(team_summary)
    operating_profit = calculate_operating_profit(team_summary)
    target_achievement_pct = calculate_target_achievement_pct(target_comparison)
    gross_margin = calculate_gross_margin(total_revenue, gross_profit)
    operating_margin = calculate_operating_margin(total_revenue, operating_profit)
    expense_ratio = calculate_expense_ratio(team_summary)
    mom_growth = calculate_mom_growth(team_monthly)

    return {
        "total_revenue": total_revenue,
        "gross_profit": gross_profit,
        "operating_profit": operating_profit,
        "target_achievement_pct": target_achievement_pct,
        "gross_margin": gross_margin,
        "operating_margin": operating_margin,
        "expense_ratio": expense_ratio,
        "mom_growth": mom_growth,
    }


def calculate_total_revenue(team_summary: pd.DataFrame) -> float:
    return float(team_summary["매출"].sum())


def calculate_gross_profit(team_summary: pd.DataFrame) -> float:
    if "매출이익" in team_summary.columns and not team_summary["매출이익"].eq(0).all():
        return float(team_summary["매출이익"].sum())
    return float((team_summary["매출"] - team_summary["매입"]).sum())


def calculate_operating_profit(team_summary: pd.DataFrame) -> float:
    if "영업이익" in team_summary.columns and not team_summary["영업이익"].eq(0).all():
        return float(team_summary["영업이익"].sum())
    if "경상이익" in team_summary.columns:
        return float(team_summary["경상이익"].sum())
    return 0.0


def calculate_target_achievement_pct(target_comparison: pd.DataFrame) -> float | None:
    total_target = float(target_comparison["Total"].sum())
    if total_target == 0:
        return None
    return float(target_comparison["실적매출"].sum()) / total_target


def calculate_gross_margin(total_revenue: float, gross_profit: float) -> float | None:
    return _safe_ratio(gross_profit, total_revenue)


def calculate_operating_margin(total_revenue: float, operating_profit: float) -> float | None:
    return _safe_ratio(operating_profit, total_revenue)


def calculate_expense_ratio(team_summary: pd.DataFrame) -> float | None:
    expense_total = float(team_summary["총비용"].sum())
    revenue_total = float(team_summary["매출"].sum())
    return _safe_ratio(expense_total, revenue_total)


def calculate_mom_growth(team_monthly: pd.DataFrame, metric_name: str = "매출") -> float | None:
    revenue_monthly = (
        team_monthly[team_monthly["구분"] == metric_name]
        .groupby(["월번호", "월"], as_index=False)["값"]
        .sum()
        .sort_values("월번호")
    )
    if len(revenue_monthly) < 2:
        return None

    latest = revenue_monthly.iloc[-1]["값"]
    previous = revenue_monthly.iloc[-2]["값"]
    if previous == 0:
        return None
    return float(latest - previous) / float(previous)


def build_monthly_kpi_frame(team_monthly: pd.DataFrame) -> pd.DataFrame:
    """Return a monthly aggregate table useful for line charts and filter logic."""

    monthly = (
        team_monthly.groupby(["구분", "월번호", "월"], as_index=False)["값"]
        .sum()
        .sort_values(["구분", "월번호"])
    )
    monthly["월"] = pd.Categorical(monthly["월"], categories=MONTH_COLUMNS, ordered=True)
    return monthly


def _require_dataframe(workbook: dict[str, object], key: str) -> pd.DataFrame:
    dataframe = workbook.get(key)
    if not isinstance(dataframe, pd.DataFrame):
        raise ValueError(f"정규화 데이터셋 `{key}`를 찾지 못했습니다.")
    return dataframe


def _safe_ratio(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return float(numerator) / float(denominator)
