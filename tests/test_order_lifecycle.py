"""Сценарные тесты: жизненный цикл заказа new → in_progress → done.

ВАЖНО: в проекте нет view/URL для смены статуса (см. ISSUES.md, ISSUE-04), поэтому
переходы в сценариях выполняются на уровне модели (имитация действия мастера/админа
в Django-админке), а проверяются через реальные HTTP-запросы к кабинетам.
"""
from decimal import Decimal

import pytest
from django.urls import reverse

from core.models import Order

pytestmark = [pytest.mark.django_db, pytest.mark.scenario]

STATUSES = ['new', 'in_progress', 'done']


def master_counts(response):
    return {'new': response.context['orders_new'],
            'in_progress': response.context['orders_in_progress'],
            'done': response.context['orders_done']}


def transition(order, new_status):
    """Переход статуса (в проекте выполняется через админку)."""
    order.status = new_status
    order.save(update_fields=['status'])


def test_order_goes_through_full_lifecycle(login_as, client_profile, master, service):
    c = login_as(client_profile.user)

    # Шаг 1. Клиент создаёт заказ → начальное состояние «new»
    response = c.post(reverse('order-add'), {'master': master.pk, 'services': [service.pk]})
    order = Order.objects.get()
    assert response.status_code == 302
    assert order.status == 'new'

    # Шаг 2. Заказ виден клиенту и мастеру, у мастера он «новый»
    assert [o.pk for o in c.get(reverse('client-dashboard')).context['orders']] == [order.pk]
    login_as(master.user)
    assert master_counts(c.get(reverse('master-dashboard'))) == {'new': 1, 'in_progress': 0, 'done': 0}

    # Шаг 3. new → in_progress
    transition(order, 'in_progress')
    assert master_counts(c.get(reverse('master-dashboard'))) == {'new': 0, 'in_progress': 1, 'done': 0}

    # Шаг 4. in_progress → done (конечное состояние)
    transition(order, 'done')
    assert master_counts(c.get(reverse('master-dashboard'))) == {'new': 0, 'in_progress': 0, 'done': 1}

    # Шаг 5. Выполненный заказ остаётся в истории клиента, стоимость не изменилась
    login_as(client_profile.user)
    history = c.get(reverse('client-dashboard')).context['orders']
    assert [(o.pk, o.status, o.total_price()) for o in history] == [(order.pk, 'done', Decimal('50.00'))]


@pytest.mark.parametrize('status', STATUSES)
def test_admin_can_create_order_in_each_state_and_master_sees_it(
        login_as, admin_user, client_profile, master, service, status):
    data = {'client': client_profile.pk, 'master': master.pk, 'services': [service.pk],
            'status': status}

    login_as(admin_user).post(reverse('order-add'), data)
    response = login_as(master.user).get(reverse('master-dashboard'))

    assert master_counts(response) == {s: int(s == status) for s in STATUSES}


def test_admin_cannot_create_order_in_unknown_state(login_as, admin_user, client_profile,
                                                    master, service):
    data = {'client': client_profile.pk, 'master': master.pk, 'services': [service.pk],
            'status': 'cancelled'}

    response = login_as(admin_user).post(reverse('order-add'), data)

    assert response.status_code == 200
    assert Order.objects.count() == 0
