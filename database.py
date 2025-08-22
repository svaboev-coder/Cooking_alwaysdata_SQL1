import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Any, Optional, Tuple
from config import DB_CONFIG
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseManager:
    """Менеджер для работы с базой данных"""
    
    def __init__(self):
        self.connection = None
        self.demo_mode = False
        try:
            self.connect()
        except Exception as e:
            logger.warning(f"Не удалось подключиться к БД: {e}")
            logger.info("Переключение в демо-режим")
            self.demo_mode = True
    
    def connect(self) -> None:
        """Установка соединения с базой данных"""
        try:
            # Добавляем таймауты для более стабильного соединения
            config = DB_CONFIG.copy()
            config.update({
                'connect_timeout': 10,
                'options': '-c statement_timeout=30000'
            })
            
            self.connection = psycopg2.connect(**config)
            self.connection.autocommit = True
            logger.info("Успешное подключение к базе данных")
        except Exception as e:
            logger.error(f"Ошибка подключения к базе данных: {e}")
            raise
    
    def disconnect(self) -> None:
        """Закрытие соединения с базой данных"""
        if self.connection:
            self.connection.close()
            logger.info("Соединение с базой данных закрыто")
    
    def is_connected(self) -> bool:
        """Проверка состояния соединения с базой данных"""
        try:
            if self.connection and not self.connection.closed:
                # Проверяем соединение простым запросом
                with self.connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    return True
            return False
        except Exception:
            return False
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        """Выполнение SQL запроса с возвратом результатов"""
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(query, params)
                result = cursor.fetchall()
                return result
        except Exception as e:
            logger.error(f"Ошибка выполнения запроса: {e}")
            raise
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """Выполнение SQL запроса для обновления данных"""
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            with self.connection.cursor() as cursor:
                cursor.execute(query, params)
                rows_affected = cursor.rowcount
                return rows_affected
        except Exception as e:
            logger.error(f"Ошибка выполнения обновления: {e}")
            raise
    
    def get_tables(self) -> List[str]:
        """Получение списка всех таблиц в базе данных"""
        if self.demo_mode:
            return ["демо_таблица_1", "демо_таблица_2", "справочник_номеров"]
        
        query = """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """
        result = self.execute_query(query)
        return [table['table_name'] for table in result]
    
    def get_table_structure(self, table_name: str) -> List[Dict[str, Any]]:
        """Получение структуры таблицы"""
        query = """
            SELECT 
                c.column_name as "Field",
                c.data_type as "Type",
                c.is_nullable as "Null",
                CASE WHEN pk.column_name IS NOT NULL THEN 'PRI' ELSE '' END as "Key"
            FROM information_schema.columns c
            LEFT JOIN (
                SELECT ku.column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage ku 
                    ON tc.constraint_name = ku.constraint_name
                WHERE tc.constraint_type = 'PRIMARY KEY' 
                    AND ku.table_name = %s
            ) pk ON c.column_name = pk.column_name
            WHERE c.table_name = %s
            ORDER BY c.ordinal_position
        """
        return self.execute_query(query, (table_name, table_name))
    
    def get_table_columns(self, table_name: str) -> List[str]:
        """Получение списка колонок таблицы"""
        structure = self.get_table_structure(table_name)
        return [column['Field'] for column in structure]
    
    def get_table_data(self, table_name: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Получение данных из таблицы с ограничением"""
        if self.demo_mode:
            demo_data = {
                "демо_таблица_1": [
                    {'id': 1, 'имя': 'Иванов И.И.', 'дата': '2024-01-15'},
                    {'id': 2, 'имя': 'Петров П.П.', 'дата': '2024-01-16'},
                    {'id': 3, 'имя': 'Сидоров С.С.', 'дата': '2024-01-17'}
                ],
                "справочник_номеров": [
                    {'номер': 'к1/1'}, {'номер': 'к1/2'}, {'номер': 'к2/1'},
                    {'номер': 'Б1/1'}, {'номер': 'Б1/2'}
                ]
            }
            return demo_data.get(table_name, demo_data["демо_таблица_1"])[:limit]
        
        query = f"SELECT * FROM \"{table_name}\" LIMIT %s"
        return self.execute_query(query, (limit,))
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Получение полной информации о таблице"""
        if self.demo_mode:
            # Демо-данные для тестирования
            demo_data = {
                "демо_таблица_1": {
                    'name': 'демо_таблица_1',
                    'structure': [
                        {'Field': 'id', 'Type': 'int(11)', 'Null': 'NO', 'Key': 'PRI'},
                        {'Field': 'имя', 'Type': 'varchar(100)', 'Null': 'NO', 'Key': ''},
                        {'Field': 'дата', 'Type': 'date', 'Null': 'YES', 'Key': ''}
                    ],
                    'columns': ['id', 'имя', 'дата'],
                    'sample_data': [{'id': 1, 'имя': 'Иванов И.И.', 'дата': '2024-01-15'}],
                    'row_count': 5
                },
                "справочник_номеров": {
                    'name': 'справочник_номеров',
                    'structure': [
                        {'Field': 'номер', 'Type': 'varchar(10)', 'Null': 'NO', 'Key': 'PRI'}
                    ],
                    'columns': ['номер'],
                    'sample_data': [{'номер': 'к1/1'}, {'номер': 'к1/2'}, {'номер': 'к2/1'}],
                    'row_count': 6
                }
            }
            return demo_data.get(table_name, demo_data["демо_таблица_1"])
        
        try:
            structure = self.get_table_structure(table_name)
            sample_data = self.get_table_data(table_name, 1)
            
            return {
                'name': table_name,
                'structure': structure,
                'columns': [col['Field'] for col in structure],
                'sample_data': sample_data,
                'row_count': self.get_table_row_count(table_name)
            }
        except Exception as e:
            logger.error(f"Ошибка получения информации о таблице {table_name}: {e}")
            raise
    
    def get_table_row_count(self, table_name: str) -> int:
        """Получение количества строк в таблице"""
        query = f"SELECT COUNT(*) as count FROM \"{table_name}\""
        result = self.execute_query(query)
        return result[0]['count'] if result else 0
    
    def search_in_table(self, table_name: str, search_column: str, search_value: str) -> List[Dict[str, Any]]:
        """Поиск данных в таблице"""
        query = f"SELECT * FROM \"{table_name}\" WHERE \"{search_column}\" LIKE %s"
        return self.execute_query(query, (f"%{search_value}%",))
    
    def insert_record(self, table_name: str, data: Dict[str, Any]) -> int:
        """Вставка новой записи в таблицу"""
        columns = ', '.join([f"\"{col}\"" for col in data.keys()])
        placeholders = ', '.join(['%s'] * len(data))
        query = f"INSERT INTO \"{table_name}\" ({columns}) VALUES ({placeholders})"
        
        return self.execute_update(query, tuple(data.values()))
    
    def update_record(self, table_name: str, data: Dict[str, Any], condition: Dict[str, Any]) -> int:
        """Обновление записи в таблице"""
        set_clause = ', '.join([f"\"{col}\" = %s" for col in data.keys()])
        where_clause = ' AND '.join([f"\"{col}\" = %s" for col in condition.keys()])
        query = f"UPDATE \"{table_name}\" SET {set_clause} WHERE {where_clause}"
        
        params = tuple(data.values()) + tuple(condition.values())
        return self.execute_update(query, params)

    def check_date_conflicts(self, room: str, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """Проверка пересечения дат с существующими записями"""
        try:
            if self.demo_mode:
                # В демо-режиме возвращаем пустой список конфликтов
                return []
            
            query = """
                SELECT номер, дата, ФИО
                FROM посетители
                WHERE номер = %s 
                AND дата BETWEEN %s AND %s
                ORDER BY дата
            """
            
            result = self.execute_query(query, (room, start_date, end_date))
            return result
        except Exception as e:
            logger.error(f"Ошибка проверки конфликтов дат: {e}")
            return []


# Создание глобального экземпляра менеджера базы данных
db_manager = DatabaseManager()

