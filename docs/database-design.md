# Database design (starting point for Askary)

Askary owns this: check it, change what is wrong, then write `database/init.sql` or SQLAlchemy models himself.

## What the ML features require (please keep)
- `assignments`: due_at, weight, submitted_at (null if not submitted), score (null if unknown)
- `courses`: start_date
- `study_sessions`: started_at, minutes

## Proposed tables
| Table | Columns |
|---|---|
| users | id, name, email (unique), password_hash, weekly_study_hours, created_at |
| courses | id, user_id, name, code, start_date, end_date |
| assignments | id, course_id, title, due_at, weight (0-100), estimated_hours, submitted_at, score (0-100) |
| study_sessions | id, user_id, course_id, started_at, minutes (above 0) |
| predictions | id, assignment_id, risk (0-1), level, model_version, created_at |
| schedule_blocks | id, user_id, assignment_id, block_date, hours |

```mermaid
erDiagram
  users ||--o{ courses : has
  courses ||--o{ assignments : has
  users ||--o{ study_sessions : logs
  courses ||--o{ study_sessions : for
  assignments ||--o{ predictions : scored
  users ||--o{ schedule_blocks : plans
  assignments ||--o{ schedule_blocks : for
```

## Decisions for Askary
- What is deleted when a course is deleted?
- Which columns need indexes?
- Create tables with init.sql or with SQLAlchemy? Choose one, not both.
