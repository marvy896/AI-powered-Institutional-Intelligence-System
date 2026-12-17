
from src.auth import (
    has_permission,
    get_user_permissions,
    require_permission,
)


def make_user(role):
    return {
        "user_id": 1,
        "username": f"test_{role}",
        "role": role,
        "department_id": 1,
    }


print("=" * 50)
print("AI-IIS ROLE PERMISSION TESTS")
print("=" * 50)

# TEST 1: Administrator
admin = make_user("admin")

assert has_permission(admin, "manage_users")
assert has_permission(admin, "manage_system_settings")
print("PASS: Administrator has full permissions")

# TEST 2: Management
management = make_user("management")

assert has_permission(
    management, "view_executive_overview"
)
assert has_permission(
    management, "view_machine_learning"
)
assert not has_permission(
    management, "manage_users"
)
print("PASS: Management permissions")

# TEST 3: HOD
hod = make_user("hod")

assert has_permission(
    hod, "view_department_academic_performance"
)
assert not has_permission(
    hod, "manage_users"
)
print("PASS: HOD permissions")

# TEST 4: Data Officer
officer = make_user("data_officer")

assert has_permission(officer, "upload_results")
assert has_permission(officer, "import_academic_data")
assert not has_permission(
    officer, "manage_grading_configuration"
)
print("PASS: Data Officer permissions")

# TEST 5: Lecturer
lecturer = make_user("lecturer")

assert has_permission(
    lecturer, "view_assigned_course_analytics"
)
assert has_permission(
    lecturer, "submit_course_results"
)
assert not has_permission(
    lecturer, "manage_users"
)
print("PASS: Lecturer permissions")

# TEST 6: Invalid user
assert not has_permission(None, "manage_users")
print("PASS: Invalid user rejected")

# TEST 7: Unauthorized action
try:
    require_permission(lecturer, "manage_users")
    raise AssertionError("Unauthorized access was allowed")
except PermissionError:
    print("PASS: Unauthorized action blocked")

# TEST 8: Unknown role
unknown_user = make_user("unknown")
assert get_user_permissions(unknown_user) == set()
print("PASS: Unknown role has no permissions")

print("=" * 50)
print("ALL PERMISSION TESTS PASSED!")
print("=" * 50)
