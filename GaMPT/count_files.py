#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Скрипт подсчёта строк и размера файлов для ТЕКСТ_ПРОГРАММЫ.md"""
import os

BASE = os.path.dirname(os.path.abspath(__file__))

# Файлы для включения в таблицу (относительно BASE)
FILES = [
    ("manage.py", "Точка входа для запуска приложения Django"),
    ("GaMPT/settings.py", "Базовые настройки приложения, БД, статика"),
    ("GaMPT/urls.py", "Маршрутизация URL"),
    ("GaMPT/wsgi.py", "WSGI-конфигурация"),
    ("GaMPT/asgi.py", "ASGI-конфигурация"),
    ("shop/models.py", "Модели базы данных"),
    ("shop/views.py", "Представления: авторизация, каталог, заказы, админка"),
    ("shop/forms.py", "Формы входа и регистрации"),
    ("shop/password_manager.py", "Хеширование и валидация паролей"),
    ("shop/middleware.py", "Middleware авторизации и ролей"),
    ("shop/admin_table_manager.py", "Менеджер таблиц админки"),
    ("shop/context_processors.py", "Контекст для шаблонов"),
    ("shop/user_logging.py", "Логирование действий"),
    ("shop/admin.py", "Регистрация моделей в админке Django"),
    ("shop/templatetags/admin_extras.py", "Шаблонные теги админ-таблиц"),
    ("shop/tests.py", "Тесты"),
    ("shop/metrics.py", "Метрики приложения"),
    ("shop/metrics_view.py", "Представление метрик"),
    ("api_shop/views.py", "REST API ViewSets"),
    ("api_shop/serializers.py", "Сериализаторы REST API"),
    ("api_shop/urls.py", "Маршруты API"),
    ("api_shop/tests.py", "Тесты API"),
    ("shop/templates/base.html", "Базовый шаблон"),
    ("shop/templates/components/header.html", "Шапка сайта"),
    ("shop/templates/auth/login.html", "Страница входа"),
    ("shop/templates/auth/register.html", "Страница регистрации"),
    ("shop/templates/auth/forgot_password.html", "Восстановление пароля"),
    ("shop/templates/auth/reset_password_confirm.html", "Подтверждение сброса пароля"),
    ("shop/templates/customer/home.html", "Главная покупателя"),
    ("shop/templates/customer/catalog.html", "Каталог товаров"),
    ("shop/templates/customer/product_detail.html", "Страница товара"),
    ("shop/templates/customer/cart.html", "Корзина"),
    ("shop/templates/customer/checkout.html", "Оформление заказа"),
    ("shop/templates/customer/orders.html", "Мои заказы"),
    ("shop/templates/customer/receipt.html", "Чек заказа"),
    ("shop/templates/profile/profile.html", "Профиль"),
    ("shop/templates/profile/settings.html", "Настройки"),
    ("shop/templates/profile/change_password_request.html", "Запрос смены пароля"),
    ("shop/templates/profile/change_password_confirm.html", "Подтверждение смены пароля"),
    ("shop/templates/admin/home.html", "Главная админа"),
    ("shop/templates/admin/users.html", "Управление пользователями"),
    ("shop/templates/admin/products.html", "Управление товарами"),
    ("shop/templates/admin/logs.html", "Логи действий"),
    ("shop/templates/admin/backup.html", "Резервное копирование"),
    ("shop/templates/admin/import_data.html", "Импорт данных"),
    ("shop/templates/admin/all_tables.html", "Все таблицы"),
    ("shop/templates/admin/table_view.html", "Просмотр таблицы"),
    ("shop/templates/admin/table_add.html", "Добавление записи"),
    ("shop/templates/admin/table_edit.html", "Редактирование записи"),
    ("shop/templates/director/home.html", "Главная директора"),
    ("shop/templates/director/reports.html", "Отчёты"),
    ("shop/templates/director/analytics.html", "Аналитика"),
    ("shop/templates/director/suppliers.html", "Поставщики"),
    ("shop/templates/director/external_api.html", "Внешний API"),
    ("shop/templates/supplier/home.html", "Главная поставщика"),
    ("shop/templates/supplier/inventory.html", "Остатки товаров"),
    ("shop/templates/supplier/add_product.html", "Добавление товара"),
    ("shop/templates/supplier/edit_product.html", "Редактирование товара"),
    ("shop/templates/faq.html", "Часто задаваемые вопросы"),
    ("shop/templates/feedback.html", "Обратная связь"),
    ("Dockerfile", "Сборка образа приложения"),
    ("docker-compose.yml", "Оркестрация сервисов"),
    ("requirements.txt", "Зависимости Python"),
    ("locustfile.py", "Нагрузочное тестирование"),
]

def main():
    print("| № | Название файла | Описание | Кол-во строк | Размер (КБ) |")
    print("|---|----------------|----------|--------------|-------------|")
    for i, (rel_path, desc) in enumerate(FILES, 1):
        path = os.path.join(BASE, rel_path.replace("/", os.sep))
        if not os.path.exists(path):
            print(f"| {i} | {rel_path} | {desc} | — | — |")
            continue
        with open(path, "rb") as f:
            content = f.read()
        try:
            lines = content.decode("utf-8").count("\n") + (1 if content else 0)
        except UnicodeDecodeError:
            lines = content.count(b"\n") + 1
        size_kb = round(len(content) / 1024, 2)
        name = os.path.basename(path)
        print(f"| {i} | {name} | {desc} | {lines} | {size_kb} |")

if __name__ == "__main__":
    main()
