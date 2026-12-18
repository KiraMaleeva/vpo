"""Модульные тесты вспомогательных функций views (БД и сессия заменены моками)."""
from unittest.mock import Mock, patch

import pytest

from core import views


@pytest.mark.parametrize('attrs, is_master, is_client', [
    ([], False, False),
    (['master'], True, False),
    (['client'], False, True),
    (['master', 'client'], True, True),
])
def test_role_helpers(attrs, is_master, is_client):
    user = Mock(spec=attrs)   # hasattr(user, 'master') истинно только если атрибут в spec

    assert views.is_master(user) is is_master
    assert views.is_client(user) is is_client


def test_get_cart_creates_session_when_missing():
    session = Mock()
    session.session_key = None
    session.create.side_effect = lambda: setattr(session, 'session_key', 'abc123')
    request = Mock(session=session)

    with patch.object(views.Cart.objects, 'get_or_create', return_value=('CART', True)) as get_or_create:
        result = views._get_cart(request)

    session.create.assert_called_once_with()
    get_or_create.assert_called_once_with(session_key='abc123')
    assert result == 'CART'


def test_get_cart_reuses_existing_session():
    session = Mock()
    session.session_key = 'existing'
    request = Mock(session=session)

    with patch.object(views.Cart.objects, 'get_or_create', return_value=('CART', False)) as get_or_create:
        views._get_cart(request)

    session.create.assert_not_called()
    get_or_create.assert_called_once_with(session_key='existing')
