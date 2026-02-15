"""
Тесты REST API и взаимодействия сервисов.
Запуск: python manage.py test api_shop
"""
from django.test import TestCase, Client
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from shop.models import Role, User, Product, Game, Genre, Publisher, Platform, Manufacture
from shop.password_manager import PasswordManager


class ApiProductsTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        r = Role.objects.create(name_role='админ')
        self.admin = User.objects.create(
            first_name_user='A', last_name_user='A',
            email_user='apiadmin@test.ru', phone_user='79005555555',
            password_user=PasswordManager.hash_password('admin'),
            role=r
        )
        pub = Publisher.objects.create(name_publisher='Pub')
        m = Manufacture.objects.create(name_manufacture='M')
        pl = Platform.objects.create(name_platform='PC', manufacture=m)
        g = Game.objects.create(name_game='Game', create_date='2020-01-01', publisher=pub)
        Product.objects.create(game=g, platform=pl, price_product=99, count_product=5)

    def test_products_list_requires_auth(self):
        resp = self.client.get('/api/products/')
        self.assertIn(resp.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_products_list_with_auth(self):
        self.client.force_authenticate(user=None)
        from django.contrib.auth.models import User as AuthUser
        auth_user = AuthUser.objects.create_superuser('super', 's@t.ru', 'pass')
        self.client.force_authenticate(user=auth_user)
        resp = self.client.get('/api/products/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.data
        if isinstance(data, dict) and 'results' in data:
            data = data['results']
        self.assertGreaterEqual(len(data), 1)


class ApiRolesTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        Role.objects.create(name_role='тест')

    def test_roles_list_with_superuser(self):
        from django.contrib.auth.models import User as AuthUser
        AuthUser.objects.create_superuser('admin', 'a@a.ru', 'pass')
        self.client.force_authenticate(user=AuthUser.objects.get(username='admin'))
        resp = self.client.get('/api/roles/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)


class ApiUnitTest(TestCase):
    def test_role_serializer_representation(self):
        role = Role.objects.create(name_role='покупатель')
        self.assertEqual(str(role), 'покупатель')
        self.assertEqual(role.name_role, 'покупатель')

    def test_genres_list_endpoint_returns_200_with_auth(self):
        from django.contrib.auth.models import User as AuthUser
        Genre.objects.create(name_genre='RPG')
        AuthUser.objects.create_superuser('apiuser', 'u@u.ru', 'pass')
        self.client = APIClient()
        self.client.force_authenticate(user=AuthUser.objects.get(username='apiuser'))
        resp = self.client.get('/api/genres/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.json() if hasattr(resp, 'json') else resp.data
        if isinstance(data, dict) and 'results' in data:
            data = data['results']
        self.assertGreaterEqual(len(data), 1)
        self.assertEqual(data[0]['name_genre'], 'RPG')
