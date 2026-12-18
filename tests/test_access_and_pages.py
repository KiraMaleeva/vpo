"""Интеграционные тесты: матрица прав доступа по ролям."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

# (имя маршрута, роль, ожидаемый статус). 302 — редирект на страницу входа.
ACCESS_MATRIX = [
    ('service-add', 'anonymous', 302), ('service-add', 'client', 302),
    ('service-add', 'master', 302), ('service-add', 'admin', 200),
    ('part-list', 'anonymous', 302), ('part-list', 'client', 302),
    ('part-list', 'master', 302), ('part-list', 'admin', 200),
    ('part-add', 'anonymous', 302), ('part-add', 'client', 302),
    ('part-add', 'master', 302), ('part-add', 'admin', 200),
    ('stats', 'anonymous', 302), ('stats', 'client', 302), ('stats', 'master', 302),
    ('order-list', 'anonymous', 302), ('order-list', 'client', 200),
    ('order-list', 'master', 200), ('order-list', 'admin', 200),
    ('order-add', 'anonymous', 302), ('order-add', 'client', 200),
    ('order-add', 'master', 403), ('order-add', 'admin', 200),
    ('master-dashboard', 'anonymous', 302), ('master-dashboard', 'client', 302),
    ('master-dashboard', 'master', 200), ('master-dashboard', 'admin', 302),
    ('client-dashboard', 'anonymous', 302), ('client-dashboard', 'client', 200),
    ('client-dashboard', 'master', 302), ('client-dashboard', 'admin', 302),
]


@pytest.mark.parametrize('url_name, role, expected', ACCESS_MATRIX)
def test_access_matrix(client_as, url_name, role, expected):
    test_client = client_as(role)

    response = test_client.get(reverse(url_name))

    assert response.status_code == expected
    if expected == 302:
        assert response.url.startswith('/accounts/login/')
