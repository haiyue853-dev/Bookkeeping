import csv
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing

from app.database import DatabaseManager
from app.services import backup_database, export_records_to_csv, restore_database


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "bookkeeping.db")
        self.backup_path = os.path.join(self.temp_dir.name, "backup.db")
        self.csv_path = os.path.join(self.temp_dir.name, "records.csv")
        self.manager = DatabaseManager(self.db_path)
        self.manager.add_record(
            {
                "record_date": "2026-05-01",
                "record_type": "收入",
                "category": "沙发销售",
                "amount": 2000,
                "party": "客户A",
                "quantity": 2,
                "unit_price": 1000,
                "remark": "首单",
            }
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_export_records_to_csv_writes_header_and_rows(self):
        export_records_to_csv(self.manager.get_records(), self.csv_path)

        with open(self.csv_path, "r", encoding="utf-8-sig", newline="") as file:
            rows = list(csv.reader(file))

        self.assertEqual(rows[0], ["ID", "日期", "收支类型", "分类名称", "金额", "往来客户/供应商", "数量", "单价", "备注"])
        self.assertEqual(rows[1][1], "2026-05-01")
        self.assertEqual(rows[1][2], "收入")
        self.assertEqual(rows[1][3], "沙发销售")

    def test_backup_database_copies_database_file(self):
        backup_database(self.db_path, self.backup_path)

        self.assertTrue(os.path.exists(self.backup_path))
        with closing(sqlite3.connect(self.backup_path)) as connection:
            count = connection.execute("SELECT COUNT(*) FROM records").fetchone()[0]
        self.assertEqual(count, 1)

    def test_restore_database_replaces_database_content(self):
        backup_database(self.db_path, self.backup_path)
        self.manager.add_record(
            {
                "record_date": "2026-05-02",
                "record_type": "支出",
                "category": "运费",
                "amount": 100,
                "party": "物流A",
                "quantity": None,
                "unit_price": None,
                "remark": "第二条",
            }
        )

        restore_database(self.backup_path, self.db_path)

        restored_manager = DatabaseManager(self.db_path)
        records = restored_manager.get_records()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["category"], "沙发销售")

    def test_restore_database_rejects_invalid_backup_file(self):
        invalid_path = os.path.join(self.temp_dir.name, "invalid.db")
        with open(invalid_path, "w", encoding="utf-8") as file:
            file.write("not a sqlite database")

        with self.assertRaisesRegex(ValueError, "备份文件"):
            restore_database(invalid_path, self.db_path)


if __name__ == "__main__":
    unittest.main()

