import os
import sqlite3
import unittest
from contextlib import closing
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image

from database import get_database_path, list_records, load_record, save_record


class DatabaseTests(unittest.TestCase):
    def test_save_and_load_text_and_image(self):
        with TemporaryDirectory() as temporary_directory:
            with patch.dict(os.environ, {"LOCALAPPDATA": temporary_directory}):
                source_image = Image.new("RGB", (9, 6), "white")
                database_path = save_record(
                    "recognized words",
                    source_image,
                    "file",
                    r"C:\scans\source.png",
                    r"C:\output\recognized.txt",
                )

                records = list_records()
                self.assertEqual(len(records), 1)
                self.assertEqual(records[0]["source_type"], "file")
                self.assertEqual(records[0]["source_path"], r"C:\scans\source.png")
                self.assertEqual(records[0]["recognized_text"], "recognized words")

                record = load_record(records[0]["id"])
                self.assertIsNotNone(record)
                self.assertEqual(record["recognized_text"], "recognized words")
                self.assertEqual(record["text_file_path"], r"C:\output\recognized.txt")
                self.assertEqual(record["image_format"], "PNG")
                self.assertEqual(
                    Image.open(BytesIO(record["source_image"])).size,
                    (9, 6),
                )
                with closing(sqlite3.connect(str(database_path))) as connection:
                    self.assertEqual(
                        connection.execute(
                            "SELECT COUNT(*) FROM ocr_records"
                        ).fetchone()[0],
                        1,
                    )

    def test_list_is_empty_before_any_records_are_saved(self):
        with TemporaryDirectory() as temporary_directory:
            with patch.dict(os.environ, {"LOCALAPPDATA": temporary_directory}):
                self.assertEqual(list_records(), [])
                self.assertFalse(get_database_path().exists())


if __name__ == "__main__":
    unittest.main()
