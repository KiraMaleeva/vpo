"""Профиль нагрузки: гости (каталог) и авторизованные клиенты (заказы, корзина).

Запуск:
    locust -f loadtest/locustfile.py --host http://127.0.0.1:8000 --headless -u 20 -r 2 -t 5m --csv loadtest/results/load
Учётные данные клиента: LOAD_USER / LOAD_PASSWORD (по умолчанию load_client / load-pass-123).
"""
import os
import random
import re

from locust import HttpUser, between, task

WORDS = ['Услуга', '01', '1', 'Услуга 1', 'qq']
USER = os.getenv('LOAD_USER', 'load_client')
PASSWORD = os.getenv('LOAD_PASSWORD', 'load-pass-123')


def collect_service_ids(client):
    response = client.get('/services/', name='/services/ (init)')
    ids = re.findall(r'/services/(\d+)/', response.text)
    return sorted(set(ids)) or ['1']


class Visitor(HttpUser):
    """Гость: просматривает каталог, ищет, открывает карточки."""
    weight = 8
    wait_time = between(1, 3)

    def on_start(self):
        self.service_ids = collect_service_ids(self.client)

    @task(2)
    def home(self):
        self.client.get('/', name='/')

    @task(5)
    def catalog(self):
        self.client.get('/services/', name='/services/')

    @task(3)
    def search(self):
        self.client.get('/services/', params={'q': random.choice(WORDS)}, name='/services/?q=')

    @task(3)
    def detail(self):
        self.client.get(f'/services/{random.choice(self.service_ids)}/', name='/services/[id]/')

    @task(1)
    def news(self):
        self.client.get('/news/', name='/news/')

    @task(1)
    def cart(self):
        self.client.get('/cart/', name='/cart/')


class ClientUser(HttpUser):
    """Авторизованный клиент: заказы, кабинет, корзина."""
    weight = 2
    wait_time = between(1, 3)

    def on_start(self):
        self.client.get('/login/', name='/login/ (GET)')
        token = self.client.cookies.get('csrftoken', '')
        with self.client.post(
                '/login/', data={'username': USER, 'password': PASSWORD, 'csrfmiddlewaretoken': token},
                headers={'Referer': self.host + '/login/'}, allow_redirects=False,
                name='/login/ (POST)', catch_response=True) as response:
            if response.status_code == 302:
                response.success()
            else:
                response.failure(f'Вход не выполнен: {response.status_code}')
        self.service_ids = collect_service_ids(self.client)

    @task(3)
    def orders(self):
        self.client.get('/orders/', name='/orders/')

    @task(2)
    def dashboard(self):
        self.client.get('/dashboard/client/', name='/dashboard/client/')

    @task(2)
    def add_to_cart(self):
        token = self.client.cookies.get('csrftoken', '')
        self.client.post(
            f'/cart/add/{random.choice(self.service_ids)}/', headers={'X-CSRFToken': token}, name='/cart/add/[id]/')
