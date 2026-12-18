"""Стресс-тест: ступенчатый рост числа пользователей до max_users, затем спад и проверка восстановления.

Запуск:
    locust -f loadtest/locust_stress.py --host http://127.0.0.1:8000 --headless --csv loadtest/results/stress
"""
from locust import LoadTestShape

from locustfile import ClientUser, Visitor  # noqa: F401  (классы пользователей подхватывает Locust)


class StepLoadShape(LoadTestShape):
    step_users = 10        # на сколько пользователей растём за шаг
    step_time = 30         # секунд на шаг
    max_users = 200        # потолок роста
    spawn_rate = 10
    recovery_users = 5     # нагрузка после спада
    recovery_time = 60     # секунд наблюдения за восстановлением

    def tick(self):
        run_time = self.get_run_time()
        ramp_time = (self.max_users // self.step_users) * self.step_time
        if run_time < ramp_time:
            return (int(run_time // self.step_time) + 1) * self.step_users, self.spawn_rate
        if run_time < ramp_time + self.recovery_time:
            return self.recovery_users, self.spawn_rate
        return None
