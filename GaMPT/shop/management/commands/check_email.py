# -*- coding: utf-8 -*-
"""
Проверка настройки почты. Запуск: python manage.py check_email
"""
import os
import sys
from pathlib import Path

from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = 'Проверяет, почему письма не уходят на почту (диагностика .env и SMTP)'

    def handle(self, *args, **options):
        base_dir = Path(settings.BASE_DIR).resolve()
        cwd = Path(os.getcwd()).resolve()
        parent = base_dir.parent

        self.stdout.write('')
        self.stdout.write('=== Проверка настройки почты ===')
        self.stdout.write('')

        # 1. Где ищем .env
        paths_to_try = [
            base_dir / '.env',
            cwd / '.env',
            parent / '.env',
        ]
        self.stdout.write('Ищем файл .env в папках:')
        for p in paths_to_try:
            exists = p.exists()
            self.stdout.write('  {}  {}'.format('ДА' if exists else 'нет', p))
        self.stdout.write('')

        # 2. Проверяем .env.txt (частая ошибка в Windows)
        for d in [base_dir, cwd]:
            env_txt = d / '.env.txt'
            if env_txt.exists():
                self.stdout.write(self.style.WARNING(
                    'Найден файл .env.txt в {} — переименуйте его в .env (без .txt)!'.format(d)
                ))
                self.stdout.write('')
                break

        # 3. Текущие значения (пароль не показываем)
        user = os.environ.get('EMAIL_HOST_USER', '')
        pwd = os.environ.get('EMAIL_HOST_PASSWORD', '')
        self.stdout.write('Переменные окружения после загрузки settings:')
        self.stdout.write('  EMAIL_HOST_USER = {}'.format(user if user else '(пусто)'))
        self.stdout.write('  EMAIL_HOST_PASSWORD = {}'.format('задан' if pwd else '(пусто)'))
        self.stdout.write('  USE_SMTP_EMAIL = {}'.format(os.environ.get('USE_SMTP_EMAIL', '(не задан)')))
        self.stdout.write('')

        # 4. Какой бэкенд
        backend = settings.EMAIL_BACKEND
        if 'smtp' in backend.lower():
            self.stdout.write(self.style.SUCCESS('Отправка писем: через SMTP (на почту).'))
        else:
            self.stdout.write(self.style.ERROR('Отправка писем: в КОНСОЛЬ (на почту не уходит).'))
        self.stdout.write('')

        # 5. Что делать
        if not user or not pwd:
            self.stdout.write('Что сделать:')
            self.stdout.write('  1. Создайте файл с именем именно .env (не .env.txt) в папке:')
            self.stdout.write('     {}'.format(base_dir))
            self.stdout.write('  2. Внутри .env должны быть строки (без кавычек снаружи, пароль с пробелами — в кавычках):')
            self.stdout.write('     EMAIL_HOST_USER=lolik2288229@gmail.com')
            self.stdout.write('     EMAIL_HOST_PASSWORD="gqks dsph otsj moca"')
            self.stdout.write('  3. Без пробелов вокруг знака =. Каждая переменная с новой строки.')
            self.stdout.write('  4. Установите: pip install python-dotenv')
            self.stdout.write('  5. Перезапустите сервер.')
            self.stdout.write('')
            self.stdout.write('Если вы редактировали .env.example — скопируйте его в .env:')
            self.stdout.write('     copy .env.example .env   (в cmd из папки GaMPT)')
        else:
            self.stdout.write('EMAIL_HOST_USER и EMAIL_HOST_PASSWORD заданы. Если письма всё равно в консоль — перезапустите runserver.')
        self.stdout.write('')
