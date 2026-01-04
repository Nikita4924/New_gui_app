"""
gui/windows/register_window.py - Окно регистрации новых пользователей
"""

import customtkinter as ctk
from tkinter import messagebox
from typing import Optional, Dict, Any, Callable
import logging

logger = logging.getLogger(__name__)

try:
    from database.database_db_manager import Database
except ImportError:
    raise RuntimeError("Не найден модуль database.db_manager")


class RegisterWindow(ctk.CTkToplevel):
    """Окно регистрации нового пользователя"""

    def __init__(self, parent, db: Database,
                 on_success: Optional[Callable[[Optional[Dict[str, Any]]], None]] = None):
        """
        Args:
            parent: Родительское окно
            db: Объект Database
            on_success: Callback при успешной регистрации
        """
        super().__init__(parent)
        self.title("Регистрация")
        self.geometry("450x550")
        self.resizable(False, False)

        self.db = db
        self.on_success = on_success

        self._build_ui()

    def _build_ui(self):
        """Построить интерфейс"""
        
        # Фрейм
        main = ctk.CTkFrame(self)
        main.pack(fill="both", expand=True, padx=20, pady=20)

        # Заголовок
        ctk.CTkLabel(
            main,
            text="📝 Регистрация",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(0, 6))

        ctk.CTkLabel(
            main,
            text="Создайте новый аккаунт",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        ).pack(pady=(0, 20))

        # Логин
        ctk.CTkLabel(main, text="Логин (username)", font=("Arial", 11)).pack(anchor="w", pady=(0, 4))
        self.username_entry = ctk.CTkEntry(
            main,
            placeholder_text="Уникальное имя пользователя",
            height=36
        )
        self.username_entry.pack(fill="x", pady=(0, 12))

        # Полное имя
        ctk.CTkLabel(main, text="Полное имя", font=("Arial", 11)).pack(anchor="w", pady=(0, 4))
        self.fullname_entry = ctk.CTkEntry(
            main,
            placeholder_text="Иван Петров",
            height=36
        )
        self.fullname_entry.pack(fill="x", pady=(0, 12))

        # Телефон
        ctk.CTkLabel(main, text="Телефон", font=("Arial", 11)).pack(anchor="w", pady=(0, 4))
        self.phone_entry = ctk.CTkEntry(
            main,
            placeholder_text="+7 (700) 000-00-00",
            height=36
        )
        self.phone_entry.pack(fill="x", pady=(0, 12))

        # Пароль
        ctk.CTkLabel(main, text="Пароль", font=("Arial", 11)).pack(anchor="w", pady=(0, 4))
        self.password_entry = ctk.CTkEntry(
            main,
            placeholder_text="Введите пароль",
            show="•",
            height=36
        )
        self.password_entry.pack(fill="x", pady=(0, 12))

        # Подтверждение пароля
        ctk.CTkLabel(main, text="Подтвердите пароль", font=("Arial", 11)).pack(anchor="w", pady=(0, 4))
        self.password_confirm_entry = ctk.CTkEntry(
            main,
            placeholder_text="Повторите пароль",
            show="•",
            height=36
        )
        self.password_confirm_entry.pack(fill="x", pady=(0, 12))

        # Роль (только для администраторов)
        admin_count = self.db.get_admin_count()
        
        if admin_count > 0:
            ctk.CTkLabel(main, text="Роль", font=("Arial", 11)).pack(anchor="w", pady=(0, 4))
            self.role_var = ctk.StringVar(value="employee")
            self.role_menu = ctk.CTkOptionMenu(
                main,
                values=["employee", "manager"],
                variable=self.role_var,
                height=36
            )
            self.role_menu.pack(fill="x", pady=(0, 12))
        else:
            # Первый пользователь - всегда админ
            self.role_var = ctk.StringVar(value="admin")
            ctk.CTkLabel(
                main,
                text="⚠️ Первый пользователь будет администратором",
                font=ctk.CTkFont(size=10),
                text_color="orange"
            ).pack(pady=(0, 12))

        # Статус
        self.status_label = ctk.CTkLabel(main, text="", text_color="red", font=("Arial", 10))
        self.status_label.pack(pady=(0, 12))

        # Кнопки
        button_frame = ctk.CTkFrame(main, fg_color="transparent")
        button_frame.pack(fill="x")

        ctk.CTkButton(
            button_frame,
            text="✅ Создать",
            command=self._on_register,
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

    def _on_register(self):
        """Обработчик регистрации"""
        try:
            # Валидация
            username = self.username_entry.get().strip()
            fullname = self.fullname_entry.get().strip()
            phone = self.phone_entry.get().strip()
            password = self.password_entry.get()
            password_confirm = self.password_confirm_entry.get()

            if not username or not password:
                self.status_label.configure(text="❌ Заполните логин и пароль")
                return

            if len(password) < 3:
                self.status_label.configure(text="❌ Пароль должен быть минимум 3 символа")
                return

            if password != password_confirm:
                self.status_label.configure(text="❌ Пароли не совпадают")
                return

            # Определить роль
            admin_count = self.db.get_admin_count()
            if admin_count == 0:
                role = "admin"
            else:
                role = self.role_var.get()

            # Создать пользователя
            user_id = self.db.add_user(
                username=username,
                password=password,
                full_name=fullname,
                phone=phone,
                role=role
            )

            if user_id:
                # Получить данные пользователя
                user = self.db.get_user_by_id(user_id)

                messagebox.showinfo(
                    "Успех",
                    f"✅ Пользователь '{username}' успешно создан\n"
                    f"Роль: {role}"
                )

                if self.on_success:
                    self.on_success(user)

                self.destroy()
            else:
                self.status_label.configure(text="❌ Ошибка создания пользователя")

        except ValueError as e:
            logger.warning(f"Ошибка валидации: {e}")
            self.status_label.configure(text=f"❌ {str(e)}")

        except Exception as e:
            logger.error(f"Ошибка регистрации: {e}", exc_info=True)
            self.status_label.configure(text=f"❌ Ошибка: {str(e)[:40]}")
