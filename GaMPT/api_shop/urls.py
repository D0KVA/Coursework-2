from django.urls import path
from rest_framework import routers
from .views import (
    RoleViewSet, UserViewSet, PaymentMethodViewSet, StatusViewSet,
    UniqueNumberViewSet, OrderViewSet, PublisherViewSet, GameViewSet,
    GenreViewSet, GameGenreViewSet, ManufactureViewSet, PlatformViewSet,
    ProductViewSet, OrderItemViewSet, ProductChangesLogViewSet
)

urlpatterns = [ 
]

router = routers.SimpleRouter()

router.register('roles', RoleViewSet, basename='roles')
router.register('users', UserViewSet, basename='users')
router.register('payment-methods', PaymentMethodViewSet, basename='payment-methods')
router.register('statuses', StatusViewSet, basename='statuses')
router.register('unique-numbers', UniqueNumberViewSet, basename='unique-numbers')
router.register('orders', OrderViewSet, basename='orders')
router.register('publishers', PublisherViewSet, basename='publishers')
router.register('games', GameViewSet, basename='games')
router.register('genres', GenreViewSet, basename='genres')
router.register('game-genres', GameGenreViewSet, basename='game-genres')
router.register('manufactures', ManufactureViewSet, basename='manufactures')
router.register('platforms', PlatformViewSet, basename='platforms')
router.register('products', ProductViewSet, basename='products')
router.register('order-items', OrderItemViewSet, basename='order-items')
router.register('product-logs', ProductChangesLogViewSet, basename='product-logs')

urlpatterns += router.urls
