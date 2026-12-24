# Лабораторна робота №2 — варіант 5

**Репозиторій:** [`psf/black`](https://github.com/psf/black)  
**Мова:** Python · **Ліцензія:** MIT  
**Призначення:** аналіз історії Git, релізів, розміру продукту, учасників і типів супроводу.

## Важливо про дані
Цей архів містить готові скрипти та документи. Фактичні CSV-файли потрібно згенерувати з повної Git-історії репозиторію на комп'ютері, де доступний GitHub. Я не підставляв вигадані числа замість результатів запуску.

## Запуск на комп'ютері
Встанови Git і Python 3.10+.

```bash
git clone https://github.com/psf/black.git repo
python -m pip install -r requirements.txt
python repo_metrics.py repo
python analysis.py
```

Після виконання з'являться:
- `commits.csv`
- `tags.csv`
- `ownership.csv`
- `evidence.csv`
- `release_size.csv`
- `sample30.csv`
- `analysis_output/` з графіками та `metrics_summary.json`

Скрипт бере історію з локальної копії `repo`, тому не залежить від лімітів GitHub API.

## Файли звіту
- `passport.md` — паспорт продукту з 12 полями.
- `sample30.md` — таблиця для ручної перевірки 30 комітів.
- `draft.md` — чернетка висновків до перевірки ШІ.
- `prompts.md`, `review.md`, `declaration.md` — робота з ШІ та декларація.
- `analysis.py` — побудова метрик і графіків.
- `repo_metrics.py` — створення CSV із Git-історії.

## Перед здачею
1. Запусти команди вище.
2. Перевір, що всі CSV створені й `analysis.py` завершується без помилок.
3. Відкрий `sample30.csv`, переглянь 30 комітів і заповни `own_category` вручну за змістом змін. Потім запусти `python analysis.py` ще раз.
4. Заповни фактичні значення в `draft.md` і `passport.md` за `metrics_summary.json`.
5. Переконайся, що в архіві є CSV, графіки та всі Markdown-файли.

## Джерела
- Репозиторій: https://github.com/psf/black
- GitHub API metadata: https://api.github.com/repos/psf/black
- SemVer 2.0.0: https://semver.org/
- ISO/IEC 25010:2023: https://www.iso.org/standard/78176.html
- Swanson, E. B. (1976), *The Dimensions of Maintenance*: https://doi.org/10.1109/TSE.1976.233534
- ISO/IEC/IEEE 14764: https://www.iso.org/standard/71101.html
