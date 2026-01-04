"""
gui/windows/quick_entry_window.py - Быстрый ввод заказов

Позволяет быстро добавить заказ:
- Выбрать услугу
- Сумма автоматически заполняется
- Процент берётся из БД
- Доходы рассчитываются автоматически
"""

import customtkinter as ctk
from tkinter import messagebox
from typing import Optional, Dict, Any, Callable
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

try:
    from database.database_db_manager import Database
except ImportError:
    raise RuntimeError("Не найден модуль database.db_manager")


class QuickEntryWindow(ctk.CTkToplevel):
    """Быстрый ввод заказов с автоматическим расчётом"""

    def __init__(self, parent, db: Database, current_user: Dict[str, Any],
                 on_saved: Optional[Callable] = None):
        """
        Args:
            parent: Родительское окно
            db: Объект Database
            current_user: Текущий пользователь
            on_saved: Callback после сохранения
        """
        super().__init__(parent)
        self.title("⚡ Быстрая запись")
        self.geometry("500x600")
        self.resizable(False, False)

        self.db = db
        self.current_user = current_user
        self.on_saved = on_saved

        # Переменные
        self.selected_service = None
        self.selected_master = None

        self._build_ui()

    def _build_ui(self):
        """Построить интерфейс"""
        
        # Заголовок
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 0))

        ctk.CTkLabel(
            header,
            text="⚡ Новый заказ",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Быстрое добавление заказа с автоматическим расчётом",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        ).pack(anchor="w", pady=(2, 0))

        # Основной фрейм
        main = ctk.CTkFrame(self)
        main.pack(fill="both", expand=True, padx=20, pady=20)

        # ==================== SERVICE SELECTION ====================
        ctk.CTkLabel(
            main,
            text="1️⃣ Услуга",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", pady=(0, 8))

        service_frame = ctk.CTkFrame(main, fg_color="gray20", corner_radius=8)
        service_frame.pack(fill="x", pady=(0, 15))

        self.service_var = ctk.StringVar(value="Выберите услугу")
        self.service_menu = ctk.CTkOptionMenu(
            service_frame,
            values=["Выберите услугу"],
            variable=self.service_var,
            command=self._on_service_selected
        )
        self.service_menu.pack(fill="x", padx=12, pady=12)

        # ==================== AMOUNT DISPLAY ====================
        ctk.CTkLabel(
            main,
            text="2️⃣ Сумма",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", pady=(0, 8))

        amount_frame = ctk.CTkFrame(main, fg_color="gray20", corner_radius=8)
        amount_frame.pack(fill="x", pady=(0, 15))

        self.amount_label = ctk.CTkLabel(
            amount_frame,
            text="0 тг",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="green"
        )
        self.amount_label.pack(pady=12)

        # Custom amount input
        ctk.CTkLabel(amount_frame, text="Или введите свою сумму:", font=("Arial", 10)).pack(anchor="w", padx=12, pady=(6, 0))
        
        self.amount_entry = ctk.CTkEntry(
            amount_frame,
            placeholder_text="Введите сумму в тг",
            height=32
        )
        self.amount_entry.pack(fill="x", padx=12, pady=(6, 12))

        # ==================== MASTER SELECTION ====================
        ctk.CTkLabel(
            main,
            text="3️⃣ Мастер",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", pady=(0, 8))

        master_frame = ctk.CTkFrame(main, fg_color="gray20", corner_radius=8)
        master_frame.pack(fill="x", pady=(0, 15))

        self.master_var = ctk.StringVar(value="Выберите мастера")
        self.master_menu = ctk.CTkOptionMenu(
            master_frame,
            values=["Выберите мастера"],
            variable=self.master_var,
            command=self._on_master_selected
        )
        self.master_menu.pack(fill="x", padx=12, pady=12)

        # ==================== COMMISSION INFO ====================
        ctk.CTkLabel(
            main,
            text="4️⃣ Расчёт",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", pady=(0, 8))

        calc_frame = ctk.CTkFrame(main, fg_color="gray20", corner_radius=8)
        calc_frame.pack(fill="x", pady=(0, 15))

        self.calc_text = ctk.CTkLabel(
            calc_frame,
            text="",
            font=ctk.CTkFont(size=10),
            justify="left"
        )
        self.calc_text.pack(fill="x", padx=12, pady=12)

        # ==================== NOTES ====================
        ctk.CTkLabel(
            main,
            text="5️⃣ Примечание (опционально)",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w", pady=(0, 8))

        self.notes_entry = ctk.CTkEntry(
            main,
            placeholder_text="Примечание к заказу",
            height=32
        )
        self.notes_entry.pack(fill="x", pady=(0, 20))

        # ==================== BUTTONS ====================
        button_frame = ctk.CTkFrame(main, fg_color="transparent")
        button_frame.pack(fill="x")

        ctk.CTkButton(
            button_frame,
            text="✅ Сохранить",
            command=self._on_save,
            height=40,
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(side="left", expand=True, padx=(0, 6))

        ctk.CTkButton(
            button_frame,
            text="❌ Отмена",
            command=self.destroy,
            height=40,
            fg_color="gray50",
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(side="left", expand=True, padx=(6, 0))

        # Load data
        self._load_services()
        self._load_masters()

    def _load_services(self):
        """Загрузить список услуг"""
        try:
            services = self.db.get_services()
            service_options = [f"{s['name']} ({s['price']:.0f} тг)" for s in services]

            if service_options:
                self.service_menu.configure(values=service_options)
                self.service_menu.set(service_options[0] if service_options else "Выберите услугу")
            else:
                self.service_menu.configure(values=["Услуг нет"])

        except Exception as e:
            logger.error(f"Ошибка загрузки услуг: {e}")

    def _load_masters(self):
        """Загрузить список мастеров"""
        try:
            masters = self.db.get_employees()
            
            # Если текущий пользователь - мастер, показать только его
            if self.current_user['role'] == 'employee':
                master_options = [f"{self.current_user['full_name']} (вы)"]
            else:
                master_options = [f"{m['full_name']}" for m in masters]

            if master_options:
                self.master_menu.configure(values=master_options)
                self.master_menu.set(master_options[0])
                self._on_master_selected(master_options[0])
            else:
                self.master_menu.configure(values=["Мастеров нет"])

        except Exception as e:
            logger.error(f"Ошибка загрузки мастеров: {e}")

    def _on_service_selected(self, selection: str):
        """Услуга выбрана"""
        try:
            if selection and "(" in selection:
                service_name = selection.split(" (")[0].strip()
                services = self.db.get_services()

                for s in services:
                    if s['name'] == service_name:
                        self.selected_service = s
                        self.amount_entry.delete(0, "end")
                        self.amount_entry.insert(0, str(int(s['price'])))
                        self.amount_label.configure(text=f"{int(s['price'])} тг")
                        self._update_calculation()
                        break

        except Exception as e:
            logger.error(f"Ошибка выбора услуги: {e}")

    def _on_master_selected(self, selection: str):
        """Мастер выбран"""
        try:
            masters = self.db.get_employees()

            for m in masters:
                if m['full_name'] == selection.replace(" (вы)", ""):
                    self.selected_master = m
                    self._update_calculation()
                    break

        except Exception as e:
            logger.error(f"Ошибка выбора мастера: {e}")

    def _update_calculation(self):
        """Обновить расчёт доходов"""
        try:
            if not self.selected_service or not self.selected_master:
                self.calc_text.configure(text="Выберите услугу и мастера")
                return

            # Получить сумму из поля ввода
            try:
                amount = float(self.amount_entry.get() or 0)
            except ValueError:
                amount = float(self.selected_service['price'])

            if amount <= 0:
                self.calc_text.configure(text="Сумма должна быть больше 0")
                return

            # Получить процент мастера
            percent = self.db.get_master_commission(self.selected_master['id'])

            # Рассчитать доходы
            master_earned = (amount * percent) / 100
            salon_earned = amount - master_earned

            calc_info = f"""
💰 Сумма заказа: {amount:,.0f} тг
👨‍💼 Процент {self.selected_master['full_name']}: {percent:.0f}%

👨‍💼 Его доход: {master_earned:,.0f} тг
🏢 Доход салона: {salon_earned:,.0f} тг
            """.strip()

            self.calc_text.configure(text=calc_info)

        except Exception as e:
            logger.error(f"Ошибка расчёта: {e}")
            self.calc_text.configure(text=f"Ошибка расчёта: {str(e)[:50]}")

    def _on_save(self):
        """Сохранить заказ"""
        try:
            if not self.selected_service:
                messagebox.showwarning("Предупреждение", "Выберите услугу")
                return

            if not self.selected_master:
                messagebox.showwarning("Предупреждение", "Выберите мастера")
                return

            # Получить сумму
            try:
                amount = float(self.amount_entry.get() or 0)
            except ValueError:
                amount = float(self.selected_service['price'])

            if amount <= 0:
                messagebox.showerror("Ошибка", "Введите корректную сумму")
                return

            # Получить процент
            percent = self.db.get_master_commission(self.selected_master['id'])

            # Добавить в БД
            ts = int(datetime.now().timestamp())
            record_id = self.db.add_daily_record(
                date_ts=ts,
                service_id=self.selected_service['id'],
                service_name=self.selected_service['name'],
                master_id=self.selected_master['id'],
                master_name=self.selected_master['full_name'],
                total_amount=amount,
                commission_percent=percent,
                payment_type="cash",
                notes=self.notes_entry.get().strip()
            )

            messagebox.showinfo(
                "Успех",
                f"✅ Заказ #{record_id} добавлен\n\n"
                f"Услуга: {self.selected_service['name']}\n"
                f"Мастер: {self.selected_master['full_name']}\n"
                f"Сумма: {amount:,.0f} тг"
            )

            if self.on_saved:
                self.on_saved()

            self.destroy()

        except Exception as e:
            logger.error(f"Ошибка сохранения: {e}", exc_info=True)
            messagebox.showerror("Ошибка", f"Ошибка сохранения: {str(e)}")
