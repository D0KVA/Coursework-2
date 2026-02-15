from django.shortcuts import redirect
from django.urls import resolve, reverse
from django.utils.deprecation import MiddlewareMixin


# Страницы, доступные без авторизации
PUBLIC_URL_NAMES = {
    'login',
    'register',
    'logout',
    'forgot_password',
    'forgot_password_email',
    'reset_password_confirm',
    'reset_password_token',
    'access_denied',
    'faq',
    'feedback',
}


class LoginRequiredMiddleware:
    """Перенаправляет неавторизованных пользователей на страницу входа."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (request.path.startswith('/static/') or request.path.startswith('/media/') 
                or request.path.startswith('/metrics') or request.path.startswith('/prometheus/')
                or request.path.startswith('/api/') or request.path.startswith('/django-admin/')):
            return self.get_response(request)
        try:
            url_name = resolve(request.path).url_name
        except Exception:
            return self.get_response(request)
        if url_name in PUBLIC_URL_NAMES:
            return self.get_response(request)
        if not request.session.get('user_id'):
            login_url = reverse('login')
            next_url = request.get_full_path()
            return redirect(f'{login_url}?next={next_url}')
        return self.get_response(request)


class RoleRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user_id = request.session.get('user_id')
        
        if user_id:
            role = request.session.get('role', 'покупатель')
            
            admin_urls = ['admin_home', 'admin_users', 'admin_products', 'admin_logs', 
                         'admin_edit_user', 'admin_delete_user', 'admin_edit_product', 'admin_delete_product',
                         'admin_export_users', 'admin_export_products', 'admin_export_orders',
                         'admin_export_roles', 'admin_export_genres', 'admin_export_publishers',
                         'admin_export_statuses', 'admin_export_payment_methods',
                         'admin_import_data', 'admin_backup', 'admin_backup_download',
                         'admin_all_tables', 'admin_table_view', 'admin_table_add', 'admin_table_edit', 
                         'admin_table_delete', 'admin_table_bulk_delete',
                         'admin_add_role', 'admin_delete_role', 'admin_add_genre', 'admin_delete_genre',
                         'admin_add_publisher', 'admin_delete_publisher', 'admin_add_platform', 'admin_delete_platform']
            director_urls = ['director_home', 'director_reports', 'director_analytics', 'director_analytics_export_csv',
                           'director_suppliers', 'director_edit_supplier', 'director_delete_supplier', 'director_external_api',
                           'director_change_order_status']
            supplier_urls = ['supplier_home', 'supplier_inventory', 'supplier_deliveries', 'supplier_add_product', 'supplier_edit_product']
            customer_urls = ['customer_home', 'customer_catalog', 'customer_orders', 'product_detail', 'cart_view', 'cart_add', 'cart_remove', 'cart_update', 'checkout', 'order_receipt']
            profile_urls = ['user_profile', 'change_password_request', 'change_password_confirm', 'change_password_direct', 'user_settings']
            
            try:
                resolved = resolve(request.path).url_name
            except:
                return self.get_response(request)
            
            if resolved in profile_urls:
                return self.get_response(request)
            
            if resolved in admin_urls and role != 'админ':
                return redirect('access_denied')
            
            if resolved in director_urls and role != 'директор':
                return redirect('access_denied')
            
            if resolved in supplier_urls and role != 'поставщик':
                return redirect('access_denied')
            
            if resolved in customer_urls and role not in ['покупатель', 'user']:
                return redirect('access_denied')

        return self.get_response(request)


class AdminPanelProtectionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith('/admin/'):
            role = request.session.get('role')
            if role != 'админ':
                return redirect('access_denied')
        
        return self.get_response(request)