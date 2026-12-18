"""Общие константы и хелперы UI-тестов."""
import uuid

PASSWORD = 'Str0ng-pass-123'


def unique(prefix: str) -> str:
    """Уникальное значение, чтобы тесты не зависели друг от друга."""
    return f'{prefix}_{uuid.uuid4().hex[:8]}'
