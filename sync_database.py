#!/usr/bin/env python3
"""
Database Migration Script
Safe programmatic wrapper around Flask-Migrate / Alembic.
"""

import os
import sys
import argparse
from flask import Flask
from flask_migrate import (
    Migrate,
    upgrade,
    migrate,
    init,
    stamp,
    downgrade,
    current,
    history
)
from main.config import Config
from main.models import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MIGRATIONS_DIR = os.path.join(BASE_DIR, "migrations")


# -------------------- APP FACTORY --------------------

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    Migrate(app, db)
    return app


# -------------------- HELPERS --------------------

def migrations_exist():
    return os.path.exists(MIGRATIONS_DIR)


def require_migrations():
    if not migrations_exist():
        print("❌ migrations/ directory not found.")
        print("👉 Run: python migrate_db.py --init")
        return False
    return True


# -------------------- COMMANDS --------------------

def init_migrations():
    if migrations_exist():
        print("⚠️  migrations/ already exists. Skipping init.")
        return True

    print("🔧 Initializing migrations...")
    try:
        with create_app().app_context():
            init(directory=MIGRATIONS_DIR)
        print("✅ Migrations initialized.")
        return True
    except Exception as e:
        print(f"❌ Init failed: {e}")
        return False


def create_migration(message):
    if not require_migrations():
        return False

    print("📝 Creating migration...")
    try:
        with create_app().app_context():
            migrate(message=message, directory=MIGRATIONS_DIR)
        print("✅ Migration created.")
        return True
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False


def apply_migrations():
    if not require_migrations():
        return False

    print("🚀 Applying migrations...")
    try:
        with create_app().app_context():
            upgrade(directory=MIGRATIONS_DIR)
        print("✅ Database upgraded.")
        return True
    except Exception as e:
        print(f"❌ Upgrade failed: {e}")
        return False


def rollback_migration(revision):
    if not require_migrations():
        return False

    print(f"↩️  Rolling back to {revision}...")
    try:
        with create_app().app_context():
            downgrade(revision=revision, directory=MIGRATIONS_DIR)
        print("✅ Rollback complete.")
        return True
    except Exception as e:
        print(f"❌ Rollback failed: {e}")
        return False


def stamp_migrations(revision):
    if not require_migrations():
        return False

    print(f"🏷️  Stamping DB with {revision}...")
    try:
        with create_app().app_context():
            stamp(revision=revision, directory=MIGRATIONS_DIR)
        print("✅ Database stamped.")
        return True
    except Exception as e:
        print(f"❌ Stamp failed: {e}")
        return False


def show_status():
    if not require_migrations():
        return False

    print("📊 Migration Status\n")

    try:
        with create_app().app_context():
            print("▶ Current revision:")
            current(directory=MIGRATIONS_DIR)

            print("\n▶ Migration history:")
            history(directory=MIGRATIONS_DIR)

        return True
    except Exception as e:
        print(f"❌ Status failed: {e}")
        return False


# -------------------- CLI --------------------

def main():
    parser = argparse.ArgumentParser(description="Database Migration Manager")

    parser.add_argument("--init", action="store_true", help="Initialize migrations")
    parser.add_argument("--create", nargs="?", const="Auto migration", help="Create migration")
    parser.add_argument("--apply", action="store_true", help="Apply migrations")
    parser.add_argument("--status", action="store_true", help="Show migration status")
    parser.add_argument("--rollback", nargs="?", const="-1", help="Rollback (default: -1)")
    parser.add_argument("--stamp", nargs="?", const="head", help="Stamp DB (default: head)")

    args = parser.parse_args()

    if not any(vars(args).values()):
        parser.print_help()
        return 1

    if args.init:
        return 0 if init_migrations() else 1
    if args.create is not None:
        return 0 if create_migration(args.create) else 1
    if args.apply:
        return 0 if apply_migrations() else 1
    if args.status:
        return 0 if show_status() else 1
    if args.rollback is not None:
        return 0 if rollback_migration(args.rollback) else 1
    if args.stamp is not None:
        return 0 if stamp_migrations(args.stamp) else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
