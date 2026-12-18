"""UI-тесты (Playwright, sync). Запуск: pytest ui_tests --no-cov [--browser chromium --browser firefox --browser webkit]."""
import re

import pytest
from playwright.sync_api import expect

from ui_helpers import PASSWORD, unique
from ui_pages import (
    BasePage, LoginPage, OrderFormPage, RegisterPage, ServiceFormPage, ServicesPage, expect_logged_in_as,
)


# ───── Аутентификация ─────

def test_login_shows_user_in_header(page, live_server, plain_user):
    login = LoginPage(page, live_server.url).open()

    login.login(plain_user.username, PASSWORD)

    expect(page).to_have_url(live_server.url + '/')
    expect_logged_in_as(login, plain_user.username)


def test_login_with_wrong_password_stays_on_login(page, live_server, plain_user):
    login = LoginPage(page, live_server.url).open()

    login.login(plain_user.username, 'wrong-password', expect_success=False)

    expect(page).to_have_url(re.compile(r'/login/'))
    expect(login.logout_button).to_have_count(0)


def test_register_logs_new_user_in(page, live_server, db):
    username = unique('new')
    register = RegisterPage(page, live_server.url).open()

    register.register(username, PASSWORD)

    expect(page).to_have_url(live_server.url + '/')
    expect_logged_in_as(register, username)


def test_logout_returns_to_anonymous_state(page, live_server, plain_user):
    login = LoginPage(page, live_server.url).open().login(plain_user.username, PASSWORD)
    expect(login.logout_button).to_be_visible()

    login.logout_button.click()

    expect(login.login_link).to_be_visible()


def test_guest_is_redirected_from_orders_to_login(page, live_server, db):
    page.goto(live_server.url + '/orders/')

    expect(page).to_have_url(re.compile(r'/accounts/login/'))


# ───── Каталог ─────

def test_services_search_shows_only_matching(page, live_server, make_service):
    wanted = make_service(unique('Замена масла'))
    other = make_service(unique('Покраска'))

    services = ServicesPage(page, live_server.url).search('масла')

    expect(services.service(wanted.name)).to_be_visible()
    expect(services.service(other.name)).to_have_count(0)


def test_unknown_service_returns_404(page, live_server, db):
    response = page.goto(live_server.url + '/services/999999/')

    assert response.status == 404


# ───── Формы ─────

def test_admin_creates_service_through_ui(page, live_server, admin_account, service_type):
    LoginPage(page, live_server.url).open().login(admin_account.username, PASSWORD)
    name = unique('Новая услуга')

    ServiceFormPage(page, live_server.url).open().create(name, '150.50', service_type.name)

    expect(page).to_have_url(re.compile(r'/services/'))
    expect(page.get_by_text(name)).to_be_visible()


def test_client_creates_order_through_ui(page, live_server, client_account, master_account, make_service):
    make_service()
    LoginPage(page, live_server.url).open().login(client_account.username, PASSWORD)

    OrderFormPage(page, live_server.url).open().create(master_account.username)

    expect(page).to_have_url(live_server.url + '/orders/')


# ───── Вёрстка, интерактивность, консоль ─────

def test_logo_leads_to_home(page, live_server, db):
    BasePage(page, live_server.url).open()
    page.goto(live_server.url + '/services/')
    base = BasePage(page, live_server.url)

    base.logo.click()

    expect(page).to_have_url(live_server.url + '/')


def test_favicon_is_declared(page, live_server, db):
    home = BasePage(page, live_server.url).open()

    expect(home.favicon).to_have_attribute('href', re.compile(r'favicon'))


@pytest.mark.parametrize('width', [360, 768, 1280])
def test_home_has_no_horizontal_scroll(page, live_server, db, width):
    page.set_viewport_size({'width': width, 'height': 800})

    BasePage(page, live_server.url).open()
    page.wait_for_load_state('load')

    overflow = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
    assert overflow <= 5, f'горизонтальная прокрутка: +{overflow}px при ширине {width}px'


def test_home_has_no_console_errors_or_failed_requests(page, live_server, db):
    problems = []
    page.on('console', lambda msg: problems.append(f'console: {msg.text}') if msg.type == 'error' else None)
    page.on('response', lambda r: problems.append(f'{r.status} {r.url}') if r.status >= 400 else None)

    page.goto(live_server.url + '/', wait_until='networkidle')

    assert problems == []

