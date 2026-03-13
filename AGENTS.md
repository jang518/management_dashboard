# AGENTS.md

## Project Overview
This repository is a Python-based business dashboard application.

The goal is to build a responsive executive dashboard from Excel data.
The application should load an Excel workbook with multiple sheets, transform and validate the data with pandas, calculate business KPIs, and render an interactive dashboard using Plotly Dash.

Primary objective:
- Create a maintainable Excel-driven dashboard project with a clean business UI and modular architecture.

## Tech Stack
Use the following stack unless explicitly instructed otherwise:
- Python
- pandas
- openpyxl
- plotly
- dash

Do not replace this stack with React, Next.js, or another frontend framework unless explicitly requested.

## Expected Project Structure
Use this project structure:

- `data/`
  - input Excel files such as `dashboard_data.xlsx`
- `src/`
  - `load_data.py`
  - `transform_data.py`
  - `kpi_calculation.py`
  - `charts.py`
- `dashboard/`
  - `app.py`
- `static/`
  - `style.css`
- `requirements.txt`

Keep responsibilities separated:
- data loading in `load_data.py`
- transformation and schema cleanup in `transform_data.py`
- KPI calculations in `kpi_calculation.py`
- chart builders in `charts.py`
- Dash app layout and callbacks in `dashboard/app.py`

Do not put all logic into a single script.

## Data Expectations
Input data comes from an Excel workbook with multiple sheets.
Expected sheets may include:
- `total`
- `팀별실적`
- `목표`
- `실적(23~26)`

Preserve original Korean sheet names and business column names whenever possible.
Do not silently rename or translate business-critical fields unless there is a clear normalization layer and it is documented in code comments.

If expected sheets or columns are missing:
- validate explicitly
- fail clearly with readable error messages
- do not fabricate fake columns or guessed values

## Dashboard Requirements
Build a responsive executive dashboard with the following layout.

Top row:
- Total Revenue
- Gross Profit
- Operating Profit
- Target Achievement %

Second row:
- Gross Margin
- Operating Margin
- Expense Ratio
- MoM Growth

Third row:
- Team revenue comparison (horizontal bar)
- Team operating profit comparison (horizontal bar)

Fourth row:
- Monthly revenue trend (line chart)
- Monthly operating profit trend (line chart)

Fifth row:
- Team revenue contribution (donut chart)
- Target achievement by team (bar chart)

Bottom:
- Team detail table

## Interaction Requirements
Support these filters when implementing interactivity:
- year
- team
- month

Use sensible defaults.
Avoid overly complex callback structures when a simpler implementation is sufficient.

## UI and Styling Rules
The dashboard should use:
- a clean business style
- responsive layout
- dashboard-like KPI cards
- readable spacing and hierarchy
- visually consistent chart sizing

Color rules:
- green = good / above target
- red = below target

Prefer simple, maintainable CSS in `static/style.css`.

## Working Rules
When implementing or modifying code:
- keep functions small and reusable
- minimize hardcoded assumptions
- prefer explicit transformations over implicit behavior
- keep naming consistent and readable
- document assumptions when Excel schema is ambiguous
- optimize first for clarity and correctness, then for convenience
- preserve modular structure

Before major code changes:
- briefly state the implementation plan
- identify any schema assumptions

After changes:
- summarize changed files
- report assumptions and validation status

## Guardrails
Do not:
- switch away from Python Dash unless explicitly requested
- collapse all logic into one file
- add unnecessary frameworks or heavy dependencies
- invent missing business metrics without explanation
- silently ignore missing or malformed Excel data
- change the intended project structure without a reason

## Validation
After implementing changes, verify:
- imports are correct
- files follow the intended structure
- Excel sheets load safely
- KPI calculations do not break on normal input
- charts render with the transformed data
- the Dash app runs from `dashboard/app.py`

Where practical, validate with:
- basic import checks
- app startup checks
- sample data flow checks

## Response Style
For coding tasks:
1. Briefly explain the plan.
2. Implement changes in the recommended structure.
3. Summarize changed files.
4. Note assumptions, validation results, and any remaining risks.
