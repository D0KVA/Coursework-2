import os
import django
import psycopg2

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'GaMPT.settings')
django.setup()

from django.conf import settings

def apply_sql_file(filename):
    """Применить SQL файл к базе данных"""
    db_settings = settings.DATABASES['default']
    
    conn = psycopg2.connect(
        host=db_settings['HOST'],
        port=db_settings['PORT'],
        database=db_settings['NAME'],
        user=db_settings['USER'],
        password=db_settings['PASSWORD']
    )
    
    cursor = conn.cursor()
    
    with open(filename, 'r', encoding='utf-8') as f:
        sql = f.read()
    
    try:
        cursor.execute(sql)
        conn.commit()
        print(f'✓ Успешно применен файл: {filename}')
    except Exception as e:
        conn.rollback()
        print(f'✗ Ошибка при применении {filename}: {e}')
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    print('Применение SQL скриптов...\n')
    
    # Применяем процедуры
    apply_sql_file('sql/procedures.sql')
    
    # Применяем представления
    apply_sql_file('sql/views.sql')
    
    # Применяем триггеры
    apply_sql_file('sql/triggers.sql')
    
    print('\nГотово!')
