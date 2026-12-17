import sqlite3

from src.auth import (
    initialize_auth_db,
    create_user,
    authenticate_user,
    verify_password,
    set_user_active,
)


# Create an isolated test database in memory
conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row

print("Initializing authentication database...")

initialize_auth_db(conn)


# ---------------------------------------------------------
# TEST 1: CREATE USER
# ---------------------------------------------------------

print("\nTEST 1: Creating test administrator")

user_id = create_user(
    conn=conn,
    username="testadmin",
    password="TestAdmin@2026Secure",
    role="admin",
)

print("User created successfully:", user_id)


# ---------------------------------------------------------
# TEST 2: VALID LOGIN
# ---------------------------------------------------------

print("\nTEST 2: Valid login")

user = authenticate_user(
    conn,
    "testadmin",
    "TestAdmin@2026Secure",
)

assert user is not None
assert user["username"] == "testadmin"
assert user["role"] == "admin"

print("PASS: Valid login accepted")


# ---------------------------------------------------------
# TEST 3: INVALID PASSWORD
# ---------------------------------------------------------

print("\nTEST 3: Invalid password")

user = authenticate_user(
    conn,
    "testadmin",
    "WrongPassword123!",
)

assert user is None

print("PASS: Invalid password rejected")


# ---------------------------------------------------------
# TEST 4: PASSWORD HASH VERIFICATION
# ---------------------------------------------------------

print("\nTEST 4: Password hash verification")

record = conn.execute(
    """
    SELECT password_hash, password_salt
    FROM users
    WHERE username = ?
    """,
    ("testadmin",),
).fetchone()

assert verify_password(
    "TestAdmin@2026Secure",
    record["password_hash"],
    record["password_salt"],
)

assert not verify_password(
    "WrongPassword123!",
    record["password_hash"],
    record["password_salt"],
)

print("PASS: Password hashing and verification")


# ---------------------------------------------------------
# TEST 5: DISABLE USER
# ---------------------------------------------------------

print("\nTEST 5: Disable account")

set_user_active(conn, user_id, False)

user = authenticate_user(
    conn,
    "testadmin",
    "TestAdmin@2026Secure",
)

assert user is None

print("PASS: Disabled account rejected")


# ---------------------------------------------------------
# TEST 6: DUPLICATE USERNAME
# ---------------------------------------------------------

print("\nTEST 6: Duplicate username")

try:
    create_user(
        conn,
        "testadmin",
        "AnotherSecurePassword@2026",
        "admin",
    )

    raise AssertionError(
        "Duplicate username should not be accepted."
    )

except ValueError as exc:
    assert "already exists" in str(exc)

print("PASS: Duplicate username rejected")


# ---------------------------------------------------------
# FINAL RESULT
# ---------------------------------------------------------

print("\n" + "=" * 50)
print("ALL AUTHENTICATION TESTS PASSED!")
print("=" * 50)

conn.close()