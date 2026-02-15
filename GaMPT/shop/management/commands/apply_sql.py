"""
Применение SQL-скриптов (процедуры, представления, триггеры).
Запуск: python manage.py apply_sql
"""
import re
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import connection


def split_sql_script(text):
    """Разбивает SQL-скрипт на отдельные команды, не разрывая блоки $$...$$."""
    text = text.strip()
    if not text:
        return []
    positions = [0]
    for m in re.finditer(r';\s*\n', text):
        # Разрезаем только если точка с запятой не внутри $$ ... $$
        before = text[:m.start()]
        if before.count('$$') % 2 == 0:
            positions.append(m.end())
    statements = []
    for j in range(len(positions)):
        start, end = positions[j], positions[j + 1] if j + 1 < len(positions) else len(text)
        stmt = text[start:end].strip()
        if stmt and not stmt.startswith('--'):
            statements.append(stmt)
    return statements


class Command(BaseCommand):
    help = 'Применить SQL-скрипты: procedures.sql, views.sql, triggers.sql'

    def handle(self, *args, **options):
        base_dir = settings.BASE_DIR
        files = [
            base_dir / 'sql' / 'procedures.sql',
            base_dir / 'sql' / 'views.sql',
            base_dir / 'sql' / 'triggers.sql',
        ]
        for path in files:
            if not path.exists():
                self.stdout.write(self.style.WARNING(f'Файл не найден: {path}'))
                continue
            with open(path, 'r', encoding='utf-8') as f:
                sql = f.read()
            statements = split_sql_script(sql)
            failed = 0
            for stmt in statements:
                if not stmt.strip():
                    continue
                try:
                    with connection.cursor() as cursor:
                        cursor.execute(stmt)
                except Exception as e:
                    failed += 1
                    self.stdout.write(self.style.ERROR(f'  {path.name}: {str(e)[:80]}'))
            if failed == 0:
                self.stdout.write(self.style.SUCCESS(f'Применён: {path.name}'))
            else:
                self.stdout.write(self.style.WARNING(f'{path.name}: {failed} ошибок'))
        self.stdout.write(self.style.SUCCESS('Готово.'))
