#!/usr/bin/env python3
"""
Script to fix NULL archived values in the database.
Run with: python fix_archived.py
"""

import sys
import os

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from main.models import Milestone

def fix_archived_values():
    """Fix all NULL archived values in the database"""
    with app.app_context():
        try:
            # Count and fix NULL archived values
            null_archived = Milestone.query.filter(Milestone.archived.is_(None)).all()
            print(f"Found {len(null_archived)} milestones with NULL archived value")
            
            for milestone in null_archived:
                print(f"  - Fixing milestone #{milestone.id}: '{milestone.title}'")
                milestone.archived = False
                # If archived_date exists but archived is False/None, clear it
                if milestone.archived_date and not milestone.archived:
                    milestone.archived_date = None
            
            db.session.commit()
            print(f"✓ Successfully fixed {len(null_archived)} milestones")
            
            # Verify the fix
            still_null = Milestone.query.filter(Milestone.archived.is_(None)).count()
            print(f"✓ After fix: {still_null} milestones still have NULL archived value")
            
            # Also fix any archived=True without archived_date
            archived_without_date = Milestone.query.filter(
                Milestone.archived == True,
                Milestone.archived_date.is_(None)
            ).all()
            
            if archived_without_date:
                print(f"Found {len(archived_without_date)} archived milestones without date")
                for milestone in archived_without_date:
                    print(f"  - Adding date to milestone #{milestone.id}")
                    milestone.archived_date = db.func.now()
                
                db.session.commit()
                print(f"✓ Added dates to {len(archived_without_date)} archived milestones")
            
            return True
            
        except Exception as e:
            print(f"✗ Error: {str(e)}")
            db.session.rollback()
            return False

if __name__ == "__main__":
    print("=== Fixing NULL archived values ===")
    if fix_archived_values():
        print("=== Fix completed successfully ===")
    else:
        print("=== Fix failed ===")
        sys.exit(1)