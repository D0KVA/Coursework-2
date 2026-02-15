"""
Очистка всех товаров и загрузка небольшого набора тестовых товаров.
Пользователи, заказы, роли не трогаем. Удаляются только OrderItem, ProductChangesLog, Product;
затем создаются игры/платформы (если нет) и товары.
Запуск: python manage.py load_test_products
"""
from django.core.management.base import BaseCommand
from django.db import transaction, connection
from shop.models import (
    OrderItem, ProductChangesLog, Product, GameGenre, Game,
    Platform, Manufacture, Genre, Publisher,
)
from datetime import date


class Command(BaseCommand):
    help = 'Очистить все товары и загрузить тестовые товары (игры/платформы создаются при необходимости)'

    def add_arguments(self, parser):
        parser.add_argument('--no-input', action='store_true', help='Не спрашивать подтверждение')

    def handle(self, *args, **options):
        if not options.get('no_input'):
            confirm = input('Удалить все товары и загрузить тестовые? (yes/no): ')
            if confirm.lower() != 'yes':
                self.stdout.write('Отменено.')
                return

        with transaction.atomic():
            self.stdout.write('Удаление позиций заказов и логов...')
            OrderItem.objects.all().delete()
            ProductChangesLog.objects.all().delete()
            self.stdout.write('Удаление товаров...')
            with connection.cursor() as cur:
                cur.execute('DROP TRIGGER IF EXISTS product_after_insert ON "Products";')
                cur.execute('DROP TRIGGER IF EXISTS product_after_update ON "Products";')
                cur.execute('DROP TRIGGER IF EXISTS product_after_delete ON "Products";')
            Product.objects.all().delete()
            try:
                with connection.cursor() as cur:
                    cur.execute('''CREATE TRIGGER product_after_insert AFTER INSERT ON "Products" FOR EACH ROW EXECUTE PROCEDURE tr_product_after_insert();''')
                    cur.execute('''CREATE TRIGGER product_after_update AFTER UPDATE ON "Products" FOR EACH ROW EXECUTE PROCEDURE tr_product_after_update();''')
                    cur.execute('''CREATE TRIGGER product_after_delete AFTER DELETE ON "Products" FOR EACH ROW EXECUTE PROCEDURE tr_product_after_delete();''')
            except Exception:
                pass

            # Используем существующие или создаём минимальный набор
            pub, _ = Publisher.objects.get_or_create(
                name_publisher='CD Projekt',
                defaults={'country_publisher': 'Польша'}
            )
            pub2, _ = Publisher.objects.get_or_create(
                name_publisher='Valve',
                defaults={'country_publisher': 'США'}
            )
            g_rpg, _ = Genre.objects.get_or_create(name_genre='RPG', defaults={'description_genre': 'RPG'})
            g_act, _ = Genre.objects.get_or_create(name_genre='Экшен', defaults={'description_genre': 'Экшен'})
            m_sony, _ = Manufacture.objects.get_or_create(name_manufacture='Sony')
            m_pc, _ = Manufacture.objects.get_or_create(name_manufacture='PC')
            pl_ps, _ = Platform.objects.get_or_create(
                name_platform='PlayStation 5',
                defaults={'manufacture': m_sony}
            )
            pl_pc, _ = Platform.objects.get_or_create(
                name_platform='PC',
                defaults={'manufacture': m_pc}
            )
            pl_xbox, _ = Platform.objects.get_or_create(
                name_platform='Xbox Series X',
                defaults={'manufacture': Manufacture.objects.get_or_create(name_manufacture='Microsoft')[0]}
            )

            self.stdout.write('Создание игр...')
            game1, _ = Game.objects.get_or_create(
                name_game='The Witcher 3',
                defaults={
                    'create_date': date(2015, 5, 19),
                    'publisher': pub,
                    'description_game': 'Ролевая игра от CD Projekt',
                }
            )
            game2, _ = Game.objects.get_or_create(
                name_game='Cyberpunk 2077',
                defaults={
                    'create_date': date(2020, 12, 10),
                    'publisher': pub,
                    'description_game': 'Киберпанк RPG',
                }
            )
            game3, _ = Game.objects.get_or_create(
                name_game='Half-Life 2',
                defaults={
                    'create_date': date(2004, 11, 16),
                    'publisher': pub2,
                    'description_game': 'Культовый шутер',
                }
            )
            game4, _ = Game.objects.get_or_create(
                name_game='Elden Ring',
                defaults={
                    'create_date': date(2022, 2, 25),
                    'publisher': Publisher.objects.get_or_create(name_publisher='Bandai Namco', defaults={'country_publisher': 'Япония'})[0],
                    'description_game': 'Открытый мир RPG',
                }
            )
            for game, genre in [(game1, g_rpg), (game2, g_rpg), (game2, g_act), (game3, g_act), (game4, g_rpg)]:
                GameGenre.objects.get_or_create(game=game, genre=genre)

            self.stdout.write('Создание тестовых товаров...')
            products_data = [
                (game1, pl_pc, 'GOTY', 599.99, 25),
                (game1, pl_ps, 'Стандарт', 2999.00, 15),
                (game2, pl_pc, 'Deluxe', 2499.00, 30),
                (game2, pl_ps, None, 3499.00, 10),
                (game3, pl_pc, None, 299.00, 50),
                (game4, pl_pc, None, 1999.00, 20),
                (game4, pl_xbox, None, 2199.00, 12),
            ]
            for game, platform, edition, price, count in products_data:
                Product.objects.create(
                    game=game,
                    platform=platform,
                    edition_product=edition,
                    price_product=price,
                    count_product=count
                )

        self.stdout.write(self.style.SUCCESS('Готово: товары очищены, загружено 7 тестовых товаров.'))
