"""
gui/windows/main_window.py - Главное окно приложения

Реализует:
- Сайдбар с навигацией
- Динамическую загрузку панелей
- Управление текущим пользователем
- Выход из системы
"""

import customtkinter as ctk
from tkinter import messagebox
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

try:
    from database.db_manager import Database
except ImportError:
    raise RuntimeError("Не найден модуль database.db_manager")


class MainWindow(ctk.CTk):
    """Главное окно приложения"""

    def __init__(self, current_user: Dict[str, Any], db: Database):
        """
        Args:
            current_user: Текущий пользователь
            db: Объект Database
        """
        super().__init__()

        self.current_user = current_user
        self.db = db

        self.title("Barber App - Главное меню")
        self.geometry("1200x700")

        # Текущая активная панель
        self.current_panel = None

        self._build_ui()
        self._load_panel("home")

    def _build_ui(self):
        """Построить интерфейс"""
        
        # ==================== SIDEBAR ====================
        sidebar = ctk.CTkFrame(self, fg_color="gray20", width=200, corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Логотип
        ctk.CTkLabel(
            sidebar,
            text="✂️ Barber",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(20, 10), padx=10)

        ctk.CTkLabel(
            sidebar,
            text="Management",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        ).pack(pady=(0, 20), padx=10)

        # Информация о пользователе
        user_info = ctk.CTkFrame(sidebar, fg_color="gray30", corner_radius=8)
        user_info.pack(fill="x", padx=10, pady=(0, 20))

        ctk.CTkLabel(
            user_info,
            text=f"👤 {self.current_user['full_name']}",
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(pady=(8, 0), padx=8)

        role_name = {
            'admin': '👑 Администратор',
            'manager': '📋 Менеджер',
            'employee': '👨‍💼 Сотрудник'
        }
        ctk.CTkLabel(
            user_info,
            text=role_name.get(self.current_user['role'], 'Пользователь'),
            font=ctk.CTkFont(size=9),
            text_color="gray"
        ).pack(pady=(0, 8), padx=8)

        # Меню навигации
        ctk.CTkLabel(
            sidebar,
            text="МЕНЮ",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color="gray"
        ).pack(anchor="w", padx=15, pady=(20, 10))

        # Кнопки навигации (всем)
        self._add_nav_button(sidebar, "🏠 Домой", "home")

        if self.current_user['role'] == 'employee':
            # Для сотрудников
            self._add_nav_button(sidebar, "👤 Профиль", "profile")
            self._add_nav_button(sidebar, "📝 Мои заказы", "my_records")

        else:
            # Для менеджеров и админов
            self._add_nav_button(sidebar, "👥 Сотрудники", "employees")
            self._add_nav_button(sidebar, "⚡ Быстрая запись", "quick_entry")
            self._add_nav_button(sidebar, "📊 Отчёты", "dashboard")

            if self.current_user['role'] == 'admin':
                self._add_nav_button(sidebar, "⚙️ Настройки", "settings")

        # Разделитель
        ctk.CTkFrame(sidebar, fg_color="gray30", height=1).pack(fill="x", padx=10, pady=20)

        # Кнопка выхода
        ctk.CTkButton(
            sidebar,
            text="🚪 Выход",
            command=self._on_logout,
            fg_color="gray40",
            height=40
        ).pack(fill="x", padx=10)

        # ==================== CONTENT AREA ====================
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(side="right", fill="both", expand=True)

    def _add_nav_button(self, parent, text: str, panel_name: str):
        """Добавить кнопку навигации"""
        ctk.CTkButton(
            parent,
            text=text,
            command=lambda: self._load_panel(panel_name),
            fg_color="gray30",
            hover_color="gray40",
            height=40,
            anchor="w",
            font=ctk.CTkFont(size=11)
        ).pack(fill="x", padx=10, pady=4)

    def _load_panel(self, panel_name: str):
        """Загрузить панель"""
        try:
            # Очистить текущую
            if self.current_panel:
                self.current_panel.pack_forget()

            # Загрузить новую
            if panel_name == "home":
                self.current_panel = self._build_home_panel()

            elif panel_name == "profile":
                from gui.windows.profile_window import ProfileWindow
                self.current_panel = ProfileWindow(
                    self.content_frame,
                    self.db,
                    self.current_user
                )

            elif panel_name == "my_records":
                from gui.windows.my_records_window import MyRecordsWindow
                self.current_panel = MyRecordsWindow(
                    self.content_frame,
                    self.db,
                    self.current_user
                )

            elif panel_name == "employees":
                from gui.windows.employees_window import EmployeesWindow
                self.current_panel = EmployeesWindow(
                    self.content_frame,
                    self.db,
                    self.current_user
                )

            elif panel_name == "quick_entry":
                from gui.windows.quick_entry_window import QuickEntryWindow
                quick_entry = QuickEntryWindow(
                    self,
                    self.db,
                    self.current_user,
                    on_saved=lambda: self._load_panel("quick_entry")
                )
                return

            elif panel_name == "dashboard":
                from gui.windows.manager_dashboard import ManagerDashboard
                self.current_panel = ManagerDashboard(
                    self.content_frame,
                    self.db,
                    self.current_user
                )

            elif panel_name == "settings":
                self.current_panel = self._build_settings_panel()

            if self.current_panel:
                self.current_panel.pack(fill="both", expand=True)

        except Exception as e:
            logger.error(f"Ошибка загрузки панели {panel_name}: {e}", exc_info=True)
            messagebox.showerror("Ошибка", f"Ошибка загрузки: {str(e)}")

    def _build_home_panel(self) -> ctk.CTkFrame:
        """Построить домашнюю панель"""
        panel = ctk.CTkFrame(self.content_frame, fg_color="transparent")

        # Заголовок
        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 0))

        ctk.CTkLabel(
            header,
            text=f"👋 Добро пожаловать, {self.current_user['full_name']}!",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text=f"Вы вошли как {self.current_user['role'].upper()}",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        ).pack(anchor="w", pady=(4, 20))

        # Контент
        content = ctk.CTkFrame(panel)
        content.pack(fill="both", expand=True, padx=30, pady=20)

        if self.current_user['role'] == 'employee':
            # Для сотрудников
            info_text = """
🎯 Главное меню

Как сотрудник, вы можете:

👤 Профиль
   Просмотреть свои данные

📝 Мои заказы
   История всех ваших заказов и заработков
            """
        else:
            # Для менеджеров
            info_text = """
🎯 Главное меню

Как менеджер, вы можете:

👥 Сотрудники
   Управлять командой: создавать, редактировать

⚡ Быстрая запись
   Быстро добавлять заказы для мастеров

📊 Отчёты
   Просматривать финансовые отчёты за месяц
   Управлять процентами мастеров
   Экспортировать отчёты в CSV
            """

        ctk.CTkLabel(
            content,
            text=info_text.strip(),
            font=ctk.CTkFont(size=12),
            justify="left"
        ).pack(anchor="w", pady=20)

        return panel

    def _build_settings_panel(self) -> ctk.CTkFrame:
        """Построить панель настроек"""
        panel = ctk.CTkFrame(self.content_frame)

        ctk.CTkLabel(
            panel,
            text="⚙️ Настройки",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(20, 0), padx=20, anchor="w")

        info = ctk.CTkFrame(panel, fg_color="gray20", corner_radius=8)
        info.pack(fill="x", padx=20, pady=20)

        settings_text = f"""
📌 Информация о приложении

Приложение: Barber App v2.0
Дата: Декабрь 2025
БД: SQLite3

Текущий пользователь:
  • Имя: {self.current_user['full_name']}
  • Логин: {self.current_user['username']}
  • Роль: {self.current_user['role']}

📊 Статистика:
  • Сотрудников: {len(self.db.get_employees())}
  • Услуг: {len(self.db.get_services())}
        """

        ctk.CTkLabel(
            info,
            text=settings_text.strip(),
            font=ctk.CTkFont(size=11),
            justify="left"
        ).pack(fill="both", expand=True, padx=15, pady=15)

        return panel

    def _on_logout(self):
        """Выйти из системы"""
        if messagebox.askyesno("Выход", "Вы уверены что хотите выйти?"):
            self.destroy()
            # Перезагрузить login_window
            from gui.windows.login_window import LoginWindow
            login = LoginWindow(self.db)
            login.run()

    def run(self):
        """Запустить главный цикл"""
        self.mainloop()
