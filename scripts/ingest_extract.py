"""Loads the current full extract into TargetSystemRecord — a loose stand-in
for an FDMEE-style load into a downstream target application.

Run directly against DATABASE_URL:
    .venv/bin/python -m scripts.ingest_extract
"""

import json

from app.core.database import SessionLocal
from app.models.target_system_record import TargetSystemRecord
from app.services.extract import full_extract


def ingest() -> int:
    db = SessionLocal()
    try:
        extract = full_extract(db)
        db.query(TargetSystemRecord).delete()
        for node in extract["nodes"]:
            db.add(TargetSystemRecord(node_id=node["id"], payload=json.dumps(node)))
        db.commit()
        return len(extract["nodes"])
    finally:
        db.close()


if __name__ == "__main__":
    row_count = ingest()
    print(f"Loaded {row_count} rows into TargetSystemRecord")
