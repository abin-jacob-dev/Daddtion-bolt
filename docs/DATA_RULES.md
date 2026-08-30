# Data Rules

- Working days are `AttendanceSession(status=SUBMITTED)` in the requested range.
- `CLUB_LEAVE` sessions are excluded from working-day, present-day, absent-day, and percentage calculations.
- For a submitted session, active eligible students receive exactly one record: selected absent students are `ABSENT`; all other eligible students are `PRESENT`.
- Inactive students remain historically queryable but are excluded from new attendance by default.
- A student’s membership denominator begins on `date_of_joining`; future work will define the end boundary for deactivated students.
- Percentage is zero when the denominator is zero; display precision will be defined by analytics UI tests.
- Missing records in historical sessions are not silently treated as present.
