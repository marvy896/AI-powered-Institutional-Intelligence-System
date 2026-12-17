import getpass

from src.database import get_connection, initialize_database
from src.auth import initialize_auth_db, create_user


def bootstrap_admin():
    print("=" * 45)
    print("AI-IIS INITIAL ADMINISTRATOR SETUP")
    print("=" * 45)

    initialize_database()

    conn = get_connection()

    try:
        initialize_auth_db(conn)

        existing_admin = conn.execute(
            """
            SELECT user_id
            FROM users
            WHERE role = 'admin'
            LIMIT 1
            """
        ).fetchone()

        if existing_admin:
            print("\nAn administrator already exists.")
            print("Initial administrator setup is blocked.")
            return

        username = input(
            "Enter administrator username: "
        ).strip()

        if len(username) < 3:
            print("\nUsername must be at least 3 characters.")
            return

        password = getpass.getpass(
            "Enter administrator password: "
        )

        if len(password) < 12:
            print("\nPassword must be at least 12 characters.")
            return

        confirm_password = getpass.getpass(
            "Confirm administrator password: "
        )

        if password != confirm_password:
            print("\nPasswords do not match.")
            return

        create_user(
            conn=conn,
            username=username,
            password=password,
            role="admin",
            department_id=None
        )

        print("\n" + "=" * 45)
        print("ADMINISTRATOR CREATED SUCCESSFULLY!")
        print("=" * 45)
        print(f"Username: {username}")
        print("Role: admin")
        print("You can now log in to AI-IIS.")

    except Exception as e:
        print(f"\nError creating administrator: {e}")

    finally:
        conn.close()


if __name__ == "__main__":
    bootstrap_admin()