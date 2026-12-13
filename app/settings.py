"""Модуль конфигурации приложения интернет-магазина.

Загружает переменные окружения из файла .env и определяет настройки Flask.
"""

import os

from dotenv import load_dotenv


# Ищем файл .env в корне проекта и загружаем переменные в системное окружение
load_dotenv()


class Config:
    """Базовый класс настроек приложения Flask.

    Содержит параметры безопасности и подключения к базе данных PostgreSQL.
    Все атрибуты класса должны быть написаны ВЕРХНИМ РЕГИСТРОМ, чтобы Flask
    загрузил их через метод app.config.from_object().
    """

    # Секретный ключ для криптографической подписи сессий, cookie и форм.
    # Если ключ не задан в .env, используется запасной ключ для разработки.
    SECRET_KEY = os.getenv('SECRET_KEY', 'fallback-dev-secret-key')

    # Строка подключения (URI) к PostgreSQL в формате:
    # postgresql://пользователь:пароль@хост:порт/имя_базы
    SQLALCHEMY_DATABASE_URI = os.getenv('SQLALCHEMY_DATABASE_URI')

    # Отключаем встроенную систему отслеживания изменений объектов SQLAlchemy,
    # так как она устарела и потребляет лишнюю оперативную память
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class TestConfig(Config):
    """Конфигурация для запуска автотестов в изолированной БД."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
