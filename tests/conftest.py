"""Общие фикстуры для всех тестов."""
from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth.models import User

from core.models import (
    CarType,
    Master,
    Order,
    Part,
    PartType,
    Service,
    ServiceType,
)
from core.models import (
    Client as ClientProfile,
)

PASSWORD = 'Str0ng-pass-123'


@pytest.fixture(autouse=True)
def _isolated_settings(settings, tmp_path):
    """Быстрый хешер паролей и временный MEDIA_ROOT — тесты ничего не пишут в проект."""
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
    settings.MEDIA_ROOT = tmp_path / 'media'


# ───── Справочники ─────

@pytest.fixture
def service_type(db):
    return ServiceType.objects.create(name='Диагностика')


@pytest.fixture
def service(service_type):
    return Service.objects.create(
        name='Компьютерная диагностика', price=Decimal('50.00'), service_type=service_type)


@pytest.fixture
def part_type(db):
    return PartType.objects.create(name='Фильтры')


@pytest.fixture
def part(part_type):
    return Part.objects.create(
        name='Масляный фильтр', price=Decimal('12.50'), part_type=part_type, quantity=5)


# ───── Пользователи и роли ─────

@pytest.fixture
def make_client_profile(db):
    def _make(username='client1'):
        user = User.objects.create_user(username, password=PASSWORD)
        return ClientProfile.objects.create(
            user=user, phone='+375 (29) 111-11-11', birth_date=date(1990, 1, 1),
            car_type=CarType.objects.get_or_create(name='Легковой')[0])
    return _make


@pytest.fixture
def make_master(db):
    def _make(username='master1'):
        user = User.objects.create_user(username, password=PASSWORD)
        return Master.objects.create(
            user=user, phone='+375 (29) 222-22-22', birth_date=date(1985, 5, 15))
    return _make


@pytest.fixture
def client_profile(make_client_profile):
    return make_client_profile()


@pytest.fixture
def master(make_master):
    return make_master()


@pytest.fixture
def make_order(db):
    def _make(client, master, services=(), parts=(), status='new'):
        order = Order.objects.create(client=client, master=master, status=status)
        order.services.set(services)
        order.parts.set(parts)
        return order
    return _make


@pytest.fixture
def login_as(client):
    """login_as(user) -> тестовый клиент, залогиненный под user."""
    def _login(user):
        client.force_login(user)
        return client
    return _login


@pytest.fixture
def client_as(client, admin_user, make_client_profile, make_master):
    """client_as('anonymous'|'client'|'master'|'admin') -> тестовый клиент с нужной ролью."""
    def _client_as(role):
        users = {
            'admin': lambda: admin_user,
            'client': lambda: make_client_profile('role_client').user,
            'master': lambda: make_master('role_master').user,
        }
        if role != 'anonymous':
            client.force_login(users[role]())
        return client
    return _client_as
