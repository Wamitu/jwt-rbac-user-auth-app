"""
Seed script — creates 3 roles and 3 users (one per role).

Run inside the container:
    docker compose exec web python -m db.seed

Or locally (with DATABASE_URL set):
    python -m db.seed

Seeded credentials
──────────────────
super_admin : alice@example.com  / SuperAdmin1!
admin       : bob@example.com    / Admin1234!
user        : charlie@example.com / User1234!
"""

import sys
import os

# Allow running as `python db/seed.py` from the project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from db.session import SessionLocal
from db.models.role import Role
from db.models.user import User
from core.security import hash_password

ROLES = [
    {
        "title": "super_admin",
        "description": "Full system access — can manage all users, roles, and system settings.",
    },
    {
        "title": "admin",
        "description": "Administrative access — can manage users and view audit logs.",
    },
    {
        "title": "user",
        "description": "Standard user — can view and update their own profile.",
    },
]

USERS = [
    {
        "first_name": "Alice",
        "last_name": "Admin",
        "email": "alice@example.com",
        "phone": "+254700000001",
        "password": "SuperAdmin1!",
        "role_title": "super_admin",
    },
    {
        "first_name": "Bob",
        "last_name": "Manager",
        "email": "bob@example.com",
        "phone": "+254700000002",
        "password": "Admin1234!",
        "role_title": "admin",
    },
    {
        "first_name": "Charlie",
        "last_name": "User",
        "email": "charlie@example.com",
        "phone": "+254700000003",
        "password": "User1234!",
        "role_title": "user",
    },
]


def seed():
    db = SessionLocal()
    try:
        # ── Roles ──────────────────────────────────────────────────────────
        role_map: dict[str, Role] = {}
        for r in ROLES:
            existing = db.query(Role).filter(Role.title == r["title"]).first()
            if existing:
                role_map[r["title"]] = existing
                print(f"  role exists   → {r['title']}")
            else:
                role = Role(**r)
                db.add(role)
                db.flush()
                role_map[r["title"]] = role
                print(f"  role created  → {r['title']}")

        db.commit()

        # ── Users ──────────────────────────────────────────────────────────
        for u in USERS:
            if db.query(User).filter(User.email == u["email"]).first():
                print(f"  user exists   → {u['email']}")
                continue
            user = User(
                first_name=u["first_name"],
                last_name=u["last_name"],
                email=u["email"],
                phone=u["phone"],
                hashed_password=hash_password(u["password"]),
                role_id=role_map[u["role_title"]].id,
            )
            db.add(user)
            print(f"  user created  → {u['email']} ({u['role_title']})")

        db.commit()
        print("\nSeed complete.")
    except Exception as exc:
        db.rollback()
        print(f"\nSeed failed: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
