from django.db import models


class Role(models.Model):
    id_role = models.AutoField(primary_key=True)
    name_role = models.CharField(max_length=15, unique=True)

    class Meta:
        db_table = 'Roles'

    def __str__(self):
        return self.name_role


class User(models.Model):
    id_user = models.AutoField(primary_key=True)
    first_name_user = models.CharField(max_length=20)
    last_name_user = models.CharField(max_length=30)
    middle_name_user = models.CharField(max_length=30, blank=True, null=True)
    email_user = models.EmailField(max_length=40, unique=True)
    phone_user = models.CharField(max_length=11, unique=True)
    password_user = models.CharField(max_length=64)
    role = models.ForeignKey(Role, on_delete=models.CASCADE, db_column='Role_ID', null=True, blank=True)

    class Meta:
        db_table = 'Users'

    def __str__(self):
        return f"{self.first_name_user} {self.last_name_user}"


class PaymentMethod(models.Model):
    id_payment_method = models.AutoField(primary_key=True)
    name_payment_method = models.CharField(max_length=35)

    class Meta:
        db_table = 'PaymentMethods'

    def __str__(self):
        return self.name_payment_method


class Status(models.Model):
    id_status = models.AutoField(primary_key=True)
    name_status = models.CharField(max_length=15)

    class Meta:
        db_table = 'Statuses'

    def __str__(self):
        return self.name_status


class UniqueNumber(models.Model):
    id_unique_number = models.AutoField(primary_key=True)
    name_unique_number = models.IntegerField(unique=True)

    class Meta:
        db_table = 'UniqueNumbers'

    def __str__(self):
        return str(self.name_unique_number)


class Order(models.Model):
    id_order = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_column='User_ID')
    order_date = models.DateField()
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.CASCADE, db_column='PaymentMethod_ID')
    status = models.ForeignKey(Status, on_delete=models.CASCADE, db_column='Status_ID')
    unique_number = models.OneToOneField(UniqueNumber, on_delete=models.CASCADE, db_column='UniqueNumber_ID')

    class Meta:
        db_table = 'Orders'

    def __str__(self):
        return f"Order #{self.id_order} ({self.user})"

    @property
    def items(self):
        """Список позиций заказа (для шаблонов)."""
        return self.orderitem.select_related('product__game', 'product__platform').all()

    @property
    def total_amount(self):
        """Сумма заказа по позициям."""
        from django.db.models import Sum
        return self.orderitem.aggregate(s=Sum('price_order_item'))['s'] or 0


class Publisher(models.Model):
    id_publisher = models.AutoField(primary_key=True)
    name_publisher = models.CharField(max_length=45, unique=True)
    country_publisher = models.CharField(max_length=30, blank=True, null=True)

    class Meta:
        db_table = 'Publishers'

    def __str__(self):
        return self.name_publisher


class Game(models.Model):
    id_game = models.AutoField(primary_key=True)
    name_game = models.CharField(max_length=40, unique=True)
    create_date = models.DateField()
    publisher = models.ForeignKey(Publisher, on_delete=models.CASCADE, db_column='Publisher_ID')
    description_game = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'Games'

    def __str__(self):
        return self.name_game


class Genre(models.Model):
    id_genre = models.AutoField(primary_key=True)
    name_genre = models.CharField(max_length=28, unique=True)
    description_genre = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'Genres'

    def __str__(self):
        return self.name_genre


class GameGenre(models.Model):
    id_game_genre = models.AutoField(primary_key=True)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, db_column='Game_ID')
    genre = models.ForeignKey(Genre, on_delete=models.CASCADE, db_column='Genre_ID')

    class Meta:
        db_table = 'GameGenres'

    def __str__(self):
        return f"{self.game} - {self.genre}"


class Manufacture(models.Model):
    id_manufacture = models.AutoField(primary_key=True)
    name_manufacture = models.CharField(max_length=25, unique=True)

    class Meta:
        db_table = 'Manufacture'

    def __str__(self):
        return self.name_manufacture


class Platform(models.Model):
    id_platform = models.AutoField(primary_key=True)
    name_platform = models.CharField(max_length=25, unique=True)
    manufacture = models.ForeignKey(Manufacture, on_delete=models.CASCADE, db_column='Manufacture_ID')

    class Meta:
        db_table = 'Platforms'

    def __str__(self):
        return self.name_platform


def product_image_path(instance, filename):
    """Путь для загрузки изображений товаров."""
    import uuid
    ext = filename.rsplit('.', 1)[-1] if '.' in filename else 'jpg'
    return f"products/{uuid.uuid4().hex[:12]}.{ext}"


class Product(models.Model):
    id_product = models.AutoField(primary_key=True)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, db_column='Game_ID')
    platform = models.ForeignKey(Platform, on_delete=models.CASCADE, db_column='Platform_ID')
    edition_product = models.CharField(max_length=30, blank=True, null=True)
    price_product = models.DecimalField(max_digits=10, decimal_places=2)
    count_product = models.IntegerField()
    image_url = models.URLField(max_length=500, blank=True, null=True, verbose_name="Ссылка на изображение")
    image = models.FileField(upload_to=product_image_path, blank=True, null=True, verbose_name="Изображение товара")

    class Meta:
        db_table = 'Products'

    def get_image_url(self):
        """Возвращает URL изображения: загруженный файл или ссылка."""
        if self.image:
            return self.image.url
        return self.image_url

    def __str__(self):
        return f"{self.game} ({self.platform})"


class OrderItem(models.Model):
    id_order_item = models.AutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, db_column='Order_ID', related_name='orderitem')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, db_column='Product_ID')
    quantity_order_item = models.IntegerField()
    price_order_item = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'OrderItems'

    def __str__(self):
        return f"{self.product} x {self.quantity_order_item}"

    @property
    def quantity(self):
        return self.quantity_order_item

    @property
    def price(self):
        return self.price_order_item


class ProductChangesLog(models.Model):
    id_log = models.AutoField(primary_key=True)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, db_column='ProductID')
    change_type = models.CharField(max_length=10)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ProductChangesLog'

    def __str__(self):
        return f"{self.change_type} - {self.product}"


class PasswordResetToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    token = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'PasswordResetTokens'
    
    def is_expired(self):
        from django.utils import timezone
        from datetime import timedelta
        return timezone.now() > self.created_at + timedelta(hours=24)


class UserSettings(models.Model):
    """Настройки пользователя: тема, формат даты/чисел, размер страницы, сохранённые фильтры"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, db_column='User_ID')
    theme = models.CharField(max_length=20, default='dark', choices=[
        ('dark', 'Тёмная'),
        ('light', 'Светлая'),
        ('system', 'Системная'),
    ])
    date_format = models.CharField(max_length=30, default='d.m.Y')  # d.m.Y, Y-m-d, etc.
    number_format = models.CharField(max_length=20, default='1.2')  # decimal places, thousand sep
    page_size = models.PositiveIntegerField(default=20)  # записей на странице
    saved_filters = models.JSONField(default=dict, blank=True)  # {"catalog": {"genre": 1}, ...}
    
    class Meta:
        db_table = 'UserSettings'
    
    def __str__(self):
        return f"Настройки пользователя {self.user_id}"


class UserActionLog(models.Model):
    """Логирование действий пользователей"""
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, db_column='User_ID')
    action = models.CharField(max_length=50)  # login, logout, order_create, product_edit, ...
    details = models.TextField(blank=True, null=True)  # JSON или текст
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'UserActionLog'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.action} at {self.created_at}"

class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get('cart')
        if not cart:
            cart = self.session['cart'] = {}
        self.cart = cart
    
    def add(self, product, quantity=1):
        product_id = str(product.id_product)
        if product_id not in self.cart:
            self.cart[product_id] = {
                'quantity': 0,
                'price': str(product.price_product)
            }
        self.cart[product_id]['quantity'] += quantity
        self.save()
    
    def remove(self, product_id):
        product_id = str(product_id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()
    
    def update_quantity(self, product_id, quantity):
        product_id = str(product_id)
        if product_id in self.cart:
            self.cart[product_id]['quantity'] = quantity
            self.save()
    
    def clear(self):
        self.session['cart'] = {}
        self.save()
    
    def save(self):
        self.session.modified = True
    
    def get_total_price(self):
        from decimal import Decimal
        return sum(Decimal(item['price']) * item['quantity'] for item in self.cart.values())
    
    def get_items(self):
        try:
            product_ids = [int(k) for k in self.cart.keys() if str(k).isdigit()]
        except (ValueError, TypeError):
            product_ids = []
        if not product_ids:
            return []
        products = Product.objects.filter(id_product__in=product_ids)
        items = []
        for product in products:
            item = self.cart[str(product.id_product)]
            items.append({
                'product': product,
                'quantity': item['quantity'],
                'total_price': product.price_product * item['quantity']
            })
        return items
    
    def __len__(self):
        return sum(item['quantity'] for item in self.cart.values())
