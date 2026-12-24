# Джерела та методика

1. `psf/black` — https://github.com/psf/black
2. Git documentation — https://git-scm.com/docs
3. Semantic Versioning 2.0.0 — https://semver.org/
4. ISO/IEC 25010:2023 — https://www.iso.org/standard/78176.html
5. Swanson, E. B. (1976). The Dimensions of Maintenance. IEEE Transactions on Software Engineering. https://doi.org/10.1109/TSE.1976.233534
6. ISO/IEC/IEEE 14764 — https://www.iso.org/standard/71101.html

## Методичні визначення
- SemVer: MAJOR — несумісні зміни API; MINOR — нова сумісна функціональність; PATCH — сумісні виправлення.
- Супровід за Swanson: corrective, adaptive, perfective; preventive додано в подальших стандартах супроводу.
- Bus factor у цій роботі є спрощеним: кількість найактивніших ідентифікаторів, потрібних для досягнення 30%, 50% або 70% загальної кількості небот-комітів.
- Класифікатор комітів — евристика за subject; ручна категорія має ґрунтуватися на diff.
