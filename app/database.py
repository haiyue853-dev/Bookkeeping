import sqlite3
from contextlib import closing
from typing import Dict, List, Optional


class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._initialize_database()

    def _connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_database(self):
        with closing(self._connect()) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_date TEXT NOT NULL,
                    record_type TEXT NOT NULL,
                    category TEXT NOT NULL,
                    amount REAL NOT NULL,
                    party TEXT,
                    quantity REAL,
                    unit_price REAL,
                    remark TEXT
                )
                """
            )
            connection.commit()

    def add_record(self, record: Dict) -> int:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                INSERT INTO records (
                    record_date, record_type, category, amount,
                    party, quantity, unit_price, remark
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["record_date"],
                    record["record_type"],
                    record["category"],
                    record["amount"],
                    record.get("party"),
                    record.get("quantity"),
                    record.get("unit_price"),
                    record.get("remark"),
                ),
            )
            connection.commit()
            return cursor.lastrowid

    def update_record(self, record_id: int, record: Dict) -> None:
        with closing(self._connect()) as connection:
            connection.execute(
                """
                UPDATE records
                SET record_date = ?, record_type = ?, category = ?, amount = ?,
                    party = ?, quantity = ?, unit_price = ?, remark = ?
                WHERE id = ?
                """,
                (
                    record["record_date"],
                    record["record_type"],
                    record["category"],
                    record["amount"],
                    record.get("party"),
                    record.get("quantity"),
                    record.get("unit_price"),
                    record.get("remark"),
                    record_id,
                ),
            )
            connection.commit()

    def delete_record(self, record_id: int) -> None:
        with closing(self._connect()) as connection:
            connection.execute("DELETE FROM records WHERE id = ?", (record_id,))
            connection.commit()

    def get_records(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        record_type: str = "全部",
    ) -> List[Dict]:
        query = "SELECT * FROM records WHERE 1 = 1"
        params = []

        if start_date:
            query += " AND record_date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND record_date <= ?"
            params.append(end_date)
        if record_type and record_type != "全部":
            query += " AND record_type = ?"
            params.append(record_type)

        query += " ORDER BY record_date ASC, id ASC"

        with closing(self._connect()) as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def get_record_by_id(self, record_id: int) -> Optional[Dict]:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT * FROM records WHERE id = ?",
                (record_id,),
            ).fetchone()
        return dict(row) if row else None

    def _sum_amount(self, where_clause: str, params: tuple) -> float:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT COALESCE(SUM(amount), 0) AS total FROM records WHERE " + where_clause,
                params,
            ).fetchone()
        return float(row["total"])

    def get_summary(self, today: str, month: str, year: str) -> Dict[str, float]:
        today_income = self._sum_amount(
            "record_date = ? AND record_type = ?", (today, "收入")
        )
        today_expense = self._sum_amount(
            "record_date = ? AND record_type = ?", (today, "支出")
        )
        month_income = self._sum_amount(
            "record_date LIKE ? AND record_type = ?", (month + "%", "收入")
        )
        month_expense = self._sum_amount(
            "record_date LIKE ? AND record_type = ?", (month + "%", "支出")
        )
        year_income = self._sum_amount(
            "record_date LIKE ? AND record_type = ?", (year + "%", "收入")
        )
        year_expense = self._sum_amount(
            "record_date LIKE ? AND record_type = ?", (year + "%", "支出")
        )
        return {
            "today_income": today_income,
            "today_expense": today_expense,
            "month_income": month_income,
            "month_expense": month_expense,
            "month_profit": month_income - month_expense,
            "year_income": year_income,
            "year_expense": year_expense,
            "year_profit": year_income - year_expense,
        }
