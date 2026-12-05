"""SQLite database connection, initialization, and CRUD helpers."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from database.seed_data import DISEASE_CATALOG, REFERENCE_CROPS

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_connection(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with foreign key enforcement and Row mapping."""
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str, seed_reference: bool = True) -> None:
    """Create database tables from schema.sql and optionally seed reference data."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection(db_path) as conn:
        conn.executescript(schema_sql)
        if seed_reference:
            _seed_reference_records(conn)
        conn.commit()


def _seed_reference_records(conn: sqlite3.Connection) -> None:
    """Idempotently upsert crops, all 21 PlantVillage disease records, and treatments."""
    # Remove legacy Stage 5 placeholder label if present from earlier database initialization.
    conn.execute(
        "DELETE FROM diseases WHERE class_label = ?",
        ("Corn_(maize)___Common_rust_",),
    )

    for crop_name, description in REFERENCE_CROPS:
        conn.execute(
            """
            INSERT INTO crops (crop_name, description)
            VALUES (?, ?)
            ON CONFLICT(crop_name) DO UPDATE SET description = excluded.description
            """,
            (crop_name, description),
        )

    for entry in DISEASE_CATALOG:
        crop_row = conn.execute(
            "SELECT crop_id FROM crops WHERE crop_name = ?",
            (entry["crop_name"],),
        ).fetchone()
        if crop_row is None:
            continue

        conn.execute(
            """
            INSERT INTO diseases
                (crop_id, class_label, disease_name, is_healthy, symptoms, causes, reference_source)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(class_label) DO UPDATE SET
                crop_id = excluded.crop_id,
                disease_name = excluded.disease_name,
                is_healthy = excluded.is_healthy,
                symptoms = excluded.symptoms,
                causes = excluded.causes,
                reference_source = excluded.reference_source
            """,
            (
                crop_row["crop_id"],
                entry["class_label"],
                entry["disease_name"],
                entry["is_healthy"],
                entry["symptoms"],
                entry["causes"],
                entry["reference_source"],
            ),
        )

        disease_row = conn.execute(
            "SELECT disease_id FROM diseases WHERE class_label = ?",
            (entry["class_label"],),
        ).fetchone()
        if disease_row is None:
            continue

        conn.execute(
            """
            INSERT INTO treatments
                (disease_id, prevention, management_recommendations, safety_note)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(disease_id) DO UPDATE SET
                prevention = excluded.prevention,
                management_recommendations = excluded.management_recommendations,
                safety_note = excluded.safety_note
            """,
            (
                disease_row["disease_id"],
                entry["prevention"],
                entry["management_recommendations"],
                entry["safety_note"],
            ),
        )


def get_disease_info_by_label(db_path: str, class_label: str) -> Optional[Dict[str, Any]]:
    """Retrieve crop, disease, and treatment details matching a model class label."""
    query = """
        SELECT
            d.disease_id,
            c.crop_id,
            c.crop_name,
            d.class_label,
            d.disease_name,
            d.is_healthy,
            d.symptoms,
            d.causes,
            d.reference_source,
            t.prevention,
            t.management_recommendations,
            t.safety_note
        FROM diseases d
        JOIN crops c ON d.crop_id = c.crop_id
        LEFT JOIN treatments t ON d.disease_id = t.disease_id
        WHERE d.class_label = ?
    """
    with get_connection(db_path) as conn:
        row = conn.execute(query, (class_label,)).fetchone()
    return dict(row) if row is not None else None


def save_prediction(
    db_path: str,
    crop_name: str,
    disease_name: str,
    confidence: float,
    image_path: str,
    disease_id: Optional[int] = None,
    created_at: Optional[str] = None,
) -> int:
    """Persist a prediction record in SQLite and return the new prediction_id."""
    timestamp = created_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    query = """
        INSERT INTO predictions (disease_id, crop_name, disease_name, confidence, image_path, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            query,
            (disease_id, crop_name, disease_name, float(confidence), image_path, timestamp),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_all_predictions(db_path: str) -> List[Dict[str, Any]]:
    """Fetch all stored prediction records ordered newest first."""
    query = """
        SELECT prediction_id, disease_id, crop_name, disease_name, confidence, image_path, created_at
        FROM predictions
        ORDER BY prediction_id DESC
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(query).fetchall()
    return [dict(row) for row in rows]


def get_prediction_by_id(db_path: str, prediction_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single prediction record along with linked disease and treatment info."""
    query = """
        SELECT
            p.prediction_id,
            p.disease_id,
            p.crop_name,
            p.disease_name,
            p.confidence,
            p.image_path,
            p.created_at,
            d.class_label,
            d.symptoms,
            d.causes,
            d.reference_source,
            t.prevention,
            t.management_recommendations,
            t.safety_note
        FROM predictions p
        LEFT JOIN diseases d ON p.disease_id = d.disease_id
        LEFT JOIN treatments t ON d.disease_id = t.disease_id
        WHERE p.prediction_id = ?
    """
    with get_connection(db_path) as conn:
        row = conn.execute(query, (prediction_id,)).fetchone()
    return dict(row) if row is not None else None


def delete_prediction_by_id(db_path: str, prediction_id: int) -> Optional[str]:
    """Delete a prediction record by ID and return its image_path if deleted."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT image_path FROM predictions WHERE prediction_id = ?",
            (prediction_id,),
        ).fetchone()
        if row is None:
            return None

        conn.execute(
            "DELETE FROM predictions WHERE prediction_id = ?",
            (prediction_id,),
        )
        conn.commit()
        return str(row["image_path"])
