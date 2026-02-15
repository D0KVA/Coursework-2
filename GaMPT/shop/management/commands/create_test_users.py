"""
Создать или обновить тестовых пользователей в БД (пароли приводятся к нужному формату).
Не удаляет другие данные. Запуск: python manage.py create_test_users
После выполнения можно войти: admin@test.ru / admin123, admin@gampt.ru / 123456 и т.д.
"""
from django.core.management.base import BaseCommand
from shop.models import User, Role
from shop.password_manager import PasswordManager


TEST_USERS = [
    {'email': 'admin@gampt.ru', 'password': '123456', 'first': 'Админ', 'last': 'Админов', 'phone': '79001111111', 'role': 'админ'},
    {'email': 'admin@test.ru', 'password': 'admin123', 'first': 'Админ Тест', 'last': 'Тестов', 'phone': '79001111112', 'role': 'админ'},
    {'email': 'director@gampt.ru', 'password': '123456', 'first': 'Директор', 'last': 'Директоров', 'phone': '79002222222', 'role': 'директор'},
    {'email': 'supplier@gampt.ru', 'password': '123456', 'first': 'Поставщик', 'last': 'Поставщиков', 'phone': '79003333333', 'role': 'поставщик'},
    {'email': 'customer@gampt.ru', 'password': '123456', 'first': 'Иван', 'last': 'Покупателей', 'phone': '79004444444', 'role': 'покупатель'},
    {'email': 'user2@gampt.ru', 'password': '123456', 'first': 'Мария', 'last': 'Тестова', 'phone': '79005555555', 'role': 'покупатель'},
]


class Command(BaseCommand):
    help = 'Создать или обновить тестовых пользователей (логин/пароль см. в ТЕСТОВЫЕ_ДАННЫЕ.txt)'

    def handle(self, *args, **options):
        for name in ['админ', 'директор', 'поставщик', 'покупатель']:
            Role.objects.get_or_create(name_role=name)

        created = 0
        updated = 0
        for u in TEST_USERS:
            role = Role.objects.filter(name_role=u['role']).first()
            if not role:
                self.stdout.write(self.style.WARNING(f'Роль {u["role"]} не найдена, пропуск {u["email"]}'))
                continue
            password_hash = PasswordManager.hash_password(u['password'])
            user, is_new = User.objects.get_or_create(
                email_user=u['email'],
                defaults={
                    'first_name_user': u['first'],
                    'last_name_user': u['last'],
                    'phone_user': u['phone'],
                    'password_user': password_hash,
                    'role': role,
                }
            )
            if is_new:
                created += 1
            else:
                user.first_name_user = u['first']
                user.last_name_user = u['last']
                user.phone_user = u['phone']
                user.password_user = password_hash
                user.role = role
                user.save()
                updated += 1

        self.stdout.write(self.style.SUCCESS(f'Готово: создано {created}, обновлено {updated} пользователей.'))
        self.stdout.write('')
        self.stdout.write('Вход:')
        self.stdout.write('  admin@test.ru    / admin123')
        self.stdout.write('  admin@gampt.ru   / 123456')
        self.stdout.write('  director@gampt.ru / 123456')
        self.stdout.write('  supplier@gampt.ru / 123456')
        self.stdout.write('  customer@gampt.ru / 123456')
