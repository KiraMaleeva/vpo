"""Тесты, фиксирующие известные дефекты (см. ISSUES.md).

Каждый тест описывает ОЖИДАЕМОЕ поведение и помечен xfail(strict=True):
пока дефект есть — тест «ожидаемо падает»; когда дефект исправят, тест начнёт
проходить, strict-режим пометит это как ошибку — и маркер xfail нужно будет снять.
"""
from decimal import Decimal

import pytest
import responses
from django.contrib.auth.models import User
from django.urls import reverse

from core.forms import ReviewForm
from core.models import PromoCode

pytestmark = pytest.mark.django_db


def defect(issue):
    return pytest.mark.xfail(strict=True, reason=f'ISSUES.md {issue}')


@defect('ISSUE-01')
def test_registered_user_gets_client_profile(client):
    client.post(reverse('register'), {'username': 'newbie', 'password1': 'Str0ng-pass-123',
                                      'password2': 'Str0ng-pass-123'})

    assert hasattr(User.objects.get(username='newbie'), 'client')


@defect('ISSUE-05')
@responses.activate
def test_client_total_spent_is_not_multiplied_by_joins(login_as, admin_user, client_profile,
                                                       master, make_order, service_type, part_type):
    from core.models import Part, Service
    services = [Service.objects.create(name=n, price=Decimal(p), service_type=service_type)
                for n, p in [('A', '100'), ('B', '200')]]
    parts = [Part.objects.create(name=n, price=Decimal(p), part_type=part_type, quantity=1)
             for n, p in [('X', '10'), ('Y', '20')]]
    make_order(client_profile, master, services, parts)

    stats = login_as(admin_user).get(reverse('stats')).context['clients_stats']

    assert Decimal(stats[0].total_spent) == Decimal(330)   # сейчас получается 660


@defect('ISSUE-06')
@pytest.mark.parametrize('param', ['min_price', 'max_price', 'type'])
def test_service_list_ignores_non_numeric_filters(client, service, param):
    response = client.get(reverse('service-list'), {param: 'abc'})

    assert response.status_code == 200


@defect('ISSUE-07')
def test_part_list_ignores_non_numeric_type(login_as, admin_user, part):
    assert login_as(admin_user).get(reverse('part-list'), {'type': 'abc'}).status_code == 200


@defect('ISSUE-08')
def test_review_rating_is_limited_to_five():
    assert ReviewForm(data={'rating': '6', 'text': 'x'}).is_valid() is False


@defect('ISSUE-09')
def test_promocode_discount_cannot_exceed_100():
    from django.core.exceptions import ValidationError
    promo = PromoCode(code='MEGA', discount=150)

    with pytest.raises(ValidationError):
        promo.clean_fields()
