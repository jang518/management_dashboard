"""Excel workbook loading utilities for the management dashboard."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

DEFAULT_EXCEL_PATH = Path("data/대시보드용.xlsx")
EXPECTED_SHEETS = ("total", "팀별실적", "목표", "실적(23~26)")


def validate_excel_path(excel_path: str | Path = DEFAULT_EXCEL_PATH) -> Path:
    """Validate that the Excel source file exists before reading."""

    path = Path(excel_path)
    if not path.exists():
        raise FileNotFoundError(f"엑셀 파일을 찾을 수 없습니다: {path}")
    if not path.is_file():
        raise FileNotFoundError(f"엑셀 파일 경로가 올바르지 않습니다: {path}")
    return path


def load_excel_file(
    excel_path: str | Path = DEFAULT_EXCEL_PATH,
    *,
    sheet_name: str | int | list[str] | None = None,
    header: int | None = None,
) -> pd.DataFrame | dict[str, pd.DataFrame]:
    """Load an Excel workbook or specific sheets with safe defaults."""

    path = validate_excel_path(excel_path)
    try:
        return pd.read_excel(
            path,
            sheet_name=sheet_name,
            header=header,
            engine="openpyxl",
        )
    except ValueError as exc:
        raise ValueError(f"엑셀 시트를 읽는 중 오류가 발생했습니다: {exc}") from exc
    except Exception as exc:
        raise RuntimeError(f"엑셀 파일을 읽는 중 오류가 발생했습니다: {path}") from exc


def load_workbook_sheets(
    excel_path: str | Path = DEFAULT_EXCEL_PATH,
    expected_sheets: tuple[str, ...] = EXPECTED_SHEETS,
) -> dict[str, pd.DataFrame]:
    """Load required workbook sheets as raw DataFrames."""

    workbook = load_excel_file(excel_path=excel_path, sheet_name=None, header=None)
    if not isinstance(workbook, dict):
        raise TypeError("워크북 로드 결과가 시트 딕셔너리가 아닙니다.")
    validate_expected_sheets(workbook, expected_sheets=expected_sheets)
    return workbook


def validate_expected_sheets(
    workbook: dict[str, pd.DataFrame],
    expected_sheets: tuple[str, ...] = EXPECTED_SHEETS,
) -> None:
    """Raise a readable error when required sheets are missing."""

    missing_sheets = [sheet_name for sheet_name in expected_sheets if sheet_name not in workbook]
    if missing_sheets:
        missing_text = ", ".join(missing_sheets)
        available_text = ", ".join(workbook.keys())
        raise ValueError(
            f"필수 시트가 누락되었습니다: {missing_text}. 현재 시트 목록: {available_text}"
        )

