"""Page Object'ы для UI-тестов. Селекторы опираются на base.html и имена полей Django-форм."""
from playwright.sync_api import Page, expect


class BasePage:
    path = '/'

    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url.rstrip('/')

    def open(self):
        self.page.goto(self.base_url + self.path)
        return self

    # --- общие элементы шапки (base.html) ---
    @property
    def logo(self):
        return self.page.locator('a.logo-link')

    @property
    def logout_button(self):
        return self.page.locator("form.logout-form button[type='submit']")

    @property
    def login_link(self):
        return self.page.get_by_role('link', name='Войти', exact=True)

    @property
    def favicon(self):
        return self.page.locator("link[rel='icon']")

    def submit(self, field_name: str):
        """Нажать submit в форме, содержащей поле field_name."""
        self.page.locator(f"form:has([name='{field_name}']) [type='submit']").click()


class LoginPage(BasePage):
    path = '/login/'

    def login(self, username: str, password: str, expect_success: bool = True):
        self.page.locator("input[name='username']").fill(username)
        self.page.locator("input[name='password']").fill(password)
        self.submit('username')
        if expect_success:
            self.logout_button.wait_for(state='visible', timeout=5000)
        else:
            self.page.wait_for_load_state('networkidle')
        return self


class RegisterPage(BasePage):
    path = '/register/'

    def register(self, username: str, password: str):
        self.page.locator("input[name='username']").fill(username)
        self.page.locator("input[name='password1']").fill(password)
        self.page.locator("input[name='password2']").fill(password)
        self.submit('password1')
        # Ждем завершения регистрации
        self.logout_button.wait_for(state='visible', timeout=5000)
        return self


class ServicesPage(BasePage):
    path = '/services/'

    def search(self, query: str):
        self.page.goto(f'{self.base_url}{self.path}?q={query}')
        return self

    def service(self, name: str):
        return self.page.get_by_text(name)


class ServiceFormPage(BasePage):
    path = '/services/add/'

    def create(self, name: str, price: str, service_type_label: str):
        self.page.locator("input[name='name']").fill(name)
        self.page.locator("input[name='price']").fill(price)
        self.page.locator("select[name='service_type']").select_option(label=service_type_label)
        self.submit('price')
        return self


class OrderFormPage(BasePage):
    path = '/orders/add/'

    def create(self, master_label: str):
        self.page.locator("select[name='master']").select_option(label=master_label)
        self.page.locator("input[name='services']").first.check()
        self.submit('master')
        return self


def expect_logged_in_as(page: BasePage, username: str):
    expect(page.logout_button).to_contain_text(username)