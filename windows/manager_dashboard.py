"""
gui/windows/manager_dashboard.py - Панель управления менеджера

Функциональность:
- Просмотр отчёта за месяц
- Управление процентами для мастеров (40%, 45%, 50%, 55%, 60%)
- Переопределение процента для конкретного мастера
- Экспорт отчёта
"""

import customtkinter as ctk
from tkinter import messagebox, filedialog
from typing import Optional, Dict, Any
from datetime import datetime
import logging
import csv

logger = logging.getLogger(__name__)

try:
    from database.database_db_manager import Database
except ImportError:
    raise RuntimeError("Не найден модуль database.db_manager")


class ManagerDashboard(ctk.CTkFrame):
    """Панель управления менеджера с отчётами и процентами"""

    def __init__(self, parent, db: Database, current_user: Dict[str, Any]):
        super().__init__(parent)
        self.db = db
        self.current_user = current_user
        self.pack(fill="both", expand=True)

        # Текущий месяц/год для отчёта
        now = datetime.now()
        self.selected_year = now.year
        self.selected_month = now.month

        self._build_ui()
        self._load_report()

    def _build_ui(self):
        """Построить интерфейс"""
        
        # ==================== HEADER ====================
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 10))

        ctk.CTkLabel(
            header,
            text="📊 Отчёт и управление",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text="Выберите период для анализа",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        ).pack(side="left", padx=(20, 0))

        # ==================== PERIOD SELECTOR ====================
        period_frame = ctk.CTkFrame(self, fg_color="gray20", corner_radius=10)
        period_frame.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkLabel(period_frame, text="Месяц:").pack(side="left", padx=(12, 6), pady=10)

        month_var = ctk.StringVar(value=str(self.selected_month))
        months = [f"{i:02d}" for i in range(1, 13)]
        month_menu = ctk.CTkOptionMenu(
            period_frame,
            values=months,
            variable=month_var,
            command=lambda m: self._on_month_changed(int(m))
        )
        month_menu.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(period_frame, text="Год:").pack(side="left", padx=(0, 6))

        year_var = ctk.StringVar(value=str(self.selected_year))
        years = [str(y) for y in range(2024, 2030)]
        year_menu = ctk.CTkOptionMenu(
            period_frame,
            values=years,
            variable=year_var,
            command=lambda y: self._on_year_changed(int(y))
        )
        year_menu.pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            period_frame,
            text="🔄 Обновить",
            command=self._load_report,
            width=100
        ).pack(side="right", padx=12, pady=10)

        # ==================== MAIN CONTENT ====================
        content = ctk.CTkFrame(self)
        content.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # Left column - Report
        left = ctk.CTkFrame(content)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Report title
        ctk.CTkLabel(
            left,
            text="📈 Финансовый отчёт",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", pady=(0, 10))

        # Summary box
        summary_box = ctk.CTkFrame(left, fg_color="gray20", corner_radius=8)
        summary_box.pack(fill="x", pady=(0, 15))

        self.summary_text = ctk.CTkLabel(
            summary_box,
            text="",
            font=ctk.CTkFont(size=11),
            justify="left"
        )
        self.summary_text.pack(fill="x", padx=12, pady=12)

        # Master details (scrollable)
        ctk.CTkLabel(
            left,
            text="По мастерам",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", pady=(10, 5))

        self.masters_text = ctk.CTkTextbox(
            left,
            corner_radius=8,
            state="disabled",
            height=250
        )
        self.masters_text.pack(fill="both", expand=True)

        # Export button
        ctk.CTkButton(
            left,
            text="💾 Экспортировать в CSV",
            command=self._export_report,
            height=35
        ).pack(fill="x", pady=(10, 0))

        # Right column - Commission settings
        right = ctk.CTkFrame(content)
        right.pack(side="right", fill="both", padx=(10, 0), width=300)

        ctk.CTkLabel(
            right,
            text="⚙️ Проценты мастеров",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", pady=(0, 10))

        # Global commission
        global_box = ctk.CTkFrame(right, fg_color="gray20", corner_radius=8)
        global_box.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            global_box,
            text="Глобальный процент",
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(anchor="w", padx=12, pady=(12, 6))

        commission_frame = ctk.CTkFrame(global_box, fg_color="transparent")
        commission_frame.pack(fill="x", padx=12, pady=(0, 12))

        # Preset buttons
        for percent in [40, 45, 50, 55, 60]:
            ctk.CTkButton(
                commission_frame,
                text=f"{percent}%",
                width=50,
                command=lambda p=percent: self._set_global_commission(p)
            ).pack(side="left", padx=3)

        # Master-specific commissions
        ctk.CTkLabel(
            right,
            text="Для конкретного мастера",
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(anchor="w", pady=(15, 10))

        master_box = ctk.CTkFrame(right, fg_color="gray20", corner_radius=8)
        master_box.pack(fill="both", expand=True)

        # Master selector
        ctk.CTkLabel(master_box, text="Мастер:").pack(anchor="w", padx=12, pady=(12, 6))

        self.master_var = ctk.StringVar()
        self.master_menu = ctk.CTkOptionMenu(
            master_box,
            values=["Выберите мастера"],
            variable=self.master_var,
            command=self._on_master_selected
        )
        self.master_menu.pack(fill="x", padx=12, pady=(0, 12))

        # Current commission display
        self.current_commission_label = ctk.CTkLabel(
            master_box,
            text="Текущий процент: 50%",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        self.current_commission_label.pack(anchor="w", padx=12, pady=(0, 12))

        # Commission buttons for master
        commission_master_frame = ctk.CTkFrame(master_box, fg_color="transparent")
        commission_master_frame.pack(fill="x", padx=12, pady=(0, 12))

        for percent in [40, 45, 50, 55, 60]:
            ctk.CTkButton(
                commission_master_frame,
                text=f"{percent}%",
                width=45,
                command=lambda p=percent: self._set_master_commission(p)
            ).pack(side="left", padx=2)

        # Load masters
        self._load_masters()

    def _load_report(self):
        """Загрузить отчёт за месяц"""
        try:
            report = self.db.get_monthly_report(self.selected_year, self.selected_month)

            if not report:
                self.summary_text.configure(text="Нет данных за выбранный период")
                self.masters_text.configure(state="normal")
                self.masters_text.delete("1.0", "end")
                self.masters_text.configure(state="disabled")
                return

            # Заполнить summary
            summary = f"""
📅 Период: {report['month']}

💰 Общие показатели:
   Всего доход: {report['total_revenue']:,.0f} тг
   Мастерам выплачено: {report['total_masters_earned']:,.0f} тг
   Доход салона: {report['total_salon_earned']:,.0f} тг
   Всего заказов: {report['records_count']}

📊 Процент прибыльности салона:
   {(report['total_salon_earned'] / max(report['total_revenue'], 1) * 100):.1f}%
            """.strip()

            self.summary_text.configure(text=summary)

            # Заполнить детали по мастерам
            masters_text = "ID | Мастер | Заказов | Сумма | Его доход | Процент\n"
            masters_text += "─" * 70 + "\n"

            for m in report['by_master']:
                masters_text += (
                    f"{m['master_id']:<3} | "
                    f"{m['master_name']:<20} | "
                    f"{m['records_count']:<7} | "
                    f"{m['total_amount']:>10,.0f} | "
                    f"{m['master_earned']:>10,.0f} | "
                    f"{m['avg_commission']:.0f}%\n"
                )

            self.masters_text.configure(state="normal")
            self.masters_text.delete("1.0", "end")
            self.masters_text.insert("1.0", masters_text)
            self.masters_text.configure(state="disabled")

        except Exception as e:
            logger.error(f"Ошибка загрузки отчёта: {e}", exc_info=True)
            messagebox.showerror("Ошибка", f"Ошибка загрузки отчёта: {str(e)}")

    def _load_masters(self):
        """Загрузить список мастеров"""
        try:
            masters = self.db.get_employees()
            master_options = [f"{m['id']} | {m['full_name']}" for m in masters]

            if master_options:
                self.master_menu.configure(values=master_options)
                self.master_menu.set(master_options[0])
                self._on_master_selected(master_options[0])
            else:
                self.master_menu.configure(values=["Мастеров нет"])
                self.master_menu.set("Мастеров нет")

        except Exception as e:
            logger.error(f"Ошибка загрузки мастеров: {e}")
            messagebox.showerror("Ошибка", f"Ошибка загрузки мастеров: {str(e)}")

    def _on_month_changed(self, month: int):
        """Месяц изменился"""
        self.selected_month = month
        self._load_report()

    def _on_year_changed(self, year: int):
        """Год изменился"""
        self.selected_year = year
        self._load_report()

    def _on_master_selected(self, selection: str):
        """Мастер выбран"""
        try:
            if " | " in selection:
                master_id = int(selection.split(" | ")[0])
                percent = self.db.get_master_commission(master_id)
                self.current_commission_label.configure(
                    text=f"Текущий процент: {percent:.0f}%"
                )
        except Exception as e:
            logger.error(f"Ошибка выбора мастера: {e}")

    def _set_global_commission(self, percent: float):
        """Установить глобальный процент"""
        try:
            if self.db.set_global_commission(percent):
                messagebox.showinfo(
                    "Успех",
                    f"✅ Глобальный процент установлен: {percent}%\n\n"
                    f"Это будет применяться к новым мастерам"
                )
                self._load_report()
            else:
                messagebox.showerror("Ошибка", "Не удалось сохранить настройку")

        except Exception as e:
            logger.error(f"Ошибка установки глобального процента: {e}")
            messagebox.showerror("Ошибка", f"Ошибка: {str(e)}")

    def _set_master_commission(self, percent: float):
        """Установить процент для выбранного мастера"""
        try:
            selection = self.master_var.get()
            if not selection or " | " not in selection:
                messagebox.showwarning("Предупреждение", "Выберите мастера")
                return

            master_id = int(selection.split(" | ")[0])
            master_name = selection.split(" | ")[1]

            if self.db.set_master_commission(master_id, percent):
                messagebox.showinfo(
                    "Успех",
                    f"✅ Процент для {master_name} установлен: {percent}%"
                )
                self._on_master_selected(selection)
                self._load_report()
            else:
                messagebox.showerror("Ошибка", "Не удалось сохранить процент")

        except Exception as e:
            logger.error(f"Ошибка установки процента: {e}")
            messagebox.showerror("Ошибка", f"Ошибка: {str(e)}")

    def _export_report(self):
        """Экспортировать отчёт в CSV"""
        try:
            report = self.db.get_monthly_report(self.selected_year, self.selected_month)

            if not report or not report['by_master']:
                messagebox.showinfo("Информация", "Нет данных для экспорта")
                return

            # Выбрать место сохранения
            filepath = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV файлы", "*.csv"), ("Все файлы", "*.*")],
                initialfile=f"barber_report_{self.selected_year}_{self.selected_month:02d}.csv"
            )

            if not filepath:
                return

            # Сохранить CSV
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)

                # Заголовок
                writer.writerow([f"Отчёт {report['month']}"])
                writer.writerow([])

                # Общие показатели
                writer.writerow(["Финансовые показатели"])
                writer.writerow(["Общий доход", f"{report['total_revenue']:,.0f} тг"])
                writer.writerow(["Выплачено мастерам", f"{report['total_masters_earned']:,.0f} тг"])
                writer.writerow(["Доход салона", f"{report['total_salon_earned']:,.0f} тг"])
                writer.writerow(["Всего заказов", report['records_count']])
                writer.writerow([])

                # Детали по мастерам
                writer.writerow(["ID", "Мастер", "Заказов", "Сумма", "Выплачено", "Процент"])

                for m in report['by_master']:
                    writer.writerow([
                        m['master_id'],
                        m['master_name'],
                        m['records_count'],
                        f"{m['total_amount']:,.0f}",
                        f"{m['master_earned']:,.0f}",
                        f"{m['avg_commission']:.0f}%"
                    ])

            messagebox.showinfo("Успех", f"✅ Отчёт сохранён:\n{filepath}")

        except Exception as e:
            logger.error(f"Ошибка экспорта: {e}", exc_info=True)
            messagebox.showerror("Ошибка", f"Ошибка экспорта: {str(e)}")
