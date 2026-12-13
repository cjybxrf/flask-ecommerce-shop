"""Фикстуры pytest для тестирования приложения интернет-магазина."""

import pytest

from app import create_app, db
from app.models import Category, Product, User
from app.settings import TestConfig


@pytest.fixture
def app():
    """Создаёт экземпляр приложения с чистой тестовой базой перед каждым тестом."""
    application = create_app(TestConfig)

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Возвращает тестовый HTTP-клиент для имитации запросов браузера."""
    return app.test_client()


@pytest.fixture
def seed_data(app):
    """Наполняет тестовую БД категориями, товарами, обычным пользователем и админом."""
    with app.app_context():
        phones = Category(name='Смартфоны')
        laptops = Category(name='Ноутбуки')
        db.session.add_all([phones, laptops])
        db.session.flush()

        p1 = Product(
            title='iPhone 15',
            description='Смартфон Apple',
            price=90000.00,
            in_stock=True,
            category_id=phones.id,
        )
        p2 = Product(
            title='MacBook Air',
            description='Ноутбук Apple',
            price=130000.00,
            in_stock=True,
            category_id=laptops.id,
        )
        p3 = Product(
            title='Старый телефон',
            description='Нет в наличии',
            price=10000.00,
            in_stock=False,
            category_id=phones.id,
        )
        db.session.add_all([p1, p2, p3])

        user = User(email='buyer@test.ru', is_admin=False)
        user.set_password('secret123')

        admin = User(email='admin@test.ru', is_admin=True)
        admin.set_password('admin123')

        db.session.add_all([user, admin])
        db.session.commit()

        return {
            'phones_id': phones.id,
            'p1_id': p1.id,
            'p2_id': p2.id,
            'p3_id': p3.id,
        }
