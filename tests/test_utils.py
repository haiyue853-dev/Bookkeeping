import os
import tempfile
import unittest
from unittest import mock

from app.utils import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    build_record_payload,
    compose_date_text,
    generate_day_options,
    generate_month_options,
    generate_year_options,
    get_database_path,
    get_categories_for_type,
    validate_date_text,
)


class UtilsTests(unittest.TestCase):
    def test_validate_date_text_accepts_iso_format(self):
        self.assertTrue(validate_date_text("2026-05-01"))
        self.assertFalse(validate_date_text("2026/05/01"))
        self.assertFalse(validate_date_text("2026-13-01"))

    def test_get_categories_for_type_returns_expected_presets(self):
        self.assertEqual(get_categories_for_type("收入"), INCOME_CATEGORIES)
        self.assertEqual(get_categories_for_type("支出"), EXPENSE_CATEGORIES)
        self.assertEqual(get_categories_for_type("其他"), [])

    def test_build_record_payload_uses_auto_amount_from_quantity_and_unit_price(self):
        payload = build_record_payload(
            record_date="2026-05-01",
            record_type="收入",
            category="沙发销售",
            amount_text="",
            party="客户A",
            quantity_text="2",
            unit_price_text="617.25",
            remark="备注",
        )

        self.assertEqual(payload["amount"], 1234.5)
        self.assertEqual(payload["quantity"], 2.0)
        self.assertEqual(payload["unit_price"], 617.25)

    def test_build_record_payload_keeps_manual_amount_when_present(self):
        payload = build_record_payload(
            record_date="2026-05-01",
            record_type="收入",
            category="沙发销售",
            amount_text="1500",
            party="客户A",
            quantity_text="2",
            unit_price_text="617.25",
            remark="备注",
        )

        self.assertEqual(payload["amount"], 1500.0)

    def test_build_record_payload_rejects_missing_amount_when_not_computable(self):
        with self.assertRaisesRegex(ValueError, "总金额"):
            build_record_payload(
                record_date="2026-05-01",
                record_type="收入",
                category="沙发销售",
                amount_text="",
                party="",
                quantity_text="",
                unit_price_text="",
                remark="",
            )

    def test_build_record_payload_rejects_invalid_required_fields(self):
        with self.assertRaisesRegex(ValueError, "日期格式"):
            build_record_payload(
                record_date="2026/05/01",
                record_type="收入",
                category="沙发销售",
                amount_text="100",
                party="",
                quantity_text="",
                unit_price_text="",
                remark="",
            )

        with self.assertRaisesRegex(ValueError, "总金额"):
            build_record_payload(
                record_date="2026-05-01",
                record_type="收入",
                category="沙发销售",
                amount_text="abc",
                party="",
                quantity_text="",
                unit_price_text="",
                remark="",
            )

        with self.assertRaisesRegex(ValueError, "总金额"):
            build_record_payload(
                record_date="2026-05-01",
                record_type="收入",
                category="沙发销售",
                amount_text="0",
                party="",
                quantity_text="",
                unit_price_text="",
                remark="",
            )

        with self.assertRaisesRegex(ValueError, "数量"):
            build_record_payload(
                record_date="2026-05-01",
                record_type="收入",
                category="沙发销售",
                amount_text="100",
                party="",
                quantity_text="-1",
                unit_price_text="",
                remark="",
            )

    def test_compose_date_text_returns_iso_date(self):
        self.assertEqual(compose_date_text("2026", "5", "1"), "2026-05-01")

    def test_generate_date_options_cover_expected_ranges(self):
        self.assertEqual(generate_month_options()[0], "1")
        self.assertEqual(generate_month_options()[-1], "12")
        self.assertEqual(generate_day_options()[0], "1")
        self.assertEqual(generate_day_options()[-1], "31")
        years = generate_year_options(2026)
        self.assertEqual(years[0], "2026")
        self.assertEqual(years[-1], "2036")
        self.assertEqual(len(years), 11)

    def test_get_database_path_uses_executable_directory_when_frozen(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            fake_executable = os.path.join(temp_dir, "bookkeeping.exe")
            with mock.patch("sys.frozen", True, create=True), mock.patch(
                "sys.executable", fake_executable
            ):
                path = get_database_path()

        self.assertTrue(path.endswith("bookkeeping.db"))
        self.assertIn(temp_dir, path)


if __name__ == "__main__":
    unittest.main()
