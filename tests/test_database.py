import tempfile
import unittest
from pathlib import Path

from database import StructuredDataDB


class StructuredDataDBTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = StructuredDataDB(Path(self.temp_dir.name) / "test.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_source_hash_controls_reprocessing_and_versioning(self):
        first = self.db.upsert_source(
            tool="cursor",
            file_path=".cursor/rules.md",
            file_name="rules.md",
            file_hash="hash-v1",
            last_modified="2026-01-01T00:00:00",
        )
        unchanged = self.db.upsert_source(
            tool="cursor",
            file_path=".cursor/rules.md",
            file_name="rules.md",
            file_hash="hash-v1",
            last_modified="2026-01-01T00:00:00",
        )
        changed = self.db.upsert_source(
            tool="cursor",
            file_path=".cursor/rules.md",
            file_name="rules.md",
            file_hash="hash-v2",
            last_modified="2026-01-02T00:00:00",
        )

        self.assertEqual((first[0], 1, True), first)
        self.assertEqual((first[0], 1, False), unchanged)
        self.assertEqual((first[0], 2, True), changed)

    def test_current_and_historical_items_are_kept_separately(self):
        source_id, version, _ = self.db.upsert_source(
            tool="claude",
            file_path=".claude/decisions.md",
            file_name="decisions.md",
            file_hash="hash-v1",
            last_modified="2026-01-01T00:00:00",
        )
        self.db.insert_items_for_source(
            source_id,
            "claude",
            "decisions.md",
            version,
            [
                {
                    "item_type": "decision",
                    "title": "Use RTL",
                    "summary": "The interface uses RTL layout.",
                    "tags": ["rtl", "ui"],
                }
            ],
        )

        self.assertEqual(1, self.db.count_current_items())
        self.assertEqual(1, len(self.db.search_current_items("rtl")))

        self.db.mark_current_items_as_old(source_id)

        self.assertEqual(0, self.db.count_current_items())
        self.assertEqual(1, self.db.count_all_items())


if __name__ == "__main__":
    unittest.main()
