"""
database/db_manager.py - Database Manager с бухгалтерским учётом

Структура:
- users: сотрудники и менеджеры
- services: услуги
- daily_records: каждый заказ
- master_commissions: процент для мастера
- transactions: все финансовые движения (для аудита)
- settings: глобальные настройки
"""

import sqlite3
import os
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Database:
    """Database handler с бухгалтерским уровнем учёта"""

    def __init__(self, db_path: str = "database/database.sqlite"):
        """Инициализация БД"""
        self.db_path = db_path
        self._ensure_db_dir()
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self._init_db()

    def _ensure_db_dir(self) -> None:
        """Убедиться что директория существует"""
        os.makedirs(os.path.dirname(self.db_path) if os.path.dirname(self.db_path) else ".", exist_ok=True)

    def _init_db(self) -> None:
        """Инициализация схемы БД"""
        try:
            with self.conn:
                # ==================== USERS ====================
                self.cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL,
                        full_name TEXT,
                        phone TEXT,
                        role TEXT DEFAULT 'employee' CHECK (role IN ('admin', 'manager', 'employee')),
                        created_ts INTEGER NOT NULL,
                        is_active INTEGER DEFAULT 1
                    )
                """)

                # ==================== SERVICES ====================
                self.cursor.execute("""
                    CREATE TABLE IF NOT EXISTS services (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT UNIQUE NOT NULL,
                        price REAL NOT NULL CHECK (price >= 0),
                        created_ts INTEGER NOT NULL,
                        is_active INTEGER DEFAULT 1
                    )
                """)

                # ==================== DAILY_RECORDS (Каждый заказ) ====================
                self.cursor.execute("""
                    CREATE TABLE IF NOT EXISTS daily_records (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date_ts INTEGER NOT NULL,
                        service_id INTEGER NOT NULL,
                        service_name TEXT NOT NULL,
                        master_id INTEGER NOT NULL,
                        master_name TEXT NOT NULL,
                        total_amount REAL NOT NULL CHECK (total_amount >= 0),
                        master_commission_percent REAL NOT NULL DEFAULT 50.0,
                        master_earned REAL NOT NULL DEFAULT 0.0,
                        salon_earned REAL NOT NULL DEFAULT 0.0,
                        payment_type TEXT DEFAULT 'cash' CHECK (payment_type IN ('cash', 'kaspi', 'transfer')),
                        notes TEXT,
                        created_ts INTEGER NOT NULL,
                        FOREIGN KEY (service_id) REFERENCES services(id),
                        FOREIGN KEY (master_id) REFERENCES users(id)
                    )
                """)

                # ==================== MASTER_COMMISSIONS (Процент для мастера) ====================
                self.cursor.execute("""
                    CREATE TABLE IF NOT EXISTS master_commissions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        master_id INTEGER NOT NULL UNIQUE,
                        commission_percent REAL NOT NULL DEFAULT 50.0,
                        service_id INTEGER,
                        changed_ts INTEGER NOT NULL,
                        FOREIGN KEY (master_id) REFERENCES users(id),
                        FOREIGN KEY (service_id) REFERENCES services(id)
                    )
                """)

                # ==================== TRANSACTIONS (Финансовый аудит) ====================
                self.cursor.execute("""
                    CREATE TABLE IF NOT EXISTS transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        transaction_type TEXT NOT NULL CHECK (transaction_type IN ('order', 'withdrawal', 'adjustment', 'bonus')),
                        master_id INTEGER,
                        amount REAL NOT NULL,
                        description TEXT,
                        related_order_id INTEGER,
                        created_ts INTEGER NOT NULL,
                        FOREIGN KEY (master_id) REFERENCES users(id),
                        FOREIGN KEY (related_order_id) REFERENCES daily_records(id)
                    )
                """)

                # ==================== SETTINGS ====================
                self.cursor.execute("""
                    CREATE TABLE IF NOT EXISTS settings (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        key TEXT UNIQUE NOT NULL,
                        value TEXT NOT NULL,
                        updated_ts INTEGER NOT NULL
                    )
                """)

                logger.info("✅ БД схема инициализирована")
                self.conn.commit()

        except Exception as e:
            logger.error(f"❌ Ошибка инициализации БД: {e}")
            raise

    # ==================== USER OPERATIONS ====================

    def add_user(self, username: str, password: str, full_name: str = "",
                 phone: str = "", role: str = "employee") -> int:
        """Добавить пользователя"""
        if role not in ('admin', 'manager', 'employee'):
            raise ValueError(f"Неверная роль: {role}")

        try:
            ts = int(datetime.now().timestamp())
            with self.conn:
                self.cursor.execute("""
                    INSERT INTO users (username, password, full_name, phone, role, created_ts)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (username, password, full_name, phone, role, ts))
                self.conn.commit()
                return self.cursor.lastrowid

        except sqlite3.IntegrityError:
            raise ValueError(f"Username '{username}' уже существует")
        except Exception as e:
            logger.error(f"Ошибка добавления пользователя: {e}")
            raise

    def authenticate(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Аутентификация пользователя"""
        try:
            self.cursor.execute("""
                SELECT id, username, full_name, phone, role, created_ts
                FROM users
                WHERE username = ? AND password = ?
            """, (username, password))
            
            row = self.cursor.fetchone()
            return dict(row) if row else None

        except Exception as e:
            logger.error(f"Ошибка аутентификации: {e}")
            return None

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Получить пользователя по ID"""
        try:
            self.cursor.execute("""
                SELECT id, username, full_name, phone, role, created_ts
                FROM users
                WHERE id = ?
            """, (user_id,))
            
            row = self.cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            logger.error(f"Ошибка получения пользователя: {e}")
            return None

    def get_users(self, role: Optional[str] = None) -> List[Dict[str, Any]]:
        """Получить список пользователей"""
        try:
            if role:
                self.cursor.execute("""
                    SELECT id, username, full_name, phone, role, created_ts
                    FROM users
                    WHERE role = ?
                    ORDER BY full_name
                """, (role,))
            else:
                self.cursor.execute("""
                    SELECT id, username, full_name, phone, role, created_ts
                    FROM users
                    ORDER BY full_name
                """)
            
            return [dict(row) for row in self.cursor.fetchall()]

        except Exception as e:
            logger.error(f"Ошибка получения пользователей: {e}")
            return []

    def get_employees(self) -> List[Dict[str, Any]]:
        """Получить только сотрудников (мастеров)"""
        return self.get_users(role='employee')

    def update_user(self, user_id: int, **kwargs) -> bool:
        """Обновить данные пользователя"""
        allowed = {'username', 'password', 'full_name', 'phone', 'role'}
        updates = {k: v for k, v in kwargs.items() if k in allowed}

        if not updates:
            return True

        try:
            set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
            values = list(updates.values()) + [user_id]

            with self.conn:
                self.cursor.execute(f"""
                    UPDATE users SET {set_clause} WHERE id = ?
                """, values)
                self.conn.commit()
                return True

        except Exception as e:
            logger.error(f"Ошибка обновления пользователя: {e}")
            return False

    def get_admin_count(self) -> int:
        """Получить количество администраторов"""
        try:
            self.cursor.execute("SELECT COUNT(*) as c FROM users WHERE role = 'admin'")
            row = self.cursor.fetchone()
            return int(row['c']) if row else 0
        except Exception as e:
            logger.error(f"Ошибка подсчёта администраторов: {e}")
            return 0

    # ==================== SERVICE OPERATIONS ====================

    def add_service(self, name: str, price: float) -> int:
        """Добавить услугу"""
        if price < 0:
            raise ValueError("Цена не может быть отрицательной")

        try:
            ts = int(datetime.now().timestamp())
            with self.conn:
                self.cursor.execute("""
                    INSERT INTO services (name, price, created_ts)
                    VALUES (?, ?, ?)
                """, (name, price, ts))
                self.conn.commit()
                return self.cursor.lastrowid

        except sqlite3.IntegrityError:
            raise ValueError(f"Услуга '{name}' уже существует")
        except Exception as e:
            logger.error(f"Ошибка добавления услуги: {e}")
            raise

    def get_services(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """Получить список услуг"""
        try:
            if active_only:
                self.cursor.execute("""
                    SELECT id, name, price FROM services
                    WHERE is_active = 1 ORDER BY name
                """)
            else:
                self.cursor.execute("""
                    SELECT id, name, price FROM services ORDER BY name
                """)
            
            return [dict(row) for row in self.cursor.fetchall()]

        except Exception as e:
            logger.error(f"Ошибка получения услуг: {e}")
            return []

    # ==================== COMMISSION OPERATIONS ====================

    def set_master_commission(self, master_id: int, percent: float,
                              service_id: Optional[int] = None) -> bool:
        """Установить процент комиссии для мастера"""
        if percent < 0 or percent > 100:
            raise ValueError("Процент должен быть от 0 до 100")

        try:
            ts = int(datetime.now().timestamp())
            with self.conn:
                # Проверить наличие мастера
                self.cursor.execute("SELECT id FROM users WHERE id = ?", (master_id,))
                if not self.cursor.fetchone():
                    raise ValueError(f"Мастер с ID {master_id} не существует")

                # Обновить или создать
                self.cursor.execute("""
                    INSERT INTO master_commissions (master_id, commission_percent, service_id, changed_ts)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(master_id) DO UPDATE SET
                        commission_percent = ?, service_id = ?, changed_ts = ?
                """, (master_id, percent, service_id, ts, percent, service_id, ts))
                self.conn.commit()
                return True

        except Exception as e:
            logger.error(f"Ошибка установки комиссии: {e}")
            return False

    def get_master_commission(self, master_id: int) -> float:
        """Получить процент комиссии для мастера (по умолчанию 50%)"""
        try:
            self.cursor.execute("""
                SELECT commission_percent FROM master_commissions
                WHERE master_id = ?
            """, (master_id,))
            
            row = self.cursor.fetchone()
            return float(row['commission_percent']) if row else 50.0

        except Exception as e:
            logger.error(f"Ошибка получения комиссии: {e}")
            return 50.0

    # ==================== DAILY RECORDS OPERATIONS ====================

    def add_daily_record(self, date_ts: int, service_id: int, service_name: str,
                        master_id: int, master_name: str, total_amount: float,
                        commission_percent: Optional[float] = None,
                        payment_type: str = "cash", notes: str = "") -> int:
        """
        Добавить запись о заказе
        
        Автоматически рассчитывает доходы мастера и салона на основе процента
        """
        try:
            # Если процент не указан, взять из БД
            if commission_percent is None:
                commission_percent = self.get_master_commission(master_id)

            # Рассчитать доходы
            master_earned = (total_amount * commission_percent) / 100
            salon_earned = total_amount - master_earned

            ts = int(datetime.now().timestamp())
            with self.conn:
                self.cursor.execute("""
                    INSERT INTO daily_records
                    (date_ts, service_id, service_name, master_id, master_name,
                     total_amount, master_commission_percent, master_earned,
                     salon_earned, payment_type, notes, created_ts)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (date_ts, service_id, service_name, master_id, master_name,
                      total_amount, commission_percent, master_earned,
                      salon_earned, payment_type, notes, ts))
                
                record_id = self.cursor.lastrowid

                # Добавить транзакцию в аудит
                self.cursor.execute("""
                    INSERT INTO transactions
                    (transaction_type, master_id, amount, description, related_order_id, created_ts)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, ('order', master_id, master_earned, service_name, record_id, ts))

                self.conn.commit()
                return record_id

        except Exception as e:
            logger.error(f"Ошибка добавления записи: {e}")
            raise

    def get_daily_records(self, from_ts: Optional[int] = None,
                         to_ts: Optional[int] = None,
                         master_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Получить записи о заказах с фильтрацией"""
        try:
            query = "SELECT * FROM daily_records WHERE 1=1"
            params: List[Any] = []

            if from_ts is not None:
                query += " AND date_ts >= ?"
                params.append(from_ts)

            if to_ts is not None:
                query += " AND date_ts <= ?"
                params.append(to_ts)

            if master_id is not None:
                query += " AND master_id = ?"
                params.append(master_id)

            query += " ORDER BY date_ts DESC"

            self.cursor.execute(query, params)
            return [dict(row) for row in self.cursor.fetchall()]

        except Exception as e:
            logger.error(f"Ошибка получения записей: {e}")
            return []

    def delete_daily_record(self, record_id: int) -> bool:
        """Удалить запись о заказе"""
        try:
            with self.conn:
                # Получить информацию перед удалением
                self.cursor.execute("""
                    SELECT master_id, master_earned FROM daily_records WHERE id = ?
                """, (record_id,))
                row = self.cursor.fetchone()

                if row:
                    # Удалить саму запись
                    self.cursor.execute("DELETE FROM daily_records WHERE id = ?", (record_id,))
                    
                    # Удалить связанные транзакции
                    self.cursor.execute("""
                        DELETE FROM transactions WHERE related_order_id = ?
                    """, (record_id,))
                    
                    self.conn.commit()
                    return True

        except Exception as e:
            logger.error(f"Ошибка удаления записи: {e}")
            return False

        return False

    # ==================== MONTHLY REPORT ====================

    def get_monthly_report(self, year: int, month: int) -> Dict[str, Any]:
        """
        Получить подробный отчёт за месяц (бухгалтерская точность)
        
        Returns:
            {
                'month': 'Январь 2025',
                'total_revenue': 100000,
                'total_masters_earned': 50000,
                'total_salon_earned': 50000,
                'records_count': 20,
                'by_master': [
                    {
                        'master_id': 1,
                        'master_name': 'Аружан',
                        'commission_percent': 50,
                        'records_count': 5,
                        'total_amount': 25000,
                        'master_earned': 12500,
                        'salon_earned': 12500
                    }
                ]
            }
        """
        try:
            # Диапазон дат
            start = int(datetime(year, month, 1).timestamp())
            if month == 12:
                end = int(datetime(year + 1, 1, 1).timestamp())
            else:
                end = int(datetime(year, month + 1, 1).timestamp())

            # Общая статистика
            self.cursor.execute("""
                SELECT 
                    COUNT(*) as records_count,
                    SUM(total_amount) as total_revenue,
                    SUM(master_earned) as total_masters_earned,
                    SUM(salon_earned) as total_salon_earned
                FROM daily_records
                WHERE date_ts >= ? AND date_ts < ?
            """, (start, end))

            summary = dict(self.cursor.fetchone())

            # Детализация по мастерам
            self.cursor.execute("""
                SELECT 
                    master_id,
                    master_name,
                    AVG(master_commission_percent) as avg_commission,
                    COUNT(*) as records_count,
                    SUM(total_amount) as total_amount,
                    SUM(master_earned) as master_earned,
                    SUM(salon_earned) as salon_earned
                FROM daily_records
                WHERE date_ts >= ? AND date_ts < ?
                GROUP BY master_id
                ORDER BY master_earned DESC
            """, (start, end))

            by_master = [dict(row) for row in self.cursor.fetchall()]

            return {
                'month': f"{self._month_name(month)} {year}",
                'year': year,
                'month_num': month,
                'total_revenue': summary['total_revenue'] or 0.0,
                'total_masters_earned': summary['total_masters_earned'] or 0.0,
                'total_salon_earned': summary['total_salon_earned'] or 0.0,
                'records_count': summary['records_count'] or 0,
                'by_master': by_master
            }

        except Exception as e:
            logger.error(f"Ошибка получения отчёта: {e}")
            return {}

    def _month_name(self, month: int) -> str:
        """Получить название месяца"""
        names = {
            1: 'Январь', 2: 'Февраль', 3: 'Март', 4: 'Апрель',
            5: 'Май', 6: 'Июнь', 7: 'Июль', 8: 'Август',
            9: 'Сентябрь', 10: 'Октябрь', 11: 'Ноябрь', 12: 'Декабрь'
        }
        return names.get(month, '')

    # ==================== MASTER BALANCE ====================

    def get_master_balance(self, master_id: int) -> Dict[str, float]:
        """Получить текущий баланс мастера"""
        try:
            # Заработано
            self.cursor.execute("""
                SELECT COALESCE(SUM(master_earned), 0) as earned
                FROM daily_records
                WHERE master_id = ?
            """, (master_id,))
            earned = float(self.cursor.fetchone()['earned'])

            # Выплачено
            self.cursor.execute("""
                SELECT COALESCE(SUM(amount), 0) as paid
                FROM transactions
                WHERE master_id = ? AND transaction_type = 'withdrawal'
            """, (master_id,))
            paid = float(self.cursor.fetchone()['paid'])

            return {
                'earned': earned,
                'paid': paid,
                'balance': earned - paid
            }

        except Exception as e:
            logger.error(f"Ошибка расчёта баланса: {e}")
            return {'earned': 0.0, 'paid': 0.0, 'balance': 0.0}

    # ==================== SETTINGS ====================

    def set_global_commission(self, percent: float) -> bool:
        """Установить глобальный процент для новых мастеров"""
        if percent < 0 or percent > 100:
            raise ValueError("Процент должен быть от 0 до 100")

        try:
            ts = int(datetime.now().timestamp())
            with self.conn:
                self.cursor.execute("""
                    INSERT INTO settings (key, value, updated_ts)
                    VALUES ('global_commission', ?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = ?, updated_ts = ?
                """, (str(percent), ts, str(percent), ts))
                self.conn.commit()
                return True

        except Exception as e:
            logger.error(f"Ошибка сохранения настройки: {e}")
            return False

    def get_global_commission(self) -> float:
        """Получить глобальный процент"""
        try:
            self.cursor.execute("""
                SELECT value FROM settings WHERE key = 'global_commission'
            """)
            row = self.cursor.fetchone()
            return float(row['value']) if row else 50.0
        except Exception as e:
            logger.error(f"Ошибка получения глобального процента: {e}")
            return 50.0

    def close(self) -> None:
        """Закрыть соединение с БД"""
        if self.conn:
            self.conn.close()

    def __del__(self):
        """Cleanup"""
        self.close()
