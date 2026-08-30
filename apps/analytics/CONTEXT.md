# Analytics Context

## Responsibility

Permission-checked attendance summaries, daily Chart.js payloads, leaderboard periods, student history, and dashboard metrics.

## Dependencies

- `accounts`: role guards.
- `attendance`: session/record statuses.
- `students`: profile membership and active state.

## Public contracts

- `student_summary(student, start, end)` returns working/present/absent days and percentage.
- `leaderboard(period)` supports this month, last month, this year, and all time; active students only.
- `teacher_today_summary()` feeds the teacher dashboard.
- `teacher_analytics:daily_chart_data` returns Chart.js JSON.

## Invariants

Only submitted sessions count. Club leave is excluded. A student's denominator starts on joining date. Zero working days produces 0 percent. Ties sort by name after percentage.

## Implementation state

Daily/monthly trends, breakdown, most-absent ranking, true student month grid, leaderboard, and dashboard metrics are implemented/tested.

## Validation

Analytics tests cover leave exclusion, ordering, percentage calculations, route permissions, and student isolation.

## Next risks

Keep all new charts on selectors from this module so UI/report denominators cannot diverge.

## Change guardrails

Preserve existing selectors, chart endpoints, leaderboard behavior, routes, tests, and this context file. Add analytics views incrementally; never remove working analytics behavior while changing another app.
