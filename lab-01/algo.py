"""Перевірка контрольного символу ISSN. Варіант 5."""

from typing import Any


def issn_valid(issn: str) -> bool:
    """Повертає True, якщо ISSN має правильний формат і контрольний символ."""
    if not isinstance(issn, str):
        return False
    if len(issn) != 9:
        return False
    if issn[4] != "-":
        return False

    digits = issn[:4] + issn[5:8]
    check = issn[8]

    if not all("0" <= char <= "9" for char in digits):
        return False
    if not (("0" <= check <= "9") or check == "X"):
        return False

    weights = (8, 7, 6, 5, 4, 3, 2)
    total = sum(int(digit) * weight for digit, weight in zip(digits, weights))
    remainder = total % 11
    value = 11 - remainder

    if value == 10:
        expected = "X"
    elif value == 11:
        expected = "0"
    else:
        expected = str(value)

    return check == expected


def issn_valid_counted(issn: str) -> tuple[bool, int]:
    """Версія для навчального підрахунку кроків.

    Кроками вважаються виконані перевірки, ітерації циклу,
    множення, додавання, операція остачі та фінальне порівняння.
    """
    steps = 1  # перевірка типу
    if not isinstance(issn, str):
        return False, steps

    steps += 1  # перевірка довжини
    if len(issn) != 9:
        return False, steps

    steps += 1  # перевірка дефіса
    if issn[4] != "-":
        return False, steps

    digits = issn[:4] + issn[5:8]
    check = issn[8]

    steps += 1  # перевірка семи цифр
    if not all("0" <= char <= "9" for char in digits):
        return False, steps

    steps += 1  # перевірка контрольного символу
    if not (("0" <= check <= "9") or check == "X"):
        return False, steps

    total = 0
    for digit, weight in zip(digits, (8, 7, 6, 5, 4, 3, 2)):
        steps += 1  # одна ітерація циклу
        steps += 1  # множення
        product = int(digit) * weight
        steps += 1  # додавання
        total += product

    steps += 1  # остача від ділення
    remainder = total % 11
    steps += 1  # обчислення 11 - remainder
    value = 11 - remainder

    steps += 1  # вибір контрольного символу
    if value == 10:
        expected = "X"
    elif value == 11:
        expected = "0"
    else:
        expected = str(value)

    steps += 1  # фінальне порівняння
    return check == expected, steps


def run_tests() -> None:
    """Запускає автоматичні перевірки без сторонніх бібліотек."""
    tests: list[tuple[Any, bool, str]] = [
        ("0378-5955", True, "контрольний приклад"),
        ("0317-8471", True, "приклад ISSN"),
        ("1050-124X", True, "контрольний символ X"),
        ("0000-0000", True, "нульова сума"),
        ("0378-5954", False, "неправильний контрольний символ"),
        ("03785955", False, "немає дефіса"),
        ("0378 5955", False, "пробіл замість дефіса"),
        ("0378-595", False, "короткий рядок"),
        ("0378-59555", False, "довгий рядок"),
        ("037A-5955", False, "літера в основних цифрах"),
        ("1050-124x", False, "мала x"),
        ("１２３４-５６７８", False, "не ASCII-цифри"),
        ("", False, "порожній рядок"),
        (None, False, "None замість рядка"),
        (123456789, False, "число замість рядка"),
        ("0378/5955", False, "неправильний роздільник"),
        ("0378-595Y", False, "недопустимий контрольний символ"),
        ("-378-5955", False, "дефіс не на місці"),
    ]

    for number, (value, expected, description) in enumerate(tests, start=1):
        actual = issn_valid(value)
        assert actual is expected, (
            f"Тест {number} ({description}): очікувалося {expected}, отримано {actual}"
        )

    print(f"Усі тести пройдено: {len(tests)}")


if __name__ == "__main__":
    run_tests()
