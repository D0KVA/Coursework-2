#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Скрипт для генерации документа «Текст программы» в формате курсовой работы.
Создаёт файл docs/ИСХОДНЫЙ_КОД_ПРОГРАММЫ.txt с заголовками и кодом каждого файла.
"""
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUTPUT = os.path.join(BASE, "docs", "ИСХОДНЫЙ_КОД_ПРОГРАММЫ.txt")

# Порядок файлов для включения
FILES = [
    "manage.py",
    "requirements.txt",
    "GaMPT/settings.py",
    "GaMPT/urls.py",
    "GaMPT/wsgi.py",
    "GaMPT/asgi.py",
    "shop/models.py",
    "shop/forms.py",
    "shop/password_manager.py",
    "shop/middleware.py",
    "shop/views.py",
    "shop/admin_table_manager.py",
    "shop/context_processors.py",
    "shop/user_logging.py",
    "shop/admin.py",
    "shop/templatetags/admin_extras.py",
    "shop/tests.py",
    "api_shop/views.py",
    "api_shop/serializers.py",
    "api_shop/urls.py",
    "api_shop/tests.py",
    "Dockerfile",
    "docker-compose.yml",
]

# Максимум строк для больших файлов (views.py разбить на части)
MAX_LINES_PER_FILE = 500


def get_file_info(rel_path):
    path = os.path.join(BASE, rel_path.replace("/", os.sep))
    if not os.path.exists(path):
        return None, 0, 0
    with open(path, "rb") as f:
        content = f.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        text = content.decode("utf-8", errors="replace")
    lines = text.splitlines()
    return text, len(lines), len(content)


def main():
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as out:
        out.write("ИСХОДНЫЙ КОД ПРОГРАММЫ GaMPT Shop\n")
        out.write("=" * 80 + "\n\n")

        for rel_path in FILES:
            path = os.path.join(BASE, rel_path.replace("/", os.sep))
            if not os.path.exists(path):
                out.write(f"\n[Файл не найден: {rel_path}]\n\n")
                continue

            text, line_count, size_bytes = get_file_info(rel_path)
            name = os.path.basename(path)
            full_path = os.path.abspath(path)

            lines = text.splitlines()
            total = len(lines)

            if total <= MAX_LINES_PER_FILE:
                blocks = [(0, total)]
            else:
                blocks = []
                start = 0
                while start < total:
                    end = min(start + MAX_LINES_PER_FILE, total)
                    blocks.append((start, end))
                    start = end

            for idx, (start, end) in enumerate(blocks):
                part_suffix = f" (часть {idx + 1}/{len(blocks)})" if len(blocks) > 1 else ""
                out.write("\n")
                out.write("=" * 80 + "\n")
                out.write(f"ФАЙЛ: {name}{part_suffix}\n")
                out.write(f"ПОЛНЫЙ ПУТЬ: {full_path}\n")
                out.write(f"РАЗМЕР: {size_bytes} байт | Строк: {line_count}\n")
                out.write("=" * 80 + "\n\n")

                for i in range(start, end):
                    out.write(lines[i] + "\n")

                out.write("\n")

    print(f"Готово: {OUTPUT}")


if __name__ == "__main__":
    main()
