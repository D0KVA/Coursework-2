"""
Полный сброс БД: применение SQL, загрузка тестовых данных и товаров.
Запуск: python manage.py reset_db
"""
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Сброс БД: apply_sql → seed_data → load_test_products (без запросов подтверждения)'

    def add_arguments(self, parser):
        parser.add_argument('--skip-sql', action='store_true', help='Не применять SQL (триггеры/процедуры/представления)')

    def handle(self, *args, **options):
        self.stdout.write('Проверка миграций...')
        call_command('migrate', '--no-input')
        if not options.get('skip_sql'):
            self.stdout.write('Применение SQL...')
            call_command('apply_sql')
        self.stdout.write('Загрузка тестовых данных (роли, пользователи, справочники, товары)...')
        call_command('seed_data', '--no-input')
        self.stdout.write('Очистка товаров и загрузка тестового набора товаров...')
        call_command('load_test_products', '--no-input')
        self.stdout.write(self.style.SUCCESS('Сброс выполнен. Логин: admin@gampt.ru / 123456'))
