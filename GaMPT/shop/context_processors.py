"""Context processor: текущий пользователь и тема для всех шаблонов."""
from .models import User, UserSettings


def current_user(request):
    """Добавляет user и user_theme в контекст шаблона."""
    user_id = request.session.get('user_id')
    user = User.objects.filter(id_user=user_id).select_related('role').first() if user_id else None
    theme = 'dark'
    if user:
        try:
            settings_obj = UserSettings.objects.filter(user=user).first()
            if settings_obj and getattr(settings_obj, 'theme', None):
                theme = settings_obj.theme
        except Exception:
            pass
    return {
        'user': user,
        'user_theme': theme,
    }
