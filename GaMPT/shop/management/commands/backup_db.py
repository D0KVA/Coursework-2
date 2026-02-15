"""
Резервное копирование БД PostgreSQL (pg_dump).
Восстановление: pg_restore или psql (см. README).
"""
import os
import subprocess
from datetime import datetime
from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = 'Создать резервную копию базы данных PostgreSQL'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output', '-o',
            type=str,
            default=None,
            help='Путь к файлу бэкапа (по умолчанию: backups/gampt_YYYY-MM-DD_HH-MM.sql)'
        )
        parser.add_argument(
            '--format', '-f',
            choices=['plain', 'custom', 'dir'],
            default='plain',
            help='Формат: plain (SQL), custom (pg_restore), dir'
        )

    def handle(self, *args, **options):
        db = settings.DATABASES['default']
        host = db.get('HOST', '127.0.0.1')
        port = db.get('PORT', '5432')
        name = db['NAME']
        user = db['USER']
        password = db.get('PASSWORD', '')

        if not options['output']:
            backup_dir = os.path.join(settings.BASE_DIR, 'backups')
            os.makedirs(backup_dir, exist_ok=True)
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M')
            ext = 'sql' if options['format'] == 'plain' else 'dump'
            options['output'] = os.path.join(backup_dir, f'gampt_{timestamp}.{ext}')

        env = os.environ.copy()
        if password:
            env['PGPASSWORD'] = str(password)

        cmd = [
            'pg_dump',
            '-h', host,
            '-p', port,
            '-U', user,
            '-d', name,
        ]
        if options['format'] == 'plain':
            cmd.extend(['--format=plain', '--no-owner', '--no-acl'])
        elif options['format'] == 'custom':
            cmd.extend(['--format=custom', '--no-owner', '--no-acl'])
        else:
            cmd.extend(['--format=directory', '--no-owner', '--no-acl'])

        cmd.extend(['-f', options['output']])

        self.stdout.write(f'Создание бэкапа: {options["output"]}')
        try:
            subprocess.run(cmd, env=env, check=True)
            self.stdout.write(self.style.SUCCESS(f'Готово: {options["output"]}'))
        except FileNotFoundError:
            self.stderr.write(self.style.ERROR('pg_dump не найден. Установите PostgreSQL client.'))
        except subprocess.CalledProcessError as e:
            self.stderr.write(self.style.ERROR(f'Ошибка pg_dump: {e}'))
