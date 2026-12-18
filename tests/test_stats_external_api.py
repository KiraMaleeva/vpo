"""Страница статистики: HTTP-заглушки (responses) вместо реальных внешних сервисов."""
import base64
import re
from decimal import Decimal

import pytest
import requests
import responses
from django.urls import reverse

from core.models import Service, ServiceType

pytestmark = pytest.mark.django_db

WEATHER_URL = re.compile(r'https://wttr\.in/Minsk.*')
CURRENCY_URL = 'https://api.exchangerate-api.com/v4/latest/USD'
WEATHER_OK = {'current_condition': [{'temp_C': '7', 'weatherDesc': [{'value': 'Cloudy'}]}]}
CURRENCY_OK = {'base': 'USD', 'rates': {'BYN': 3.3, 'EUR': 0.9}}


def open_stats(login_as, admin_user):
    return login_as(admin_user).get(reverse('stats'))


@responses.activate
def test_stats_uses_data_from_external_services(login_as, admin_user):
    responses.add(responses.GET, WEATHER_URL, json=WEATHER_OK, status=200)
    responses.add(responses.GET, CURRENCY_URL, json=CURRENCY_OK, status=200)

    response = open_stats(login_as, admin_user)

    assert response.status_code == 200
    assert response.context['weather'] == {'temp': '7', 'description': 'Cloudy'}
    assert response.context['currency']['rates']['BYN'] == 3.3
    assert len(responses.calls) == 2


@responses.activate
def test_page_survives_timeouts_of_both_services(login_as, admin_user):
    responses.add(responses.GET, WEATHER_URL, body=requests.exceptions.Timeout('slow'))
    responses.add(responses.GET, CURRENCY_URL, body=requests.exceptions.ConnectionError('down'))

    response = open_stats(login_as, admin_user)

    assert response.status_code == 200
    assert response.context['weather'] is None
    assert response.context['currency'] is None


@responses.activate
def test_page_survives_when_no_network_stubs_registered(login_as, admin_user):
    response = open_stats(login_as, admin_user)   # responses бросает ConnectionError

    assert response.status_code == 200
    assert response.context['weather'] is None


@responses.activate
def test_stats_on_empty_database(login_as, admin_user):
    response = open_stats(login_as, admin_user)

    assert response.context['total_orders'] == 0
    assert response.context['avg_price'] == 0
    assert response.context['median_price'] == 0
    assert response.context['chart'] is None
    assert response.context['most_ordered_type'] is None


@responses.activate
def test_stats_aggregates_prices_types_and_chart(login_as, admin_user, service_type):
    other = ServiceType.objects.create(name='Кузов')
    for name, price, st in [('A', '100', service_type), ('B', '200', service_type), ('C', '600', other)]:
        Service.objects.create(name=name, price=Decimal(price), service_type=st)

    response = open_stats(login_as, admin_user)

    assert response.context['avg_price'] == 300
    assert response.context['median_price'] == 200
    top = response.context['popular_types'][0]
    assert (top.name, top.service_count) == ('Диагностика', 2)
    assert base64.b64decode(response.context['chart'])[:8] == b'\x89PNG\r\n\x1a\n'