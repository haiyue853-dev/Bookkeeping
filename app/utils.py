import datetime
import os
import sys
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Optional


INCOME_CATEGORIES = ["沙发销售", "椅子销售", "抱枕销售", "其他收入"]
EXPENSE_CATEGORIES = [
    "木材采购",
    "布料采购",
    "海绵采购",
    "钉子五金",
    "工人工资",
    "运费",
    "水电杂费",
    "其他支出",
]


def validate_date_text(date_text: str) -> bool:
    try:
        datetime.datetime.strptime(date_text.strip(), "%Y-%m-%d")
        return True
    except ValueError:
        return False


def get_categories_for_type(record_type: str) -> List[str]:
    if record_type == "收入":
        return INCOME_CATEGORIES
    if record_type == "支出":
        return EXPENSE_CATEGORIES
    return []


def build_record_payload(
    record_date: str,
    record_type: str,
    category: str,
    amount_text: str,
    party: str,
    quantity_text: str,
    unit_price_text: str,
    remark: str,
) -> Dict[str, Optional[float]]:
    record_date = record_date.strip()
    record_type = record_type.strip()
    category = category.strip()
    amount_text = amount_text.strip()

    if not validate_date_text(record_date):
        raise ValueError("日期格式必须是 YYYY-MM-DD")
    if record_type not in ("收入", "支出"):
        raise ValueError("收支类型只能是收入或支出")
    if not category:
        raise ValueError("分类名称不能为空")

    quantity = _parse_optional_decimal(quantity_text, "数量")
    unit_price = _parse_optional_decimal(unit_price_text, "单价")
    amount = _resolve_amount(amount_text, quantity, unit_price)

    return {
        "record_date": record_date,
        "record_type": record_type,
        "category": category,
        "amount": float(amount),
        "party": party.strip(),
        "quantity": float(quantity) if quantity is not None else None,
        "unit_price": float(unit_price) if unit_price is not None else None,
        "remark": remark.strip(),
    }


def _parse_optional_decimal(value: str, field_name: str) -> Optional[Decimal]:
    text = value.strip()
    if not text:
        return None
    try:
        parsed = Decimal(text)
    except InvalidOperation:
        raise ValueError("{}必须是数字".format(field_name))
    if parsed < 0:
        raise ValueError("{}不能小于 0".format(field_name))
    return parsed


def _resolve_amount(amount_text: str, quantity: Optional[Decimal], unit_price: Optional[Decimal]) -> Decimal:
    if amount_text:
        try:
            amount = Decimal(amount_text)
        except InvalidOperation:
            raise ValueError("总金额必须是数字")
        if amount <= 0:
            raise ValueError("总金额必须大于 0")
        return amount

    if quantity is not None and unit_price is not None:
        amount = quantity * unit_price
        if amount <= 0:
            raise ValueError("总金额必须大于 0")
        return amount

    raise ValueError("总金额不能为空，或填写数量和单价自动计算")


def compose_date_text(year: str, month: str, day: str) -> str:
    return "{:04d}-{:02d}-{:02d}".format(int(year), int(month), int(day))


def generate_year_options(start_year: int = 2026, years_forward: int = 10) -> List[str]:
    return [str(year) for year in range(start_year, start_year + years_forward + 1)]


def generate_month_options() -> List[str]:
    return [str(month) for month in range(1, 13)]


def generate_day_options() -> List[str]:
    return [str(day) for day in range(1, 32)]


def get_database_path() -> str:
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, "bookkeeping.db")


def get_today_text() -> str:
    return datetime.date.today().strftime("%Y-%m-%d")


def get_current_month_text() -> str:
    return datetime.date.today().strftime("%Y-%m")
