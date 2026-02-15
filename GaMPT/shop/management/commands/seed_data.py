"""
Очистка таблиц и загрузка тестовых данных.
Запуск: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.utils import ProgrammingError
from shop.models import (
    OrderItem, Order, ProductChangesLog, Product, GameGenre, Game, Platform,
    Manufacture, Genre, Publisher, User, PasswordResetToken, UserSettings,
    UserActionLog, UniqueNumber, Role, Status, PaymentMethod
)
from shop.password_manager import PasswordManager
from datetime import date


class Command(BaseCommand):
    help = 'Очистить таблицы и загрузить тестовые данные (роли, пользователи, жанры, товары и т.д.)'

    def add_arguments(self, parser):
        parser.add_argument('--no-input', action='store_true', help='Не спрашивать подтверждение')

    def handle(self, *args, **options):
        if not options.get('no_input'):
            confirm = input('Удалить все данные и загрузить тестовые? (yes/no): ')
            if confirm.lower() != 'yes':
                self.stdout.write('Отменено.')
                return

        self.stdout.write('Очистка таблиц...')
        # Порядок удаления из-за внешних ключей
        OrderItem.objects.all().delete()
        Order.objects.all().delete()
        UniqueNumber.objects.all().delete()
        ProductChangesLog.objects.all().delete()
        # Временно снимаем триггеры с Products, иначе при удалении лог вставляет id и нарушает FK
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
            pass  # процедуры триггеров не применены (запустите apply_sql)
        GameGenre.objects.all().delete()
        Game.objects.all().delete()
        Platform.objects.all().delete()
        Manufacture.objects.all().delete()
        Genre.objects.all().delete()
        Publisher.objects.all().delete()
        for model in (UserActionLog, UserSettings, PasswordResetToken):
            try:
                model.objects.all().delete()
            except Exception:
                pass  # таблица может отсутствовать
        try:
            User.objects.all().delete()
        except ProgrammingError as e:
            err = str(e)
            if 'PasswordResetTokens' in err or 'does not exist' in err.lower() or 'не существует' in err:
                with connection.cursor() as cur:
                    cur.execute('DELETE FROM "Users"')
            else:
                raise
        Role.objects.all().delete()
        Status.objects.all().delete()
        PaymentMethod.objects.all().delete()

        self.stdout.write('Создание ролей...')
        r_admin = Role.objects.create(name_role='админ')
        r_director = Role.objects.create(name_role='директор')
        r_supplier = Role.objects.create(name_role='поставщик')
        r_customer = Role.objects.create(name_role='покупатель')

        self.stdout.write('Создание статусов и способов оплаты...')
        Status.objects.create(name_status='В обработке')
        Status.objects.create(name_status='Выполнен')
        Status.objects.create(name_status='Отменён')
        PaymentMethod.objects.create(name_payment_method='Банковская карта')
        PaymentMethod.objects.create(name_payment_method='Наличные')
        PaymentMethod.objects.create(name_payment_method='СБП')

        self.stdout.write('Создание издателей и жанров...')
        pub1 = Publisher.objects.create(name_publisher='CD Projekt', country_publisher='Польша')
        pub2 = Publisher.objects.create(name_publisher='Electronic Arts', country_publisher='США')
        pub3 = Publisher.objects.create(name_publisher='Valve', country_publisher='США')
        Genre.objects.create(name_genre='RPG', description_genre='Ролевые игры')
        Genre.objects.create(name_genre='Экшен', description_genre='Экшен')
        Genre.objects.create(name_genre='Стратегия', description_genre='Стратегии')
        Genre.objects.create(name_genre='Гонки', description_genre='Гонки')
        Genre.objects.create(name_genre='Шутер', description_genre='Шутеры')
        g_rpg = Genre.objects.get(name_genre='RPG')
        g_act = Genre.objects.get(name_genre='Экшен')
        g_str = Genre.objects.get(name_genre='Стратегия')

        self.stdout.write('Создание производителей и платформ...')
        m1 = Manufacture.objects.create(name_manufacture='Sony')
        m2 = Manufacture.objects.create(name_manufacture='Microsoft')
        m3 = Manufacture.objects.create(name_manufacture='PC')
        Platform.objects.create(name_platform='PlayStation 5', manufacture=m1)
        Platform.objects.create(name_platform='Xbox Series X', manufacture=m2)
        Platform.objects.create(name_platform='PC', manufacture=m3)
        Platform.objects.create(name_platform='Nintendo Switch', manufacture=Manufacture.objects.create(name_manufacture='Nintendo'))
        pl_ps = Platform.objects.get(name_platform='PlayStation 5')
        pl_pc = Platform.objects.get(name_platform='PC')
        pl_xbox = Platform.objects.get(name_platform='Xbox Series X')

        self.stdout.write('Создание игр и товаров...')
        game1 = Game.objects.create(name_game='The Witcher 3', create_date=date(2015, 5, 19), publisher=pub1, description_game='Ролевая игра от CD Projekt')
        game2 = Game.objects.create(name_game='Cyberpunk 2077', create_date=date(2020, 12, 10), publisher=pub1, description_game='Киберпанк RPG')
        game3 = Game.objects.create(name_game='FIFA 24', create_date=date(2023, 9, 29), publisher=pub2, description_game='Футбольный симулятор')
        game4 = Game.objects.create(name_game='Half-Life 2', create_date=date(2004, 11, 16), publisher=pub3, description_game='Культовый шутер')
        GameGenre.objects.create(game=game1, genre=g_rpg)
        GameGenre.objects.create(game=game2, genre=g_rpg)
        GameGenre.objects.create(game=game2, genre=g_act)
        GameGenre.objects.create(game=game3, genre=g_str)
        GameGenre.objects.create(game=game4, genre=g_act)
        Product.objects.create(game=game1, platform=pl_pc, edition_product='GOTY', price_product=599.99, count_product=50)
        Product.objects.create(game=game1, platform=pl_ps, edition_product='Стандарт', price_product=2999.00, count_product=30)
        Product.objects.create(game=game2, platform=pl_pc, edition_product='Deluxe', price_product=2499.00, count_product=45)
        Product.objects.create(game=game2, platform=pl_ps, price_product=3499.00, count_product=20)
        Product.objects.create(game=game3, platform=pl_ps, price_product=4999.00, count_product=15)
        Product.objects.create(game=game4, platform=pl_pc, price_product=299.00, count_product=100)

        self.stdout.write('Создание тестовых пользователей...')
        pass_hash = PasswordManager.hash_password('123456')
        pass_admin = PasswordManager.hash_password('admin123')
        User.objects.create(
            first_name_user='Админ', last_name_user='Админов', email_user='admin@gampt.ru', phone_user='79001111111',
            password_user=pass_hash, role=r_admin
        )
        User.objects.create(
            first_name_user='Админ Тест', last_name_user='Тестов', email_user='admin@test.ru', phone_user='79001111112',
            password_user=pass_admin, role=r_admin
        )
        User.objects.create(
            first_name_user='Директор', last_name_user='Директоров', email_user='director@gampt.ru', phone_user='79002222222',
            password_user=pass_hash, role=r_director
        )
        User.objects.create(
            first_name_user='Поставщик', last_name_user='Поставщиков', email_user='supplier@gampt.ru', phone_user='79003333333',
            password_user=pass_hash, role=r_supplier
        )
        User.objects.create(
            first_name_user='Иван', last_name_user='Покупателей', email_user='customer@gampt.ru', phone_user='79004444444',
            password_user=pass_hash, role=r_customer
        )
        User.objects.create(
            first_name_user='Мария', last_name_user='Тестова', email_user='user2@gampt.ru', phone_user='79005555555',
            password_user=pass_hash, role=r_customer
        )

        self.stdout.write(self.style.SUCCESS('Готово! Тестовые данные загружены.'))
        self.stdout.write('')
        self.stdout.write('Вход для проверки:')
        self.stdout.write('  Админ:     admin@gampt.ru    / 123456')
        self.stdout.write('  Админ:     admin@test.ru    / admin123')
        self.stdout.write('  Директор:  director@gampt.ru  / 123456')
        self.stdout.write('  Поставщик: supplier@gampt.ru / 123456')
        self.stdout.write('  Покупатель: customer@gampt.ru / 123456')
