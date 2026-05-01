import csv
import os
import shutil
import sqlite3
from contextlib import closing
from typing import Iterable, Mapping


CSV_HEADERS = [
    "ID",
    "日期",
    "收支类型",
    "分类名称",
    "金额",
    "往来客户/供应商",
    "数量",
    "单价",
    "备注",
]


def export_records_to_csv(records: Iterable[Mapping], file_path: str) -> None:
    with open(file_path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(CSV_HEADERS)
        for record in records:
            writer.writerow(
                [
                    record.get("id", ""),
                    record.get("record_date", ""),
                    record.get("record_type", ""),
                    record.get("category", ""),
                    record.get("amount", ""),
                    record.get("party", ""),
                    record.get("quantity", ""),
                    record.get("unit_price", ""),
                    record.get("remark", ""),
                ]
            )


def backup_database(source_db_path: str, backup_path: str) -> None:
    _ensure_parent_directory(backup_path)
    _validate_database_file(source_db_path)
    shutil.copy2(source_db_path, backup_path)


def restore_database(backup_path: str, target_db_path: str) -> None:
    _ensure_parent_directory(target_db_path)
    _validate_database_file(backup_path)
    shutil.copy2(backup_path, target_db_path)


def _ensure_parent_directory(file_path: str) -> None:
    directory = os.path.dirname(file_path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory)


def _validate_database_file(file_path: str) -> None:
    if not os.path.exists(file_path):
        raise ValueError("备份文件不存在")

    try:
        with closing(sqlite3.connect(file_path)) as connection:
            row = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='records'"
            ).fetchone()
    except sqlite3.Error as error:
        raise ValueError("备份文件不是有效的数据库") from error

    if row is None:
        raise ValueError("备份文件中缺少 records 表")
