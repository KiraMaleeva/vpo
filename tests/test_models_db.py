"""Интеграционные тесты моделей: ограничения БД, каскады, порядок, расчёты."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.models import (
    Article,
    Cart,
    CartItem,
    CarType,
    Client,
    CompanyHistory,
    Master,
    Order,
    Partner,
    PromoCode,
    Service,
)

pytestmark = pytest.mark.django_db


def test_order_total_price_with_real_relations(client_profile, master, service, part, make_order):
    order = make_order(client_profile, master, [service], [part])

    assert order.total_price() == Decimal('62.50')


def test_order_without_items_costs_zero(client_profile, master, make_order):
    assert make_order(client_profile, master).total_price() == 0


def test_order_default_status_is_new(client_profile, master):
    assert Order.objects.create(client=client_profile, master=master).status == 'new'


def test_user_cannot_have_two_client_profiles(client_profile):
    with pytest.raises(IntegrityError), transaction.atomic():
        Client.objects.create(user=client_profile.user, phone='+375 (29) 000-00-00',
                              birth_date=date(1990, 1, 1))


def test_promocode_code_must_be_unique(db):
    PromoCode.objects.create(code='X', discount=5)

    with pytest.raises(IntegrityError), transaction.atomic():
        PromoCode.objects.create(code='X', discount=10)


def test_cart_item_unique_per_cart_and_service(service):
    cart = Cart.objects.create(session_key='s1')
    CartItem.objects.create(cart=cart, service=service)

    with pytest.raises(IntegrityError), transaction.atomic():
        CartItem.objects.create(cart=cart, service=service)


def test_cart_totals_with_real_items(service, service_type):
    cart = Cart.objects.create(session_key='s1')
    second = Service.objects.create(name='Б', price=Decimal(10), service_type=service_type)
    CartItem.objects.create(cart=cart, service=service, quantity=2)
    CartItem.objects.create(cart=cart, service=second, quantity=1)

    assert cart.total() == Decimal('110.00')
    assert cart.items_count() == 3


def test_deleting_service_type_cascades_to_services(service):
    service.service_type.delete()

    assert Service.objects.count() == 0


def test_deleting_car_type_keeps_client(client_profile):
    CarType.objects.all().delete()

    client_profile.refresh_from_db()
    assert client_profile.car_type is None


def test_deleting_service_removes_cart_items(service):
    cart = Cart.objects.create(session_key='s1')
    CartItem.objects.create(cart=cart, service=service)

    service.delete()

    assert CartItem.objects.count() == 0


def test_master_full_clean_rejects_bad_phone_and_minor(db):
    user = User.objects.create_user('young', password='x')
    master = Master(user=user, phone='123', birth_date=timezone.localdate() - timedelta(days=365 * 10))

    with pytest.raises(ValidationError) as exc:
        master.full_clean(exclude=['photo'])

    assert {'phone', 'birth_date'} <= set(exc.value.message_dict)


def test_default_orderings(db):
    Partner.objects.create(name='Б', logo='b.png', website='https://b.example')
    Partner.objects.create(name='А', logo='a.png', website='https://a.example')
    CompanyHistory.objects.create(year=2020, title='Позже', description='-')
    CompanyHistory.objects.create(year=2005, title='Раньше', description='-')

    assert [p.name for p in Partner.objects.all()] == ['А', 'Б']
    assert [h.year for h in CompanyHistory.objects.all()] == [2005, 2020]


def test_articles_are_sorted_newest_first(db):
    old = Article.objects.create(title='Старая', summary='-', content='-')
    new = Article.objects.create(title='Новая', summary='-', content='-')
    Article.objects.filter(pk=old.pk).update(published=timezone.now() - timedelta(days=5))

    assert list(Article.objects.all()) == [new, old]
