from django.apps import apps
from django.db import models
from django.core.exceptions import ValidationError
from typing import Dict, List, Any, Optional, Type
from dataclasses import dataclass


def _safe_model_name(model_class_or_instance):
    """Имя модели из класса или экземпляра (издатель и др. могут приходить по-разному)."""
    if not model_class_or_instance:
        return ""
    if hasattr(model_class_or_instance, '__name__'):
        return model_class_or_instance.__name__
    return getattr(model_class_or_instance, '__class__', type(model_class_or_instance)).__name__


def _get_related_model_class(related_model):
    """Получить класс связанной модели (на вход может быть класс или экземпляр)."""
    if not related_model:
        return None
    if hasattr(related_model, 'objects'):
        return related_model
    return getattr(related_model, '__class__', type(related_model))


def _resolve_fk_value(related_model, value):
    """
    Преобразовать значение FK (id или строка с id) в экземпляр модели.
    Django требует для ForeignKey именно экземпляр, не id.
    """
    if value is None or value == '':
        return None
    if hasattr(value, 'pk'):
        return value  # уже экземпляр
    try:
        pk = int(value) if not isinstance(value, int) else value
    except (TypeError, ValueError):
        return None
    model_class = _get_related_model_class(related_model)
    if not model_class or not hasattr(model_class, 'objects'):
        return None
    try:
        return model_class.objects.get(pk=pk)
    except (model_class.DoesNotExist, ValueError):
        return None


@dataclass
class FieldMetadata:
    """Метаданные поля модели"""
    name: str
    field_type: str
    display_name: str
    is_required: bool
    is_foreign_key: bool
    related_model: Optional[Type[models.Model]] = None
    related_model_name: str = ""  # имя связанной модели для шаблона (всегда строка)
    choices: Optional[List[tuple]] = None


@dataclass
class TableMetadata:
    """Метаданные таблицы"""
    name: str
    model_class: Type[models.Model]
    display_name: str
    icon: str
    fields: List[FieldMetadata]
    pk_name: str = ""  # имя поля первичного ключа (для шаблонов, без _meta)
    can_add: bool = True
    can_edit: bool = True
    can_delete: bool = True


class AdminTableManager:
    """Универсальный менеджер для работы с таблицами админки"""
    
    # Конфигурация таблиц с иконками и настройками
    TABLE_CONFIG = {
        'User': {
            'display_name': 'Пользователи',
            'icon': '👥',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'Role': {
            'display_name': 'Роли',
            'icon': '🔐',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'Product': {
            'display_name': 'Товары',
            'icon': '🎮',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'Game': {
            'display_name': 'Игры',
            'icon': '🕹️',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'Genre': {
            'display_name': 'Жанры',
            'icon': '🎭',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'GameGenre': {
            'display_name': 'Игры-Жанры',
            'icon': '🔗',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'Platform': {
            'display_name': 'Платформы',
            'icon': '💻',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'Manufacture': {
            'display_name': 'Производители',
            'icon': '🏭',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'Publisher': {
            'display_name': 'Издатели',
            'icon': '🏢',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'Order': {
            'display_name': 'Заказы',
            'icon': '📦',
            'can_add': True,
            'can_edit': True,
            'can_delete': False  # Заказы лучше не удалять
        },
        'OrderItem': {
            'display_name': 'Элементы заказов',
            'icon': '📋',
            'can_add': False,  # Создаются автоматически
            'can_edit': True,
            'can_delete': True
        },
        'Status': {
            'display_name': 'Статусы',
            'icon': '📊',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'PaymentMethod': {
            'display_name': 'Способы оплаты',
            'icon': '💳',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'UniqueNumber': {
            'display_name': 'Уникальные номера',
            'icon': '🔢',
            'can_add': False,  # Создаются автоматически
            'can_edit': False,
            'can_delete': False
        },
        'ProductChangesLog': {
            'display_name': 'Логи изменений',
            'icon': '📝',
            'can_add': False,  # Создаются автоматически
            'can_edit': False,
            'can_delete': True
        },
        'PasswordResetToken': {
            'display_name': 'Токены сброса паролей',
            'icon': '🔑',
            'can_add': False,
            'can_edit': False,
            'can_delete': True
        },
        'UserSettings': {
            'display_name': 'Настройки пользователей',
            'icon': '⚙️',
            'can_add': True,
            'can_edit': True,
            'can_delete': True
        },
        'UserActionLog': {
            'display_name': 'Лог действий пользователей',
            'icon': '📋',
            'can_add': False,
            'can_edit': False,
            'can_delete': True
        }
    }
    
    # Поля, которые нужно скрыть при отображении
    HIDDEN_FIELDS = {
        'User': ['password_user'],  # Пароли не показываем
        'PasswordResetToken': ['token']  # Токены не показываем
    }
    
    # Поля только для чтения
    READONLY_FIELDS = {
        'User': ['id_user'],
        'Order': ['id_order', 'order_date'],
        'ProductChangesLog': ['id_log', 'changed_at'],
        'PasswordResetToken': ['created_at', 'is_used']
    }
    
    @classmethod
    def get_all_tables(cls) -> List[TableMetadata]:
        """Получить метаданные всех таблиц"""
        tables = []
        
        # Получаем все модели из приложения shop
        shop_models = apps.get_app_config('shop').get_models()
        
        for model in shop_models:
            model_name = model.__name__
            
            # Пропускаем модели, которые не нужно показывать в админке
            if model_name in ['Cart']:  # Cart не является моделью БД
                continue
            
            config = cls.TABLE_CONFIG.get(model_name, {
                'display_name': model_name,
                'icon': '📄',
                'can_add': True,
                'can_edit': True,
                'can_delete': True
            })
            
            fields = cls._get_model_fields(model)
            pk_name = model._meta.pk.name

            table_metadata = TableMetadata(
                name=model_name,
                model_class=model,
                display_name=config['display_name'],
                icon=config['icon'],
                fields=fields,
                pk_name=pk_name,
                can_add=config['can_add'],
                can_edit=config['can_edit'],
                can_delete=config['can_delete']
            )
            
            tables.append(table_metadata)
        
        # Сортируем по имени для удобства
        return sorted(tables, key=lambda x: x.display_name)
    
    @classmethod
    def get_table_metadata(cls, table_name: str) -> Optional[TableMetadata]:
        """Получить метаданные конкретной таблицы"""
        all_tables = cls.get_all_tables()
        for table in all_tables:
            if table.name == table_name:
                return table
        return None
    
    @classmethod
    def get_table_data(cls, table_name: str, limit: int = None) -> models.QuerySet:
        """Получить данные таблицы"""
        table_metadata = cls.get_table_metadata(table_name)
        if not table_metadata:
            raise ValueError(f"Таблица {table_name} не найдена")
        
        queryset = table_metadata.model_class.objects.all()
        
        # Оптимизируем запросы для связанных полей
        foreign_key_fields = [
            field.name for field in table_metadata.fields 
            if field.is_foreign_key
        ]
        
        if foreign_key_fields:
            queryset = queryset.select_related(*foreign_key_fields)
        
        if limit:
            queryset = queryset[:limit]
        
        return queryset
    
    @classmethod
    def create_record(cls, table_name: str, data: Dict[str, Any]) -> models.Model:
        """Создать новую запись. FK передаются как id — преобразуются в экземпляры моделей."""
        table_metadata = cls.get_table_metadata(table_name)
        if not table_metadata:
            raise ValueError(f"Таблица {table_name} не найдена")
        
        if not table_metadata.can_add:
            raise ValueError(f"Создание записей в таблице {table_name} запрещено")
        
        model = table_metadata.model_class
        pk_name = getattr(table_metadata.model_class._meta.pk, 'name', None) or table_metadata.pk_name
        cleaned_data = {}
        for field in table_metadata.fields:
            if field.name not in data or field.name == pk_name:
                continue
            value = data[field.name]
            if value is None or value == '':
                if not field.is_required:
                    cleaned_data[field.name] = None
                continue
            if field.is_foreign_key and field.related_model is not None:
                instance = _resolve_fk_value(field.related_model, value)
                if instance is None and field.is_required:
                    raise ValidationError(f"Поле {field.display_name}: неверный или отсутствующий объект")
                cleaned_data[field.name] = instance
            elif hasattr(value, 'read') and callable(value.read):
                cleaned_data[field.name] = value
            else:
                cleaned_data[field.name] = value
        
        try:
            record = model.objects.create(**cleaned_data)
            return record
        except Exception as e:
            raise ValidationError(f"Ошибка создания записи: {str(e)}")
    
    @classmethod
    def update_record(cls, table_name: str, record_id: Any, data: Dict[str, Any]) -> models.Model:
        """Обновить запись. FK в data приходят как id — преобразуются в экземпляры моделей."""
        table_metadata = cls.get_table_metadata(table_name)
        if not table_metadata:
            raise ValueError(f"Таблица {table_name} не найдена")
        
        if not table_metadata.can_edit:
            raise ValueError(f"Редактирование записей в таблице {table_name} запрещено")
        
        model_name = table_metadata.model_class.__name__
        readonly = set(cls.READONLY_FIELDS.get(model_name, []))
        
        try:
            pk_field = table_metadata.model_class._meta.pk.name
            record = table_metadata.model_class.objects.get(**{pk_field: record_id})
            
            fields_by_name = {f.name: f for f in table_metadata.fields}
            for field_name, value in data.items():
                if field_name in readonly or not hasattr(record, field_name):
                    continue
                field_meta = fields_by_name.get(field_name)
                if value is None or value == '':
                    if not (field_meta and field_meta.is_required):
                        setattr(record, field_name, None)
                elif field_meta and field_meta.is_foreign_key and field_meta.related_model is not None:
                    instance = _resolve_fk_value(field_meta.related_model, value)
                    setattr(record, field_name, instance)
                elif hasattr(value, 'read') and callable(value.read):
                    setattr(record, field_name, value)
                else:
                    setattr(record, field_name, value)
            
            record.save()
            return record
        except table_metadata.model_class.DoesNotExist:
            raise ValueError(f"Запись с ID {record_id} не найдена")
        except Exception as e:
            raise ValidationError(f"Ошибка обновления записи: {str(e)}")
    
    @classmethod
    def delete_record(cls, table_name: str, record_id: int) -> bool:
        """Удалить запись"""
        table_metadata = cls.get_table_metadata(table_name)
        if not table_metadata:
            raise ValueError(f"Таблица {table_name} не найдена")
        
        if not table_metadata.can_delete:
            raise ValueError(f"Удаление записей из таблицы {table_name} запрещено")
        
        try:
            pk_field = table_metadata.model_class._meta.pk.name
            record = table_metadata.model_class.objects.get(**{pk_field: record_id})
            record.delete()
            return True
        except table_metadata.model_class.DoesNotExist:
            raise ValueError(f"Запись с ID {record_id} не найдена")
        except Exception as e:
            raise ValidationError(f"Ошибка удаления записи: {str(e)}")
    
    @classmethod
    def bulk_delete(cls, table_name: str, record_ids: List[int]) -> int:
        """Массовое удаление записей"""
        table_metadata = cls.get_table_metadata(table_name)
        if not table_metadata:
            raise ValueError(f"Таблица {table_name} не найдена")
        
        if not table_metadata.can_delete:
            raise ValueError(f"Удаление записей из таблицы {table_name} запрещено")
        
        try:
            pk_field = table_metadata.model_class._meta.pk.name
            deleted_count, _ = table_metadata.model_class.objects.filter(
                **{f"{pk_field}__in": record_ids}
            ).delete()
            return deleted_count
        except Exception as e:
            raise ValidationError(f"Ошибка массового удаления: {str(e)}")
    
    @classmethod
    def _get_model_fields(cls, model: Type[models.Model]) -> List[FieldMetadata]:
        """Получить метаданные полей модели"""
        fields = []
        model_name = model.__name__
        hidden_fields = cls.HIDDEN_FIELDS.get(model_name, [])
        
        for field in model._meta.fields:
            # Пропускаем скрытые поля
            if field.name in hidden_fields:
                continue
            
            field_type = field.__class__.__name__
            is_foreign_key = isinstance(field, models.ForeignKey)
            
            # Определяем отображаемое имя поля
            display_name = field.verbose_name if hasattr(field, 'verbose_name') and field.verbose_name else field.name
            
            # Получаем choices если есть
            choices = field.choices if hasattr(field, 'choices') and field.choices else None
            
            related_model = field.related_model if is_foreign_key else None
            related_model_name = _safe_model_name(related_model) if related_model is not None else ""
            
            field_metadata = FieldMetadata(
                name=field.name,
                field_type=field_type,
                display_name=display_name,
                is_required=not field.null and not field.blank,
                is_foreign_key=is_foreign_key,
                related_model=related_model,
                related_model_name=related_model_name,
                choices=choices
            )
            
            fields.append(field_metadata)
        
        return fields
    
    @classmethod
    def get_record_display_value(cls, record: models.Model, field_name: str) -> str:
        """Получить отображаемое значение поля записи"""
        try:
            value = getattr(record, field_name)
            
            if value is None:
                return "-"
            
            # Для foreign key показываем строковое представление связанного объекта
            field = record._meta.get_field(field_name)
            if isinstance(field, models.ForeignKey) and value:
                return str(value)
            
            # Для булевых полей
            if isinstance(value, bool):
                return "Да" if value else "Нет"
            
            # Для дат
            if hasattr(value, 'strftime'):
                return value.strftime('%d.%m.%Y %H:%M' if hasattr(value, 'hour') else '%d.%m.%Y')
            
            return str(value)
        except Exception:
            return "-"