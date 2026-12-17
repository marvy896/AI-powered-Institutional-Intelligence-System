from pathlib import Path
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "ai_iis.db"
SCHEMA_PATH = PROJECT_ROOT / "src" / "schema.sql"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database(db_path: Path = DB_PATH) -> None:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection(db_path) as conn:
        conn.executescript(schema)
        # Migrate Phase 1's fixed 40/60 CA/exam limits to flexible 0-100
        # component storage. The total_score remains constrained to 0-100.
        result = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='results'"
        ).fetchone()
        table_sql = result[0] if result else ""
        if "ca_score BETWEEN 0 AND 40" in table_sql and "exam_score BETWEEN 0 AND 60" in table_sql:
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.executescript(
                """BEGIN;
                CREATE TABLE results_new (
                    result_id TEXT PRIMARY KEY,
                    student_id TEXT NOT NULL,
                    course_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    ca_score REAL DEFAULT 0 CHECK (ca_score BETWEEN 0 AND 100),
                    exam_score REAL DEFAULT 0 CHECK (exam_score BETWEEN 0 AND 100),
                    total_score REAL NOT NULL CHECK (total_score BETWEEN 0 AND 100),
                    grade TEXT,
                    grade_point REAL,
                    result_status TEXT DEFAULT 'Published' CHECK (result_status IN ('Draft', 'Submitted', 'Approved', 'Published', 'Withheld')),
                    FOREIGN KEY (student_id) REFERENCES students(student_id),
                    FOREIGN KEY (course_id) REFERENCES courses(course_id),
                    FOREIGN KEY (session_id) REFERENCES academic_sessions(session_id),
                    UNIQUE (student_id, course_id, session_id)
                );
                INSERT INTO results_new SELECT * FROM results;
                DROP TABLE results;
                ALTER TABLE results_new RENAME TO results;
                CREATE INDEX IF NOT EXISTS idx_results_session ON results(session_id);
                CREATE INDEX IF NOT EXISTS idx_results_student ON results(student_id);
                COMMIT;
                """
            )
            conn.execute("PRAGMA foreign_keys = ON")


if __name__ == "__main__":
    initialize_database()
    print(f"Database initialized: {DB_PATH}")
