#!/usr/bin/env python3
"""
Restore database from latest backup
"""
import os
import glob
import shutil

def find_latest_backup():
    """Find the most recent backup file"""
    backup_files = glob.glob('instance/database.db.backup_*')
    if not backup_files:
        print("❌ No backup files found")
        return None
    
    # Sort by modification time (newest first)
    backup_files.sort(key=os.path.getmtime, reverse=True)
    latest_backup = backup_files[0]
    
    return latest_backup

def restore_database():
    """Restore database from backup"""
    print("=" * 60)
    print("DATABASE RESTORE FROM BACKUP")
    print("=" * 60)
    
    # Find latest backup
    backup_file = find_latest_backup()
    if not backup_file:
        return
    
    print(f"\n📦 Found backup: {backup_file}")
    print(f"   Size: {os.path.getsize(backup_file) / 1024:.1f} KB")
    print(f"   Modified: {time.ctime(os.path.getmtime(backup_file))}")
    
    # Ask for confirmation
    response = input("\nRestore database from this backup? (y/N): ").strip().lower()
    if response not in ['y', 'yes']:
        print("Cancelled.")
        return
    
    # Current database info
    current_db = 'instance/database.db'
    if os.path.exists(current_db):
        print(f"\n⚠️  Current database: {current_db}")
        print(f"   Size: {os.path.getsize(current_db) / 1024:.1f} KB")
        print(f"   Modified: {time.ctime(os.path.getmtime(current_db))}")
        
        # Create backup of current state before restore
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        pre_restore_backup = f"{current_db}.pre_restore_{timestamp}"
        shutil.copy2(current_db, pre_restore_backup)
        print(f"   Created pre-restore backup: {pre_restore_backup}")
    
    # Restore
    try:
        shutil.copy2(backup_file, current_db)
        print(f"\n✅ Restored: {backup_file} -> {current_db}")
        
        # Verify
        if os.path.exists(current_db):
            print(f"✅ Database restored successfully")
            print(f"   New size: {os.path.getsize(current_db) / 1024:.1f} KB")
    except Exception as e:
        print(f"\n❌ Error during restore: {e}")

if __name__ == '__main__':
    import time
    restore_database()