import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime


DB_PATH = Path("extracted_data.db")


class StructuredDataDB:
    def __init__(self, db_path=DB_PATH):
        self.db_path = Path(db_path)
        self.create_tables()

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.db_path)

        try:
            yield connection
        finally:
            connection.close()

    def get_current_time(self):
        return datetime.now().isoformat()

    # ============================================================
    # CREATE TABLES
    # ============================================================

    def create_tables(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tool TEXT NOT NULL,
                    file_path TEXT NOT NULL UNIQUE,
                    file_name TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    last_modified TEXT NOT NULL,
                    current_version INTEGER NOT NULL DEFAULT 1,
                    indexed_at TEXT NOT NULL
                )
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS extracted_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    tags TEXT,
                    source_id INTEGER NOT NULL,
                    source_tool TEXT NOT NULL,
                    source_file TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    is_current INTEGER NOT NULL DEFAULT 1,
                    valid_from TEXT NOT NULL,
                    valid_to TEXT,
                    observed_at TEXT NOT NULL,
                    FOREIGN KEY (source_id) REFERENCES sources(id)
                )
                """
            )

            connection.commit()

    # ============================================================
    # SOURCES
    # ============================================================

    def get_source_by_path(self, file_path):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    id,
                    tool,
                    file_path,
                    file_name,
                    file_hash,
                    last_modified,
                    current_version,
                    indexed_at
                FROM sources
                WHERE file_path = ?
                """,
                (file_path,)
            )

            return cursor.fetchone()

    def upsert_source(self, tool, file_path, file_name, file_hash, last_modified):
        indexed_at = self.get_current_time()
        existing_source = self.get_source_by_path(file_path)

        with self.connect() as connection:
            cursor = connection.cursor()

            if existing_source:
                source_id = existing_source[0]
                old_file_hash = existing_source[4]
                old_version = existing_source[6]

                if old_file_hash == file_hash:
                    return source_id, old_version, False

                new_version = old_version + 1

                cursor.execute(
                    """
                    UPDATE sources
                    SET tool = ?,
                        file_name = ?,
                        file_hash = ?,
                        last_modified = ?,
                        current_version = ?,
                        indexed_at = ?
                    WHERE id = ?
                    """,
                    (
                        tool,
                        file_name,
                        file_hash,
                        last_modified,
                        new_version,
                        indexed_at,
                        source_id
                    )
                )

                connection.commit()
                return source_id, new_version, True

            cursor.execute(
                """
                INSERT INTO sources (
                    tool,
                    file_path,
                    file_name,
                    file_hash,
                    last_modified,
                    current_version,
                    indexed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tool,
                    file_path,
                    file_name,
                    file_hash,
                    last_modified,
                    1,
                    indexed_at
                )
            )

            source_id = cursor.lastrowid
            connection.commit()

            return source_id, 1, True

    # ============================================================
    # VERSIONING / HISTORY
    # ============================================================

    def mark_current_items_as_old(self, source_id):
        valid_to = self.get_current_time()

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE extracted_items
                SET is_current = 0,
                    valid_to = ?
                WHERE source_id = ?
                  AND is_current = 1
                """,
                (
                    valid_to,
                    source_id
                )
            )

            connection.commit()

    # ============================================================
    # INSERT STRUCTURED ITEMS
    # ============================================================

    def insert_item(
        self,
        item_type,
        title,
        summary,
        tags,
        source_id,
        source_tool,
        source_file,
        version
    ):
        now = self.get_current_time()

        if isinstance(tags, list):
            tags = ",".join(tags)

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                INSERT INTO extracted_items (
                    item_type,
                    title,
                    summary,
                    tags,
                    source_id,
                    source_tool,
                    source_file,
                    version,
                    is_current,
                    valid_from,
                    valid_to,
                    observed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_type,
                    title,
                    summary,
                    tags,
                    source_id,
                    source_tool,
                    source_file,
                    version,
                    1,
                    now,
                    None,
                    now
                )
            )

            connection.commit()

    def insert_items_for_source(self, source_id, source_tool, source_file, version, items):
        for item in items:
            self.insert_item(
                item_type=item.get("item_type", ""),
                title=item.get("title", ""),
                summary=item.get("summary", ""),
                tags=item.get("tags", []),
                source_id=source_id,
                source_tool=source_tool,
                source_file=source_file,
                version=version
            )

    # ============================================================
    # CURRENT DATA QUERIES
    # ============================================================

    def get_current_items_by_type(self, item_type):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    item_type,
                    title,
                    summary,
                    tags,
                    source_tool,
                    source_file,
                    version,
                    valid_from,
                    observed_at
                FROM extracted_items
                WHERE item_type = ?
                  AND is_current = 1
                ORDER BY source_tool, source_file, title
                """,
                (item_type,)
            )

            return cursor.fetchall()

    def get_all_current_items(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    item_type,
                    title,
                    summary,
                    tags,
                    source_tool,
                    source_file,
                    version,
                    valid_from,
                    observed_at
                FROM extracted_items
                WHERE is_current = 1
                ORDER BY item_type, source_tool, source_file, title
                """
            )

            return cursor.fetchall()

    def search_current_items(self, keyword):
        keyword_pattern = f"%{keyword}%"

        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    item_type,
                    title,
                    summary,
                    tags,
                    source_tool,
                    source_file,
                    version,
                    valid_from,
                    observed_at
                FROM extracted_items
                WHERE is_current = 1
                  AND (
                        title LIKE ?
                     OR summary LIKE ?
                     OR tags LIKE ?
                  )
                ORDER BY item_type, source_tool, source_file, title
                """,
                (
                    keyword_pattern,
                    keyword_pattern,
                    keyword_pattern
                )
            )

            return cursor.fetchall()

    # ============================================================
    # HISTORY QUERIES
    # ============================================================

    def get_history_by_source(self, source_id):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    item_type,
                    title,
                    summary,
                    tags,
                    source_tool,
                    source_file,
                    version,
                    is_current,
                    valid_from,
                    valid_to,
                    observed_at
                FROM extracted_items
                WHERE source_id = ?
                ORDER BY version ASC, observed_at ASC
                """,
                (source_id,)
            )

            return cursor.fetchall()

    def get_all_history_items(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    item_type,
                    title,
                    summary,
                    tags,
                    source_tool,
                    source_file,
                    version,
                    is_current,
                    valid_from,
                    valid_to,
                    observed_at
                FROM extracted_items
                ORDER BY source_tool, source_file, version ASC, item_type
                """
            )

            return cursor.fetchall()

    def get_first_items_by_type(self, item_type):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT
                    item_type,
                    title,
                    summary,
                    tags,
                    source_tool,
                    source_file,
                    version,
                    is_current,
                    valid_from,
                    valid_to,
                    observed_at
                FROM extracted_items
                WHERE item_type = ?
                ORDER BY observed_at ASC
                """,
                (item_type,)
            )

            return cursor.fetchall()

    # ============================================================
    # DEBUG / COUNTS
    # ============================================================

    def count_sources(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute("SELECT COUNT(*) FROM sources")
            return cursor.fetchone()[0]

    def count_current_items(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM extracted_items
                WHERE is_current = 1
                """
            )

            return cursor.fetchone()[0]

    def count_all_items(self):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute("SELECT COUNT(*) FROM extracted_items")
            return cursor.fetchone()[0]

    def count_current_items_by_source(self, source_id):
        with self.connect() as connection:
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM extracted_items
                WHERE source_id = ?
                  AND is_current = 1
                """,
                (source_id,)
            )

            return cursor.fetchone()[0]
