# Reports Context

## Responsibility

Shared report rows and CSV/XLSX/PDF renderers for teacher exports and student-owned reports.

## Dependencies

- `accounts`: role guards.
- `analytics`: authoritative summary calculations.
- `students`: report subjects.

## Public contracts

- `report_students(student=None, start=None, end=None)` reuses `student_summary`.
- `export_response(rows, export_format, start, end)` supports `csv`, `xlsx`/`excel`, and `pdf`.
- Teacher endpoints are `reports:index` and `reports:export`; student endpoint is `student_reports:my_report`.

## Invariants

Exports use the same working-day and leave rules as dashboards. Student reports contain only the authenticated linked profile.

## Implementation state

Date ranges, attachment headers, CSV/XLSX/PDF formats, student isolation, and report tests are implemented.

## Validation

Report tests verify leave exclusion, content types, attachment contracts, date ranges, and student isolation.

## Next risks

Large-result streaming and asynchronous export history are future hardening work.

## Change guardrails

Preserve existing report selectors, CSV/XLSX/PDF formats, routes, tests, migrations, and this context file. Add report features incrementally; never remove working exports while changing another app.
