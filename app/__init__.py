"""Модуль инициализации пакета приложения интернет-магазина.

Содержит глобальные экземпляры расширений Flask
и фабрику приложения create_app.
"""

from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

from .settings import Config


# Создаём объект ORM для работы с базой данных PostgreSQL через модели
db = SQLAlchemy()

# Создаём объект для управления миграциями (изменениями структуры таблиц БД)
migrate = Migrate()

# Создаём менеджер сессий для аутентификации и авторизации пользователей
login_manager = LoginManager()

# Endpoint страницы входа, куда перенаправлять неавторизованных гостей
login_manager.login_view = 'main.login'


def create_app(config_class=Config):
    """Фабрика создания и настройки экземпляра приложения Flask.

    Args:
        config_class: Класс конфигурации (по умолчанию используется Config).
            Позволяет подменять настройки (например, для автотестов).

    Returns:
        Flask: Полностью настроенный экземпляр приложения.
    """
    # Создаём основной экземпляр веб-приложения Flask
    app = Flask(__name__)

    # Загружаем все настройки (SECRET_KEY, DATABASE_URI и др.) из класса Config
    app.config.from_object(config_class)

    # Привязываем расширение базы данных к созданному приложению
    db.init_app(app)

    # Привязываем систему миграций к приложению и объекту базы данных
    migrate.init_app(app, db)

    # Привязываем менеджер авторизации к приложению
    login_manager.init_app(app)

    # Импортируем модели БД, чтобы Alembic (Flask-Migrate) видел все таблицы
    from . import models  # noqa: F401

    # Импортируем основной блюпринт с маршрутами сайта
    from .routes import main_bp

    from .cli import seed_command

    from .error_handlers import errors_bp

    app.register_blueprint(errors_bp)

    app.cli.add_command(seed_command)

    # Регистрируем блюпринт (подключаем все маршруты к приложению)
    app.register_blueprint(main_bp)

    # Возвращаем готовое к запуску приложение
    return app
