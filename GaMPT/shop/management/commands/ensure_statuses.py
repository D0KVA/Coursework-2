"""
Создаёт статусы заказов и способы оплаты, если их ещё нет.
Запуск: python manage.py ensure_statuses
"""
from django.core.management.base import BaseCommand
from shop.models import Status, PaymentMethod


class Command(BaseCommand):
    help = 'Создаёт статусы заказов и способы оплаты для оформления заказов'

    def handle(self, *args, **options):
        for name in ['В обработке', 'Обрабатывается', 'Выполнен', 'Доставлен', 'Отменен', 'Отменён']:
            _, created = Status.objects.get_or_create(name_status=name, defaults={'name_status': name})
            if created:
                self.stdout.write(self.style.SUCCESS(f'Создан статус: {name}'))

        payments = ['Банковская карта', 'Наличные', 'СБП']
        for name in payments:
            _, created = PaymentMethod.objects.get_or_create(
                name_payment_method=name,
                defaults={'name_payment_method': name}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Создан способ оплаты: {name}'))
        self.stdout.write(self.style.SUCCESS('Готово. Можно оформлять заказы.'))
