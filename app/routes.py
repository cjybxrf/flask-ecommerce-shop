"""Модуль маршрутов (контроллеров) интернет-магазина.

Реализует каталог с динамической фильтрацией и пагинацией, аутентификацию
пользователей (регистрация, вход, выход), а также сессионную корзину
и оформление заказа в PostgreSQL.
"""

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
    abort
)
from flask_login import current_user, login_required, login_user, logout_user

from . import db
from .models import Category, Order, OrderItem, Product, User
from sqlalchemy.orm import joinedload
from functools import wraps

# Создаём блюпринт 'main' — все url_for() будут вызываться с префиксом 'main.'
main_bp = Blueprint('main', __name__)


@main_bp.app_context_processor
def utility_processor():
    """Добавляет глобальную функцию url_with_page во все HTML-шаблоны.

    Позволяет переключать страницы пагинации, не теряя при этом
    выбранные пользователем фильтры (поиск, категорию, цену, сортировку).
    """

    def url_with_page(page_num):
        args = request.args.to_dict()
        args['page'] = page_num
        return url_for('main.catalog', **args)

    return dict(url_with_page=url_with_page)


# ==============================================================================
# 1. КАТАЛОГ И ФИЛЬТРАЦИЯ
# ==============================================================================


@main_bp.route('/')
def catalog():
    """Главная страница каталога с динамической фильтрацией и пагинацией."""
    # Начинаем построение ленивого SQL-запроса
    query = Product.query

    # Считываем параметры фильтрации из адресной строки (GET-параметры)
    search_q = request.args.get('q', '').strip()
    category_id = request.args.get('category', type=int)
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    in_stock = request.args.get('in_stock')
    sort_by = request.args.get('sort', 'default')

    # Пошагово накладываем условия только для заполненных фильтров
    if search_q:
        query = query.filter(Product.title.ilike(f'%{search_q}%'))

    if category_id:
        query = query.filter(Product.category_id == category_id)

    if min_price is not None:
        query = query.filter(Product.price >= min_price)

    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    if in_stock == 'on':
        query = query.filter(Product.in_stock.is_(True))

    # Применяем сортировку
    if sort_by == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort_by == 'price_desc':
        query = query.order_by(Product.price.desc())
    else:
        query = query.order_by(Product.id.desc())

    # Выполняем запрос в PostgreSQL с разбивкой на страницы
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('PRODUCTS_PER_PAGE', 12)
    products = query.paginate(page=page, per_page=per_page, error_out=False)

    # Загружаем список всех категорий для выпадающего списка в форме фильтров
    categories = Category.query.order_by(Category.name.asc()).all()

    return render_template(
        'catalog.html', products=products, categories=categories
    )


# ==============================================================================
# 2. АУТЕНТИФИКАЦИЯ (РЕГИСТРАЦИЯ, ВХОД, ВЫХОД)
# ==============================================================================


@main_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Регистрация нового покупателя."""
    if current_user.is_authenticated:
        return redirect(url_for('main.catalog'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Заполните email и пароль.', 'danger')
            return render_template('register.html')

        # Проверяем, не занята ли почта
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Пользователь с таким email уже зарегистрирован.', 'warning')
            return render_template('register.html')

        # Создаём пользователя, хэшируем пароль и сохраняем в БД
        new_user = User(email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)
        flash('Регистрация прошла успешно!', 'success')
        return redirect(url_for('main.catalog'))

    return render_template('register.html')


@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Вход пользователя в систему."""
    if current_user.is_authenticated:
        return redirect(url_for('main.catalog'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Вы успешно вошли в аккаунт.', 'success')
            # Если гостя перекинуло на вход с закрытой страницы,
            # возвращаем туда
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.catalog'))

        flash('Неверный email или пароль.', 'danger')

    return render_template('login.html')


@main_bp.route('/logout')
@login_required
def logout():
    """Выход из аккаунта."""
    logout_user()
    flash('Вы вышли из системы.', 'info')
    return redirect(url_for('main.catalog'))


# ==============================================================================
# 3. КОРЗИНА ПОКУПОК И ОФОРМЛЕНИЕ ЗАКАЗА
# ==============================================================================


@main_bp.route('/cart/add/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    """Добавляет 1 единицу товара в сессионную корзину."""
    # Проверяем, существует ли товар в БД, иначе вернётся 404
    product = db.get_or_404(Product, product_id)

    if not product.in_stock:
        flash('К сожалению, этого товара нет в наличии.', 'warning')
        return redirect(request.referrer or url_for('main.catalog'))

    cart = session.get('cart', {})
    p_id = str(product.id)
    cart[p_id] = cart.get(p_id, 0) + 1
    session['cart'] = cart

    # Внутри add_to_cart вместо безусловного flash(...):
    if request.referrer and '/cart' not in request.referrer:
        flash(f'Товар «{product.title}» добавлен в корзину.', 'success')

    return redirect(request.referrer or url_for('main.catalog'))


@main_bp.route('/cart')
def view_cart():
    """Отображает содержимое корзины и подсчитывает итоговую сумму."""
    cart = session.get('cart', {})
    cart_items = []
    total_price = 0

    if cart:
        # Преобразуем строковые ключи сессии в числа для SQL-запроса IN (...)
        product_ids = [int(pid) for pid in cart.keys()]
        products = Product.query.filter(Product.id.in_(product_ids)).all()

        for product in products:
            qty = cart[str(product.id)]
            subtotal = product.price * qty
            total_price += subtotal
            cart_items.append(
                {
                    'product': product,
                    'quantity': qty,
                    'subtotal': subtotal,
                }
            )

    return render_template(
        'cart.html', cart_items=cart_items, total_price=total_price
    )


@main_bp.route('/cart/decrease/<int:product_id>', methods=['POST'])
def decrease_cart_item(product_id):
    """Уменьшает количество товара в корзине на 1 или удаляет позицию, если остался 1 шт."""
    cart = session.get('cart', {})
    p_id = str(product_id)

    if p_id in cart:
        if cart[p_id] > 1:
            cart[p_id] -= 1
            session['cart'] = cart
        else:
            # Если оставалась 1 штука, удаляем позицию через уже готовый логический блок
            product = db.session.get(Product, product_id)
            cart.pop(p_id, None)
            session['cart'] = cart
            if product:
                flash(f'Товар «{product.title}» удалён из корзины.', 'danger')

    return redirect(url_for('main.view_cart'))


@main_bp.route('/cart/remove/<int:product_id>', methods=['POST'])
def remove_from_cart(product_id):
    """Удаляет позицию товара из корзины и выводит его название в уведомлении."""
    # Находим товар в БД по ID, чтобы получить его название (если не найден — вернётся None)
    product = db.session.get(Product, product_id)
    cart = session.get('cart', {})
    # Удаляем товар из словаря корзины, если он там был
    if cart.pop(str(product_id), None) is not None:
        session['cart'] = cart
        if product:
            flash(f'Товар «{product.title}» удалён из корзины.', 'danger')
        else:
            flash('Товар удалён из корзины.', 'danger')
    return redirect(url_for('main.view_cart'))


@main_bp.route('/checkout', methods=['POST'])
@login_required
def checkout():
    """Переносит товары из сессионной корзины в таблицы Order и OrderItem."""
    cart = session.get('cart', {})
    if not cart:
        flash('Ваша корзина пуста.', 'warning')
        return redirect(url_for('main.catalog'))

    product_ids = [int(pid) for pid in cart.keys()]
    products = Product.query.filter(Product.id.in_(product_ids)).all()

    if not products:
        session.pop('cart', None)
        flash('Выбранные товары больше недоступны.', 'danger')
        return redirect(url_for('main.catalog'))

    total_price = sum(p.price * cart[str(p.id)] for p in products)

    # Создаём заказ и делаем flush(),
    # чтобы получить ID заказа до финального коммита
    new_order = Order(user_id=current_user.id, total_price=total_price)
    db.session.add(new_order)
    db.session.flush()

    for product in products:
        order_item = OrderItem(
            order_id=new_order.id,
            product_id=product.id,
            quantity=cart[str(product.id)],
            price=product.price,
        )
        db.session.add(order_item)

    db.session.commit()
    session.pop('cart', None)

    flash(f'Заказ №{new_order.id} успешно оформлен!', 'success')
    return redirect(url_for('main.orders'))


@main_bp.route('/orders')
@login_required
def orders():
    """Личный кабинет покупателя со списком всех его оформленных заказов."""
    user_orders = (
        Order.query.filter_by(user_id=current_user.id)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .order_by(Order.created_at.desc())
        .all()
    )
    return render_template('orders.html', orders=user_orders)


# ==============================================================================
# 4. АДМИН-ПАНЕЛЬ (УПРАВЛЕНИЕ ТОВАРАМИ)
# ==============================================================================


def admin_required(f):
    """Декоратор для защиты маршрутов, доступных только администраторам."""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)  # Ошибка 403 Forbidden для обычных пользователей
        return f(*args, **kwargs)
    return decorated_function


@main_bp.route('/admin/products', methods=['GET', 'POST'])
@admin_required
def admin_products():
    """Страница управления товарами: список всех позиций и форма добавления."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        price = request.form.get('price', type=float)
        category_id = request.form.get('category_id', type=int)
        in_stock = request.form.get('in_stock') == 'on'

        if not title or price is None or price < 0 or not category_id:
            flash('Заполните обязательные поля корректно.', 'danger')
            return redirect(url_for('main.admin_products'))

        new_product = Product(
            title=title,
            description=description,
            price=price,
            category_id=category_id,
            in_stock=in_stock,
        )
        db.session.add(new_product)
        db.session.commit()

        flash(f'Товар «{new_product.title}» успешно добавлен!', 'success')
        return redirect(url_for('main.admin_products'))

    products = Product.query.order_by(Product.id.desc()).all()
    categories = Category.query.order_by(Category.name.asc()).all()
    return render_template(
        'admin_products.html', products=products, categories=categories
    )


@main_bp.route('/admin/products/<int:product_id>/toggle-stock', methods=['POST'])
@admin_required
def toggle_product_stock(product_id):
    """Быстро переключает статус наличия товара (В наличии / Нет в наличии)."""
    product = db.get_or_404(Product, product_id)
    product.in_stock = not product.in_stock
    db.session.commit()

    status_text = 'в наличии' if product.in_stock else 'нет в наличии'
    flash(f'Статус «{product.title}» изменён: {status_text}.', 'info')
    return redirect(url_for('main.admin_products'))


@main_bp.route('/admin/products/<int:product_id>/delete', methods=['POST'])
@admin_required
def delete_product(product_id):
    """Удаляет товар из каталога (если он не привязан к оформленным заказам)."""
    product = db.get_or_404(Product, product_id)

    # Проверяем, не участвует ли товар в истории заказов, чтобы не сломать внешний ключ
    if OrderItem.query.filter_by(product_id=product.id).first():
        flash(
            f'Нельзя удалить «{product.title}», так как он есть в истории заказов. '
            'Снимите его с наличия.',
            'warning',
        )
        return redirect(url_for('main.admin_products'))

    db.session.delete(product)
    db.session.commit()
    flash(f'Товар «{product.title}» удалён из базы.', 'danger')
    return redirect(url_for('main.admin_products'))
