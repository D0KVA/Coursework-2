from django.urls import path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from shop import views
from shop.metrics_view import prometheus_metrics_view

urlpatterns = [
    path("", views.login_view, name="login"),
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),

    path("customer/", views.customer_home, name="customer_home"),
    path("customer/catalog/", views.customer_catalog, name="customer_catalog"),
    path("customer/orders/", views.customer_orders, name="customer_orders"),

    path("admin/", views.admin_home, name="admin_home"),
    path("admin/users/", views.admin_users, name="admin_users"),
    path("admin/users/edit/<int:user_id>/", views.admin_edit_user, name="admin_edit_user"),
    path("admin/users/delete/<int:user_id>/", views.admin_delete_user, name="admin_delete_user"),
    path("admin/products/", views.admin_products, name="admin_products"),
    path("admin/products/edit/<int:product_id>/", views.admin_edit_product, name="admin_edit_product"),
    path("admin/products/delete/<int:product_id>/", views.admin_delete_product, name="admin_delete_product"),
    path("admin/logs/", views.admin_logs, name="admin_logs"),
    path("admin/export/users/", views.admin_export_users, name="admin_export_users"),
    path("admin/export/products/", views.admin_export_products, name="admin_export_products"),
    path("admin/export/orders/", views.admin_export_orders, name="admin_export_orders"),
    path("admin/export/roles/", views.admin_export_roles, name="admin_export_roles"),
    path("admin/export/genres/", views.admin_export_genres, name="admin_export_genres"),
    path("admin/export/publishers/", views.admin_export_publishers, name="admin_export_publishers"),
    path("admin/export/statuses/", views.admin_export_statuses, name="admin_export_statuses"),
    path("admin/export/payment-methods/", views.admin_export_payment_methods, name="admin_export_payment_methods"),
    path("admin/import/", views.admin_import_data, name="admin_import_data"),
    path("admin/backup/", views.admin_backup, name="admin_backup"),
    path("admin/backup/download/<str:filename>/", views.admin_backup_download, name="admin_backup_download"),

    path("director/", views.director_home, name="director_home"),
    path("director/reports/", views.director_reports, name="director_reports"),
    path("director/order/<int:order_id>/status/", views.director_change_order_status, name="director_change_order_status"),
    path("director/analytics/", views.director_analytics, name="director_analytics"),
    path("director/analytics/export-csv/", views.director_analytics_export_csv, name="director_analytics_export_csv"),
    path("director/external-api/", views.director_external_api, name="director_external_api"),
    path("director/suppliers/", views.director_suppliers, name="director_suppliers"),
    path("director/suppliers/edit/<int:supplier_id>/", views.director_edit_supplier, name="director_edit_supplier"),
    path("director/suppliers/delete/<int:supplier_id>/", views.director_delete_supplier, name="director_delete_supplier"),

    path("supplier/", views.supplier_home, name="supplier_home"),
    path("supplier/inventory/", views.supplier_inventory, name="supplier_inventory"),
    path("supplier/deliveries/", views.supplier_deliveries, name="supplier_deliveries"),

    path("profile/", views.user_profile, name="user_profile"),
    path("profile/settings/", views.user_settings, name="user_settings"),
    path("profile/change-password/", views.change_password_request, name="change_password_request"),
    path("profile/change-password-direct/", views.change_password_direct, name="change_password_direct"),
    path("profile/change-password/confirm/", views.change_password_confirm, name="change_password_confirm"),

    path("product/<int:product_id>/", views.product_detail, name="product_detail"),
    path("cart/", views.cart_view, name="cart_view"),
    path("cart/add/<int:product_id>/", views.cart_add, name="cart_add"),
    path("cart/remove/<int:product_id>/", views.cart_remove, name="cart_remove"),
    path("cart/update/", views.cart_update, name="cart_update"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/<int:order_id>/receipt/", views.order_receipt, name="order_receipt"),

    path("supplier/add-product/", views.supplier_add_product, name="supplier_add_product"),
    path("supplier/edit-product/<int:product_id>/", views.supplier_edit_product, name="supplier_edit_product"),

    path("forgot-password/", views.forgot_password, name="forgot_password"),
    path("reset-password/confirm/", views.reset_password_confirm, name="reset_password_confirm"),
    
    # Новые маршруты для сброса пароля через email
    path("forgot-password-email/", views.forgot_password_email, name="forgot_password_email"),
    path("reset-password/<str:token>/", views.reset_password_token, name="reset_password_token"),
    
    # Новые маршруты для управления всеми таблицами админом
    path("admin/all-tables/", views.admin_all_tables, name="admin_all_tables"),
    path("admin/table/<str:table_name>/", views.admin_table_view, name="admin_table_view"),
    path("admin/table/<str:table_name>/add/", views.admin_table_add, name="admin_table_add"),
    path("admin/table/<str:table_name>/edit/<int:record_id>/", views.admin_table_edit, name="admin_table_edit"),
    path("admin/table/<str:table_name>/delete/<int:record_id>/", views.admin_table_delete, name="admin_table_delete"),
    path("admin/table/<str:table_name>/bulk-delete/", views.admin_table_bulk_delete, name="admin_table_bulk_delete"),
    
    # Старые маршруты для совместимости
    path("admin/roles/add/", views.admin_add_role, name="admin_add_role"),
    path("admin/roles/delete/<int:role_id>/", views.admin_delete_role, name="admin_delete_role"),
    path("admin/genres/add/", views.admin_add_genre, name="admin_add_genre"),
    path("admin/genres/delete/<int:genre_id>/", views.admin_delete_genre, name="admin_delete_genre"),
    path("admin/publishers/add/", views.admin_add_publisher, name="admin_add_publisher"),
    path("admin/publishers/delete/<int:publisher_id>/", views.admin_delete_publisher, name="admin_delete_publisher"),
    path("admin/platforms/add/", views.admin_add_platform, name="admin_add_platform"),
    path("admin/platforms/delete/<int:platform_id>/", views.admin_delete_platform, name="admin_delete_platform"),

    path('api/', include('api_shop.urls')),
    path('api-auth/', include('rest_framework.urls')),
    path('django-admin/', admin.site.urls),  # Стандартная админка Django (логин: createsuperuser)

    path('prometheus/', include('django_prometheus.urls')),
    path('metrics/', prometheus_metrics_view, name='prometheus_metrics'),

    path('access-denied/', 
         TemplateView.as_view(template_name="errors/access_denied.html"), 
         name='access_denied'),
    
    # FAQ страница
    path('faq/', views.faq_view, name='faq'),
    # Обратная связь
    path('feedback/', views.feedback_view, name='feedback'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
