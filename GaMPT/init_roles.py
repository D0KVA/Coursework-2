import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'GaMPT.settings')
django.setup()

from shop.models import Role

roles = ['админ', 'директор', 'поставщик', 'покупатель']

for role_name in roles:
    role, created = Role.objects.get_or_create(name_role=role_name)
    if created:
        print(f'✓ Роль "{role_name}" создана')
    else:
        print(f'- Роль "{role_name}" уже существует')

print('\nИнициализация ролей завершена!')
