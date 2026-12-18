"""График «время отклика — число пользователей» и поиск точки деградации.

Использование: python loadtest/plot_results.py loadtest/results/stress [порог_p95_мс] [порог_ошибок_%]
Читает <префикс>_stats_history.csv (формат Locust, строки Aggregated).
"""
import csv
import statistics
import sys
from collections import defaultdict

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402


def load(prefix):
    steps = defaultdict(lambda: {'p50': [], 'p95': [], 'rps': [], 'fail': []})
    with open(f'{prefix}_stats_history.csv', encoding='utf8') as f:
        for row in csv.DictReader(f):
            if row['Name'] != 'Aggregated' or not row['User Count'] or row['95%'] in ('', 'N/A'):
                continue
            users = int(row['User Count'])
            rps = float(row['Requests/s'] or 0)
            steps[users]['p50'].append(float(row['50%']))
            steps[users]['p95'].append(float(row['95%']))
            steps[users]['rps'].append(rps)
            steps[users]['fail'].append(float(row['Failures/s'] or 0) / rps * 100 if rps else 0.0)
    return {u: {k: statistics.median(v) for k, v in d.items()} for u, d in sorted(steps.items())}


def main():
    prefix = sys.argv[1]
    p95_limit = float(sys.argv[2]) if len(sys.argv) > 2 else 1000.0
    err_limit = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    data = load(prefix)
    users = list(data)

    degradation = next((u for u in users if data[u]['p95'] > p95_limit or data[u]['fail'] > err_limit), None)

    print(f'{"Users":>6} {"RPS":>8} {"p50, мс":>9} {"p95, мс":>9} {"Ошибки, %":>10}')
    for u in users:
        d = data[u]
        print(f'{u:>6} {d["rps"]:>8.1f} {d["p50"]:>9.0f} {d["p95"]:>9.0f} {d["fail"]:>10.2f}')
    print(f'\nТочка деградации (p95 > {p95_limit:.0f} мс или ошибок > {err_limit}%): '
          f'{degradation if degradation is not None else "не достигнута"} пользователей')

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(users, [data[u]['p50'] for u in users], marker='o', label='p50')
    ax.plot(users, [data[u]['p95'] for u in users], marker='o', label='p95')
    ax.axhline(p95_limit, color='red', linestyle='--', label=f'порог {p95_limit:.0f} мс')
    if degradation is not None:
        ax.axvline(degradation, color='gray', linestyle=':', label=f'деградация: {degradation} польз.')
    ax.set_xlabel('Число одновременных пользователей')
    ax.set_ylabel('Время отклика, мс')
    ax.set_title('Время отклика в зависимости от нагрузки')
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    out = f'{prefix}_response_time.png'
    fig.savefig(out, dpi=130)
    print('График:', out)


if __name__ == '__main__':
    main()
