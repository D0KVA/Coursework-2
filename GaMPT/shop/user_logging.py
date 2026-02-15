"""
Логирование действий пользователей для соответствия требованиям проекта.
Если таблица UserActionLog ещё не создана (миграции не применены), запись пропускается без ошибки.
"""
import json


def log_user_action(user, action: str, details=None, request=None):
    """Записать действие пользователя в лог. Не падает, если таблицы нет."""
    try:
        from .models import UserActionLog
    except ImportError:
        return
    if details is not None and not isinstance(details, str):
        details = json.dumps(details, ensure_ascii=False, default=str)
    ip = None
    if request:
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if xff:
            ip = xff.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
    try:
        UserActionLog.objects.create(
            user=user,
            action=action,
            details=details or '',
            ip_address=ip
        )
    except Exception:
        # Таблица может отсутствовать до применения миграций
        pass
