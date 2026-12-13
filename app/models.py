"""Модели базы данных для интернет-магазина.

Описывает таблицы пользователей, категорий, товаров, заказов и позиций заказа,
а также функцию загрузки пользователя для Flask-Login.
"""

from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

# Импортируем экземпляры db и login_manager, созданные в app/__init__.py
from . import db, login_manager


@login_manager.user_loader
def load_user(user_id):
    """Загружает пользователя из БД по его ID из сессии (cookie).

    Эта функция обязательна для работы Flask-Login: она вызывается при каждом
    запросе авторизованного пользователя и заполняет объект current_user.
    """
    return db.session.get(User, int(user_id))


class User(UserMixin, db.Model):
    """Модель покупателя / администратора магазина."""

    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)

    # Связь "один ко многим": у одного пользователя может быть много заказов
    orders = db.relationship('Order', backref='customer', lazy=True)

    def set_password(self, password):
        """Хэширует открытый пароль и сохраняет его в поле password_hash."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Проверяет, соответствует ли введённый пароль сохранённому хэшу."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.email}>'


class Category(db.Model):
    """Модель категории товаров (например, Смартфоны, Ноутбуки)."""

    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)

    # Связь "один ко многим": в одной категории может быть много товаров
    products = db.relationship('Product', backref='category', lazy=True)

    def __repr__(self):
        return f'<Category {self.name}>'


class Product(db.Model):
    """Модель товара в каталоге."""

    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text)
    # Numeric(10, 2) хранит точные десятичные числа для денег
    # (до 99 999 999.99)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    in_stock = db.Column(db.Boolean, default=True, nullable=False)

    # Внешний ключ, связывающий товар с конкретной категорией
    category_id = db.Column(
        db.Integer, db.ForeignKey('categories.id'), nullable=False
    )

    def __repr__(self):
        return f'<Product {self.title}>'


class Order(db.Model):
    """Модель оформленного заказа."""

    __tablename__ = 'orders'

    id = db.Column(db.Integer, primary_key=True)
    # Используем timezone-aware время в UTC (современный стандарт Python)
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    total_price = db.Column(db.Numeric(10, 2), nullable=False)

    # Внешний ключ на покупателя, оформившего заказ
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Связь с позициями внутри заказа
    # (cascade удалит позиции при удалении заказа)
    items = db.relationship(
        'OrderItem', backref='order', lazy=True, cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f'<Order #{self.id}>'


class OrderItem(db.Model):
    """Модель конкретной позиции (товара и его количества) внутри заказа."""

    __tablename__ = 'order_items'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer,
                         db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer,
                           db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    # Фиксируем цену товара на момент покупки, чтобы изменение цены в каталоге
    # в будущем не исказило историю старых заказов
    price = db.Column(db.Numeric(10, 2), nullable=False)

    # Прямая связь с товаром для удобного вывода названия в личном кабинете
    product = db.relationship('Product')

    def __repr__(self):
        return f'<OrderItem order={self.order_id} product={self.product_id}>'
