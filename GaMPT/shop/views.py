from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils.http import url_has_allowed_host_and_scheme
from django.http import HttpResponse, JsonResponse
from django.db import transaction
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from django.db import models
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse
import os
import secrets
from .password_manager import PasswordManager
from .user_logging import log_user_action
from .models import (User, Role, Product, Game, Order, OrderItem,
                     Publisher, Genre, Platform, Manufacture, Status, PaymentMethod, UniqueNumber, PasswordResetToken,
                     UserSettings)
from .forms import LoginForm, RegisterForm


def get_current_user(request):
    user_id = request.session.get('user_id')
    if user_id:
        return User.objects.filter(id_user=user_id).first()
    return None


def login_view(request):
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email_user"]
            password = form.cleaned_data["password_user"]

            try:
                user = User.objects.get(email_user=email)
                if PasswordManager.verify_password(password, user.password_user):
                    request.session["user_id"] = user.id_user
                    request.session["role"] = user.role.name_role if user.role else "покупатель"
                    log_user_action(user, 'login', request=request)

                    next_url = (request.POST.get('next') or request.GET.get('next') or '').strip()
                    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts=request.get_host(), require_https=request.is_secure()):
                        return redirect(next_url)
                    role = user.role.name_role if user.role else "покупатель"
                    if role == "админ":
                        return redirect("admin_home")
                    elif role == "директор":
                        return redirect("director_home")
                    elif role == "поставщик":
                        return redirect("supplier_home")
                    else:
                        return redirect("customer_home")
                else:
                    messages.error(request, "Неверный логин или пароль")
                    return redirect("login")
            except User.DoesNotExist:
                messages.error(request, "Неверный логин или пароль")
                return redirect("login")
    else:
        form = LoginForm()
    return render(request, "auth/login.html", {"form": form})


def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            try:
                # Проверка уникальности email
                if User.objects.filter(email_user=form.cleaned_data['email_user']).exists():
                    messages.error(request, "❌ Пользователь с таким email уже существует!")
                    return render(request, "auth/register.html", {"form": form})
                
                # Проверка уникальности телефона
                if User.objects.filter(phone_user=form.cleaned_data['phone_user']).exists():
                    messages.error(request, "❌ Пользователь с таким телефоном уже существует!")
                    return render(request, "auth/register.html", {"form": form})
                
                default_role, _ = Role.objects.get_or_create(name_role="покупатель")
                user = form.save(commit=False)
                user.role = default_role
                user.save()
                log_user_action(user, 'register', {'email': user.email_user}, request=request)
                messages.success(request, "✅ Успешная регистрация! Войдите в аккаунт.")
                return redirect("login")
            except Exception as e:
                messages.error(request, f"❌ Ошибка регистрации: {str(e)}")
                return render(request, "auth/register.html", {"form": form})
        else:
            # Показываем ошибки валидации
            for field, errors in form.errors.items():
                for error in errors:
                    if field == '__all__':
                        messages.error(request, f"❌ {error}")
                    else:
                        field_name = form.fields[field].label if field in form.fields else field
                        messages.error(request, f"❌ {field_name}: {error}")
    else:
        form = RegisterForm()
    return render(request, "auth/register.html", {"form": form})


def logout_view(request):
    user = get_current_user(request)
    if user:
        log_user_action(user, 'logout', request=request)
    request.session.flush()
    return redirect("login")


# ПОКУПАТЕЛЬ
def customer_home(request):
    user = get_current_user(request)
    cart = Cart(request)
    products = Product.objects.select_related('game', 'platform').filter(count_product__gt=0)[:12]
    genres = Genre.objects.all()
    platforms = Platform.objects.all()
    from django.db.models import Count
    popular_genres = Genre.objects.annotate(
        game_count=Count('gamegenre')
    ).filter(game_count__gt=0).order_by('-game_count')[:8]
    context = {
        'user': user,
        'products': products,
        'genres': genres,
        'platforms': platforms,
        'popular_genres': popular_genres,
        'total_games': Game.objects.count(),
        'total_platforms': platforms.count(),
        'total_genres': genres.count(),
        'cart_count': len(cart),
    }
    return render(request, "customer/home.html", context)


def customer_catalog(request):
    user = get_current_user(request)
    products = Product.objects.select_related('game', 'platform').filter(count_product__gt=0)
    
    # Фильтры
    genre_id = request.GET.get('genre')
    platform_id = request.GET.get('platform')
    search = request.GET.get('search')
    sort = request.GET.get('sort', 'name')  # По умолчанию сортировка по имени
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    
    if genre_id:
        products = products.filter(game__gamegenre__genre_id=genre_id).distinct()
    if platform_id:
        products = products.filter(platform_id=platform_id)
    if search:
        products = products.filter(
            Q(game__name_game__icontains=search) | 
            Q(game__description_game__icontains=search)
        )
    if min_price:
        products = products.filter(price_product__gte=min_price)
    if max_price:
        products = products.filter(price_product__lte=max_price)
    
    # Сортировка
    if sort == 'price_asc':
        products = products.order_by('price_product')
    elif sort == 'price_desc':
        products = products.order_by('-price_product')
    elif sort == 'date':
        products = products.order_by('-game__create_date')
    else:  # name
        products = products.order_by('game__name_game')
    cart = Cart(request)
    context = {
        'user': user,
        'products': products,
        'genres': Genre.objects.all(),
        'platforms': Platform.objects.all(),
        'current_sort': sort,
        'current_search': search or '',
        'current_genre': genre_id or '',
        'current_platform': platform_id or '',
        'min_price': min_price or '',
        'max_price': max_price or '',
        'cart_count': len(cart),
    }
    return render(request, "customer/catalog.html", context)


def customer_orders(request):
    user = get_current_user(request)
    cart = Cart(request)
    from django.db.models import Sum
    base_queryset = Order.objects.filter(user=user).select_related('status', 'payment_method', 'unique_number')
    orders_qs = base_queryset.annotate(order_total=Sum('orderitem__price_order_item'))

    # Фильтр по статусу (GET: pending, processing, completed, delivered, cancelled)
    status_map = {
        'pending': 'В обработке',
        'processing': 'Обрабатывается',
        'completed': 'Выполнен',
        'delivered': 'Доставлен',
        'cancelled': ('Отменен', 'Отменён'),
    }
    status_param = request.GET.get('status', '').strip()
    if status_param and status_param in status_map:
        val = status_map[status_param]
        if isinstance(val, tuple):
            orders_qs = orders_qs.filter(status__name_status__in=val)
        else:
            orders_qs = orders_qs.filter(status__name_status=val)

    # Фильтр по периоду
    period = request.GET.get('period', '').strip()
    if period:
        today = timezone.now().date()
        if period == 'week':
            start = today - timedelta(days=7)
        elif period == 'month':
            start = today - timedelta(days=30)
        elif period == 'quarter':
            start = today - timedelta(days=90)
        elif period == 'year':
            start = today - timedelta(days=365)
        else:
            start = None
        if start:
            orders_qs = orders_qs.filter(order_date__gte=start)

    # Сортировка
    sort_param = request.GET.get('sort', 'date_desc')
    if sort_param == 'date_asc':
        orders_qs = orders_qs.order_by('order_date')
    elif sort_param == 'total_desc':
        orders_qs = orders_qs.order_by('-order_total', '-order_date')
    elif sort_param == 'total_asc':
        orders_qs = orders_qs.order_by('order_total', 'order_date')
    else:
        orders_qs = orders_qs.order_by('-order_date')

    orders = orders_qs

    # Статистика по ВСЕМ заказам пользователя (без фильтров)
    all_orders = base_queryset
    total_orders = all_orders.count()
    completed_statuses = ('Выполнен', 'Доставлен')
    completed_orders = all_orders.filter(status__name_status__in=completed_statuses).count()
    pending_orders = all_orders.filter(status__name_status__in=('В обработке', 'Обрабатывается')).count()
    total_spent = OrderItem.objects.filter(order__user=user).aggregate(s=Sum('price_order_item'))['s'] or 0

    context = {
        'user': user,
        'orders': orders,
        'cart_count': len(cart),
        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'pending_orders': pending_orders,
        'total_spent': total_spent,
    }
    return render(request, "customer/orders.html", context)


# АДМИН
def admin_home(request):
    user = get_current_user(request)
    
    # Статистика
    total_users = User.objects.count()
    total_products = Product.objects.count()
    total_orders = Order.objects.count()
    recent_orders = Order.objects.select_related('user', 'status').order_by('-order_date')[:5]
    
    context = {
        'user': user,
        'total_users': total_users,
        'total_products': total_products,
        'total_orders': total_orders,
        'recent_orders': recent_orders
    }
    return render(request, "admin/home.html", context)


def admin_users(request):
    user = get_current_user(request)
    users = User.objects.select_related('role').all()
    roles = Role.objects.all()
    
    context = {
        'user': user,
        'users': users,
        'roles': roles
    }
    return render(request, "admin/users.html", context)


def admin_products(request):
    from django.core.paginator import Paginator
    user = get_current_user(request)
    qs = Product.objects.select_related('game', 'platform').order_by('game__name_game', 'platform__name_platform')
    paginator = Paginator(qs, 15)
    page_num = request.GET.get('page', 1)
    try:
        page = paginator.page(page_num)
    except Exception:
        page = paginator.page(1)
    context = {
        'user': user,
        'products': page.object_list,
        'page': page,
        'paginator': paginator,
    }
    return render(request, "admin/products.html", context)


def admin_logs(request):
    user = get_current_user(request)
    from .models import ProductChangesLog
    
    # Получаем все логи с пагинацией
    logs = ProductChangesLog.objects.select_related('product').order_by('-changed_at')[:100]
    
    context = {
        'user': user,
        'logs': logs
    }
    return render(request, "admin/logs.html", context)


# ДИРЕКТОР
def director_home(request):
    user = get_current_user(request)
    
    # Аналитика
    today = timezone.now().date()
    last_month = today - timedelta(days=30)
    
    total_revenue = OrderItem.objects.filter(
        order__order_date__gte=last_month
    ).aggregate(total=Sum('price_order_item'))['total'] or 0
    
    orders_count = Order.objects.filter(order_date__gte=last_month).count()
    top_products = Product.objects.annotate(
        sales=Count('orderitem')
    ).order_by('-sales')[:5]
    
    context = {
        'user': user,
        'total_revenue': total_revenue,
        'orders_count': orders_count,
        'top_products': top_products
    }
    return render(request, "director/home.html", context)


def director_reports(request):
    user = get_current_user(request)
    orders = Order.objects.select_related('user', 'status', 'payment_method', 'unique_number').order_by('-order_date')[:50]
    statuses = Status.objects.all().order_by('name_status')
    context = {
        'user': user,
        'orders': orders,
        'statuses': statuses,
    }
    return render(request, "director/reports.html", context)


def director_change_order_status(request, order_id):
    """Директор меняет статус заказа (В обработке → Выполнен, Доставлен и т.д.)."""
    user = get_current_user(request)
    if not user or (user.role and user.role.name_role != 'директор'):
        messages.error(request, 'Доступ только для директора.')
        return redirect('login')
    if request.method != 'POST':
        return redirect('director_reports')
    new_status_id = request.POST.get('status_id')
    if not new_status_id:
        messages.error(request, 'Укажите новый статус.')
        return redirect('director_reports')
    order = get_object_or_404(Order, id_order=order_id)
    new_status = get_object_or_404(Status, id_status=new_status_id)
    order.status = new_status
    order.save()
    messages.success(request, f'Статус заказа #{order_id} изменён на «{new_status.name_status}».')
    return redirect('director_reports')


def director_analytics(request):
    user = get_current_user(request)
    from datetime import datetime, timedelta
    from django.db.models.functions import TruncMonth

    # Период из GET
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if not date_from:
        date_from = (timezone.now().date() - timedelta(days=365)).isoformat()
    if not date_to:
        date_to = timezone.now().date().isoformat()

    try:
        d_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        d_to = datetime.strptime(date_to, '%Y-%m-%d').date()
    except ValueError:
        d_from = timezone.now().date() - timedelta(days=365)
        d_to = timezone.now().date()

    # Сводная таблица: топ товаров за период
    from django.db.models import F
    products_stats = Product.objects.filter(
        orderitem__order__order_date__gte=d_from,
        orderitem__order__order_date__lte=d_to
    ).annotate(
        total_sales=Count('orderitem'),
        revenue=Sum('orderitem__price_order_item')
    ).order_by('-revenue')[:10]

    # Для диаграмм: выручка по месяцам
    from django.db.models import Sum as SumAgg
    from django.db.models.functions import TruncMonth
    orders_by_month = Order.objects.filter(
        order_date__gte=d_from, order_date__lte=d_to
    ).annotate(month=TruncMonth('order_date')).values('month').annotate(
        total=SumAgg('orderitem__price_order_item')
    ).order_by('month')
    months_labels = [str(x['month'])[:7] for x in orders_by_month]
    months_revenue = [float(x['total'] or 0) for x in orders_by_month]

    # Топ-5 товаров по продажам (для круговой диаграммы)
    top_products = products_stats[:5]
    top_labels = [f"{p.game.name_game[:15]}..." if len(p.game.name_game) > 15 else p.game.name_game for p in top_products]
    top_values = [float(p.revenue or 0) for p in top_products]

    # По платформам за период
    by_platform = Product.objects.filter(
        orderitem__order__order_date__gte=d_from,
        orderitem__order__order_date__lte=d_to
    ).values('platform__name_platform').annotate(
        rev=Sum('orderitem__price_order_item')
    ).order_by('-rev')[:6]
    platform_labels = [x['platform__name_platform'] for x in by_platform]
    platform_values = [float(x['rev'] or 0) for x in by_platform]

    import json
    context = {
        'user': user,
        'products_stats': products_stats,
        'date_from': date_from,
        'date_to': date_to,
        'months_labels': json.dumps(months_labels),
        'months_revenue': json.dumps(months_revenue),
        'top_labels': json.dumps(top_labels),
        'top_values': json.dumps(top_values),
        'platform_labels': json.dumps(platform_labels),
        'platform_values': json.dumps(platform_values),
    }
    return render(request, "director/analytics.html", context)


def director_analytics_export_csv(request):
    """Экспорт отчёта аналитики в CSV за выбранный период."""
    user = get_current_user(request)
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if not date_from or not date_to:
        return HttpResponse('Укажите date_from и date_to (YYYY-MM-DD)', status=400)
    try:
        from datetime import datetime
        d_from = datetime.strptime(date_from, '%Y-%m-%d').date()
        d_to = datetime.strptime(date_to, '%Y-%m-%d').date()
    except ValueError:
        return HttpResponse('Некорректный формат даты', status=400)

    products_stats = Product.objects.filter(
        orderitem__order__order_date__gte=d_from,
        orderitem__order__order_date__lte=d_to
    ).annotate(
        total_sales=Count('orderitem'),
        revenue=Sum('orderitem__price_order_item')
    ).order_by('-revenue')

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="analytics_{date_from}_{date_to}.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(['Игра', 'Платформа', 'Издание', 'Продано шт.', 'Выручка ₽'])
    for p in products_stats:
        writer.writerow([
            p.game.name_game,
            p.platform.name_platform,
            p.edition_product or '',
            p.total_sales or 0,
            p.revenue or 0
        ])
    return response


def director_external_api(request):
    user = get_current_user(request)
    rates = None
    error = None
    fallback = False
    source = None
    import requests
    from datetime import date as date_module

    def try_cbr():
        r = requests.get('https://www.cbr-xml-daily.ru/daily_json.js', timeout=15)
        r.raise_for_status()
        data = r.json()
        valute = data.get('Valute') or {}
        usd = valute.get('USD', {}).get('Value')
        eur = valute.get('EUR', {}).get('Value')
        if usd is not None and eur is not None:
            nominal_usd = valute.get('USD', {}).get('Nominal', 1)
            nominal_eur = valute.get('EUR', {}).get('Nominal', 1)
            return {
                'USD': (1.0 / (float(usd) / nominal_usd)) if usd else None,
                'EUR': (1.0 / (float(eur) / nominal_eur)) if eur else None,
                'date': (data.get('Date') or '')[:10],
            }
        return None

    def try_frankfurter():
        r = requests.get(
            'https://api.frankfurter.app/latest?from=RUB&to=USD,EUR',
            timeout=15
        )
        r.raise_for_status()
        data = r.json()
        rts = data.get('rates') or {}
        if rts.get('USD') is not None or rts.get('EUR') is not None:
            return {
                'USD': rts.get('USD'),
                'EUR': rts.get('EUR'),
                'date': data.get('date', ''),
            }
        return None

    def try_exchangerate():
        r = requests.get(
            'https://api.exchangerate-api.com/v4/latest/RUB',
            timeout=15
        )
        r.raise_for_status()
        data = r.json()
        rts = data.get('rates') or {}
        if rts.get('USD') is not None or rts.get('EUR') is not None:
            return {
                'USD': rts.get('USD'),
                'EUR': rts.get('EUR'),
                'date': data.get('date', ''),
            }
        return None

    for name, fetcher in [
        ('ЦБ РФ (cbr-xml-daily.ru)', try_cbr),
        ('Frankfurter', try_frankfurter),
        ('ExchangeRate-API', try_exchangerate),
    ]:
        try:
            rates = fetcher()
            if rates and (rates.get('USD') or rates.get('EUR')):
                source = name
                break
        except Exception:
            rates = None
            continue

    if not rates or (rates.get('USD') is None and rates.get('EUR') is None):
        rates = {
            'USD': 0.011,
            'EUR': 0.010,
            'date': str(date_module.today()),
        }
        fallback = True
        error = 'Внешние сервисы курсов недоступны. Показаны примерные значения для справки.'
        source = None

    if rates:
        if rates.get('USD') is None:
            rates['USD'] = 0.0
        if rates.get('EUR') is None:
            rates['EUR'] = 0.0

    context = {
        'user': user,
        'rates': rates,
        'error': error,
        'fallback': fallback,
        'source': source,
    }
    return render(request, "director/external_api.html", context)


# ПОСТАВЩИК
def supplier_home(request):
    user = get_current_user(request)
    
    # Товары с низким остатком
    low_stock = Product.objects.select_related('game', 'platform').filter(count_product__lt=10)
    total_products = Product.objects.count()
    
    context = {
        'user': user,
        'low_stock': low_stock,
        'total_products': total_products
    }
    return render(request, "supplier/home.html", context)


def supplier_inventory(request):
    user = get_current_user(request)
    products = Product.objects.select_related('game', 'platform').all()
    
    context = {
        'user': user,
        'products': products
    }
    return render(request, "supplier/inventory.html", context)


def supplier_deliveries(request):
    user = get_current_user(request)
    
    # История изменений товаров
    from .models import ProductChangesLog
    logs = ProductChangesLog.objects.select_related('product').order_by('-changed_at')[:50]
    
    context = {
        'user': user,
        'logs': logs
    }
    return render(request, "supplier/deliveries.html", context)


# ПРОФИЛЬ ПОЛЬЗОВАТЕЛЯ
def user_profile(request):
    user = get_current_user(request)
    
    if request.method == 'POST':
        # Обновление профиля
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        middle_name = request.POST.get('middle_name')
        phone = request.POST.get('phone')
        
        if first_name and last_name:
            user.first_name_user = first_name
            user.last_name_user = last_name
            user.middle_name_user = middle_name
            user.phone_user = phone
            user.save()
            messages.success(request, 'Профиль успешно обновлен!')
        else:
            messages.error(request, 'Заполните обязательные поля!')
        
        return redirect('user_profile')
    
    context = {
        'user': user
    }
    return render(request, "profile/profile.html", context)


def user_settings(request):
    """Настройки пользователя: тема, формат даты, размер страницы, сохранённые фильтры."""
    user = get_current_user(request)
    if not user:
        return redirect('login')
    try:
        settings_obj, _ = UserSettings.objects.get_or_create(user=user)
    except Exception:
        # Таблица UserSettings может отсутствовать до применения миграций
        class _DefaultSettings:
            theme = 'dark'
            date_format = 'd.m.Y'
            number_format = '1.2'
            page_size = 20
        settings_obj = _DefaultSettings()
        if request.method == 'POST':
            messages.info(request, 'Выполните: python manage.py migrate — затем настройки будут сохраняться.')
            return redirect('user_profile')
    else:
        if request.method == 'POST':
            settings_obj.theme = request.POST.get('theme', settings_obj.theme)
            settings_obj.date_format = request.POST.get('date_format', settings_obj.date_format)
            settings_obj.number_format = request.POST.get('number_format', settings_obj.number_format)
            try:
                settings_obj.page_size = int(request.POST.get('page_size', settings_obj.page_size))
                if settings_obj.page_size < 5:
                    settings_obj.page_size = 5
                if settings_obj.page_size > 100:
                    settings_obj.page_size = 100
            except ValueError:
                pass
            settings_obj.save()
            messages.success(request, 'Настройки сохранены.')
            return redirect('user_settings')
    context = {
        'user': user,
        'settings': settings_obj
    }
    return render(request, "profile/settings.html", context)


def change_password_direct(request):
    """Смена пароля по текущему паролю (без кода на email)."""
    user = get_current_user(request)
    if not user:
        return redirect('login')
    if request.method == 'POST':
        current = request.POST.get('current_password', '') or ''
        if isinstance(current, str):
            current_raw = current
            current_stripped = current.strip()
        else:
            current_raw = current_stripped = ''
        new_password = (request.POST.get('new_password') or '').strip()
        confirm_password = (request.POST.get('confirm_password') or '').strip()
        if not current_stripped:
            messages.error(request, 'Введите текущий пароль.')
            return redirect('change_password_direct')
        # Загружаем пользователя из БД с полем password_user (как при логине)
        user_refresh = User.objects.filter(id_user=user.id_user).only('id_user', 'password_user').first()
        if not user_refresh:
            messages.error(request, 'Сессия устарела. Войдите снова.')
            return redirect('login')
        stored = (user_refresh.password_user or '').strip()
        # Проверка: как при логине (пробуем введённое как есть и без пробелов по краям)
        verified = (
            PasswordManager.verify_password(current_raw, stored) or
            PasswordManager.verify_password(current_stripped, stored)
        )
        if not verified:
            messages.error(request, 'Неверный текущий пароль.')
            return redirect('change_password_direct')
        if new_password != confirm_password:
            messages.error(request, 'Пароли не совпадают.')
            return redirect('change_password_direct')
        if len(new_password) < 6:
            messages.error(request, 'Новый пароль должен быть не менее 6 символов.')
            return redirect('change_password_direct')
        user_refresh.password_user = PasswordManager.hash_password(new_password)
        user_refresh.save(update_fields=['password_user'])
        messages.success(request, 'Пароль успешно изменён.')
        return redirect('user_profile')
    return render(request, "profile/change_password_direct.html", {'user': user})


def change_password_request(request):
    user = get_current_user(request)
    
    if request.method == 'POST':
        import random
        import string
        from django.core.mail import send_mail
        
        # Генерируем код подтверждения
        code = ''.join(random.choices(string.digits, k=6))
        
        # Сохраняем код в сессии
        request.session['reset_code'] = code
        request.session['reset_code_time'] = timezone.now().timestamp()
        
        # Отправляем email
        try:
            send_mail(
                'Код подтверждения смены пароля',
                f'Ваш код подтверждения: {code}\nКод действителен 10 минут.',
                settings.DEFAULT_FROM_EMAIL,
                [user.email_user],
                fail_silently=False,
                auth_user=settings.EMAIL_HOST_USER or None,
                auth_password=settings.EMAIL_HOST_PASSWORD or None,
            )
            if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
                messages.info(request, f'Код выведен в консоль сервера. Код: {code}')
            else:
                messages.success(request, f'Код отправлен на {user.email_user}. Проверьте «Спам».')
        except Exception as e:
            messages.error(request, f'Не удалось отправить письмо: {str(e)}. Проверьте .env (EMAIL_HOST_USER, EMAIL_HOST_PASSWORD).')
            messages.info(request, f'Код сейчас: {code}')
        
        return redirect('change_password_confirm')
    
    context = {'user': user}
    return render(request, "profile/change_password_request.html", context)


def change_password_confirm(request):
    user = get_current_user(request)
    
    if request.method == 'POST':
        code = (request.POST.get('code') or '').strip()
        new_password = (request.POST.get('new_password') or '').strip()
        confirm_password = (request.POST.get('confirm_password') or '').strip()
        
        saved_code = request.session.get('reset_code')
        code_time = request.session.get('reset_code_time')
        
        # Проверка времени действия кода (10 минут)
        if code_time and (timezone.now().timestamp() - code_time) > 600:
            messages.error(request, 'Код подтверждения истек. Запросите новый.')
            return redirect('change_password_request')
        
        if code != saved_code:
            messages.error(request, 'Неверный код подтверждения!')
            return redirect('change_password_confirm')
        
        if new_password != confirm_password:
            messages.error(request, 'Пароли не совпадают.')
            return redirect('change_password_confirm')
        
        if len(new_password) < 6:
            messages.error(request, 'Пароль должен быть не менее 6 символов!')
            return redirect('change_password_confirm')
        
        # Меняем пароль
        user.password_user = PasswordManager.hash_password(new_password)
        user.save()
        
        # Очищаем код из сессии
        request.session.pop('reset_code', None)
        request.session.pop('reset_code_time', None)
        
        messages.success(request, 'Пароль успешно изменен!')
        return redirect('user_profile')
    
    context = {'user': user}
    return render(request, "profile/change_password_confirm.html", context)



# КОРЗИНА И ТОВАРЫ
from .models import Cart
from django.http import JsonResponse
from decimal import Decimal

def product_detail(request, product_id):
    """Детальная страница товара"""
    user = get_current_user(request)
    product = get_object_or_404(Product, id_product=product_id)
    cart = Cart(request)
    genres = Genre.objects.filter(gamegenre__game=product.game)
    similar_products = Product.objects.filter(
        game__gamegenre__genre__in=genres
    ).exclude(id_product=product_id).distinct()[:4]
    context = {
        'user': user,
        'product': product,
        'genres': genres,
        'similar_products': similar_products,
        'cart_count': len(cart),
    }
    return render(request, "customer/product_detail.html", context)


def cart_view(request):
    """Просмотр корзины"""
    user = get_current_user(request)
    cart = Cart(request)
    
    context = {
        'user': user,
        'cart_items': cart.get_items(),
        'cart_total': cart.get_total_price(),
        'cart_count': len(cart)
    }
    return render(request, "customer/cart.html", context)


def cart_add(request, product_id):
    """Добавить товар в корзину. При запросе с Accept: application/json возвращает JSON (для кнопки на странице товара)."""
    product = get_object_or_404(Product, id_product=product_id)
    cart = Cart(request)
    try:
        quantity = max(1, int(request.POST.get('quantity', 1)))
    except (ValueError, TypeError):
        quantity = 1
    wants_json = (
        'application/json' in request.headers.get('Accept', '') or
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    )
    if product.count_product >= quantity:
        cart.add(product, quantity)
        if wants_json:
            return JsonResponse({
                'success': True,
                'message': f'{product.game.name_game} добавлен в корзину!',
                'cart_count': len(cart)
            })
        messages.success(request, f'{product.game.name_game} добавлен в корзину!')
    else:
        if wants_json:
            return JsonResponse({
                'success': False,
                'message': 'Недостаточно товара на складе!'
            }, status=400)
        messages.error(request, 'Недостаточно товара на складе!')
    return redirect(request.META.get('HTTP_REFERER', 'customer_catalog'))


def cart_remove(request, product_id):
    """Удалить товар из корзины"""
    cart = Cart(request)
    cart.remove(product_id)
    messages.success(request, 'Товар удален из корзины!')
    return redirect('cart_view')


def cart_update(request):
    """Обновить количество в корзине"""
    if request.method == 'POST':
        cart = Cart(request)
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 1))
        
        if quantity > 0:
            cart.update_quantity(product_id, quantity)
            return JsonResponse({'success': True})
        else:
            cart.remove(product_id)
            return JsonResponse({'success': True, 'removed': True})
    
    return JsonResponse({'success': False})


def checkout(request):
    """Оформление заказа"""
    user = get_current_user(request)
    cart = Cart(request)
    
    if len(cart) == 0:
        messages.error(request, 'Корзина пуста!')
        return redirect('cart_view')
    
    if request.method == 'POST':
        payment_method_id = request.POST.get('payment_method')
        if not payment_method_id:
            messages.error(request, 'Выберите способ оплаты.')
            return redirect('cart_view')
        try:
            payment_method_id = int(payment_method_id)
        except (ValueError, TypeError):
            messages.error(request, 'Некорректный способ оплаты.')
            return redirect('cart_view')
        if not PaymentMethod.objects.filter(id_payment_method=payment_method_id).exists():
            messages.error(request, 'Выбранный способ оплаты не найден.')
            return redirect('cart_view')
        try:
            with transaction.atomic():
                # Статус создаём/получаем внутри той же транзакции, чтобы FK точно был в БД
                default_status, _ = Status.objects.get_or_create(
                    name_status='В обработке',
                    defaults={'name_status': 'В обработке'}
                )
                last_number = UniqueNumber.objects.aggregate(models.Max('name_unique_number'))['name_unique_number__max'] or 0
                unique_number = UniqueNumber.objects.create(name_unique_number=last_number + 1)
                order = Order.objects.create(
                    user=user,
                    order_date=timezone.now().date(),
                    payment_method_id=payment_method_id,
                    status=default_status,
                    unique_number=unique_number
                )
                for item in cart.get_items():
                    product = item['product']
                    quantity = item['quantity']
                    if product.count_product < quantity:
                        raise ValueError(f'Недостаточно товара: {product.game.name_game}')
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity_order_item=quantity,
                        price_order_item=product.price_product * quantity
                    )
                    product.count_product -= quantity
                    product.save()
            cart.clear()
            log_user_action(user, 'order_create', {'order_id': order.id_order, 'total': sum(item.price_order_item for item in order.orderitem.all())}, request=request)
            messages.success(request, f'Заказ #{order.id_order} успешно создан!')
            return redirect('order_receipt', order_id=order.id_order)
        except ValueError as e:
            messages.error(request, str(e))
            return redirect('cart_view')
        except Exception as e:
            err = str(e)
            if 'Status' in err or 'Statuses' in err or 'status' in err.lower():
                messages.error(request, f'Ошибка при создании заказа: {err}. Запустите: python manage.py ensure_statuses')
            else:
                messages.error(request, f'Ошибка при создании заказа: {err}')
            return redirect('cart_view')
    
    payment_methods = PaymentMethod.objects.all()
    context = {
        'user': user,
        'cart_items': cart.get_items(),
        'cart_total': cart.get_total_price(),
        'payment_methods': payment_methods,
        'cart_count': len(cart),
    }
    return render(request, "customer/checkout.html", context)


def order_receipt(request, order_id):
    """Чек заказа"""
    user = get_current_user(request)
    order = get_object_or_404(Order, id_order=order_id, user=user)
    order_items = OrderItem.objects.filter(order=order).select_related('product__game', 'product__platform')
    
    total = sum(item.price_order_item for item in order_items)
    
    context = {
        'user': user,
        'order': order,
        'order_items': order_items,
        'total': total
    }
    
    # Убрали PDF генерацию - используем печать браузера
    return render(request, "customer/receipt.html", context)


# ПОСТАВЩИК - УПРАВЛЕНИЕ ТОВАРАМИ
def supplier_add_product(request):
    """Добавление товара"""
    user = get_current_user(request)
    
    if request.method == 'POST':
        try:
            game_id = request.POST.get('game')
            platform_id = request.POST.get('platform')
            edition = request.POST.get('edition')
            price = request.POST.get('price')
            count = request.POST.get('count')
            image_url = request.POST.get('image_url')
            
            Product.objects.create(
                game_id=game_id,
                platform_id=platform_id,
                edition_product=edition,
                price_product=price,
                count_product=count,
                image_url=image_url
            )
            
            messages.success(request, 'Товар успешно добавлен!')
            return redirect('supplier_inventory')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    
    games = Game.objects.all()
    platforms = Platform.objects.all()
    
    context = {
        'user': user,
        'games': games,
        'platforms': platforms
    }
    return render(request, "supplier/add_product.html", context)


def supplier_edit_product(request, product_id):
    """Редактирование товара"""
    user = get_current_user(request)
    product = get_object_or_404(Product, id_product=product_id)
    
    if request.method == 'POST':
        try:
            product.edition_product = request.POST.get('edition')
            product.price_product = request.POST.get('price')
            product.count_product = request.POST.get('count')
            product.image_url = request.POST.get('image_url')
            product.save()
            
            messages.success(request, 'Товар успешно обновлен!')
            return redirect('supplier_inventory')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    
    context = {
        'user': user,
        'product': product
    }
    return render(request, "supplier/edit_product.html", context)


# ВОССТАНОВЛЕНИЕ ПАРОЛЯ
def forgot_password(request):
    """Восстановление пароля"""
    if request.method == 'POST':
        email = request.POST.get('email')
        
        try:
            user = User.objects.get(email_user=email)
            
            # Генерируем код
            import random
            import string
            code = ''.join(random.choices(string.digits, k=6))
            
            # Сохраняем в сессии
            request.session['reset_email'] = email
            request.session['reset_code'] = code
            request.session['reset_code_time'] = timezone.now().timestamp()
            
            # Отправляем email
            from django.core.mail import send_mail
            from django.conf import settings as django_settings
            try:
                send_mail(
                    'Восстановление пароля GaMPT',
                    f'Ваш код для восстановления пароля: {code}\nКод действителен 10 минут.',
                    django_settings.DEFAULT_FROM_EMAIL,
                    [email],
                    fail_silently=False,
                    auth_user=django_settings.EMAIL_HOST_USER or None,
                    auth_password=django_settings.EMAIL_HOST_PASSWORD or None,
                )
                if django_settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
                    messages.info(request, f'Код отправлен в консоль сервера (SMTP не настроен). Код: {code}')
                else:
                    messages.success(request, f'Код отправлен на {email}. Проверьте папку «Спам».')
            except Exception as e:
                messages.error(
                    request,
                    f'Не удалось отправить письмо: {str(e)}. Проверьте .env (EMAIL_HOST_USER, EMAIL_HOST_PASSWORD, пароль приложения Gmail).'
                )
                messages.info(request, f'Код для входа сейчас: {code}')
            
            return redirect('reset_password_confirm')
        except User.DoesNotExist:
            messages.error(request, 'Пользователь с таким email не найден!')
    
    return render(request, "auth/forgot_password.html")


def reset_password_confirm(request):
    """Подтверждение восстановления пароля"""
    if request.method == 'POST':
        code = request.POST.get('code')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        saved_code = request.session.get('reset_code')
        saved_email = request.session.get('reset_email')
        code_time = request.session.get('reset_code_time')
        
        # Проверка времени
        if code_time and (timezone.now().timestamp() - code_time) > 600:
            messages.error(request, 'Код истек. Запросите новый.')
            return redirect('forgot_password')
        
        if code != saved_code:
            messages.error(request, 'Неверный код!')
            return redirect('reset_password_confirm')
        
        if new_password != confirm_password:
            messages.error(request, 'Пароли не совпадают!')
            return redirect('reset_password_confirm')
        
        if len(new_password) < 6:
            messages.error(request, 'Пароль должен быть не менее 6 символов!')
            return redirect('reset_password_confirm')
        
        # Меняем пароль
        user = User.objects.get(email_user=saved_email)
        user.password_user = PasswordManager.hash_password(new_password)
        user.save()
        
        # Очищаем сессию
        request.session.pop('reset_code', None)
        request.session.pop('reset_email', None)
        request.session.pop('reset_code_time', None)
        
        messages.success(request, 'Пароль успешно изменен! Войдите с новым паролем.')
        return redirect('login')
    
    return render(request, "auth/reset_password_confirm.html")



# CRUD ДЛЯ АДМИНА
import csv
from django.http import HttpResponse

def admin_export_users(request):
    """Экспорт пользователей в CSV"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="users.csv"'
    response.write('\ufeff')  # BOM для Excel
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Имя', 'Фамилия', 'Email', 'Телефон', 'Роль'])
    
    users = User.objects.select_related('role').all()
    for user in users:
        writer.writerow([
            user.id_user,
            user.first_name_user,
            user.last_name_user,
            user.email_user,
            user.phone_user,
            user.role.name_role if user.role else ''
        ])
    
    return response


def admin_export_products(request):
    """Экспорт товаров в CSV"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="products.csv"'
    response.write('\ufeff')
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Игра', 'Платформа', 'Издание', 'Цена', 'Остаток'])
    
    products = Product.objects.select_related('game', 'platform').all()
    for product in products:
        writer.writerow([
            product.id_product,
            product.game.name_game,
            product.platform.name_platform,
            product.edition_product or '',
            product.price_product,
            product.count_product
        ])
    
    return response


def admin_export_roles(request):
    """Экспорт ролей в CSV"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="roles.csv"'
    response.write('\ufeff')
    w = csv.writer(response)
    w.writerow(['Роль'])
    for r in Role.objects.all():
        w.writerow([r.name_role])
    return response


def admin_export_genres(request):
    """Экспорт жанров в CSV"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="genres.csv"'
    response.write('\ufeff')
    w = csv.writer(response)
    w.writerow(['Жанр', 'Описание'])
    for g in Genre.objects.all():
        w.writerow([g.name_genre, g.description_genre or ''])
    return response


def admin_export_publishers(request):
    """Экспорт издателей в CSV"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="publishers.csv"'
    response.write('\ufeff')
    w = csv.writer(response)
    w.writerow(['Издатель', 'Страна'])
    for p in Publisher.objects.all():
        w.writerow([p.name_publisher, p.country_publisher or ''])
    return response


def admin_export_statuses(request):
    """Экспорт статусов в CSV"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="statuses.csv"'
    response.write('\ufeff')
    w = csv.writer(response)
    w.writerow(['Статус'])
    for s in Status.objects.all():
        w.writerow([s.name_status])
    return response


def admin_export_payment_methods(request):
    """Экспорт способов оплаты в CSV"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="payment_methods.csv"'
    response.write('\ufeff')
    w = csv.writer(response)
    w.writerow(['Способ оплаты'])
    for pm in PaymentMethod.objects.all():
        w.writerow([pm.name_payment_method])
    return response


def admin_export_orders(request):
    """Экспорт заказов в CSV"""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="orders.csv"'
    response.write('\ufeff')
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Дата', 'Пользователь', 'Email', 'Статус', 'Сумма'])
    
    orders = Order.objects.select_related('user', 'status').all()
    for order in orders:
        total = sum(item.price_order_item for item in order.orderitem.all())
        writer.writerow([
            order.id_order,
            order.order_date,
            f"{order.user.first_name_user} {order.user.last_name_user}",
            order.user.email_user,
            order.status.name_status,
            total
        ])
    
    return response


# БЭКАП И ВОССТАНОВЛЕНИЕ БД (только для админа)
import subprocess
import shutil
from pathlib import Path
from django.http import FileResponse


def _find_pg_dump():
    """Ищем pg_dump в PATH или в типичной папке PostgreSQL на Windows."""
    exe = shutil.which('pg_dump')
    if exe:
        return exe
    if os.name == 'nt':
        for base in [os.environ.get('ProgramFiles', 'C:\\Program Files'),
                     os.environ.get('ProgramFiles(x86)', 'C:\\Program Files (x86)')]:
            if not base:
                continue
            pg_dir = Path(base) / 'PostgreSQL'
            if pg_dir.exists():
                for sub in sorted(pg_dir.iterdir(), reverse=True):
                    bin_pg = sub / 'bin' / 'pg_dump.exe'
                    if bin_pg.exists():
                        return str(bin_pg)
    return None


def admin_backup(request):
    """Страница бэкапа: создание копии БД и восстановление из файла."""
    user = get_current_user(request)
    backup_dir = Path(settings.BASE_DIR) / 'backups'
    backup_dir.mkdir(parents=True, exist_ok=True)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            db = settings.DATABASES['default']
            timestamp = timezone.now().strftime('%Y-%m-%d_%H-%M')
            filename = f'gampt_{timestamp}.sql'
            filepath = backup_dir / filename
            env = os.environ.copy()
            if db.get('PASSWORD'):
                env['PGPASSWORD'] = str(db['PASSWORD'])
            pg_dump_exe = _find_pg_dump()
            if pg_dump_exe:
                try:
                    subprocess.run([
                        pg_dump_exe, '-h', db.get('HOST', '127.0.0.1'), '-p', db.get('PORT', '5432'),
                        '-U', db['USER'], '-d', db['NAME'], '--no-owner', '--no-acl', '-f', str(filepath)
                    ], env=env, check=True, capture_output=True, text=True)
                    messages.success(request, f'Бэкап создан: {filename}. Скачайте его в списке ниже.')
                except subprocess.CalledProcessError as e:
                    messages.error(request, (e.stderr or str(e))[:500])
            else:
                # Резервный вариант: дамп данных через Django (JSON), если pg_dump недоступен
                try:
                    from django.core import serializers
                    json_filename = f'gampt_{timestamp}.json'
                    json_path = backup_dir / json_filename
                    all_objects = []
                    for model in [Role, Status, PaymentMethod, Publisher, Genre, Manufacture, Platform, Game, Product, User]:
                        try:
                            all_objects.extend(list(model.objects.all()))
                        except Exception:
                            pass
                    with open(json_path, 'w', encoding='utf-8') as f:
                        serializers.serialize('json', all_objects, stream=f, use_natural_foreign_keys=True)
                    messages.success(
                        request,
                        'pg_dump не найден. Создан резервный бэкап в JSON: ' + json_filename +
                        '. Для полного SQL-бэкапа установите PostgreSQL и добавьте папку bin в PATH.'
                    )
                except Exception as e:
                    messages.error(request, 'Ошибка резервного бэкапа: ' + str(e)[:300])
            return redirect('admin_backup')
        
        if action == 'restore' and request.FILES.get('backup_file'):
            f = request.FILES['backup_file']
            if not f.name.endswith('.sql'):
                messages.error(request, 'Нужен файл с расширением .sql')
                return redirect('admin_backup')
            confirm = request.POST.get('confirm_restore') == 'yes'
            if not confirm:
                messages.error(request, 'Отметьте подтверждение восстановления.')
                return redirect('admin_backup')
            db = settings.DATABASES['default']
            env = os.environ.copy()
            if db.get('PASSWORD'):
                env['PGPASSWORD'] = str(db['PASSWORD'])
            tmp = backup_dir / f'_restore_{f.name}'
            try:
                with open(tmp, 'wb') as out:
                    for chunk in f.chunks():
                        out.write(chunk)
                subprocess.run([
                    'psql', '-h', db.get('HOST', '127.0.0.1'), '-p', db.get('PORT', '5432'),
                    '-U', db['USER'], '-d', db['NAME'], '-f', str(tmp)
                ], env=env, check=True, capture_output=True)
                messages.success(request, 'База восстановлена из загруженного файла.')
            except FileNotFoundError:
                messages.error(request, 'psql не найден. Установите PostgreSQL client.')
            except subprocess.CalledProcessError as e:
                messages.error(request, f'Ошибка восстановления: {e.stderr.decode() if e.stderr else str(e)}')
            finally:
                if tmp.exists():
                    try:
                        tmp.unlink()
                    except Exception:
                        pass
            return redirect('admin_backup')
    
    backups = sorted(
        list(backup_dir.glob('gampt_*.sql')) + list(backup_dir.glob('gampt_*.json')),
        key=lambda p: p.stat().st_mtime, reverse=True
    )[:20]
    context = {
        'user': user,
        'backups': [{'name': p.name, 'size': p.stat().st_size, 'mtime': p.stat().st_mtime} for p in backups],
    }
    return render(request, 'admin/backup.html', context)


def admin_backup_download(request, filename):
    """Скачать файл бэкапа по имени (gampt_*.sql или gampt_*.json)."""
    if '..' in filename or not filename.startswith('gampt_'):
        return HttpResponse('Неверное имя файла', status=400)
    if not (filename.endswith('.sql') or filename.endswith('.json')):
        return HttpResponse('Неверное имя файла', status=400)
    path = Path(settings.BASE_DIR) / 'backups' / filename
    if not path.exists():
        return HttpResponse('Файл не найден', status=404)
    return FileResponse(open(path, 'rb'), as_attachment=True, filename=filename)


def admin_delete_user(request, user_id):
    """Удаление пользователя"""
    if request.method == 'POST':
        try:
            try:
                user = User.objects.get(id_user=user_id)
                user.delete()
            except Exception as e:
                err_str = str(e)
                if 'PasswordResetTokens' in err_str or 'не существует' in err_str or 'does not exist' in err_str.lower():
                    _delete_user_raw(user_id)
                else:
                    raise
            messages.success(request, 'Пользователь удален!')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    return redirect('admin_users')


def admin_edit_user(request, user_id):
    """Редактирование пользователя"""
    user = get_current_user(request)
    edit_user = get_object_or_404(User, id_user=user_id)
    
    if request.method == 'POST':
        try:
            edit_user.first_name_user = request.POST.get('first_name')
            edit_user.last_name_user = request.POST.get('last_name')
            edit_user.middle_name_user = request.POST.get('middle_name')
            edit_user.email_user = request.POST.get('email')
            edit_user.phone_user = request.POST.get('phone')
            role_id = request.POST.get('role')
            if role_id:
                edit_user.role_id = role_id
            edit_user.save()
            messages.success(request, 'Пользователь обновлен!')
            return redirect('admin_users')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    
    roles = Role.objects.all()
    context = {
        'user': user,
        'edit_user': edit_user,
        'roles': roles
    }
    return render(request, "admin/edit_user.html", context)


def admin_delete_product(request, product_id):
    """Удаление товара"""
    if request.method == 'POST':
        try:
            product = Product.objects.get(id_product=product_id)
            product.delete()
            messages.success(request, 'Товар удален!')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    return redirect('admin_products')


def admin_edit_product(request, product_id):
    """Редактирование товара"""
    user = get_current_user(request)
    product = get_object_or_404(Product, id_product=product_id)
    
    if request.method == 'POST':
        try:
            product.edition_product = request.POST.get('edition')
            product.price_product = request.POST.get('price')
            product.count_product = request.POST.get('count')
            product.image_url = request.POST.get('image_url')
            product.save()
            messages.success(request, 'Товар обновлен!')
            return redirect('admin_products')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    
    context = {
        'user': user,
        'product': product
    }
    return render(request, "admin/edit_product.html", context)



# ДИРЕКТОР - УПРАВЛЕНИЕ ПОСТАВЩИКАМИ
def director_suppliers(request):
    """Управление поставщиками"""
    user = get_current_user(request)
    suppliers = User.objects.filter(role__name_role='поставщик').select_related('role')
    
    context = {
        'user': user,
        'suppliers': suppliers
    }
    return render(request, "director/suppliers.html", context)


def director_edit_supplier(request, supplier_id):
    """Редактирование поставщика"""
    user = get_current_user(request)
    supplier = get_object_or_404(User, id_user=supplier_id, role__name_role='поставщик')
    
    if request.method == 'POST':
        try:
            supplier.first_name_user = request.POST.get('first_name')
            supplier.last_name_user = request.POST.get('last_name')
            supplier.middle_name_user = request.POST.get('middle_name')
            supplier.phone_user = request.POST.get('phone')
            supplier.save()
            messages.success(request, 'Поставщик обновлен!')
            return redirect('director_suppliers')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    
    context = {
        'user': user,
        'supplier': supplier
    }
    return render(request, "director/edit_supplier.html", context)


def director_delete_supplier(request, supplier_id):
    """Удаление поставщика"""
    if request.method == 'POST':
        try:
            supplier = User.objects.get(id_user=supplier_id, role__name_role='поставщик')
            supplier.delete()
            messages.success(request, 'Поставщик удален!')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    return redirect('director_suppliers')


# ИМПОРТ ДАННЫХ ДЛЯ АДМИНА (только справочники и товары; пользователей не импортируем — нет паролей)
def _decode_csv_file(csv_file):
    import io
    encodings = ['utf-8-sig', 'utf-8', 'cp1251', 'iso-8859-1']
    for enc in encodings:
        try:
            csv_file.seek(0)
            return csv_file.read().decode(enc)
        except UnicodeDecodeError:
            continue
    return None


def admin_import_data(request):
    """Импорт из CSV: товары и простые справочники (роли, жанры, издатели, статусы, способы оплаты)."""
    user = get_current_user(request)
    
    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        data_type = request.POST.get('data_type')
        
        if csv_file.size > 10 * 1024 * 1024:
            messages.error(request, 'Файл слишком большой. Максимум: 10MB')
            return redirect('admin_import_data')
        if not csv_file.name.lower().endswith('.csv'):
            messages.error(request, 'Поддерживаются только CSV файлы')
            return redirect('admin_import_data')
        
        try:
            import io
            decoded = _decode_csv_file(csv_file)
            if not decoded:
                messages.error(request, 'Не удалось определить кодировку файла')
                return redirect('admin_import_data')
            
            reader = csv.DictReader(io.StringIO(decoded))
            count = 0
            errors = []
            
            if data_type == 'products':
                for row_num, row in enumerate(reader, start=2):
                    try:
                        for field in ['Игра', 'Платформа', 'Цена', 'Остаток']:
                            if not row.get(field, '').strip():
                                errors.append(f"Строка {row_num}: нет поля «{field}»")
                                break
                        else:
                            try:
                                game = Game.objects.get(name_game=row['Игра'].strip())
                            except Game.DoesNotExist:
                                errors.append(f"Строка {row_num}: игра «{row['Игра']}» не найдена")
                                continue
                            try:
                                platform = Platform.objects.get(name_platform=row['Платформа'].strip())
                            except Platform.DoesNotExist:
                                errors.append(f"Строка {row_num}: платформа «{row['Платформа']}» не найдена")
                                continue
                            try:
                                price = float(row['Цена'].replace(',', '.'))
                                if price < 0:
                                    raise ValueError('цена < 0')
                            except ValueError:
                                errors.append(f"Строка {row_num}: некорректная цена")
                                continue
                            try:
                                count_product = int(row['Остаток'])
                                if count_product < 0:
                                    raise ValueError('остаток < 0')
                            except ValueError:
                                errors.append(f"Строка {row_num}: некорректный остаток")
                                continue
                            edition = row.get('Издание', '').strip()
                            existing = Product.objects.filter(game=game, platform=platform, edition_product=edition).first()
                            if existing:
                                existing.price_product = price
                                existing.count_product = count_product
                                existing.save()
                            else:
                                Product.objects.create(
                                    game=game, platform=platform, edition_product=edition or None,
                                    price_product=price, count_product=count_product,
                                    image_url=row.get('Изображение', '').strip() or None
                                )
                            count += 1
                    except Exception as e:
                        errors.append(f"Строка {row_num}: {str(e)}")
                
            elif data_type == 'roles':
                for row_num, row in enumerate(reader, start=2):
                    name = (row.get('Роль') or row.get('name_role') or '').strip()
                    if not name:
                        continue
                    _, created = Role.objects.get_or_create(name_role=name, defaults={'name_role': name})
                    if created:
                        count += 1
                        
            elif data_type == 'genres':
                for row_num, row in enumerate(reader, start=2):
                    name = (row.get('Жанр') or row.get('name_genre') or '').strip()
                    if not name:
                        continue
                    desc = (row.get('Описание') or row.get('description_genre') or '').strip()
                    _, created = Genre.objects.get_or_create(name_genre=name, defaults={'name_genre': name, 'description_genre': desc or None})
                    if created:
                        count += 1
                        
            elif data_type == 'publishers':
                for row_num, row in enumerate(reader, start=2):
                    name = (row.get('Издатель') or row.get('name_publisher') or '').strip()
                    if not name:
                        continue
                    country = (row.get('Страна') or row.get('country_publisher') or '').strip()
                    _, created = Publisher.objects.get_or_create(name_publisher=name, defaults={'name_publisher': name, 'country_publisher': country or None})
                    if created:
                        count += 1
                        
            elif data_type == 'statuses':
                for row_num, row in enumerate(reader, start=2):
                    name = (row.get('Статус') or row.get('name_status') or '').strip()
                    if not name:
                        continue
                    _, created = Status.objects.get_or_create(name_status=name, defaults={'name_status': name})
                    if created:
                        count += 1
                        
            elif data_type == 'payment_methods':
                for row_num, row in enumerate(reader, start=2):
                    name = (row.get('Способ оплаты') or row.get('name_payment_method') or '').strip()
                    if not name:
                        continue
                    _, created = PaymentMethod.objects.get_or_create(name_payment_method=name, defaults={'name_payment_method': name})
                    if created:
                        count += 1
                        
            else:
                messages.error(request, 'Выберите тип данных для импорта')
                return redirect('admin_import_data')
            
            if count > 0:
                messages.success(request, f'Импортировано записей: {count}')
            if errors:
                msg = '\n'.join(errors[:15])
                if len(errors) > 15:
                    msg += f'\n... и ещё {len(errors) - 15}'
                messages.warning(request, msg)
            return redirect('admin_import_data')
            
        except Exception as e:
            messages.error(request, f'Ошибка импорта: {str(e)}')
    
    sample_data = {
        'products': [['Игра', 'Платформа', 'Издание', 'Цена', 'Остаток', 'Изображение'], ['Cyberpunk 2077', 'PC', 'Deluxe', '2999.99', '50', '']],
        'roles': [['Роль'], ['менеджер'], ['курьер']],
        'genres': [['Жанр', 'Описание'], ['RPG', 'Ролевые игры'], ['Шутер', '']],
        'publishers': [['Издатель', 'Страна'], ['CD Projekt', 'Польша'], ['Valve', 'США']],
        'statuses': [['Статус'], ['В обработке'], ['Доставлен']],
        'payment_methods': [['Способ оплаты'], ['Банковская карта'], ['СБП']],
    }
    context = {
        'user': user,
        'sample_data': sample_data,
        'available_roles': Role.objects.all(),
        'available_games': Game.objects.all()[:10],
        'available_platforms': Platform.objects.all(),
    }
    return render(request, "admin/import_data.html", context)


# ФУНКЦИИ ДЛЯ СБРОСА ПАРОЛЯ ЧЕРЕЗ EMAIL
def forgot_password_email(request):
    """Запрос сброса пароля через email"""
    if request.method == 'POST':
        email = request.POST.get('email')
        
        try:
            user = User.objects.get(email_user=email)
            
            # Генерируем уникальный токен
            token = secrets.token_urlsafe(32)
            
            # Создаем или обновляем токен сброса
            reset_token, created = PasswordResetToken.objects.get_or_create(
                user=user,
                defaults={'token': token}
            )
            if not created:
                reset_token.token = token
                reset_token.is_used = False
                reset_token.created_at = timezone.now()
                reset_token.save()
            
            # Формируем ссылку для сброса
            reset_url = request.build_absolute_uri(
                reverse('reset_password_token', args=[token])
            )
            
            # Отправляем email
            try:
                send_mail(
                    'Сброс пароля GaMPT',
                    f'Для сброса пароля перейдите по ссылке:\n{reset_url}\n\nСсылка действительна 24 часа.',
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                    fail_silently=False,
                    auth_user=settings.EMAIL_HOST_USER or None,
                    auth_password=settings.EMAIL_HOST_PASSWORD or None,
                )
                if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
                    messages.info(request, f'Ссылка выведена в консоль (SMTP не настроен). Ссылка: {reset_url}')
                else:
                    messages.success(request, f'Ссылка отправлена на {email}. Проверьте папку «Спам».')
            except Exception as e:
                messages.error(
                    request,
                    f'Не удалось отправить письмо: {str(e)}. Проверьте .env (EMAIL_HOST_USER, EMAIL_HOST_PASSWORD).'
                )
                messages.info(request, f'Ссылка для входа сейчас: {reset_url}')
            
            return redirect('login')
            
        except User.DoesNotExist:
            messages.error(request, 'Пользователь с таким email не найден!')
    
    return render(request, "auth/forgot_password.html")


def reset_password_token(request, token):
    """Сброс пароля по токену"""
    try:
        reset_token = PasswordResetToken.objects.get(token=token, is_used=False)
        
        if reset_token.is_expired():
            messages.error(request, 'Ссылка для сброса пароля истекла. Запросите новую.')
            return redirect('forgot_password_email')
        
        if request.method == 'POST':
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')
            
            if new_password != confirm_password:
                messages.error(request, 'Пароли не совпадают!')
                return render(request, "auth/reset_password_token.html", {'token': token})
            
            if len(new_password) < 6:
                messages.error(request, 'Пароль должен быть не менее 6 символов!')
                return render(request, "auth/reset_password_token.html", {'token': token})
            
            # Меняем пароль
            user = reset_token.user
            user.password_user = PasswordManager.hash_password(new_password)
            user.save()
            
            # Помечаем токен как использованный
            reset_token.is_used = True
            reset_token.save()
            
            messages.success(request, 'Пароль успешно изменен! Войдите с новым паролем.')
            return redirect('login')
        
        return render(request, "auth/reset_password_token.html", {'token': token})
        
    except PasswordResetToken.DoesNotExist:
        messages.error(request, 'Недействительная ссылка для сброса пароля.')
        return redirect('forgot_password_email')


# АДМИН - УПРАВЛЕНИЕ ВСЕМИ ТАБЛИЦАМИ
from .admin_table_manager import AdminTableManager

def admin_all_tables(request):
    """Просмотр всех таблиц для админа"""
    user = get_current_user(request)
    
    # Получаем метаданные всех таблиц
    tables_metadata = AdminTableManager.get_all_tables()
    
    # Добавляем количество записей для каждой таблицы
    tables_data = []
    for table_meta in tables_metadata:
        try:
            count = table_meta.model_class.objects.count()
            tables_data.append({
                'metadata': table_meta,
                'count': count
            })
        except Exception as e:
            # Если не удается получить количество, ставим 0
            tables_data.append({
                'metadata': table_meta,
                'count': 0
            })
    
    context = {
        'user': user,
        'tables_data': tables_data
    }
    return render(request, "admin/all_tables.html", context)


def admin_table_view(request, table_name):
    """Просмотр конкретной таблицы с пагинацией"""
    from django.core.paginator import Paginator
    user = get_current_user(request)
    
    try:
        table_metadata = AdminTableManager.get_table_metadata(table_name)
        if not table_metadata:
            messages.error(request, f"Таблица {table_name} не найдена")
            return redirect('admin_all_tables')
        
        per_page = int(request.GET.get('per_page', 50))
        if per_page not in (25, 50, 100, 200):
            per_page = 50
        queryset = AdminTableManager.get_table_data(table_name, limit=None)
        paginator = Paginator(queryset, per_page)
        page_num = request.GET.get('page', 1)
        try:
            page = paginator.page(page_num)
        except Exception:
            page = paginator.page(1)
        records = page.object_list
        total_count = paginator.count
        
        context = {
            'user': user,
            'table_metadata': table_metadata,
            'records': records,
            'total_count': total_count,
            'page': page,
            'paginator': paginator,
            'per_page': per_page,
        }
        return render(request, "admin/table_view.html", context)
        
    except Exception as e:
        messages.error(request, f"Ошибка загрузки таблицы: {str(e)}")
        return redirect('admin_all_tables')


def admin_table_add(request, table_name):
    """Добавление записи в таблицу"""
    user = get_current_user(request)
    
    try:
        table_metadata = AdminTableManager.get_table_metadata(table_name)
        if not table_metadata or not table_metadata.can_add:
            messages.error(request, f"Добавление в таблицу {table_name} запрещено")
            return redirect('admin_table_view', table_name=table_name)
        
        if request.method == 'POST':
            # Собираем данные из формы
            data = {}
            for field in table_metadata.fields:
                if field.name in request.POST:
                    value = request.POST.get(field.name)
                    if value:  # Только непустые значения
                        data[field.name] = value
            # Загрузка изображения для Product
            if table_name == 'Product' and request.FILES.get('image'):
                data['image'] = request.FILES['image']
            
            try:
                AdminTableManager.create_record(table_name, data)
                messages.success(request, f"Запись успешно добавлена в таблицу {table_metadata.display_name}")
                return redirect('admin_table_view', table_name=table_name)
            except Exception as e:
                messages.error(request, f"Ошибка создания записи: {str(e)}")
        
        # Получаем связанные объекты для foreign key полей (класс может быть классом или экземпляром)
        related_objects = {}
        for field in table_metadata.fields:
            if field.is_foreign_key and field.related_model is not None:
                model_class = field.related_model if hasattr(field.related_model, 'objects') else getattr(field.related_model, '__class__', field.related_model)
                if hasattr(model_class, 'objects'):
                    related_objects[field.name] = model_class.objects.all()
        
        context = {
            'user': user,
            'table_metadata': table_metadata,
            'related_objects': related_objects
        }
        return render(request, "admin/table_add.html", context)
        
    except Exception as e:
        messages.error(request, f"Ошибка: {str(e)}")
        return redirect('admin_all_tables')


def admin_table_edit(request, table_name, record_id):
    """Редактирование записи в таблице"""
    user = get_current_user(request)
    
    try:
        table_metadata = AdminTableManager.get_table_metadata(table_name)
        if not table_metadata or not table_metadata.can_edit:
            messages.error(request, f"Редактирование в таблице {table_name} запрещено")
            return redirect('admin_table_view', table_name=table_name)
        
        # Получаем запись для редактирования
        pk_field = table_metadata.model_class._meta.pk.name
        record = get_object_or_404(table_metadata.model_class, **{pk_field: record_id})
        
        if request.method == 'POST':
            # Собираем данные из формы (POST + FILES для FileField/ImageField)
            data = {}
            for field in table_metadata.fields:
                if field.name in request.POST:
                    data[field.name] = request.POST.get(field.name)
                if field.field_type in ('FileField', 'ImageField') and request.FILES.get(field.name):
                    data[field.name] = request.FILES[field.name]
            
            try:
                AdminTableManager.update_record(table_name, record_id, data)
                messages.success(request, f"Запись успешно обновлена в таблице {table_metadata.display_name}")
                return redirect('admin_table_view', table_name=table_name)
            except Exception as e:
                messages.error(request, f"Ошибка обновления записи: {str(e)}")
        
        # Получаем связанные объекты для foreign key полей (класс может быть классом или экземпляром)
        related_objects = {}
        for field in table_metadata.fields:
            if field.is_foreign_key and field.related_model is not None:
                model_class = field.related_model if hasattr(field.related_model, 'objects') else getattr(field.related_model, '__class__', field.related_model)
                if hasattr(model_class, 'objects'):
                    related_objects[field.name] = model_class.objects.all()
        
        context = {
            'user': user,
            'table_metadata': table_metadata,
            'record': record,
            'related_objects': related_objects
        }
        return render(request, "admin/table_edit.html", context)
        
    except Exception as e:
        messages.error(request, f"Ошибка: {str(e)}")
        return redirect('admin_table_view', table_name=table_name)


def admin_table_delete(request, table_name, record_id):
    """Удаление записи из таблицы"""
    if request.method == 'POST':
        try:
            table_metadata = AdminTableManager.get_table_metadata(table_name)
            if not table_metadata or not table_metadata.can_delete:
                messages.error(request, f"Удаление из таблицы {table_name} запрещено")
            else:
                try:
                    AdminTableManager.delete_record(table_name, record_id)
                except Exception as e:
                    err_str = str(e)
                    if table_name == 'User' and ('PasswordResetTokens' in err_str or 'не существует' in err_str or 'does not exist' in err_str.lower()):
                        _delete_user_raw(record_id)
                    else:
                        raise
                messages.success(request, f"Запись успешно удалена из таблицы {table_metadata.display_name}")
        except Exception as e:
            messages.error(request, f"Ошибка удаления записи: {str(e)}")
    
    return redirect('admin_table_view', table_name=table_name)


def _delete_user_raw(user_id):
    """Удаление пользователя через raw SQL, если таблица PasswordResetTokens отсутствует."""
    from django.db import connection
    with connection.cursor() as cur:
        cur.execute('DELETE FROM "OrderItems" WHERE "Order_ID" IN (SELECT id_order FROM "Orders" WHERE "User_ID" = %s)', [user_id])
        cur.execute('DELETE FROM "Orders" WHERE "User_ID" = %s', [user_id])
        for table, col in [('UserSettings', 'User_ID'), ('UserActionLog', 'User_ID')]:
            try:
                cur.execute(f'DELETE FROM "{table}" WHERE "{col}" = %s', [user_id])
            except Exception:
                pass
        cur.execute('DELETE FROM "Users" WHERE id_user = %s', [user_id])


def admin_table_bulk_delete(request, table_name):
    """Массовое удаление записей"""
    if request.method == 'POST':
        try:
            raw_ids = request.POST.getlist('selected_records')
            if not raw_ids:
                messages.warning(request, "Не выбрано ни одной записи для удаления")
                return redirect('admin_table_view', table_name=table_name)
            record_ids = []
            pk_field = AdminTableManager.get_table_metadata(table_name).model_class._meta.pk
            for x in raw_ids:
                try:
                    if pk_field.get_internal_type() == 'AutoField' or 'Integer' in pk_field.get_internal_type():
                        record_ids.append(int(x))
                    else:
                        record_ids.append(x)
                except (ValueError, TypeError):
                    continue
            if not record_ids:
                messages.warning(request, "Нет корректных записей для удаления")
                return redirect('admin_table_view', table_name=table_name)
            if table_name == 'User':
                try:
                    deleted_count = AdminTableManager.bulk_delete(table_name, record_ids)
                except Exception as e:
                    if 'PasswordResetTokens' in str(e) or 'не существует' in str(e):
                        deleted_count = 0
                        for uid in record_ids:
                            try:
                                _delete_user_raw(uid)
                                deleted_count += 1
                            except Exception:
                                pass
                    else:
                        raise
            else:
                deleted_count = AdminTableManager.bulk_delete(table_name, record_ids)
            table_metadata = AdminTableManager.get_table_metadata(table_name)
            messages.success(request, f"Удалено {deleted_count} записей из таблицы {table_metadata.display_name}")
        except Exception as e:
            messages.error(request, f"Ошибка массового удаления: {str(e)}")
    page = request.POST.get('page', '1')
    per_page = request.POST.get('per_page', '50')
    from django.urls import reverse
    url = reverse('admin_table_view', kwargs={'table_name': table_name})
    if page or per_page:
        url += '?' + (f'page={page}&per_page={per_page}' if per_page else f'page={page}')
    return redirect(url)


def admin_add_role(request):
    """Добавление роли"""
    if request.method == 'POST':
        name = request.POST.get('name_role')
        if name:
            try:
                Role.objects.create(name_role=name)
                messages.success(request, 'Роль добавлена!')
            except Exception as e:
                messages.error(request, f'Ошибка: {e}')
    return redirect('admin_table_view', table_name='Role')


def admin_delete_role(request, role_id):
    """Удаление роли"""
    if request.method == 'POST':
        try:
            role = Role.objects.get(id_role=role_id)
            role.delete()
            messages.success(request, 'Роль удалена!')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    return redirect('admin_table_view', table_name='Role')


def admin_add_genre(request):
    """Добавление жанра"""
    if request.method == 'POST':
        name = request.POST.get('name_genre')
        description = request.POST.get('description_genre')
        if name:
            try:
                Genre.objects.create(name_genre=name, description_genre=description)
                messages.success(request, 'Жанр добавлен!')
            except Exception as e:
                messages.error(request, f'Ошибка: {e}')
    return redirect('admin_table_view', table_name='Genre')


def admin_delete_genre(request, genre_id):
    """Удаление жанра"""
    if request.method == 'POST':
        try:
            genre = Genre.objects.get(id_genre=genre_id)
            genre.delete()
            messages.success(request, 'Жанр удален!')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    return redirect('admin_table_view', table_name='Genre')


def admin_add_publisher(request):
    """Добавление издателя"""
    if request.method == 'POST':
        name = request.POST.get('name_publisher')
        country = request.POST.get('country_publisher')
        if name:
            try:
                Publisher.objects.create(name_publisher=name, country_publisher=country)
                messages.success(request, 'Издатель добавлен!')
            except Exception as e:
                messages.error(request, f'Ошибка: {e}')
    return redirect('admin_table_view', table_name='Publisher')


def admin_delete_publisher(request, publisher_id):
    """Удаление издателя"""
    if request.method == 'POST':
        try:
            publisher = Publisher.objects.get(id_publisher=publisher_id)
            publisher.delete()
            messages.success(request, 'Издатель удален!')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    return redirect('admin_table_view', table_name='Publisher')


def admin_add_platform(request):
    """Добавление платформы"""
    if request.method == 'POST':
        name = request.POST.get('name_platform')
        manufacture_id = request.POST.get('manufacture_id')
        if name and manufacture_id:
            try:
                Platform.objects.create(name_platform=name, manufacture_id=manufacture_id)
                messages.success(request, 'Платформа добавлена!')
            except Exception as e:
                messages.error(request, f'Ошибка: {e}')
    return redirect('admin_table_view', table_name='Platform')


def admin_delete_platform(request, platform_id):
    """Удаление платформы"""
    if request.method == 'POST':
        try:
            platform = Platform.objects.get(id_platform=platform_id)
            platform.delete()
            messages.success(request, 'Платформа удалена!')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    return redirect('admin_table_view', table_name='Platform')


# FAQ СТРАНИЦА
def faq_view(request):
    """Страница часто задаваемых вопросов"""
    user = get_current_user(request)
    
    # FAQ данные
    faq_data = {
        'general': [
            {
                'question': 'Что такое GaMPT?',
                'answer': 'GaMPT - это современный интернет-магазин компьютерных игр, где вы можете приобрести игры для различных платформ по выгодным ценам.'
            },
            {
                'question': 'Как зарегистрироваться в системе?',
                'answer': 'Нажмите кнопку "Регистрация" на главной странице, заполните все необходимые поля и подтвердите регистрацию. После этого вы сможете войти в систему.'
            },
            {
                'question': 'Забыл пароль, что делать?',
                'answer': 'На странице входа нажмите "Забыли пароль?", введите ваш email и следуйте инструкциям в письме для восстановления пароля.'
            },
            {
                'question': 'Какие горячие клавиши доступны?',
                'answer': 'Alt+H - главная, Alt+P - профиль, Alt+C - корзина, Alt+O - заказы, Alt+F - FAQ, Alt+S - поиск, Esc - назад. Нажмите ⌨️ в меню для подсказки.'
            }
        ],
        'shopping': [
            {
                'question': 'Как добавить товар в корзину?',
                'answer': 'На странице товара нажмите кнопку "Добавить в корзину" и выберите количество. Товар будет добавлен в вашу корзину.'
            },
            {
                'question': 'Как оформить заказ?',
                'answer': 'Перейдите в корзину, проверьте выбранные товары, нажмите "Оформить заказ", выберите способ оплаты и подтвердите заказ.'
            },
            {
                'question': 'Какие способы оплаты доступны?',
                'answer': 'Мы принимаем банковские карты, электронные кошельки и другие популярные способы оплаты. Полный список доступен при оформлении заказа.'
            },
            {
                'question': 'Можно ли отменить заказ?',
                'answer': 'Заказ можно отменить до его обработки. Обратитесь к администратору или поставщику для отмены заказа.'
            }
        ],
        'technical': [
            {
                'question': 'Системные требования для игр',
                'answer': 'Системные требования указаны на странице каждой игры. Убедитесь, что ваш компьютер соответствует минимальным требованиям.'
            },
            {
                'question': 'Как получить игру после покупки?',
                'answer': 'После оплаты заказа вы получите ключ активации или ссылку для скачивания игры на указанный email адрес.'
            },
            {
                'question': 'Проблемы с активацией ключа',
                'answer': 'Убедитесь, что вы используете правильную платформу (Steam, Epic Games, etc.) и регион. При проблемах обратитесь в поддержку.'
            },
            {
                'question': 'Возврат и обмен',
                'answer': 'Цифровые товары возврату не подлежат после получения ключа активации, кроме случаев технических проблем с нашей стороны.'
            }
        ],
        'account': [
            {
                'question': 'Как изменить данные профиля?',
                'answer': 'Перейдите в раздел "Профиль" (Alt+P), внесите необходимые изменения и нажмите "Сохранить".'
            },
            {
                'question': 'Как изменить пароль?',
                'answer': 'В профиле нажмите "Изменить пароль", введите код подтверждения из email и установите новый пароль.'
            },
            {
                'question': 'Безопасность аккаунта',
                'answer': 'Используйте сложный пароль, не передавайте данные третьим лицам. Мы используем современные методы шифрования для защиты ваших данных.'
            },
            {
                'question': 'История заказов',
                'answer': 'Все ваши заказы доступны в разделе "Мои заказы" (Alt+O). Там вы можете отслеживать статус и скачивать чеки.'
            }
        ]
    }
    
    context = {
        'user': user,
        'faq_data': faq_data
    }
    return render(request, "faq.html", context)


# ОБРАТНАЯ СВЯЗЬ
def feedback_view(request):
    """Страница обратной связи — форма для связи с поддержкой."""
    user = get_current_user(request)
    sent = False
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()
        if name and email and message:
            # В реальном проекте: отправка письма или сохранение в БД
            sent = True
        else:
            messages.error(request, 'Заполните имя, email и сообщение.')
    context = {
        'user': user,
        'sent': sent
    }
    return render(request, "feedback.html", context)