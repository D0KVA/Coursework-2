from django.contrib import admin
from django.utils.safestring import mark_safe
from .models import (
    Role, User, PaymentMethod, Status, UniqueNumber, Order, Publisher, 
    Game, Genre, GameGenre, Manufacture, Platform, Product, OrderItem, 
    ProductChangesLog, PasswordResetToken, UserSettings, UserActionLog
)

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('id_role', 'name_role')
    search_fields = ('name_role',)

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id_user', 'first_name_user', 'last_name_user', 'email_user', 'phone_user', 'role')
    list_filter = ('role',)
    search_fields = ('first_name_user', 'last_name_user', 'email_user')

@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ('id_payment_method', 'name_payment_method')

@admin.register(Status)
class StatusAdmin(admin.ModelAdmin):
    list_display = ('id_status', 'name_status')

@admin.register(UniqueNumber)
class UniqueNumberAdmin(admin.ModelAdmin):
    list_display = ('id_unique_number', 'name_unique_number')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id_order', 'user', 'order_date', 'payment_method', 'status')
    list_filter = ('order_date', 'payment_method', 'status')
    search_fields = ('user__first_name_user', 'user__last_name_user')

@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ('id_publisher', 'name_publisher', 'country_publisher')
    search_fields = ('name_publisher', 'country_publisher')

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('id_game', 'name_game', 'create_date', 'publisher')
    list_filter = ('create_date', 'publisher')
    search_fields = ('name_game',)

@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ('id_genre', 'name_genre')
    search_fields = ('name_genre',)

@admin.register(GameGenre)
class GameGenreAdmin(admin.ModelAdmin):
    list_display = ('id_game_genre', 'game', 'genre')
    list_filter = ('genre',)

@admin.register(Manufacture)
class ManufactureAdmin(admin.ModelAdmin):
    list_display = ('id_manufacture', 'name_manufacture')
    search_fields = ('name_manufacture',)

@admin.register(Platform)
class PlatformAdmin(admin.ModelAdmin):
    list_display = ('id_platform', 'name_platform', 'manufacture')
    list_filter = ('manufacture',)
    search_fields = ('name_platform',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id_product', 'game', 'platform', 'edition_product', 'price_product', 'count_product', 'image_preview')
    list_filter = ('platform', 'game__publisher')
    search_fields = ('game__name_game', 'platform__name_platform')
    readonly_fields = ('image_preview_large',)

    def image_preview(self, obj):
        url = obj.get_image_url() if obj else None
        if url:
            return mark_safe(f'<img src="{url}" width="50" height="50" style="object-fit: cover;" />')
        return "Нет изображения"
    image_preview.short_description = "Превью"

    def image_preview_large(self, obj):
        url = obj.get_image_url() if obj else None
        if url:
            return mark_safe(f'<img src="{url}" width="200" height="200" style="object-fit: cover;" />')
        return "Нет изображения"
    image_preview_large.short_description = "Изображение"

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('id_order_item', 'order', 'product', 'quantity_order_item', 'price_order_item')
    list_filter = ('order__order_date',)

@admin.register(ProductChangesLog)
class ProductChangesLogAdmin(admin.ModelAdmin):
    list_display = ('id_log', 'product', 'change_type', 'changed_at')
    list_filter = ('change_type', 'changed_at')
    readonly_fields = ('changed_at',)

@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    list_display = ('user', 'token', 'created_at', 'is_used')
    list_filter = ('is_used', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(UserSettings)
class UserSettingsAdmin(admin.ModelAdmin):
    list_display = ('user', 'theme', 'date_format', 'number_format', 'page_size')
    search_fields = ('user__email_user',)


@admin.register(UserActionLog)
class UserActionLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'created_at', 'ip_address')
    list_filter = ('action', 'created_at')
    search_fields = ('action', 'details')
    readonly_fields = ('created_at',)
