"""Автотесты основных сценариев работы интернет-магазина."""

from app.models import Order, Product, User


def test_catalog_and_filtering(client, seed_data):
    """Проверяет открытие каталога и работу фильтров (поиск, цена, наличие)."""
    # 1. Общий каталог открывается и показывает все 3 товара
    response = client.get('/')
    assert response.status_code == 200
    assert 'iPhone 15' in response.text
    assert 'MacBook Air' in response.text

    # 2. Фильтр по поисковому запросу (регистронезависимый)
    response = client.get('/?q=iphone')
    assert 'iPhone 15' in response.text
    assert 'MacBook Air' not in response.text

    # 3. Фильтр "Только в наличии" скрывает товар со статусом in_stock=False
    response = client.get('/?in_stock=on')
    assert 'iPhone 15' in response.text
    assert 'Старый телефон' not in response.text

    # 4. Фильтр по максимальной цене
    response = client.get('/?max_price=100000')
    assert 'iPhone 15' in response.text
    assert 'MacBook Air' not in response.text


def test_registration_and_login(client, app):
    """Проверяет регистрацию нового пользователя, выход и повторный вход."""
    # Регистрация
    res = client.post(
        '/register',
        data={'email': 'new@test.ru', 'password': 'mypassword'},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert 'new@test.ru' in res.text

    with app.app_context():
        assert User.query.filter_by(email='new@test.ru').first() is not None

    # Выход
    res = client.get('/logout', follow_redirects=True)
    assert 'new@test.ru' not in res.text

    # Вход с неверным паролем
    res = client.post(
        '/login',
        data={'email': 'new@test.ru', 'password': 'wrongpassword'},
        follow_redirects=True,
    )
    assert 'Неверный email или пароль' in res.text


def test_cart_and_checkout_flow(client, app, seed_data):
    """Проверяет добавление товаров в корзину, изменение количества и оформление заказа."""
    p1_id = seed_data['p1_id']
    p3_id = seed_data['p3_id']

    # 1. Добавляем iPhone 15 дважды
    client.post(f'/cart/add/{p1_id}')
    client.post(f'/cart/add/{p1_id}')

    # 2. Попытка добавить товар не в наличии отклоняется
    client.post(f'/cart/add/{p3_id}')

    res = client.get('/cart')
    assert 'iPhone 15' in res.text
    assert '180000.00' in res.text
    assert 'Старый телефон' not in res.text

    # 3. Уменьшаем количество на 1
    client.post(f'/cart/decrease/{p1_id}')
    res = client.get('/cart')
    assert '90000.00' in res.text

    # 4. Гостя при попытке оформить заказ редиректит на страницу входа
    res = client.post('/checkout')
    assert res.status_code == 302
    assert '/login' in res.headers['Location']

    # 5. Авторизуемся и оформляем заказ
    client.post('/login', data={'email': 'buyer@test.ru', 'password': 'secret123'})
    res = client.post('/checkout', follow_redirects=True)
    assert res.status_code == 200
    assert 'Заказ №1 успешно оформлен' in res.text

    # Проверяем запись в базе данных и историю заказов /orders
    with app.app_context():
        order = Order.query.first()
        assert order is not None
        assert float(order.total_price) == 90000.00
        assert len(order.items) == 1

    res = client.get('/orders')
    assert 'Заказ №1' in res.text
    assert 'iPhone 15' in res.text


def test_admin_permissions_and_crud(client, app, seed_data):
    """Проверяет защиту админ-панели (403 для покупателя) и добавление товара админом."""
    # 1. Обычный покупатель получает 403 Forbidden
    client.post('/login', data={'email': 'buyer@test.ru', 'password': 'secret123'})
    res = client.get('/admin/products')
    assert res.status_code == 403
    client.get('/logout')

    # 2. Администратор имеет доступ и может добавить новый товар
    client.post('/login', data={'email': 'admin@test.ru', 'password': 'admin123'})
    res = client.post(
        '/admin/products',
        data={
            'title': 'iPad Pro',
            'description': 'Новый планшет',
            'price': '110000',
            'category_id': seed_data['phones_id'],
            'in_stock': 'on',
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert 'iPad Pro' in res.text

    with app.app_context():
        assert Product.query.filter_by(title='iPad Pro').first() is not None


def test_custom_404_page(client):
    """Проверяет отображение кастомной страницы 404."""
    res = client.get('/non-existent-page-123')
    assert res.status_code == 404
    assert 'Страница не найдена' in res.text
