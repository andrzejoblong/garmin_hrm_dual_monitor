#!/usr/bin/env python3
"""Import CSV file back to database."""
import asyncio
import csv
import sys
from datetime import datetime
from pathlib import Path

# Add parent to path to import from src
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from garmin_hrm_dual_monitor.database import get_engine, init_db
from garmin_hrm_dual_monitor.models import HeartRateSample, Training, TrainingStatus
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession


async def import_csv(csv_path: Path, training_name: str | None = None) -> None:
    """Import CSV file to database."""
    await init_db()

    session_factory = sessionmaker(
        get_engine(), class_=AsyncSession, expire_on_commit=False
    )

    print(f"📂 Reading CSV: {csv_path}")

    with open(csv_path, "r") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if not rows:
        print("❌ CSV file is empty!")
        return

    print(f"✓ Found {len(rows)} samples")

    # Extract timestamps for training period
    first_ts = datetime.fromisoformat(rows[0]["timestamp"])
    last_ts = datetime.fromisoformat(rows[-1]["timestamp"])

    print(f"📅 Training period: {first_ts} to {last_ts}")

    # Create training session
    async with session_factory() as session:
        training = Training(
            name=training_name or f"Imported: {csv_path.stem}",
            started_at=first_ts,
            ended_at=last_ts,
            status=TrainingStatus.completed,
        )
        session.add(training)
        await session.commit()
        await session.refresh(training)
        training_id = training.id
        print(f"✓ Created training session #{training_id}: {training.name}")

    # Import samples in batches
    batch_size = 500
    async with session_factory() as session:
        for i in range(0, len(rows), batch_size):
            batch = rows[i : i + batch_size]
            samples = []

            for row in batch:
                timestamp = datetime.fromisoformat(row["timestamp"])
                heart_rate = int(row["heart_rate"])
                contact_detected = row["contact_detected"].lower() == "true"
                rr_avg_ms = float(row["rr_avg_ms"]) if row["rr_avg_ms"] else None
                rr_count = int(row["rr_count"])
                rr_intervals_str = row.get("rr_intervals_ms", "")
                raw_data = row.get("raw_data")

                sample = HeartRateSample(
                    training_id=training_id,
                    timestamp=timestamp,
                    heart_rate=heart_rate,
                    contact_detected=contact_detected,
                    rr_avg_ms=rr_avg_ms,
                    rr_count=rr_count,
                    raw_data=raw_data,
                )

                # Parse RR intervals
                if rr_intervals_str and rr_intervals_str.strip():
                    try:
                        rr_intervals = [
                            float(x.strip())
                            for x in rr_intervals_str.split(",")
                            if x.strip()
                        ]
                        sample.set_rr_intervals(rr_intervals)
                    except ValueError:
                        pass

                samples.append(sample)

            session.add_all(samples)
            await session.commit()
            print(f"  ✓ Imported {i + len(batch)}/{len(rows)} samples")

    print(f"\n✅ Import complete!")
    print(f"   Training ID: {training_id}")
    print(f"   Samples: {len(rows)}")
    print(f"   Duration: {last_ts - first_ts}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Import CSV to database")
    parser.add_argument("csv_file", type=Path, help="CSV file to import")
    parser.add_argument("--name", type=str, help="Training name", default=None)

    args = parser.parse_args()

    if not args.csv_file.exists():
        print(f"❌ File not found: {args.csv_file}")
        sys.exit(1)

    asyncio.run(import_csv(args.csv_file, args.name))
