import time
import schedule
from datetime import datetime
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import models
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
from shop.models import User, Product, Order, OrderItem, Role, Status, Platform


INFLUXDB_URL = "http://localhost:8164"
INFLUXDB_TOKEN = "11jrjvZhwPFn9ZecMTeI3iN20PEegU5HFBHfNPWBoJ2O005ja-zpGfScsZOVeZb0nhAiShPH-9MGs9zHcIArmA=="
INFLUXDB_ORG = "MPT"
INFLUXDB_BUCKET = "metrics"

client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
write_api = client.write_api(write_options=SYNCHRONOUS)


def send_metrics():
    now = datetime.utcnow()


    total_users = User.objects.count()
    write_api.write(
        bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
        record=Point("shop_users_total").field("count", total_users).time(now)
    )

    role_stats = User.objects.values('role__name_role').annotate(count=models.Count('id_user'))
    for stat in role_stats:
        role_name = stat['role__name_role'] or "unknown"
        write_api.write(
            bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
            record=Point("shop_users_by_role")
                .tag("role", role_name)
                .field("count", stat['count'])
                .time(now)
        )

    total_products = Product.objects.count()
    in_stock = Product.objects.filter(count_product__gt=0).count()
    write_api.write(
        bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
        record=Point("shop_products_total").tag("availability", "all").field("count", total_products).time(now)
    )
    write_api.write(
        bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
        record=Point("shop_products_total").tag("availability", "in_stock").field("count", in_stock).time(now)
    )

    platform_stats = Product.objects.values('platform__name_platform').annotate(count=models.Count('id_product'))
    for stat in platform_stats:
        platform = stat['platform__name_platform'] or "unknown"
        write_api.write(
            bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
            record=Point("shop_products_by_platform")
                .tag("platform", platform)
                .field("count", stat['count'])
                .time(now)
        )

    total_orders = Order.objects.count()
    write_api.write(
        bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
        record=Point("shop_orders_total").field("count", total_orders).time(now)
    )

    status_stats = Order.objects.values('status__name_status').annotate(count=models.Count('id_order'))
    for stat in status_stats:
        status_name = stat['status__name_status'] or "unknown"
        write_api.write(
            bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
            record=Point("shop_orders_by_status")
                .tag("status", status_name)
                .field("count", stat['count'])
                .time(now)
        )

    last_24h = timezone.now() - timezone.timedelta(hours=24)
    last_7d = timezone.now() - timezone.timedelta(days=7)

    revenue_24h = OrderItem.objects.filter(order__order_date__gte=last_24h.date()) \
        .aggregate(t=models.Sum(models.F('quantity_order_item') * models.F('price_order_item')))['t'] or 0
    orders_24h = Order.objects.filter(order_date__gte=last_24h.date()).count()
    aov_24h = revenue_24h / orders_24h if orders_24h else 0

    revenue_7d = OrderItem.objects.filter(order__order_date__gte=last_7d.date()) \
        .aggregate(t=models.Sum(models.F('quantity_order_item') * models.F('price_order_item')))['t'] or 0
    orders_7d = Order.objects.filter(order_date__gte=last_7d.date()).count()
    aov_7d = revenue_7d / orders_7d if orders_7d else 0

    write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
                    record=Point("shop_revenue").tag("period", "24h").field("amount", float(revenue_24h)).time(now))
    write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
                    record=Point("shop_revenue").tag("period", "7d").field("amount", float(revenue_7d)).time(now))
    write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
                    record=Point("shop_average_order_value").tag("period", "24h").field("value", float(aov_24h)).time(now))
    write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG,
                    record=Point("shop_average_order_value").tag("period", "7d").field("value", float(aov_7d)).time(now))

    print(f"[{now}] Метрики отправлены")


def run_exporter():
    send_metrics()
    schedule.every(30).seconds.do(send_metrics)
    print("Экспортер запущен")
    while True:
        schedule.run_pending()
        time.sleep(1)


class Command(BaseCommand):

    def handle(self, *args, **options):
        run_exporter()