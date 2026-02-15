from rest_framework import viewsets

from shop.models import (
    Role, User, PaymentMethod, Status, UniqueNumber,
    Order, Publisher, Game, Genre, GameGenre,
    Manufacture, Platform, Product, OrderItem, ProductChangesLog
)
from .serializers import (
    RoleSerializer, UserSerializer, PaymentMethodSerializer, StatusSerializer,
    UniqueNumberSerializer, OrderSerializer, PublisherSerializer, GameSerializer,
    GenreSerializer, GameGenreSerializer, ManufactureSerializer, PlatformSerializer,
    ProductSerializer, OrderItemSerializer, ProductChangesLogSerializer
)

from rest_framework import generics, status, serializers, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from django.contrib.auth.hashers import make_password



class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer


class PaymentMethodViewSet(viewsets.ModelViewSet):
    queryset = PaymentMethod.objects.all()
    serializer_class = PaymentMethodSerializer


class StatusViewSet(viewsets.ModelViewSet):
    queryset = Status.objects.all()
    serializer_class = StatusSerializer


class UniqueNumberViewSet(viewsets.ModelViewSet):
    queryset = UniqueNumber.objects.all()
    serializer_class = UniqueNumberSerializer


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer


class PublisherViewSet(viewsets.ModelViewSet):
    queryset = Publisher.objects.all()
    serializer_class = PublisherSerializer


class GameViewSet(viewsets.ModelViewSet):
    queryset = Game.objects.all()
    serializer_class = GameSerializer


class GenreViewSet(viewsets.ModelViewSet):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer


class GameGenreViewSet(viewsets.ModelViewSet):
    queryset = GameGenre.objects.all()
    serializer_class = GameGenreSerializer


class ManufactureViewSet(viewsets.ModelViewSet):
    queryset = Manufacture.objects.all()
    serializer_class = ManufactureSerializer


class PlatformViewSet(viewsets.ModelViewSet):
    queryset = Platform.objects.all()
    serializer_class = PlatformSerializer


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class OrderItemViewSet(viewsets.ModelViewSet):
    queryset = OrderItem.objects.all()
    serializer_class = OrderItemSerializer


class ProductChangesLogViewSet(viewsets.ModelViewSet):
    queryset = ProductChangesLog.objects.all()
    serializer_class = ProductChangesLogSerializer