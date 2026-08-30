# Route Contract

| Method | Path | Name | Role | Purpose |
| --- | --- | --- | --- | --- |
| GET | `/login/` | `accounts:login` | Public | Email/password login |
| POST | `/logout/` | `accounts:logout` | Authenticated | Logout |
| GET | `/accounts/google/login/` | allauth | Public | Google OAuth entry point |
| GET | `/` | `accounts:home` | Public/auth | Role-aware home redirect |
| GET | `/teacher/` | `accounts:teacher_dashboard` | Teacher/admin | Live teacher metrics |
| GET | `/student/` | `accounts:student_dashboard` | Student | Own summary dashboard |
| GET | `/teacher/students/` | `students:list` | Teacher/admin | Search/filter students |
| GET/POST | `/teacher/students/new/` | `students:create` | Teacher/admin | Add student/profile/login |
| GET | `/teacher/students/<int:pk>/` | `students:detail` | Teacher/admin | Student detail |
| GET/POST | `/teacher/students/<int:pk>/edit/` | `students:update` | Teacher/admin | Edit student |
| POST | `/teacher/students/<int:pk>/deactivate/` | `students:deactivate` | Teacher/admin | Soft deactivate |
| POST | `/teacher/students/<int:pk>/reactivate/` | `students:reactivate` | Teacher/admin | Reactivate |
| POST | `/teacher/students/<int:pk>/delete/` | `students:hard_delete` | Teacher/admin | Permanently delete inactive student and associated history |
| GET/POST | `/teacher/attendance/` | `attendance:take` | Teacher/admin | Submit/edit absent-only attendance |
| GET/POST | `/teacher/attendance/leave/` | `attendance:club_leave` | Teacher/admin | Mark club leave |
| GET | `/teacher/attendance/history/` | `attendance:history` | Teacher/admin | Review attendance sessions |
| GET | `/teacher/attendance/calendar/` | `attendance:calendar` | Teacher/admin | Monthly attendance calendar |
| GET | `/teacher/analytics/` | `teacher_analytics:club` | Teacher/admin | Club analytics page |
| GET | `/teacher/analytics/daily.json` | `teacher_analytics:daily_chart_data` | Teacher/admin | Chart.js daily payload |
| GET | `/teacher/analytics/monthly.json` | `teacher_analytics:monthly_chart_data` | Teacher/admin | Monthly trend Chart.js payload |
| GET | `/teacher/analytics/breakdown.json` | `teacher_analytics:breakdown_data` | Teacher/admin | Present/absent totals |
| GET | `/teacher/analytics/students/<int:pk>/` | `teacher_analytics:student` | Teacher/admin | Analytics for one student |
| GET | `/teacher/analytics/most-absent/` | `teacher_analytics:most_absent` | Teacher/admin | Most-absent ranking |
| GET | `/leaderboard/` | `analytics:leaderboard` | Teacher/student | Shared leaderboard |
| GET | `/teacher/reports/` | `reports:index` | Teacher/admin | Report table and filters |
| GET | `/teacher/reports/export/` | `reports:export` | Teacher/admin | CSV/XLSX/PDF export |
| GET | `/student/attendance/` | `student_attendance:my_attendance` | Student | Own history |
| GET | `/student/attendance/calendar/` | `student_attendance:calendar` | Student | Own calendar/list |
| GET | `/student/analytics/` | `student_analytics:my_analytics` | Student | Own analytics |
| GET | `/student/reports/` | `student_reports:my_report` | Student | Own report |
| GET | `/health/` | `core:health` | Public | Database-aware health status |
| GET | `/offline/` | `core:offline` | Public | PWA offline fallback |

All state-changing browser routes require CSRF protection. Teacher/admin checks are server-side. Student responses are filtered to the authenticated linked profile.
