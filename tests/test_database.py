import os
import sqlite3
import tempfile
import unittest
from contextlib import closing

from app.database import DatabaseManager


class DatabaseManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_bookkeeping.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_initialization_creates_database_and_table(self):
        manager = DatabaseManager(self.db_path)

        self.assertTrue(os.path.exists(self.db_path))
        with closing(sqlite3.connect(self.db_path)) as connection:
            cursor = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='records'"
            )
            self.assertEqual(cursor.fetchone()[0], "records")
        self.assertIsNotNone(manager)

    def test_insert_record_and_list_records(self):
        manager = DatabaseManager(self.db_path)

        manager.add_record(
            {
                "record_date": "2026-05-01",
                "record_type": "收入",
                "category": "沙发销售",
                "amount": 1200.5,
                "party": "张三家具城",
                "quantity": 2,
                "unit_price": 600.25,
                "remark": "现结",
            }
        )
        manager.add_record(
            {
                "record_date": "2026-05-02",
                "record_type": "收入",
                "category": "椅子销售",
                "amount": 300.0,
                "party": "李四家具城",
                "quantity": 1,
                "unit_price": 300.0,
                "remark": "第二条",
            }
        )

        records = manager.get_records()
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["record_date"], "2026-05-01")
        self.assertEqual(records[1]["record_date"], "2026-05-02")
        self.assertEqual(records[0]["category"], "沙发销售")
        self.assertEqual(records[1]["category"], "椅子销售")

    def test_update_record(self):
        manager = DatabaseManager(self.db_path)
        record_id = manager.add_record(
            {
                "record_date": "2026-05-01",
                "record_type": "支出",
                "category": "木材采购",
                "amount": 300,
                "party": "木材供应商",
                "quantity": 10,
                "unit_price": 30,
                "remark": "初始",
            }
        )

        manager.update_record(
            record_id,
            {
                "record_date": "2026-05-02",
                "record_type": "支出",
                "category": "布料采购",
                "amount": 500,
                "party": "布料商",
                "quantity": 20,
                "unit_price": 25,
                "remark": "已修改",
            },
        )

        records = manager.get_records()
        self.assertEqual(records[0]["record_date"], "2026-05-02")
        self.assertEqual(records[0]["category"], "布料采购")
        self.assertEqual(records[0]["amount"], 500)
        self.assertEqual(records[0]["remark"], "已修改")

    def test_delete_record(self):
        manager = DatabaseManager(self.db_path)
        record_id = manager.add_record(
            {
                "record_date": "2026-05-01",
                "record_type": "支出",
                "category": "运费",
                "amount": 88,
                "party": "物流",
                "quantity": None,
                "unit_price": None,
                "remark": "",
            }
        )

        manager.delete_record(record_id)

        self.assertEqual(manager.get_records(), [])

    def test_filters_by_date_range_and_type(self):
        manager = DatabaseManager(self.db_path)
        manager.add_record(
            {
                "record_date": "2026-05-01",
                "record_type": "收入",
                "category": "椅子销售",
                "amount": 800,
                "party": "客户A",
                "quantity": 4,
                "unit_price": 200,
                "remark": "",
            }
        )
        manager.add_record(
            {
                "record_date": "2026-05-03",
                "record_type": "支出",
                "category": "工人工资",
                "amount": 500,
                "party": "工人",
                "quantity": None,
                "unit_price": None,
                "remark": "",
            }
        )

        records = manager.get_records(
            start_date="2026-05-02", end_date="2026-05-31", record_type="支出"
        )

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["category"], "工人工资")

    def test_get_record_by_id_returns_single_record(self):
        manager = DatabaseManager(self.db_path)
        record_id = manager.add_record(
            {
                "record_date": "2026-05-01",
                "record_type": "收入",
                "category": "椅子销售",
                "amount": 600,
                "party": "客户B",
                "quantity": 3,
                "unit_price": 200,
                "remark": "按 ID 查询",
            }
        )

        record = manager.get_record_by_id(record_id)

        self.assertEqual(record["id"], record_id)
        self.assertEqual(record["category"], "椅子销售")

    def test_monthly_and_daily_summary(self):
        manager = DatabaseManager(self.db_path)
        manager.add_record(
            {
                "record_date": "2026-05-01",
                "record_type": "收入",
                "category": "抱枕销售",
                "amount": 1000,
                "party": "客户A",
                "quantity": 10,
                "unit_price": 100,
                "remark": "",
            }
        )
        manager.add_record(
            {
                "record_date": "2026-05-01",
                "record_type": "支出",
                "category": "布料采购",
                "amount": 300,
                "party": "供应商A",
                "quantity": 30,
                "unit_price": 10,
                "remark": "",
            }
        )
        manager.add_record(
            {
                "record_date": "2026-05-15",
                "record_type": "支出",
                "category": "运费",
                "amount": 50,
                "party": "物流A",
                "quantity": None,
                "unit_price": None,
                "remark": "",
            }
        )
        manager.add_record(
            {
                "record_date": "2026-11-20",
                "record_type": "收入",
                "category": "沙发销售",
                "amount": 2000,
                "party": "客户B",
                "quantity": 2,
                "unit_price": 1000,
                "remark": "",
            }
        )

        summary = manager.get_summary(today="2026-05-01", month="2026-05", year="2026")

        self.assertEqual(summary["today_income"], 1000)
        self.assertEqual(summary["today_expense"], 300)
        self.assertEqual(summary["month_income"], 1000)
        self.assertEqual(summary["month_expense"], 350)
        self.assertEqual(summary["month_profit"], 650)
        self.assertEqual(summary["year_income"], 3000)
        self.assertEqual(summary["year_expense"], 350)
        self.assertEqual(summary["year_profit"], 2650)


if __name__ == "__main__":
    unittest.main()
