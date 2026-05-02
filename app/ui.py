import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app.database import DatabaseManager
from app.services import backup_database, export_records_to_csv, restore_database
from app.utils import (
    build_record_payload,
    compose_date_text,
    generate_day_options,
    generate_month_options,
    generate_year_options,
    get_categories_for_type,
    get_database_path,
    get_today_text,
    validate_date_text,
)


class BookkeepingApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("家具厂记账管理软件")
        self.root.geometry("1280x720")
        self.root.minsize(1100, 650)

        self.db_path = get_database_path()
        self.database = DatabaseManager(self.db_path)
        self.selected_record_id = None

        self._configure_style()
        self._create_variables()
        self._build_layout()
        self._set_default_dates()
        self._update_category_options()
        self.refresh_records()
        self.refresh_summary()

    def _configure_style(self):
        self.root.option_add("*Font", ("Microsoft YaHei UI", 10))
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self.style.configure("Treeview", rowheight=28)
        self.style.configure("Treeview.Heading", font=("Microsoft YaHei UI", 10, "bold"))
        self.style.configure("TButton", padding=6)
        self.style.configure("Section.TLabelframe.Label", font=("Microsoft YaHei UI", 11, "bold"))

    def _create_variables(self):
        self.record_year_var = tk.StringVar()
        self.record_month_var = tk.StringVar()
        self.record_day_var = tk.StringVar()
        self.record_type_var = tk.StringVar(value="收入")
        self.category_var = tk.StringVar()
        self.amount_var = tk.StringVar()
        self.party_var = tk.StringVar()
        self.quantity_var = tk.StringVar()
        self.unit_price_var = tk.StringVar()
        self.remark_var = tk.StringVar()

        self.filter_start_year_var = tk.StringVar()
        self.filter_start_month_var = tk.StringVar()
        self.filter_start_day_var = tk.StringVar()
        self.filter_end_year_var = tk.StringVar()
        self.filter_end_month_var = tk.StringVar()
        self.filter_end_day_var = tk.StringVar()
        self.filter_month_var = tk.StringVar(value="全部")
        self.filter_type_var = tk.StringVar(value="全部")

        self.summary_month_var = tk.StringVar()
        self.summary_year_var = tk.StringVar()
        self.today_income_var = tk.StringVar(value="0.00")
        self.today_expense_var = tk.StringVar(value="0.00")
        self.month_income_var = tk.StringVar(value="0.00")
        self.month_expense_var = tk.StringVar(value="0.00")
        self.month_profit_var = tk.StringVar(value="0.00")
        self.year_income_var = tk.StringVar(value="0.00")
        self.year_expense_var = tk.StringVar(value="0.00")
        self.year_profit_var = tk.StringVar(value="0.00")

    def _build_layout(self):
        container = ttk.Frame(self.root, padding=12)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=0)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(0, weight=1)

        self._build_form_panel(container)
        self._build_right_panel(container)

    def _build_form_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="收支登记", style="Section.TLabelframe", padding=12)
        frame.grid(row=0, column=0, sticky="ns", padx=(0, 12))

        labels = [
            "日期",
            "收支类型",
            "分类名称",
            "总金额",
            "往来客户/供应商",
            "数量",
            "单价",
            "备注",
        ]
        for index, text in enumerate(labels):
            ttk.Label(frame, text=text).grid(row=index, column=0, sticky="w", pady=6)

        date_frame = ttk.Frame(frame)
        date_frame.grid(row=0, column=1, sticky="ew", pady=6)
        year_values = generate_year_options()
        month_values = generate_month_options()
        day_values = generate_day_options()
        ttk.Combobox(date_frame, textvariable=self.record_year_var, values=year_values, state="readonly", width=6).grid(row=0, column=0, padx=(0, 4))
        ttk.Label(date_frame, text="年").grid(row=0, column=1, padx=(0, 6))
        ttk.Combobox(date_frame, textvariable=self.record_month_var, values=month_values, state="readonly", width=4).grid(row=0, column=2, padx=(0, 4))
        ttk.Label(date_frame, text="月").grid(row=0, column=3, padx=(0, 6))
        ttk.Combobox(date_frame, textvariable=self.record_day_var, values=day_values, state="readonly", width=4).grid(row=0, column=4, padx=(0, 4))
        ttk.Label(date_frame, text="日").grid(row=0, column=5, padx=(0, 6))
        ttk.Button(date_frame, text="今天", command=self._set_today).grid(row=0, column=6)

        type_combo = ttk.Combobox(
            frame,
            textvariable=self.record_type_var,
            values=["收入", "支出"],
            state="readonly",
            width=18,
        )
        type_combo.grid(row=1, column=1, sticky="ew", pady=6)
        type_combo.bind("<<ComboboxSelected>>", lambda event: self._update_category_options())

        self.category_combo = ttk.Combobox(frame, textvariable=self.category_var, width=20)
        self.category_combo.grid(row=2, column=1, sticky="ew", pady=6)

        ttk.Entry(frame, textvariable=self.amount_var, width=22).grid(row=3, column=1, sticky="ew", pady=6)
        ttk.Entry(frame, textvariable=self.party_var, width=22).grid(row=4, column=1, sticky="ew", pady=6)
        quantity_entry = ttk.Entry(frame, textvariable=self.quantity_var, width=22)
        quantity_entry.grid(row=5, column=1, sticky="ew", pady=6)
        unit_price_entry = ttk.Entry(frame, textvariable=self.unit_price_var, width=22)
        unit_price_entry.grid(row=6, column=1, sticky="ew", pady=6)
        ttk.Entry(frame, textvariable=self.remark_var, width=22).grid(row=7, column=1, sticky="ew", pady=6)

        self.quantity_var.trace_add("write", self._on_amount_inputs_change)
        self.unit_price_var.trace_add("write", self._on_amount_inputs_change)

        button_frame = ttk.Frame(frame)
        button_frame.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        button_frame.columnconfigure(0, weight=1)
        button_frame.columnconfigure(1, weight=1)
        ttk.Button(button_frame, text="新增记录", command=self.add_record).grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=4)
        ttk.Button(button_frame, text="修改记录", command=self.update_record).grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=4)
        ttk.Button(button_frame, text="删除记录", command=self.delete_record).grid(row=1, column=0, sticky="ew", padx=(0, 4), pady=4)
        ttk.Button(button_frame, text="清空表单", command=self.confirm_clear_form).grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=4)
        ttk.Button(button_frame, text="备份数据库", command=self.backup_data).grid(row=2, column=0, sticky="ew", padx=(0, 4), pady=4)
        ttk.Button(button_frame, text="恢复备份", command=self.restore_data).grid(row=2, column=1, sticky="ew", padx=(4, 0), pady=4)
        ttk.Button(button_frame, text="导出 CSV", command=self.export_csv).grid(row=3, column=0, columnspan=2, sticky="ew", pady=4)

    def _build_right_panel(self, parent):
        right_frame = ttk.Frame(parent)
        right_frame.grid(row=0, column=1, sticky="nsew")
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(2, weight=1)

        self._build_filter_panel(right_frame)
        self._build_summary_panel(right_frame)
        self._build_table_panel(right_frame)

    def _build_filter_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="筛选查询", style="Section.TLabelframe", padding=10)
        frame.grid(row=0, column=0, sticky="ew")
        for column in range(8):
            frame.columnconfigure(column, weight=1 if column in (1, 3) else 0)

        ttk.Label(frame, text="开始日期").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=4)
        start_frame = ttk.Frame(frame)
        start_frame.grid(row=0, column=1, sticky="w", pady=4)
        year_values = generate_year_options()
        month_values = generate_month_options()
        day_values = generate_day_options()
        ttk.Combobox(start_frame, textvariable=self.filter_start_year_var, values=[""] + year_values, state="readonly", width=6).grid(row=0, column=0, padx=(0, 4))
        ttk.Label(start_frame, text="年").grid(row=0, column=1, padx=(0, 6))
        ttk.Combobox(start_frame, textvariable=self.filter_start_month_var, values=[""] + month_values, state="readonly", width=4).grid(row=0, column=2, padx=(0, 4))
        ttk.Label(start_frame, text="月").grid(row=0, column=3, padx=(0, 6))
        ttk.Combobox(start_frame, textvariable=self.filter_start_day_var, values=[""] + day_values, state="readonly", width=4).grid(row=0, column=4)
        ttk.Label(start_frame, text="日").grid(row=0, column=5, padx=(4, 0))

        ttk.Label(frame, text="结束日期").grid(row=0, column=2, sticky="w", padx=(12, 6), pady=4)
        end_frame = ttk.Frame(frame)
        end_frame.grid(row=0, column=3, sticky="w", pady=4)
        ttk.Combobox(end_frame, textvariable=self.filter_end_year_var, values=[""] + year_values, state="readonly", width=6).grid(row=0, column=0, padx=(0, 4))
        ttk.Label(end_frame, text="年").grid(row=0, column=1, padx=(0, 6))
        ttk.Combobox(end_frame, textvariable=self.filter_end_month_var, values=[""] + month_values, state="readonly", width=4).grid(row=0, column=2, padx=(0, 4))
        ttk.Label(end_frame, text="月").grid(row=0, column=3, padx=(0, 6))
        ttk.Combobox(end_frame, textvariable=self.filter_end_day_var, values=[""] + day_values, state="readonly", width=4).grid(row=0, column=4)
        ttk.Label(end_frame, text="日").grid(row=0, column=5, padx=(4, 0))

        ttk.Label(frame, text="收支类型").grid(row=0, column=4, sticky="w", padx=(12, 6), pady=4)
        ttk.Combobox(
            frame,
            textvariable=self.filter_type_var,
            values=["全部", "收入", "支出"],
            state="readonly",
            width=10,
        ).grid(row=0, column=5, sticky="w", pady=4)
        ttk.Button(frame, text="查询", command=self.refresh_records).grid(row=0, column=6, sticky="e", padx=(8, 4), pady=4)
        ttk.Button(frame, text="重置", command=self.reset_filters).grid(row=0, column=7, sticky="e", pady=4)

        ttk.Label(frame, text="月份筛选").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=4)
        ttk.Combobox(
            frame,
            textvariable=self.filter_month_var,
            values=["全部"] + ["{:02d}".format(month) for month in range(1, 13)],
            state="readonly",
            width=10,
        ).grid(row=1, column=1, sticky="w", pady=4)

    def _build_summary_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="自动统计", style="Section.TLabelframe", padding=10)
        frame.grid(row=1, column=0, sticky="ew", pady=(10, 10))

        selector_frame = ttk.Frame(frame)
        selector_frame.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))
        year_values = generate_year_options()
        month_values = ["{:02d}".format(month) for month in range(1, 13)]
        ttk.Label(selector_frame, text="统计月份").grid(row=0, column=0, padx=(0, 6))
        ttk.Combobox(selector_frame, textvariable=self.summary_month_var, values=month_values, state="readonly", width=6).grid(row=0, column=1, padx=(0, 12))
        ttk.Label(selector_frame, text="统计年份").grid(row=0, column=2, padx=(0, 6))
        ttk.Combobox(selector_frame, textvariable=self.summary_year_var, values=year_values, state="readonly", width=8).grid(row=0, column=3)

        metrics = [
            ("今日收入", self.today_income_var),
            ("今日支出", self.today_expense_var),
            ("月总收入", self.month_income_var),
            ("月总支出", self.month_expense_var),
            ("月净利润", self.month_profit_var),
            ("年总收入", self.year_income_var),
            ("年总支出", self.year_expense_var),
            ("年净利润", self.year_profit_var),
        ]
        for index, (label_text, variable) in enumerate(metrics):
            row = index // 4 + 1
            column = index % 4
            card = ttk.Frame(frame, padding=(8, 6))
            card.grid(row=row, column=column, sticky="nsew", padx=4, pady=4)
            frame.columnconfigure(column, weight=1)
            ttk.Label(card, text=label_text).pack(anchor="w")
            ttk.Label(card, textvariable=variable, font=("Microsoft YaHei UI", 12, "bold")).pack(anchor="w", pady=(4, 0))

    def _build_table_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="记录列表", style="Section.TLabelframe", padding=10)
        frame.grid(row=2, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        columns = (
            "id",
            "record_date",
            "record_type",
            "category",
            "amount",
            "party",
            "quantity",
            "unit_price",
            "remark",
        )
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", height=18)
        headings = {
            "id": "ID",
            "record_date": "日期",
            "record_type": "收支类型",
            "category": "分类名称",
            "amount": "金额",
            "party": "往来客户/供应商",
            "quantity": "数量",
            "unit_price": "单价",
            "remark": "备注",
        }
        widths = {
            "id": 90,
            "record_date": 100,
            "record_type": 80,
            "category": 100,
            "amount": 90,
            "party": 140,
            "quantity": 70,
            "unit_price": 80,
            "remark": 200,
        }
        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], anchor="center")

        scrollbar_y = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        self.tree.bind("<<TreeviewSelect>>", self.on_record_select)

    def _set_default_dates(self):
        self._set_record_date(get_today_text())
        self.filter_start_year_var.set("")
        self.filter_start_month_var.set("")
        self.filter_start_day_var.set("")
        self.filter_end_year_var.set("")
        self.filter_end_month_var.set("")
        self.filter_end_day_var.set("")
        self.filter_month_var.set("全部")
        current_year, current_month, _ = get_today_text().split("-")
        self.summary_year_var.set(current_year)
        self.summary_month_var.set(current_month)

    def _set_today(self):
        self._set_record_date(get_today_text())

    def _set_record_date(self, date_text):
        year, month, day = date_text.split("-")
        self.record_year_var.set(str(int(year)))
        self.record_month_var.set(str(int(month)))
        self.record_day_var.set(str(int(day)))

    def _get_record_date_text(self):
        return compose_date_text(
            self.record_year_var.get(),
            self.record_month_var.get(),
            self.record_day_var.get(),
        )

    def _build_filter_date_text(self, year, month, day):
        if not year and not month and not day:
            return ""
        if not year or not month or not day:
            raise ValueError("筛选日期需要年、月、日都选完整")
        return compose_date_text(year, month, day)

    def _on_amount_inputs_change(self, *args):
        quantity_text = self.quantity_var.get().strip()
        unit_price_text = self.unit_price_var.get().strip()
        if not quantity_text or not unit_price_text:
            return
        try:
            quantity = float(quantity_text)
            unit_price = float(unit_price_text)
        except ValueError:
            return
        self.amount_var.set(self._format_plain_number(quantity * unit_price))

    def _update_category_options(self):
        categories = get_categories_for_type(self.record_type_var.get())
        self.category_combo["values"] = categories
        if self.category_var.get() not in categories and categories:
            self.category_var.set(categories[0])

    def _get_form_payload(self):
        return build_record_payload(
            record_date=self._get_record_date_text(),
            record_type=self.record_type_var.get(),
            category=self.category_var.get(),
            amount_text=self.amount_var.get(),
            party=self.party_var.get(),
            quantity_text=self.quantity_var.get(),
            unit_price_text=self.unit_price_var.get(),
            remark=self.remark_var.get(),
        )

    def add_record(self):
        try:
            payload = self._get_form_payload()
            self.database.add_record(payload)
        except ValueError as error:
            messagebox.showerror("输入错误", str(error))
            return

        self.refresh_records()
        self.refresh_summary()
        self.clear_form(keep_type=True)
        messagebox.showinfo("保存成功", "记录已保存。")

    def update_record(self):
        if not self.selected_record_id:
            messagebox.showwarning("提示", "请先在列表中选择要修改的记录。")
            return
        try:
            payload = self._get_form_payload()
            self.database.update_record(self.selected_record_id, payload)
        except ValueError as error:
            messagebox.showerror("输入错误", str(error))
            return

        self.refresh_records()
        self.refresh_summary()
        self.clear_form()
        messagebox.showinfo("修改成功", "记录已更新。")

    def delete_record(self):
        if not self.selected_record_id:
            messagebox.showwarning("提示", "请先在列表中选择要删除的记录。")
            return
        if not messagebox.askyesno("确认删除", "确定要删除这条记录吗？"):
            return

        self.database.delete_record(self.selected_record_id)
        self.refresh_records()
        self.refresh_summary()
        self.clear_form()
        messagebox.showinfo("删除成功", "记录已删除。")

    def refresh_records(self):
        try:
            start_date = self._build_filter_date_text(
                self.filter_start_year_var.get(),
                self.filter_start_month_var.get(),
                self.filter_start_day_var.get(),
            )
            end_date = self._build_filter_date_text(
                self.filter_end_year_var.get(),
                self.filter_end_month_var.get(),
                self.filter_end_day_var.get(),
            )
        except ValueError as error:
            messagebox.showerror("输入错误", str(error))
            return

        if start_date and not validate_date_text(start_date):
            messagebox.showerror("输入错误", "开始日期格式不正确")
            return
        if end_date and not validate_date_text(end_date):
            messagebox.showerror("输入错误", "结束日期格式不正确")
            return

        if self.filter_month_var.get() != "全部":
            selected_month = self.filter_month_var.get()
            if start_date and start_date[5:7] != selected_month:
                messagebox.showerror("输入错误", "开始日期与月份筛选不一致")
                return
            if end_date and end_date[5:7] != selected_month:
                messagebox.showerror("输入错误", "结束日期与月份筛选不一致")
                return

        for item in self.tree.get_children():
            self.tree.delete(item)

        records = self.database.get_records(
            start_date=start_date or None,
            end_date=end_date or None,
            record_type=self.filter_type_var.get(),
        )
        if self.filter_month_var.get() != "全部":
            records = [record for record in records if record["record_date"][5:7] == self.filter_month_var.get()]
        for record in records:
            self.tree.insert(
                "",
                "end",
                iid=str(record["id"]),
                values=(
                    record["id"],
                    record["record_date"],
                    record["record_type"],
                    record["category"],
                    self._format_number(record["amount"]),
                    record["party"] or "",
                    self._format_optional_number(record["quantity"]),
                    self._format_optional_number(record["unit_price"]),
                    record["remark"] or "",
                ),
            )

    def refresh_summary(self):
        summary = self.database.get_summary(
            today=get_today_text(),
            month="{}-{}".format(self.summary_year_var.get(), self.summary_month_var.get()),
            year=self.summary_year_var.get(),
        )
        self.today_income_var.set(self._format_number(summary["today_income"]))
        self.today_expense_var.set(self._format_number(summary["today_expense"]))
        self.month_income_var.set(self._format_number(summary["month_income"]))
        self.month_expense_var.set(self._format_number(summary["month_expense"]))
        self.month_profit_var.set(self._format_number(summary["month_profit"]))
        self.year_income_var.set(self._format_number(summary["year_income"]))
        self.year_expense_var.set(self._format_number(summary["year_expense"]))
        self.year_profit_var.set(self._format_number(summary["year_profit"]))

    def reset_filters(self):
        self.filter_start_year_var.set("")
        self.filter_start_month_var.set("")
        self.filter_start_day_var.set("")
        self.filter_end_year_var.set("")
        self.filter_end_month_var.set("")
        self.filter_end_day_var.set("")
        self.filter_month_var.set("全部")
        self.filter_type_var.set("全部")
        self.refresh_records()

    def confirm_clear_form(self):
        if not messagebox.askyesno("确认清空", "确定要清空当前表单内容吗？"):
            return
        self.clear_form()

    def clear_form(self, keep_type=False):
        current_type = self.record_type_var.get()
        self.selected_record_id = None
        self._set_record_date(get_today_text())
        self.record_type_var.set(current_type if keep_type else "收入")
        self._update_category_options()
        self.amount_var.set("")
        self.party_var.set("")
        self.quantity_var.set("")
        self.unit_price_var.set("")
        self.remark_var.set("")

    def on_record_select(self, event=None):
        selected_items = self.tree.selection()
        if not selected_items:
            return
        record_id = int(selected_items[0])
        record = self.database.get_record_by_id(record_id)
        if not record:
            return

        self.selected_record_id = record_id
        self._set_record_date(record["record_date"])
        self.record_type_var.set(record["record_type"])
        self._update_category_options()
        self.category_var.set(record["category"])
        self.amount_var.set(self._format_plain_number(record["amount"]))
        self.party_var.set(record["party"] or "")
        self.quantity_var.set(self._format_plain_optional_number(record["quantity"]))
        self.unit_price_var.set(self._format_plain_optional_number(record["unit_price"]))
        self.remark_var.set(record["remark"] or "")

    def backup_data(self):
        default_name = "bookkeeping_backup_{}.db".format(get_today_text().replace("-", ""))
        path = filedialog.asksaveasfilename(
            title="选择备份保存位置",
            defaultextension=".db",
            initialfile=default_name,
            filetypes=[("数据库文件", "*.db")],
        )
        if not path:
            return
        try:
            backup_database(self.db_path, path)
        except (OSError, ValueError) as error:
            messagebox.showerror("备份失败", str(error))
            return
        messagebox.showinfo("备份成功", "数据库已备份到:\n{}".format(path))

    def restore_data(self):
        path = filedialog.askopenfilename(
            title="选择备份文件",
            filetypes=[("数据库文件", "*.db")],
        )
        if not path:
            return
        if not messagebox.askyesno("确认恢复", "恢复备份会覆盖当前数据，确定继续吗？"):
            return

        try:
            restore_database(path, self.db_path)
            self.database = DatabaseManager(self.db_path)
        except (OSError, ValueError) as error:
            messagebox.showerror("恢复失败", str(error))
            return
        self.refresh_records()
        self.refresh_summary()
        self.clear_form()
        messagebox.showinfo("恢复成功", "备份数据已恢复。")

    def export_csv(self):
        default_name = "bookkeeping_export_{}.csv".format(get_today_text().replace("-", ""))
        path = filedialog.asksaveasfilename(
            title="导出 CSV",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV 文件", "*.csv")],
        )
        if not path:
            return
        try:
            export_records_to_csv(self.database.get_records(), path)
        except OSError as error:
            messagebox.showerror("导出失败", str(error))
            return
        messagebox.showinfo("导出成功", "数据已导出到:\n{}".format(path))

    @staticmethod
    def _format_number(value):
        return "{:.2f}".format(float(value or 0))

    @staticmethod
    def _format_optional_number(value):
        if value in (None, ""):
            return ""
        return "{:.2f}".format(float(value))

    @staticmethod
    def _format_plain_number(value):
        text = "{:.2f}".format(float(value or 0))
        return text.rstrip("0").rstrip(".") if "." in text else text

    @staticmethod
    def _format_plain_optional_number(value):
        if value in (None, ""):
            return ""
        return BookkeepingApp._format_plain_number(value)


def main():
    root = tk.Tk()
    app = BookkeepingApp(root)
    root.mainloop()
    return app
