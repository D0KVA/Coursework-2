"""
Юнит- и функциональные тесты приложения shop.
Запуск: python manage.py test shop
"""
import json
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.db import connection
from django.db.utils import ProgrammingError

from .models import (
    Role, User, Product, Game, Genre, Publisher, Platform, Manufacture,
    Order, OrderItem, PaymentMethod, Status, UniqueNumber, UserActionLog,
    UserSettings,
)
from .password_manager import PasswordManager
from .forms import RegisterForm, LoginForm


class RoleModelTest(TestCase):
    def test_create_role(self):
        r = Role.objects.create(name_role='тест')
        self.assertEqual(r.name_role, 'тест')
        self.assertIsNotNone(r.id_role)


class PasswordHashTest(TestCase):
    """Тестирование безопасности: хэш паролей."""
    def test_password_is_hashed(self):
        hashed = PasswordManager.hash_password('secret123')
        self.assertNotEqual(hashed, 'secret123')
        self.assertEqual(len(hashed), 64)
        self.assertTrue(all(c in '0123456789abcdef' for c in hashed))

    def test_verify_password(self):
        hashed = PasswordManager.hash_password('mypass')
        self.assertTrue(PasswordManager.verify_password('mypass', hashed))
        self.assertFalse(PasswordManager.verify_password('wrong', hashed))


class UserModelTest(TestCase):
    def setUp(self):
        self.role = Role.objects.create(name_role='покупатель')

    def test_user_str(self):
        u = User.objects.create(
            first_name_user='Иван', last_name_user='Петров',
            email_user='test@test.ru', phone_user='79001234567',
            password_user=PasswordManager.hash_password('123'),
            role=self.role
        )
        self.assertIn('Иван', str(u))
        self.assertIn('Петров', str(u))


class RegisterFormValidationTest(TestCase):
    def test_password_mismatch(self):
        form = RegisterForm(data={
            'first_name_user': 'A', 'last_name_user': 'B',
            'email_user': 'a@b.ru', 'phone_user': '79001111111',
            'password_user': 'Pass123!', 'password2': 'Other456!',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('__all__', form.errors)

    def test_weak_password_rejected(self):
        form = RegisterForm(data={
            'first_name_user': 'A', 'last_name_user': 'B',
            'email_user': 'a@b.ru', 'phone_user': '79001111111',
            'password_user': '123', 'password2': '123',
        })
        self.assertFalse(form.is_valid())


class LoginViewTest(TestCase):
    def setUp(self):
        self.role = Role.objects.create(name_role='покупатель')
        self.user = User.objects.create(
            first_name_user='Test', last_name_user='User',
            email_user='login@test.ru', phone_user='79001234567',
            password_user=PasswordManager.hash_password('123456'),
            role=self.role
        )
        self.client = Client()

    def test_login_page_loads(self):
        resp = self.client.get(reverse('login'))
        self.assertEqual(resp.status_code, 200)

    def test_login_success_redirects(self):
        resp = self.client.post(reverse('login'), {
            'email_user': 'login@test.ru',
            'password_user': '123456',
        })
        self.assertEqual(resp.status_code, 302)
        self.assertIn(resp.url, [reverse('customer_home'), '/customer/'])


class AccessByRoleTest(TestCase):
    """Проверка доступа по ролям (отказоустойчивость / безопасность)."""
    def setUp(self):
        self.client = Client()
        self.role_admin = Role.objects.create(name_role='админ')
        self.role_customer = Role.objects.create(name_role='покупатель')
        self.admin = User.objects.create(
            first_name_user='Admin', last_name_user='A',
            email_user='admin@test.ru', phone_user='79001111111',
            password_user=PasswordManager.hash_password('1'),
            role=self.role_admin
        )
        self.customer = User.objects.create(
            first_name_user='User', last_name_user='U',
            email_user='user@test.ru', phone_user='79002222222',
            password_user=PasswordManager.hash_password('1'),
            role=self.role_customer
        )

    def test_admin_can_access_admin_home(self):
        self.client.post(reverse('login'), {'email_user': 'admin@test.ru', 'password_user': '1'})
        resp = self.client.get(reverse('admin_home'))
        self.assertEqual(resp.status_code, 200)

    def test_customer_cannot_access_admin_home(self):
        self.client.post(reverse('login'), {'email_user': 'user@test.ru', 'password_user': '1'})
        resp = self.client.get(reverse('admin_home'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('access-denied', resp.url)


class LoginRequiredTest(TestCase):
    """Неавторизованный пользователь перенаправляется на вход."""
    def test_catalog_redirects_to_login_without_auth(self):
        resp = self.client.get(reverse('customer_catalog'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(resp.url.split('?')[0], [reverse('login'), '/login/'])
        self.assertIn('next=', resp.url)

    def test_cart_redirects_to_login_without_auth(self):
        resp = self.client.get(reverse('cart_view'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('login', resp.url)

    def test_faq_accessible_without_auth(self):
        resp = self.client.get(reverse('faq'))
        self.assertEqual(resp.status_code, 200)


class SQLProceduresTest(TestCase):
    """Тесты вызова SQL-процедур/функций (после применения sql/procedures.sql)."""
    def setUp(self):
        self.role = Role.objects.create(name_role='покупатель')
        self.user = User.objects.create(
            first_name_user='U', last_name_user='U',
            email_user='u@u.ru', phone_user='79003333333',
            password_user=PasswordManager.hash_password('1'),
            role=self.role
        )
        pm = PaymentMethod.objects.create(name_payment_method='Карта')
        Status.objects.create(name_status='В обработке')
        pub = Publisher.objects.create(name_publisher='Test Pub')
        m = Manufacture.objects.create(name_manufacture='Test M')
        pl = Platform.objects.create(name_platform='PC', manufacture=m)
        g = Game.objects.create(name_game='Test Game', create_date='2020-01-01', publisher=pub)
        self.product = Product.objects.create(
            game=g, platform=pl, price_product=100, count_product=10
        )

    def test_update_product_stock_if_exists(self):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT update_product_stock(%s, 5, 'ADD')", [self.product.id_product])
        except ProgrammingError as e:
            if 'update_product_stock' in str(e):
                self.skipTest('SQL procedure update_product_stock not applied (run apply_sql or reset_db)')
            raise
        self.product.refresh_from_db()
        self.assertEqual(self.product.count_product, 15)


class UserLoggingTest(TestCase):
    def setUp(self):
        self.role = Role.objects.create(name_role='покупатель')
        self.user = User.objects.create(
            first_name_user='L', last_name_user='L',
            email_user='log@test.ru', phone_user='79004444444',
            password_user=PasswordManager.hash_password('1'),
            role=self.role
        )

    def test_log_user_action_does_not_crash_without_table(self):
        from .user_logging import log_user_action
        try:
            log_user_action(self.user, 'test_action', request=None)
        except Exception as e:
            self.fail(f'log_user_action must not raise: {e}')
