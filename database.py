import io
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional


def get_database_path() -> Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    data_directory = (
        Path(local_app_data)
        if local_app_data
        else Path.home() / ".local" / "share"
    )
    return data_directory / "ScreenOCR" / "ocr_history.sqlite3"


def _create_table(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS ocr_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            source_type TEXT NOT NULL,
            source_path TEXT,
            text_file_path TEXT NOT NULL,
            recognized_text TEXT NOT NULL,
            image_format TEXT,
            image_width INTEGER,
            image_height INTEGER,
            source_image BLOB
        )
        """
    )


def save_record(
    text: str,
    image,
    source_type: str,
    source_path: Optional[str],
    text_file_path: str,
) -> Path:
    image_data = None
    image_width = None
    image_height = None
    image_format = None

    if image is not None:
        image_buffer = io.BytesIO()
        image.save(image_buffer, format="PNG")
        image_data = image_buffer.getvalue()
        image_width, image_height = image.size
        image_format = "PNG"

    database_path = get_database_path()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(database_path))) as connection, connection:
        _create_table(connection)
        connection.execute(
            """
            INSERT INTO ocr_records (
                created_at, source_type, source_path, text_file_path,
                recognized_text, image_format, image_width, image_height,
                source_image
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                source_type,
                source_path,
                text_file_path,
                text,
                image_format,
                image_width,
                image_height,
                image_data,
            ),
        )

    return database_path


def list_records() -> List[Dict[str, object]]:
    database_path = get_database_path()
    if not database_path.is_file():
        return []

    with closing(sqlite3.connect(str(database_path))) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT id, created_at, source_type, source_path, text_file_path,
                recognized_text
            FROM ocr_records
            ORDER BY id DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def load_record(record_id: int) -> Optional[Dict[str, object]]:
    database_path = get_database_path()
    if not database_path.is_file():
        return None

    with closing(sqlite3.connect(str(database_path))) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            """
            SELECT id, created_at, source_type, source_path, text_file_path,
                recognized_text, image_format, image_width, image_height,
                source_image
            FROM ocr_records
            WHERE id = ?
            """,
            (record_id,),
        ).fetchone()
    return dict(row) if row else None
