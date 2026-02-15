import hashlib
import secrets
import string
from typing import Optional


class PasswordManager:
    """Класс для управления паролями с улучшенной безопасностью"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """
        Хеширует пароль с использованием SHA-256
        
        Args:
            password: Пароль в открытом виде
            
        Returns:
            Хешированный пароль
        """
        if not password:
            raise ValueError("Пароль не может быть пустым")
        
        return hashlib.sha256(password.encode('utf-8')).hexdigest()
    
    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        """
        Проверяет соответствие пароля его хешу.
        Если в БД сохранён не хеш (64 hex-символа), а открытый пароль — сравнивает напрямую
        (для пользователей, созданных через импорт).
        """
        if not hashed_password:
            return False
        pwd = password if isinstance(password, str) else ''
        if not pwd:
            return False
        stored = (hashed_password or '').strip()
        # Обычный хеш SHA-256: 64 символа, только 0-9a-f
        if len(stored) == 64 and all(c in '0123456789abcdef' for c in stored.lower()):
            return PasswordManager.hash_password(pwd) == stored
        # Иначе считаем, что в БД хранится открытый пароль (легаси/импорт)
        return pwd == stored or pwd.strip() == stored
    
    @staticmethod
    def generate_secure_password(length: int = 12) -> str:
        """
        Генерирует безопасный пароль
        
        Args:
            length: Длина пароля (по умолчанию 12)
            
        Returns:
            Сгенерированный пароль
        """
        if length < 8:
            raise ValueError("Длина пароля должна быть не менее 8 символов")
        
        # Используем различные типы символов для безопасности
        lowercase = string.ascii_lowercase
        uppercase = string.ascii_uppercase
        digits = string.digits
        special = "!@#$%^&*"
        
        # Гарантируем наличие каждого типа символов
        password = [
            secrets.choice(lowercase),
            secrets.choice(uppercase),
            secrets.choice(digits),
            secrets.choice(special)
        ]
        
        # Заполняем оставшуюся длину случайными символами
        all_chars = lowercase + uppercase + digits + special
        for _ in range(length - 4):
            password.append(secrets.choice(all_chars))
        
        # Перемешиваем символы
        secrets.SystemRandom().shuffle(password)
        
        return ''.join(password)
    
    @staticmethod
    def validate_password_strength(password: str) -> tuple[bool, list[str]]:
        """
        Проверяет силу пароля
        
        Args:
            password: Пароль для проверки
            
        Returns:
            Кортеж (is_valid, errors) где is_valid - булево значение,
            errors - список ошибок валидации
        """
        errors = []
        
        if len(password) < 6:
            errors.append("Пароль должен содержать не менее 6 символов")
        
        if not any(c.islower() for c in password):
            errors.append("Пароль должен содержать строчные буквы")
        
        if not any(c.isupper() for c in password):
            errors.append("Пароль должен содержать заглавные буквы")
        
        if not any(c.isdigit() for c in password):
            errors.append("Пароль должен содержать цифры")
        
        # Проверка на простые пароли
        common_passwords = [
            'password', '123456', 'qwerty', 'abc123', 
            'password123', '12345678', 'admin', 'user'
        ]
        
        if password.lower() in common_passwords:
            errors.append("Пароль слишком простой")
        
        return len(errors) == 0, errors