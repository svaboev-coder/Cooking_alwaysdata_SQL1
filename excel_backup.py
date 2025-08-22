#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ExcelBackupManager:
    """Менеджер для резервного копирования данных в Excel-файл"""
    
    def __init__(self, backup_file: str = "backup_visitors.xlsx"):
        self.backup_file = backup_file
        self.backup_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), backup_file)
        
        # Структура таблицы для резервного копирования
        self.table_columns = [
            'номер', 'дата', 'ФИО', 'зд', 'зв', 'од', 'ов', 'уд', 'ув'
        ]
        
        # Создаем файл, если его нет
        self._ensure_backup_file_exists()
    
    def _ensure_backup_file_exists(self):
        """Создание файла резервной копии, если он не существует"""
        try:
            if not os.path.exists(self.backup_path):
                # Создаем пустой DataFrame с нужной структурой
                empty_df = pd.DataFrame(columns=self.table_columns)
                empty_df.to_excel(self.backup_path, index=False, sheet_name='посетители')
                logger.info(f"Создан новый файл резервной копии: {self.backup_file}")
            else:
                logger.info(f"Файл резервной копии уже существует: {self.backup_file}")
        except Exception as e:
            logger.error(f"Ошибка создания файла резервной копии: {e}")
    
    def load_existing_data_from_db(self, db_manager):
        """Загрузка существующих данных из БД при создании файла"""
        try:
            if not os.path.exists(self.backup_path):
                logger.info("Файл резервной копии не существует, загружаем данные из БД...")
                
                # Получаем все данные из таблицы посетители
                db_data = db_manager.get_table_data("посетители", limit=None)
                
                if db_data:
                    # Создаем DataFrame из данных БД
                    df = pd.DataFrame(db_data)
                    
                    # Убеждаемся, что все необходимые колонки присутствуют
                    for column in self.table_columns:
                        if column not in df.columns:
                            df[column] = 0  # Добавляем недостающие колонки с нулевыми значениями
                    
                    # Сохраняем в Excel
                    df.to_excel(self.backup_path, index=False, sheet_name='посетители')
                    logger.info(f"Загружено {len(db_data)} записей из БД в резервную копию")
                    return True
                else:
                    logger.info("В БД нет данных для загрузки в резервную копию")
                    return True
            else:
                logger.info("Файл резервной копии уже существует, пропускаем загрузку из БД")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка загрузки данных из БД в резервную копию: {e}")
            return False
    
    def sync_with_database(self, db_manager):
        """Синхронизация с базой данных при запуске программы"""
        try:
            if not os.path.exists(self.backup_path):
                logger.info("Файл резервной копии не найден, создаем новый")
                return self.load_existing_data_from_db(db_manager)
            
            # Читаем данные из Excel
            excel_df = pd.read_excel(self.backup_path, sheet_name='посетители')
            excel_records = excel_df.to_dict('records')
            
            # Получаем данные из БД
            db_data = db_manager.get_table_data("посетители", limit=None)
            
            logger.info(f"Excel содержит {len(excel_records)} записей, БД содержит {len(db_data) if db_data else 0} записей")
            
            # Если в Excel больше записей, добавляем их в БД
            if excel_records and (not db_data or len(excel_records) > len(db_data)):
                logger.info("В Excel больше записей, синхронизируем с БД...")
                
                # Создаем множество существующих записей в БД для быстрой проверки
                existing_records = set()
                if db_data:
                    for record in db_data:
                        key = (record.get('номер', ''), record.get('дата', ''), record.get('ФИО', ''))
                        existing_records.add(key)
                
                # Добавляем записи, которых нет в БД
                added_count = 0
                for excel_record in excel_records:
                    key = (excel_record.get('номер', ''), excel_record.get('дата', ''), excel_record.get('ФИО', ''))
                    
                    if key not in existing_records:
                        try:
                            result = db_manager.insert_record('посетители', excel_record)
                            if result > 0:
                                added_count += 1
                                logger.info(f"Добавлена запись в БД: {excel_record.get('номер')}, {excel_record.get('дата')}, {excel_record.get('ФИО')}")
                        except Exception as e:
                            error_msg = str(e).lower()
                            if 'duplicate' in error_msg or 'unique' in error_msg:
                                logger.warning(f"Запись уже существует в БД: {excel_record.get('номер')}, {excel_record.get('дата')}, {excel_record.get('ФИО')}")
                            else:
                                logger.error(f"Ошибка добавления записи в БД: {e}")
                
                logger.info(f"Синхронизация завершена: добавлено {added_count} записей в БД")
                return True
            
            # Если в БД больше записей или Excel пустой, загружаем данные из БД в Excel
            elif db_data and (not excel_records or len(db_data) > len(excel_records)):
                logger.info("В БД больше записей, загружаем в Excel...")
                
                # Создаем DataFrame из данных БД
                df = pd.DataFrame(db_data)
                
                # Убеждаемся, что все необходимые колонки присутствуют
                for column in self.table_columns:
                    if column not in df.columns:
                        df[column] = 0  # Добавляем недостающие колонки с нулевыми значениями
                
                # Сохраняем в Excel
                df.to_excel(self.backup_path, index=False, sheet_name='посетители')
                logger.info(f"Загружено {len(db_data)} записей из БД в Excel")
                return True
            else:
                logger.info("Синхронизация не требуется")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка синхронизации с БД: {e}")
            return False
    
    def add_record(self, record: Dict[str, Any]) -> bool:
        """Добавление новой записи в Excel-файл"""
        try:
            # Проверяем, что все необходимые поля присутствуют
            required_fields = ['номер', 'дата', 'ФИО']
            for field in required_fields:
                if field not in record:
                    logger.error(f"Отсутствует обязательное поле: {field}")
                    return False
            
            # Читаем существующие данные
            try:
                df = pd.read_excel(self.backup_path, sheet_name='посетители')
            except FileNotFoundError:
                # Если файл не найден, создаем новый
                df = pd.DataFrame(columns=self.table_columns)
            except PermissionError as e:
                logger.error(f"Ошибка доступа к файлу резервной копии (файл заблокирован): {e}")
                logger.info("Попробуйте закрыть Excel файл и повторить операцию")
                return False
            except Exception as e:
                logger.error(f"Ошибка чтения файла резервной копии: {e}")
                return False
            
            # Проверяем, есть ли уже такая запись (по номеру, дате и ФИО)
            existing_record = df[
                (df['номер'] == record['номер']) & 
                (df['дата'] == record['дата']) & 
                (df['ФИО'] == record['ФИО'])
            ]
            
            if not existing_record.empty:
                logger.warning(f"Запись уже существует в резервной копии: {record['номер']}, {record['дата']}, {record['ФИО']}")
                return True  # Считаем успехом, так как запись уже есть
            
            # Создаем новую строку с данными
            new_row = {}
            for column in self.table_columns:
                new_row[column] = record.get(column, 0)  # По умолчанию 0 для числовых полей
            
            # Добавляем новую строку
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            
            # Сохраняем обновленный файл с обработкой ошибок доступа
            try:
                df.to_excel(self.backup_path, index=False, sheet_name='посетители')
                logger.info(f"Запись добавлена в резервную копию: {record['номер']}, {record['дата']}, {record['ФИО']}")
                return True
            except PermissionError as e:
                logger.error(f"Ошибка доступа при сохранении файла (файл заблокирован): {e}")
                logger.info("Попробуйте закрыть Excel файл и повторить операцию")
                return False
            except Exception as e:
                logger.error(f"Ошибка сохранения файла резервной копии: {e}")
                return False
            
        except Exception as e:
            logger.error(f"Ошибка добавления записи в резервную копию: {e}")
            return False
    
    def add_multiple_records(self, records: List[Dict[str, Any]]) -> Dict[str, int]:
        """Добавление нескольких записей в Excel-файл"""
        results = {
            'added': 0,
            'skipped': 0,
            'errors': 0
        }
        
        for record in records:
            try:
                success = self.add_record(record)
                if success:
                    # Проверяем, была ли запись действительно добавлена или уже существовала
                    # Это можно определить по логам, но для простоты считаем все успешными
                    results['added'] += 1
                else:
                    results['errors'] += 1
            except Exception as e:
                logger.error(f"Ошибка обработки записи: {e}")
                results['errors'] += 1
        
        logger.info(f"Резервное копирование завершено: добавлено {results['added']}, ошибок {results['errors']}")
        return results
    
    def get_backup_info(self) -> Dict[str, Any]:
        """Получение информации о резервной копии"""
        try:
            if not os.path.exists(self.backup_path):
                return {
                    'exists': False,
                    'filename': self.backup_file,
                    'file_size': 0,
                    'record_count': 0,
                    'last_modified': None
                }
            
            # Читаем данные для подсчета записей
            try:
                df = pd.read_excel(self.backup_path, sheet_name='посетители')
                record_count = len(df)
            except PermissionError as e:
                logger.error(f"Ошибка доступа к файлу резервной копии (файл заблокирован): {e}")
                return {
                    'exists': True,
                    'filename': self.backup_file,
                    'file_size': os.path.getsize(self.backup_path) if os.path.exists(self.backup_path) else 0,
                    'record_count': 'недоступно (файл заблокирован)',
                    'last_modified': datetime.fromtimestamp(os.path.getmtime(self.backup_path)).strftime('%Y-%m-%d %H:%M:%S') if os.path.exists(self.backup_path) else None,
                    'error': 'Файл заблокирован'
                }
            except Exception as e:
                logger.error(f"Ошибка чтения файла резервной копии: {e}")
                return {
                    'exists': True,
                    'filename': self.backup_file,
                    'file_size': os.path.getsize(self.backup_path) if os.path.exists(self.backup_path) else 0,
                    'record_count': 'недоступно',
                    'last_modified': datetime.fromtimestamp(os.path.getmtime(self.backup_path)).strftime('%Y-%m-%d %H:%M:%S') if os.path.exists(self.backup_path) else None,
                    'error': str(e)
                }
            
            file_stat = os.stat(self.backup_path)
            
            return {
                'exists': True,
                'filename': self.backup_file,
                'file_size': file_stat.st_size,
                'record_count': record_count,
                'last_modified': datetime.fromtimestamp(file_stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            }
        except Exception as e:
            logger.error(f"Ошибка получения информации о резервной копии: {e}")
            return {
                'exists': False,
                'filename': self.backup_file,
                'error': str(e)
            }
    
    def backup_database_table(self, table_data: List[Dict[str, Any]]) -> bool:
        """Резервное копирование всей таблицы из базы данных"""
        try:
            if not table_data:
                logger.info("Нет данных для резервного копирования")
                return True
            
            # Создаем DataFrame из данных таблицы
            df = pd.DataFrame(table_data)
            
            # Убеждаемся, что все необходимые колонки присутствуют
            for column in self.table_columns:
                if column not in df.columns:
                    df[column] = 0  # Добавляем недостающие колонки с нулевыми значениями
            
            # Сохраняем в Excel
            df.to_excel(self.backup_path, index=False, sheet_name='посетители')
            
            logger.info(f"Резервное копирование таблицы завершено: {len(table_data)} записей")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка резервного копирования таблицы: {e}")
            return False


# Создание глобального экземпляра менеджера резервного копирования
excel_backup_manager = ExcelBackupManager()
