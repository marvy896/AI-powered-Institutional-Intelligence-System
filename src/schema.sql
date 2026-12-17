PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS departments (
    department_id TEXT PRIMARY KEY,
    department_name TEXT NOT NULL UNIQUE,
    school_name TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS programmes (
    programme_id TEXT PRIMARY KEY,
    programme_name TEXT NOT NULL,
    award_type TEXT NOT NULL CHECK (award_type IN ('ND', 'HND', 'Other')),
    department_id TEXT NOT NULL,
    duration_years INTEGER,
    FOREIGN KEY (department_id) REFERENCES departments(department_id),
    UNIQUE (programme_name, department_id)
);

CREATE TABLE IF NOT EXISTS students (
    student_id TEXT PRIMARY KEY,
    registration_number TEXT NOT NULL UNIQUE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    other_names TEXT,
    gender TEXT CHECK (gender IN ('Male', 'Female', 'Other', 'Prefer not to say')),
    department_id TEXT NOT NULL,
    programme_id TEXT NOT NULL,
    current_level TEXT,
    admission_session TEXT,
    student_status TEXT DEFAULT 'Active' CHECK (student_status IN ('Active', 'Graduated', 'Withdrawn', 'Suspended')),
    FOREIGN KEY (department_id) REFERENCES departments(department_id),
    FOREIGN KEY (programme_id) REFERENCES programmes(programme_id)
);

CREATE TABLE IF NOT EXISTS staff (
    staff_id TEXT PRIMARY KEY,
    staff_number TEXT UNIQUE,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    department_id TEXT NOT NULL,
    role TEXT,
    email TEXT,
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
);

CREATE TABLE IF NOT EXISTS academic_sessions (
    session_id TEXT PRIMARY KEY,
    session_name TEXT NOT NULL UNIQUE,
    semester TEXT NOT NULL CHECK (semester IN ('First', 'Second', 'Third')),
    start_date TEXT,
    end_date TEXT,
    is_current INTEGER DEFAULT 0 CHECK (is_current IN (0, 1))
);

CREATE TABLE IF NOT EXISTS courses (
    course_id TEXT PRIMARY KEY,
    course_code TEXT NOT NULL UNIQUE,
    course_title TEXT NOT NULL,
    credit_units INTEGER NOT NULL CHECK (credit_units > 0),
    department_id TEXT NOT NULL,
    level TEXT,
    semester TEXT CHECK (semester IN ('First', 'Second', 'Third')),
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
);

CREATE TABLE IF NOT EXISTS course_registrations (
    registration_id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL,
    course_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    registration_date TEXT,
    registration_status TEXT DEFAULT 'Registered' CHECK (registration_status IN ('Registered', 'Approved', 'Dropped')),
    FOREIGN KEY (student_id) REFERENCES students(student_id),
    FOREIGN KEY (course_id) REFERENCES courses(course_id),
    FOREIGN KEY (session_id) REFERENCES academic_sessions(session_id),
    UNIQUE (student_id, course_id, session_id)
);

CREATE TABLE IF NOT EXISTS results (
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

CREATE TABLE IF NOT EXISTS result_submissions (
    submission_id TEXT PRIMARY KEY,
    department_id TEXT NOT NULL,
    course_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    staff_id TEXT,
    submission_status TEXT NOT NULL DEFAULT 'Pending' CHECK (submission_status IN ('Pending', 'Submitted', 'Approved', 'Returned')),
    submitted_at TEXT,
    approved_at TEXT,
    remarks TEXT,
    FOREIGN KEY (department_id) REFERENCES departments(department_id),
    FOREIGN KEY (course_id) REFERENCES courses(course_id),
    FOREIGN KEY (session_id) REFERENCES academic_sessions(session_id),
    FOREIGN KEY (staff_id) REFERENCES staff(staff_id),
    UNIQUE (course_id, session_id)
);

CREATE INDEX IF NOT EXISTS idx_students_department ON students(department_id);
CREATE INDEX IF NOT EXISTS idx_results_session ON results(session_id);
CREATE INDEX IF NOT EXISTS idx_results_student ON results(student_id);
CREATE INDEX IF NOT EXISTS idx_submissions_status ON result_submissions(submission_status);
