-- Owner: Askary. Runs only when the database volume is first created.
-- Keep in sync with backend/app/models.py and docs/database.md.
-- To re-run after changes:  docker compose down -v   then   docker compose up --build

SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  email         VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  name          VARCHAR(100) NOT NULL,
  program       VARCHAR(150) NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS courses (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  user_id    INT NOT NULL,
  name       VARCHAR(150) NOT NULL,
  code       VARCHAR(30) NULL,
  start_date DATE NULL,
  end_date   DATE NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_courses_user_id (user_id),
  CONSTRAINT fk_courses_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT ck_courses_dates CHECK (start_date IS NULL OR end_date IS NULL OR end_date >= start_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS assignments (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  course_id    INT NOT NULL,
  title        VARCHAR(200) NOT NULL,
  due_at       DATETIME NOT NULL,
  weight       DOUBLE NOT NULL DEFAULT 10,
  estimated_hours DOUBLE NULL,
  status       VARCHAR(20) NOT NULL DEFAULT 'pending',
  submitted_at DATETIME NULL,
  score        DOUBLE NULL,
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_assignments_course_id (course_id),
  INDEX ix_assignments_due_at (due_at),
  CONSTRAINT fk_assignments_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  CONSTRAINT ck_assignments_weight CHECK (weight BETWEEN 0 AND 100),
  CONSTRAINT ck_assignments_score CHECK (score IS NULL OR score BETWEEN 0 AND 100),
  CONSTRAINT ck_assignments_hours CHECK (estimated_hours IS NULL OR (estimated_hours > 0 AND estimated_hours <= 200))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS study_sessions (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  user_id    INT NOT NULL,
  course_id  INT NOT NULL,
  studied_on DATE NOT NULL,
  minutes    INT NOT NULL,
  notes      VARCHAR(500) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_study_user_id (user_id),
  INDEX ix_study_course_id (course_id),
  INDEX ix_study_studied_on (studied_on),
  CONSTRAINT fk_study_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_study_course FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  CONSTRAINT ck_study_minutes CHECK (minutes BETWEEN 1 AND 1440)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS predictions (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  assignment_id INT NOT NULL,
  risk          DOUBLE NOT NULL,
  level         VARCHAR(10) NOT NULL,
  reasons       JSON NOT NULL,
  model_version VARCHAR(30) NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_predictions_assignment_id (assignment_id),
  CONSTRAINT fk_predictions_assignment FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS schedule_blocks (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  user_id       INT NOT NULL,
  assignment_id INT NOT NULL,
  planned_date  DATE NOT NULL,
  minutes       INT NOT NULL,
  created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_schedule_user_id (user_id),
  INDEX ix_schedule_assignment_id (assignment_id),
  CONSTRAINT fk_schedule_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_schedule_assignment FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
