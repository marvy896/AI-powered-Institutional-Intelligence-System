from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime, timezone


# =========================================================
# AUTHENTICATION CONFIGURATION
# =========================================================

PASSWORD_ITERATIONS = 600_000
SALT_BYTES = 32
HASH_NAME = "sha256"

VALID_ROLES = {
    "admin",
    "management",
    "hod",
    "data_officer",
    "lecturer",
}


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

def initialize_auth_db(conn: sqlite3.Connection) -> None:
    """
    Create the authentication table if it does not exist.
    Uses the existing AI-IIS SQLite database connection.
    """
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            role TEXT NOT NULL,
            department_id INTEGER,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            last_login TEXT,

            CHECK (role IN (
                'admin',
                'management',
                'hod',
                'data_officer',
                'lecturer'
            )),

            CHECK (is_active IN (0, 1))
        )
    """)

    conn.commit()


# =========================================================
# PASSWORD HASHING
# =========================================================

def hash_password(password: str) -> tuple[str, str]:
    """
    Hash a password using PBKDF2-HMAC-SHA256.

    Returns:
        (password_hash, salt_hex)
    """

    if not isinstance(password, str):
        raise ValueError("Password must be a string.")

    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters long.")

    salt = secrets.token_bytes(SALT_BYTES)

    password_hash = hashlib.pbkdf2_hmac(
        HASH_NAME,
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
    )

    return password_hash.hex(), salt.hex()


def verify_password(
    password: str,
    stored_hash: str,
    stored_salt: str,
) -> bool:
    """
    Verify a supplied password against its stored hash.
    """

    try:
        salt = bytes.fromhex(stored_salt)

        candidate_hash = hashlib.pbkdf2_hmac(
            HASH_NAME,
            password.encode("utf-8"),
            salt,
            PASSWORD_ITERATIONS,
        ).hex()

        return hmac.compare_digest(
            candidate_hash,
            stored_hash,
        )

    except (ValueError, TypeError, AttributeError):
        return False


# =========================================================
# USER CREATION
# =========================================================

def create_user(
    conn: sqlite3.Connection,
    username: str,
    password: str,
    role: str,
    department_id: int | None = None,
) -> int:
    """
    Create a new AI-IIS user.

    Returns:
        Newly created user_id.
    """

    username = username.strip()
    role = role.strip().lower()

    if not username:
        raise ValueError("Username cannot be empty.")

    if len(username) < 3:
        raise ValueError("Username must be at least 3 characters.")

    if role not in VALID_ROLES:
        raise ValueError("Invalid user role.")

    password_hash, password_salt = hash_password(password)

    created_at = datetime.now(timezone.utc).isoformat()

    try:
        cursor = conn.execute(
            """
            INSERT INTO users (
                username,
                password_hash,
                password_salt,
                role,
                department_id,
                is_active,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, 1, ?)
            """,
            (
                username,
                password_hash,
                password_salt,
                role,
                department_id,
                created_at,
            ),
        )

        conn.commit()

        return int(cursor.lastrowid)

    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise ValueError(
            "Username already exists."
        ) from exc


# =========================================================
# LOGIN AUTHENTICATION
# =========================================================

def authenticate_user(
    conn: sqlite3.Connection,
    username: str,
    password: str,
) -> dict | None:
    """
    Authenticate a user.

    Returns:
        User information if credentials are valid.
        None if authentication fails.
    """

    username = username.strip()

    user = conn.execute(
        """
        SELECT
            user_id,
            username,
            password_hash,
            password_salt,
            role,
            department_id,
            is_active
        FROM users
        WHERE username = ?
        """,
        (username,),
    ).fetchone()

    if user is None:
        return None

    if not user["is_active"]:
        return None

    if not verify_password(
        password,
        user["password_hash"],
        user["password_salt"],
    ):
        return None

    # Record successful login
    last_login = datetime.now(timezone.utc).isoformat()

    conn.execute(
        """
        UPDATE users
        SET last_login = ?
        WHERE user_id = ?
        """,
        (last_login, user["user_id"]),
    )

    conn.commit()

    # Never return the password or its hash to the application.
    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "role": user["role"],
        "department_id": user["department_id"],
    }


# =========================================================
# ACCOUNT MANAGEMENT
# =========================================================

def set_user_active(
    conn: sqlite3.Connection,
    user_id: int,
    is_active: bool,
) -> None:
    """
    Activate or deactivate an account.
    """

    conn.execute(
        """
        UPDATE users
        SET is_active = ?
        WHERE user_id = ?
        """,
        (int(is_active), user_id),
    )

    conn.commit()


def change_password(
    conn: sqlite3.Connection,
    user_id: int,
    new_password: str,
) -> None:
    """
    Set a new password for an existing user.
    """

    password_hash, password_salt = hash_password(
        new_password
    )

    conn.execute(
        """
        UPDATE users
        SET password_hash = ?,
            password_salt = ?
        WHERE user_id = ?
        """,
        (
            password_hash,
            password_salt,
            user_id,
        ),
    )

    conn.commit()


# =========================================================
# ROLE CHECKING
# =========================================================

def user_has_role(
    user: dict | None,
    allowed_roles: set[str] | list[str],
) -> bool:
    """
    Check whether a logged-in user has the required role.
    """

    if not user:
        return False

    return user.get("role") in allowed_roles


# =========================================================
# ROLE-BASED ACCESS CONTROL (RBAC)
# =========================================================

# All permissions recognized by AI-IIS.
ALL_PERMISSIONS = {
    # Institutional dashboard
    "view_executive_overview",
    "view_academic_performance",
    "view_student_early_warning",
    "view_course_department",
    "view_result_operations",
    "view_machine_learning",
    "use_ai_decision_support",

    # Department-level access
    "view_department_academic_performance",
    "view_department_student_early_warning",
    "view_department_course_analytics",
    "view_department_result_operations",
    "use_department_ai_support",

    # Lecturer-level access
    "view_assigned_course_analytics",
    "view_assigned_student_performance",
    "view_assigned_result_records",
    "submit_course_results",

    # Data operations
    "import_academic_data",
    "upload_results",
    "edit_result_records",
    "view_data_quality",

    # Administration
    "manage_users",
    "manage_grading_configuration",
    "manage_system_settings",
}


# Permissions assigned to each role.
ROLE_PERMISSIONS = {
    "admin": ALL_PERMISSIONS,

    "management": {
        "view_executive_overview",
        "view_academic_performance",
        "view_student_early_warning",
        "view_course_department",
        "view_result_operations",
        "view_machine_learning",
        "use_ai_decision_support",
    },

    "hod": {
        "view_department_academic_performance",
        "view_department_student_early_warning",
        "view_department_course_analytics",
        "view_department_result_operations",
        "use_department_ai_support",
    },

    "data_officer": {
        "view_result_operations",
        "import_academic_data",
        "upload_results",
        "edit_result_records",
        "view_data_quality",
    },

    "lecturer": {
        "view_assigned_course_analytics",
        "view_assigned_student_performance",
        "view_assigned_result_records",
        "submit_course_results",
    },
}


# =========================================================
# PERMISSION CHECKING
# =========================================================

def get_user_permissions(user: dict | None) -> set[str]:
    """
    Return the permissions assigned to a logged-in user.

    Returns an empty set for missing or invalid users.
    """

    if not user:
        return set()

    role = user.get("role")

    if not isinstance(role, str):
        return set()

    role = role.strip().lower()

    return set(ROLE_PERMISSIONS.get(role, set()))


def has_permission(
    user: dict | None,
    permission: str,
) -> bool:
    """
    Check whether a user has a specific permission.

    Example:
        has_permission(user, "manage_users")
    """

    if not user or not isinstance(permission, str):
        return False

    return permission in get_user_permissions(user)


def require_permission(
    user: dict | None,
    permission: str,
) -> None:
    """
    Raise PermissionError when a user lacks a permission.

    Use this to protect sensitive application operations.
    """

    if not has_permission(user, permission):
        raise PermissionError(
            f"Access denied. Required permission: {permission}"
        )
