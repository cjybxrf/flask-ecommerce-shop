"""Модуль кастомных обработчиков HTTP-ошибок приложения.

Возвращает стилизованные HTML-страницы для ошибок 403, 404 и 500,
а также откатывает сессию БД при внутренних сбоях сервера.
"""

from flask import Blueprint, render_template

from . import db

errors_bp = Blueprint('errors', __name__)


@errors_bp.app_errorhandler(403)
def forbidden_error(error):
    """Обработчик ошибки 403 (Доступ запрещён)."""
    return render_template('errors/403.html'), 403


@errors_bp.app_errorhandler(404)
def not_found_error(error):
    """Обработчик ошибки 404 (Страница не найдена)."""
    return render_template('errors/404.html'), 404


@errors_bp.app_errorhandler(500)
def internal_error(error):
    """Обработчик ошибки 500 (Внутренняя ошибка сервера)."""
    # Откатываем незавершённую транзакцию, чтобы не заблокировать последующие запросы к БД
    db.session.rollback()
    return render_template('errors/500.html'), 500
