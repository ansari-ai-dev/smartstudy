# Database design (owner: Askary)

MySQL 8.4. Tables are created by `database/init.sql` on first start (`docker compose down -v` to recreate).
Deleting a user, course or assignment removes everything that belongs to it (ON DELETE CASCADE).

```mermaid
erDiagram
  users ||--o{ courses : owns
  users ||--o{ study_sessions : logs
  users ||--o{ schedule_blocks : plans
  courses ||--o{ assignments : contains
  courses ||--o{ study_sessions : "studied for"
  assignments ||--o{ predictions : "scored by ML"
  assignments ||--o{ schedule_blocks : "planned for"

  users { int id PK
          string email UK
          string password_hash
          string name
          string program
          datetime created_at }
  courses { int id PK
            int user_id FK
            string name
            string code
            date start_date
            date end_date
            datetime created_at }
  assignments { int id PK
                int course_id FK
                string title
                datetime due_at
                float weight
                float estimated_hours
                string status
                datetime submitted_at
                float score
                datetime created_at }
  study_sessions { int id PK
                   int user_id FK
                   int course_id FK
                   date studied_on
                   int minutes
                   string notes }
  predictions { int id PK
                int assignment_id FK
                float risk
                string level
                json reasons
                string model_version
                datetime created_at }
  schedule_blocks { int id PK
                    int user_id FK
                    int assignment_id FK
                    date planned_date
                    int minutes }
```

## Why this shape
- `assignments` has no `user_id`: ownership goes through `courses.user_id`, so there is one source of truth.
- `status` is `pending` or `submitted`; `submitted_at` and `score` feed the ML features (late rate, days early, mean score).
- `study_sessions.studied_on` is a date, so "active days in the last 14" is a simple distinct-date count.
- `predictions` keeps history and the `model_version` that produced each score.
- Passwords are stored only as bcrypt hashes.
