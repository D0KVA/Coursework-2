from django import template
from ..admin_table_manager import AdminTableManager

register = template.Library()

@register.filter
def get_display_value(record, field_name):
    """Получить отображаемое значение поля записи"""
    return AdminTableManager.get_record_display_value(record, field_name)

@register.filter
def get_field_value(record, field_name):
    """Получить сырое значение поля записи"""
    try:
        return getattr(record, field_name)
    except AttributeError:
        return None

@register.filter
def get_item(dictionary, key):
    """Получить элемент из словаря по ключу"""
    return dictionary.get(key)

@register.filter
def get_model_name(model_class_or_instance):
    """Получить имя модели (принимает класс или экземпляр)"""
    if not model_class_or_instance:
        return ""
    if hasattr(model_class_or_instance, '__name__'):
        return model_class_or_instance.__name__
    return getattr(model_class_or_instance, '__class__', type(model_class_or_instance)).__name__


@register.filter
def file_url(file_obj):
    """Для ImageField/FileField возвращает URL файла для отображения в img."""
    if file_obj and hasattr(file_obj, 'url'):
        return file_obj.url
    return None