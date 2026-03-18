#!/usr/bin/env python3
"""Backup database before schema changes."""
import shutil
from datetime import datetime
from pathlib import Path

DB_PATH = Path.home() / ".garmin_hrm" / "hrm.db"
BACKUP_DIR = Path.home() / ".garmin_hrm" / "backups"


def backup_database() -> Path | None:
    """Create timestamped backup of database."""
    if not DB_PATH.exists():
        print("⚠️  No database to backup")
        return None

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"hrm_backup_{timestamp}.db"

    shutil.copy2(DB_PATH, backup_path)

    size_mb = backup_path.stat().st_size / 1024 / 1024
    print(f"✓ Backup created: {backup_path}")
    print(f"  Size: {size_mb:.2f} MB")

    # Clean old backups (keep last 10)
    backups = sorted(BACKUP_DIR.glob("hrm_backup_*.db"), key=lambda p: p.stat().st_mtime)
    if len(backups) > 10:
        for old_backup in backups[:-10]:
            old_backup.unlink()
            print(f"  Removed old backup: {old_backup.name}")

    return backup_path


if __name__ == "__main__":
    backup_database()
