import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'GaMPT.settings')
django.setup()

from shop.models import User

print('\n' + '='*70)
print('📋 СПИСОК ВСЕХ ПОЛЬЗОВАТЕЛЕЙ')
print('='*70 + '\n')

users = User.objects.select_related('role').all()

if users:
    for user in users:
        print(f'👤 {user.first_name_user} {user.last_name_user}')
        print(f'   Email: {user.email_user}')
        print(f'   Телефон: {user.phone_user}')
        print(f'   Роль: {user.role.name_role if user.role else "Не назначена"}')
        print('-' * 70)
else:
    print('Пользователей нет в системе')

print(f'\nВсего пользователей: {users.count()}\n')
