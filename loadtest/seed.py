"""Тестовые данные для нагрузки. Запуск (на отдельной БД, см. docs/LOAD_TEST_PLAN.md):
    python manage.py shell < loadtest/seed.py
"""
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User

from core.models import Client, Master, Order, Service, ServiceType

SERVICES = 200
ORDERS = 60

service_type, _ = ServiceType.objects.get_or_create(name='Нагрузочный тест')
services = []
for i in range(SERVICES):
    service, _ = Service.objects.get_or_create(
        name=f'Услуга {i:03d}', defaults={'price': Decimal(10 + i), 'service_type': service_type})
    services.append(service)

client_user, _ = User.objects.get_or_create(username='load_client')
client_user.set_password('load-pass-123')
client_user.save()
client, _ = Client.objects.get_or_create(
    user=client_user, defaults={'phone': '+375 (29) 111-11-11', 'birth_date': date(1990, 1, 1)})

master_user, _ = User.objects.get_or_create(username='load_master')
master_user.set_password('load-pass-123')
master_user.save()
master, _ = Master.objects.get_or_create(
    user=master_user, defaults={'phone': '+375 (29) 222-22-22', 'birth_date': date(1985, 5, 15)})

if Order.objects.filter(client=client).count() < ORDERS:
    for i in range(ORDERS):
        order = Order.objects.create(client=client, master=master, status='new')
        order.services.set(services[i:i + 3])

print(f'Готово: услуг {Service.objects.count()}, заказов {Order.objects.count()}')
