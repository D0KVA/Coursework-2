from prometheus_client.core import GaugeMetricFamily

class UsersCountCollector:
    def collect(self):
        from shop.models import User
        metric = GaugeMetricFamily(
            'django_total_users',
            'Количество зарегистрированных пользователей в системе',
            labels=None
        )
        count = User.objects.count()
        metric.add_metric([], float(count))
        yield metric


class ProductsCountCollector:
    def collect(self):
        from shop.models import Product
        metric = GaugeMetricFamily(
            'django_total_products',
            'Количество товаров в базе данных',
            labels=None
        )
        count = Product.objects.count()
        metric.add_metric([], float(count))
        yield metric


class OrdersCountCollector:
    def collect(self):
        from shop.models import Order
        metric = GaugeMetricFamily(
            'django_total_orders',
            'Количество заказов, оформленных пользователями',
            labels=None
        )
        count = Order.objects.count()
        metric.add_metric([], float(count))
        yield metric