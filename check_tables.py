#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import db_manager

def check_tables():
    """Проверка доступных таблиц"""
    print("🔍 Проверка доступных таблиц...")
    
    try:
        tables = db_manager.get_tables()
        print(f"📋 Доступные таблицы: {tables}")
        
        for table in tables:
            try:
                info = db_manager.get_table_info(table)
                print(f"✅ Таблица '{table}': {info['row_count']} записей")
            except Exception as e:
                print(f"❌ Ошибка доступа к таблице '{table}': {e}")
                
    except Exception as e:
        print(f"❌ Ошибка получения списка таблиц: {e}")

if __name__ == "__main__":
    check_tables()


