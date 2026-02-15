import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'GaMPT.settings')
django.setup()

from shop.models import User, Role
import hashlib

def create_user(first_name, last_name, email, phone, password, role_name):
    try:
        role = Role.objects.get(name_role=role_name)
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        
        user, created = User.objects.get_or_create(
            email_user=email,
            defaults={
                'first_name_user': first_name,
                'last_name_user': last_name,
                'phone_user': phone,
                'password_user': hashed_password,
                'role': role
            }
        )
        
        if created:
            print(f'✓ Пользователь {email} ({role_name}) создан')
        else:
            print(f'- Пользователь {email} уже существует')
            
    except Exception as e:
        print(f'✗ Ошибка при создании {email}: {e}')

print('Создание тестовых пользователей...\n')

create_user('Админ', 'Админов', 'admin@test.ru', '79991111111', 'admin123', 'админ')
create_user('Директор', 'Директоров', 'director@test.ru', '79992222222', 'director123', 'директор')
create_user('Поставщик', 'Поставщиков', 'supplier@test.ru', '79993333333', 'supplier123', 'поставщик')
create_user('Покупатель', 'Покупателев', 'customer@test.ru', '79994444444', 'customer123', 'покупатель')

print('\n=== Тестовые аккаунты ===')
print('Админ: admin@test.ru / admin123')
print('Директор: director@test.ru / director123')
print('Поставщик: supplier@test.ru / supplier123')
print('Покупатель: customer@test.ru / customer123')
