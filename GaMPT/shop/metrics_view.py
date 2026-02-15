from django.http import HttpResponse
from prometheus_client import CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST, multiprocess, REGISTRY
from os import getenv


def prometheus_metrics_view(request):

    registry = CollectorRegistry()

    if getenv('PROMETHEUS_MULTIPROC_DIR'):
        multiprocess.MultiProcessCollector(registry)
    else:
        if registry._collector_to_names == {}:
            registry = REGISTRY

    from .metrics import UsersCountCollector, ProductsCountCollector, OrdersCountCollector

    def is_collector_registered(my_collector):
        for collector in registry._collector_to_names.keys():
            if isinstance(collector, my_collector):
                return True
        return False

    if not is_collector_registered(UsersCountCollector):
        registry.register(UsersCountCollector())
    if not is_collector_registered(ProductsCountCollector):
        registry.register(ProductsCountCollector())
    if not is_collector_registered(OrdersCountCollector):
        registry.register(OrdersCountCollector())

    output = generate_latest(registry)
    return HttpResponse(output, content_type=CONTENT_TYPE_LATEST)
