"""Data transformation and schema validation helpers."""

from __future__ import annotations

from collections.abc import Iterable
import re

import pandas as pd

TEAM_PERFORMANCE_SHEET = "팀별실적"
TARGET_SHEET = "목표"
TOTAL_SHEET = "total"
HISTORICAL_SHEET = "실적(23~26)"
MONTH_COLUMNS = [f"{month}월" for month in range(1, 13)]
QUARTER_COLUMNS = ["Q1", "Q2", "Q3", "Q4"]
SUMMARY_COLUMNS = QUARTER_COLUMNS + ["2026"]
TEAM_METRIC_LABELS = {"매출", "매입", "매출이익", "직접 비용", "간접 비용", "영업이익", "경상이익"}


def normalize_workbook(workbook: dict[str, pd.DataFrame]) -> dict[str, object]:
    """Normalize the workbook into datasets reusable by KPIs and charts.

    Assumptions documented from the current Excel schema:
    - `팀별실적` contains a block table where `구분` is sparsely filled and must
      be forward-filled to each team row.
    - `목표` contains quarter and total targets with row labels such as
      `목표 TST` or `목표 EST2+EST3`. Combined targets are preserved as-is.
    - `total` is a report-style sheet, so this function only extracts readable
      section labels and does not force it into a metric table.
    """

    team_performance = transform_team_performance_sheet(workbook[TEAM_PERFORMANCE_SHEET])
    team_monthly = build_team_monthly_metrics(team_performance)
    team_summary = build_team_metric_summary(team_performance)
    target_summary = transform_target_sheet(workbook[TARGET_SHEET])
    target_comparison = build_target_comparison(team_summary, target_summary)

    return {
        "raw_sheets": {sheet_name: dataframe.copy() for sheet_name, dataframe in workbook.items()},
        "team_performance": team_performance,
        "team_monthly": team_monthly,
        "team_summary": team_summary,
        "target_summary": target_summary,
        "target_comparison": target_comparison,
        "schema_summary": describe_workbook_schema(workbook, team_performance, target_summary),
    }


def transform_team_performance_sheet(raw_sheet: pd.DataFrame) -> pd.DataFrame:
    """Transform the `팀별실적` sheet into a clean team-metric table."""

    header_row_index = _find_header_row(raw_sheet, required_labels=("구분", "팀명"))
    header_values = _build_header(raw_sheet.iloc[header_row_index])
    data = raw_sheet.iloc[header_row_index + 1 :].copy()
    data.columns = header_values
    data = _drop_empty_rows(data)

    required_columns = ["구분", "팀명", *MONTH_COLUMNS, *SUMMARY_COLUMNS]
    data = data.loc[:, [column for column in required_columns if column in data.columns]]
    data["구분"] = data["구분"].ffill()
    data["구분"] = data["구분"].apply(_clean_text)
    data["팀명"] = data["팀명"].apply(_clean_text)

    metric_filter = data["구분"].isin(TEAM_METRIC_LABELS)
    team_filter = data["팀명"].ne("")
    normalized = data.loc[metric_filter & team_filter].copy()

    numeric_columns = [column for column in MONTH_COLUMNS + SUMMARY_COLUMNS if column in normalized.columns]
    normalized[numeric_columns] = normalized[numeric_columns].apply(_to_numeric_series)
    normalized["팀명"] = normalized["팀명"].str.strip()
    return normalized.reset_index(drop=True)


def transform_target_sheet(raw_sheet: pd.DataFrame) -> pd.DataFrame:
    """Transform the `목표` sheet into a clean target table."""

    header_row_index = _find_header_row(raw_sheet, required_labels=("Q1", "Q2", "Q3", "Q4", "Total"))
    data = raw_sheet.iloc[header_row_index + 1 :].copy()
    data = data.iloc[:, 1:7]
    data.columns = ["항목", "Q1", "Q2", "Q3", "Q4", "Total"]
    data = _drop_empty_rows(data)
    data["항목"] = data["항목"].apply(_clean_text)
    data = data[data["항목"].str.startswith("목표 ")].copy()

    data["팀명"] = data["항목"].str.replace(r"^목표\s+", "", regex=True).str.strip()
    for column in ["Q1", "Q2", "Q3", "Q4", "Total"]:
        data[column] = _to_numeric_series(data[column])
    return data.reset_index(drop=True)


def build_team_monthly_metrics(team_performance: pd.DataFrame) -> pd.DataFrame:
    """Convert team metrics into a long-form monthly dataset."""

    monthly = team_performance.melt(
        id_vars=["구분", "팀명"],
        value_vars=[column for column in MONTH_COLUMNS if column in team_performance.columns],
        var_name="월",
        value_name="값",
    )
    monthly["월번호"] = monthly["월"].str.extract(r"(\d+)").astype(int)
    return monthly.sort_values(["구분", "팀명", "월번호"]).reset_index(drop=True)


def build_team_metric_summary_from_monthly(
    team_monthly: pd.DataFrame,
    *,
    up_to_month_number: int,
) -> pd.DataFrame:
    """Build a wide metric summary from monthly rows up to a selected month."""

    monthly_slice = team_monthly[team_monthly["월번호"] <= up_to_month_number].copy()
    if monthly_slice.empty:
        return pd.DataFrame(
            columns=["팀명", "매출", "매입", "매출이익", "직접 비용", "간접 비용", "영업이익", "경상이익", "총비용", "이익지표", "이익지표명"]
        )

    summary = monthly_slice.pivot_table(
        index="팀명",
        columns="구분",
        values="값",
        aggfunc="sum",
        fill_value=0,
    ).reset_index()
    summary.columns.name = None

    for column in ["매출", "매입", "매출이익", "직접 비용", "간접 비용", "영업이익", "경상이익"]:
        if column not in summary.columns:
            summary[column] = 0.0

    summary["총비용"] = summary["직접 비용"] + summary["간접 비용"]
    if "매출이익" not in summary.columns or summary["매출이익"].eq(0).all():
        summary["매출이익"] = summary["매출"] - summary["매입"]
    summary["이익지표"] = summary.apply(
        lambda row: row["영업이익"] if row["영업이익"] != 0 else row["경상이익"],
        axis=1,
    )
    summary["이익지표명"] = summary.apply(
        lambda row: "영업이익" if row["영업이익"] != 0 else "경상이익",
        axis=1,
    )
    return summary.sort_values("매출", ascending=False).reset_index(drop=True)


def build_team_metric_summary(team_performance: pd.DataFrame, year_column: str = "2026") -> pd.DataFrame:
    """Build a wide metric summary table keyed by team."""

    if year_column not in team_performance.columns:
        raise ValueError(f"`팀별실적` 시트에서 연간 컬럼 `{year_column}`을 찾을 수 없습니다.")

    summary = team_performance.pivot_table(
        index="팀명",
        columns="구분",
        values=year_column,
        aggfunc="sum",
        fill_value=0,
    ).reset_index()
    summary.columns.name = None

    for column in ["매출", "매입", "매출이익", "직접 비용", "간접 비용", "영업이익", "경상이익"]:
        if column not in summary.columns:
            summary[column] = 0.0

    summary["총비용"] = summary["직접 비용"] + summary["간접 비용"]
    if "매출이익" not in summary.columns or summary["매출이익"].eq(0).all():
        summary["매출이익"] = summary["매출"] - summary["매입"]
    summary["이익지표"] = summary.apply(
        lambda row: row["영업이익"] if row["영업이익"] != 0 else row["경상이익"],
        axis=1,
    )
    summary["이익지표명"] = summary.apply(
        lambda row: "영업이익" if row["영업이익"] != 0 else "경상이익",
        axis=1,
    )
    return summary.sort_values("매출", ascending=False).reset_index(drop=True)


def build_target_comparison(
    team_summary: pd.DataFrame,
    target_summary: pd.DataFrame,
) -> pd.DataFrame:
    """Build a comparison table between actual revenue and target revenue.

    Combined target labels such as `EST2+EST3` are preserved and matched by
    aggregating the actual revenues of the listed teams.
    """

    actual_revenue_map = team_summary.set_index("팀명")["매출"].to_dict()
    comparison = target_summary.copy()
    comparison["실적매출"] = comparison["팀명"].apply(
        lambda label: _sum_combined_team_values(label, actual_revenue_map)
    )
    comparison["목표달성률"] = comparison.apply(
        lambda row: _safe_ratio(row["실적매출"], row["Total"]),
        axis=1,
    )
    comparison["목표대비차이"] = comparison["실적매출"] - comparison["Total"]
    comparison["목표대비부족액"] = (comparison["Total"] - comparison["실적매출"]).clip(lower=0)
    comparison["목표대비초과액"] = (comparison["실적매출"] - comparison["Total"]).clip(lower=0)
    comparison["진행률"] = comparison["목표달성률"]
    return comparison.sort_values("목표달성률", ascending=False).reset_index(drop=True)


def build_filter_options(workbook: dict[str, object]) -> dict[str, list[dict[str, str]]]:
    """Prepare year, team, and month filter options from normalized datasets."""

    team_summary = workbook.get("team_summary")
    if not isinstance(team_summary, pd.DataFrame):
        return {"year": [], "team": [], "month": []}

    team_options = [
        {"label": team_name, "value": team_name}
        for team_name in sorted(team_summary["팀명"].dropna().unique().tolist())
    ]
    month_options = [{"label": month_name, "value": month_name} for month_name in MONTH_COLUMNS]
    return {
        "year": [{"label": "2026", "value": "2026"}],
        "team": team_options,
        "month": month_options,
    }


def describe_workbook_schema(
    raw_workbook: dict[str, pd.DataFrame],
    team_performance: pd.DataFrame,
    target_summary: pd.DataFrame,
) -> dict[str, dict[str, list[str]]]:
    """Summarize the sheet names and key columns used in the implementation."""

    return {
        "used_sheets": {
            TEAM_PERFORMANCE_SHEET: team_performance.columns.tolist(),
            TARGET_SHEET: target_summary.columns.tolist(),
            TOTAL_SHEET: _extract_total_sheet_labels(raw_workbook[TOTAL_SHEET]),
            HISTORICAL_SHEET: _extract_historical_sheet_headers(raw_workbook[HISTORICAL_SHEET]),
        }
    }


def _find_header_row(raw_sheet: pd.DataFrame, required_labels: Iterable[str]) -> int:
    for row_index, row in raw_sheet.iterrows():
        row_values = {_clean_text(value) for value in row.tolist()}
        if all(label in row_values for label in required_labels):
            return int(row_index)
    labels_text = ", ".join(required_labels)
    raise ValueError(f"시트에서 헤더 행을 찾지 못했습니다. 필요한 라벨: {labels_text}")


def _build_header(row: pd.Series) -> list[str]:
    header: list[str] = []
    unnamed_index = 0
    for value in row.tolist():
        cleaned = _clean_text(value)
        if cleaned:
            header.append(cleaned)
            continue
        unnamed_index += 1
        header.append(f"unnamed_{unnamed_index}")
    return header


def _drop_empty_rows(dataframe: pd.DataFrame) -> pd.DataFrame:
    non_empty = dataframe.apply(lambda column: column.map(lambda value: _clean_text(value) != ""))
    return dataframe.loc[non_empty.any(axis=1)].copy()


def _clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    text = str(value).replace("\xa0", " ").strip()
    return re.sub(r"\s+", " ", text)


def _to_numeric_series(series: pd.Series) -> pd.Series:
    normalized = (
        series.fillna(0)
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.strip()
        .replace({"": "0", "nan": "0", "None": "0"})
    )
    numeric = pd.to_numeric(normalized, errors="coerce").fillna(0.0)
    return numeric


def _sum_combined_team_values(team_label: str, value_map: dict[str, float]) -> float:
    if "+" not in team_label:
        if team_label in value_map:
            return float(value_map.get(team_label, 0.0))
        prefix_matches = [value for team_name, value in value_map.items() if team_name.startswith(team_label)]
        return float(sum(prefix_matches))
    return float(sum(value_map.get(team_name.strip(), 0.0) for team_name in team_label.split("+")))


def _safe_ratio(numerator: float, denominator: float) -> float | None:
    if denominator in (0, None) or pd.isna(denominator):
        return None
    return float(numerator) / float(denominator)


def _extract_total_sheet_labels(raw_sheet: pd.DataFrame) -> list[str]:
    labels: list[str] = []
    flattened = raw_sheet.fillna("").astype(str).values.tolist()
    for row in flattened:
        for value in row[:4]:
            cleaned = _clean_text(value)
            if cleaned and any(keyword in cleaned for keyword in ("매출", "이익", "비용", "경상")):
                labels.append(cleaned)
    return list(dict.fromkeys(labels))[:12]


def _extract_historical_sheet_headers(raw_sheet: pd.DataFrame) -> list[str]:
    headers: list[str] = []
    flattened = raw_sheet.fillna("").astype(str).values.tolist()
    for row in flattened[:10]:
        for value in row:
            cleaned = _clean_text(value)
            if cleaned in {"구분", "부서명", "팀명", "Q1", "Q2", "Q3", "Q4", "2026", "2025"}:
                headers.append(cleaned)
    return list(dict.fromkeys(headers))
