"""Модульные тесты моделей: чистая логика, без БД (зависимости заменены моками)."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from django.core.exceptions import ValidationError

from core.models import (
    Article,
    Cart,
    CartItem,
    CompanyHistory,
    CompanyRequisites,
    Order,
    Part,
    PromoCode,
    Review,
    Service,
    phone_validator,
    validate_age_18,
)

FIXED_TODAY = date(2026, 10, 11)


@pytest.fixture
def frozen_today():
    """Подменяем date в core.models, чтобы возраст считался от фиксированной даты."""
    with patch('core.models.date') as mocked:
        mocked.today.return_value = FIXED_TODAY
        yield mocked


# ───── validate_age_18 ─────

@pytest.mark.parametrize('birth', [
    date(2008, 10, 11),   # ровно 18 лет сегодня — граница
    date(2000, 1, 1),
    date(1950, 6, 15),
])
def test_validate_age_18_accepts_adults(frozen_today, birth):
    # Arrange / Act / Assert: исключения быть не должно
    validate_age_18(birth)


@pytest.mark.parametrize('birth', [
    date(2008, 10, 12),   # 17 лет и 364 дня — граница
    date(2009, 1, 1),
    date(2026, 1, 1),
])
def test_validate_age_18_rejects_minors(frozen_today, birth):
    with pytest.raises(ValidationError):
        validate_age_18(birth)


# ───── phone_validator ─────

@pytest.mark.parametrize('phone', ['+375 (29) 123-45-67', '+375 (25) 999-99-99'])
def test_phone_validator_accepts_valid_format(phone):
    phone_validator(phone)


@pytest.mark.parametrize('phone', [
    '',
    '375291234567',
    '+375 (29) 1234567',
    '+375 (29) 123-45-6',
    '+375 (33) 123-45-67',     # код, не разрешённый регуляркой (см. ISSUES.md)
    '+7 (29) 123-45-67',
])
def test_phone_validator_rejects_invalid_format(phone):
    with pytest.raises(ValidationError):
        phone_validator(phone)


# ───── Order.total_price (менеджеры связей заменены моками) ─────

def _fake_order(service_prices, part_prices):
    def manager(prices):
        return Mock(all=Mock(return_value=[SimpleNamespace(price=Decimal(p)) for p in prices]))
    return SimpleNamespace(services=manager(service_prices), parts=manager(part_prices))


@pytest.mark.parametrize('services, parts, expected', [
    ([], [], '0'),
    (['30'], [], '30'),
    ([], ['99.99'], '99.99'),
    (['30', '50'], ['10.50'], '90.50'),
])
def test_order_total_price_sums_services_and_parts(services, parts, expected):
    order = _fake_order(services, parts)

    result = Order.total_price(order)

    assert result == Decimal(expected)


# ───── Cart / CartItem ─────

@pytest.mark.parametrize('price, quantity, expected', [
    ('10.50', 3, '31.50'),
    ('99.99', 1, '99.99'),
    ('0', 5, '0'),
])
def test_cartitem_subtotal(price, quantity, expected):
    item = SimpleNamespace(service=SimpleNamespace(price=Decimal(price)), quantity=quantity)

    assert CartItem.subtotal(item) == Decimal(expected)


def test_cart_total_sums_item_subtotals():
    items = [SimpleNamespace(subtotal=lambda: Decimal(10)),
             SimpleNamespace(subtotal=lambda: Decimal('2.5'))]
    cart = SimpleNamespace(items=Mock(all=Mock(return_value=items)))

    assert Cart.total(cart) == Decimal('12.5')


def test_cart_items_count_sums_quantities():
    items = [SimpleNamespace(quantity=2), SimpleNamespace(quantity=3)]
    cart = SimpleNamespace(items=Mock(all=Mock(return_value=items)))

    assert Cart.items_count(cart) == 5


def test_empty_cart_has_zero_total_and_count():
    cart = SimpleNamespace(items=Mock(all=Mock(return_value=[])))

    assert Cart.total(cart) == 0
    assert Cart.items_count(cart) == 0


# ───── __str__ ─────

@pytest.mark.parametrize('factory, expected', [
    (lambda: Service(name='Замена масла', price=Decimal(30)), 'Замена масла (30 руб.)'),
    (lambda: Part(name='Фильтр', price=Decimal('12.50')), 'Фильтр (12.50 руб.)'),
    (lambda: PromoCode(code='SALE10', discount=10), 'SALE10 — 10%'),
    (lambda: Review(author_name='Иван', rating=5), 'Иван — 5★'),
    (lambda: CompanyHistory(year=2010, title='Основание'), '2010 — Основание'),
    (lambda: CompanyRequisites(key='УНП', value='123'), 'УНП: 123'),
    (lambda: Article(title='Новость'), 'Новость'),
])
def test_model_str(factory, expected):
    assert str(factory()) == expected


# ───── Валидаторы полей (негативные и граничные) ─────

@pytest.mark.parametrize('factory, bad_field', [
    (lambda: Part(name='X', price=Decimal('-0.01'), quantity=1), 'price'),
    (lambda: Part(name='X', price=Decimal(1), quantity=-1), 'quantity'),
    (lambda: Service(name='X', price=Decimal(-1)), 'price'),
    (lambda: Review(author_name='A', rating=0, text='t'), 'rating'),
    (lambda: PromoCode(code='C', discount=0), 'discount'),
])
def test_field_validators_reject_invalid_values(factory, bad_field):
    obj = factory()

    with pytest.raises(ValidationError) as exc:
        obj.clean_fields(exclude=['part_type', 'service_type', 'date', 'is_active'])

    assert bad_field in exc.value.message_dict


@pytest.mark.parametrize('factory', [
    lambda: Part(name='X', price=Decimal(0), quantity=0),       # граница: 0 допустим
    lambda: Review(author_name='A', rating=1, text='t'),          # граница: минимум
])
def test_field_validators_accept_boundary_values(factory):
    factory().clean_fields(exclude=['part_type', 'date'])
