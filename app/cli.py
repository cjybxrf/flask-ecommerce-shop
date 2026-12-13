"""Модуль пользовательских CLI-команд для управления приложением.

Позволяет наполнить базу данных PostgreSQL тестовыми категориями, товарами
и учётной записью администратора одной командой из терминала.
"""

import click
from flask.cli import with_appcontext

from . import db
from .models import Category, Product, User


@click.command('seed')
@with_appcontext
def seed_command():
    """Заполняет базу данных тестовыми категориями, товарами и админом."""
    # Защита от дублирования данных при повторном запуске команды
    if Category.query.first():
        click.echo('База данных уже содержит данные. Заполнение отменено.')
        return

    # 1. Создаём категории
    smartphones = Category(name='Смартфоны')
    laptops = Category(name='Ноутбуки')
    accessories = Category(name='Аксессуары')
    db.session.add_all([smartphones, laptops, accessories])
    db.session.flush()  # Получаем ID категорий до коммита

    # 2. Создаём 15 тестовых товаров (для проверки фильтров и пагинации)
    products = [
        Product(
            title='iPhone 15 Pro 256GB',
            description='Титановый корпус, процессор A17 Pro, камера 48 Мп.',
            price=114990.00,
            in_stock=True,
            category_id=smartphones.id,
        ),
        Product(
            title='Samsung Galaxy S24 Ultra',
            description='Экран Dynamic AMOLED 2X, встроенный стилус S Pen.',
            price=109990.00,
            in_stock=True,
            category_id=smartphones.id,
        ),
        Product(
            title='Google Pixel 8 128GB',
            description='Чистый Android, продвинутые ИИ-функции камеры.',
            price=64990.00,
            in_stock=True,
            category_id=smartphones.id,
        ),
        Product(
            title='Xiaomi 14 512GB',
            description='Оптика Leica, быстрая зарядка 90 Вт в комплекте.',
            price=79990.00,
            in_stock=False,
            category_id=smartphones.id,
        ),
        Product(
            title='Nothing Phone (2)',
            description='Прозрачный корпус со светодиодной подсветкой Glyph.',
            price=54990.00,
            in_stock=True,
            category_id=smartphones.id,
        ),
        Product(
            title='MacBook Air 13 M3',
            description='Лёгкий ультрабук, до 18 часов работы без подзарядки.',
            price=134990.00,
            in_stock=True,
            category_id=laptops.id,
        ),
        Product(
            title='MacBook Pro 14 M3 Pro',
            description='Дисплей Liquid Retina XDR, 18 ГБ объединённой памяти.',
            price=219990.00,
            in_stock=True,
            category_id=laptops.id,
        ),
        Product(
            title='ASUS ROG Zephyrus G14',
            description='Компактный игровой ноутбук с OLED-экраном 120 Гц.',
            price=169990.00,
            in_stock=False,
            category_id=laptops.id,
        ),
        Product(
            title='Lenovo ThinkPad X1 Carbon',
            description='Бизнес-ноутбук в корпусе из углеродного волокна.',
            price=154990.00,
            in_stock=True,
            category_id=laptops.id,
        ),
        Product(
            title='Huawei MateBook D 16',
            description='Большой IPS-экран 16 дюймов, процессор Intel Core i5.',
            price=62990.00,
            in_stock=True,
            category_id=laptops.id,
        ),
        Product(
            title='Наушники AirPods Pro 2',
            description='Активное шумоподавление, разъём USB-C.',
            price=24990.00,
            in_stock=True,
            category_id=accessories.id,
        ),
        Product(
            title='Клавиатура Keychron K2 Pro',
            description='Механическая беспроводная клавиатура с подсветкой.',
            price=11990.00,
            in_stock=True,
            category_id=accessories.id,
        ),
        Product(
            title='Мышь Logitech MX Master 3S',
            description='Бесшумные клики, колесо прокрутки MagSpeed.',
            price=10490.00,
            in_stock=True,
            category_id=accessories.id,
        ),
        Product(
            title='Внешний аккумулятор Anker 20000 мАч',
            description='Мощность 65 Вт, подходит для зарядки ноутбуков.',
            price=6990.00,
            in_stock=False,
            category_id=accessories.id,
        ),
        Product(
            title='Чехол MagSafe прозрачный',
            description='Защита от царапин, встроенные магниты.',
            price=3490.00,
            in_stock=True,
            category_id=accessories.id,
        ),
    ]
    db.session.add_all(products)

    # 3. Создаём тестового пользователя / администратора
    admin = User(email='admin@shop.ru', is_admin=True)
    admin.set_password('admin123')
    db.session.add(admin)

    db.session.commit()
    click.echo('База данных успешно заполнена: 3 категории, 15 товаров и админ (admin@shop.ru / admin123).')
