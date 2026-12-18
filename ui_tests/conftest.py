"""Фикстуры UI-тестов: живой сервер Django, свои данные в каждом тесте, скриншот при падении."""
import os
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth.models import User

from ui_helpers import PASSWORD, unique

# Playwright (sync) работает в asyncio-цикле, а ORM Django это запрещает по умолчанию.
os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')

ARTIFACTS = Path(__file__).parent / 'artifacts'


@pytest.fixture(scope='session')
def browser_context_args(browser_context_args):
    return {**browser_context_args, 'viewport': {'width': 1280, 'height': 800}, 'locale': 'ru-RU'}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """При падении теста сохраняем скриншот страницы."""
    outcome = yield
    report = outcome.get_result()
    page = item.funcargs.get('page')
    if report.when == 'call' and report.failed and page is not None:
        ARTIFACTS.mkdir(exist_ok=True)
        name = re.sub(r'[^\w.-]+', '_', item.name)
        page.screenshot(path=str(ARTIFACTS / f'{name}.png'), full_page=True)


# ───── Тестовые данные: создаются заново в каждом тесте ─────

@pytest.fixture
def plain_user(live_server):
    user = User.objects.create_user(unique('user'), password=PASSWORD)
    return user


@pytest.fixture
def admin_account(live_server):
    return User.objects.create_superuser(unique('admin'), password=PASSWORD)


@pytest.fixture
def service_type(live_server):
    from core.models import ServiceType
    return ServiceType.objects.create(name=unique('Тип'))


@pytest.fixture
def make_service(service_type):
    from core.models import Service

    def _make(name=None, price='100'):
        return Service.objects.create(
            name=name or unique('Услуга'), price=Decimal(price), service_type=service_type)
    return _make


@pytest.fixture
def master_account(live_server):
    from core.models import Master
    user = User.objects.create_user(unique('master'), password=PASSWORD)
    Master.objects.create(user=user, phone='+375 (29) 222-22-22', birth_date=date(1985, 5, 15))
    return user


@pytest.fixture
def client_account(live_server):
    from core.models import Client
    user = User.objects.create_user(unique('client'), password=PASSWORD)
    Client.objects.create(user=user, phone='+375 (29) 111-11-11', birth_date=date(1990, 1, 1))
    return user