# python -m pytest --cov

import pytest
from reports import ClickbaitReport, get_report

def test_clickbait_filter():
    """Проверка фильтрации кликбейтных видео по критериям: CTR > 15 и удержание < 40.
    После вызова метода generate() проверяется, что в результате осталось ровно 2 записи,
    и что это именно A и D. Тест гарантирует, что бизнес-логика отбора кликбейта
    реализована корректно и не пропускает неподходящие видео.
    """
    data = [
        {'title': 'A', 'ctr': 20, 'retention_rate': 30},  # подходит
        {'title': 'B', 'ctr': 10, 'retention_rate': 30},  # ctr низкий
        {'title': 'C', 'ctr': 25, 'retention_rate': 50},  # удержание высокое
        {'title': 'D', 'ctr': 18, 'retention_rate': 35},  # подходит
    ]
    report = ClickbaitReport()
    result = report.generate(data)
    assert len(result) == 2
    titles = [r['title'] for r in result]
    assert 'A' in titles and 'D' in titles

def test_clickbait_sorting():
    """Проверка сортировки результатов по убыванию CTR.

        Все три записи в тестовых данных соответствуют критериям отбора (CTR > 15, удержание < 40),
        но имеют разные значения CTR: 30, 25, 28.

        Метод generate() должен вернуть список, отсортированный по убыванию CTR,
        то есть [30, 28, 25].
        """
    data = [
        {'title': 'X', 'ctr': 30, 'retention_rate': 20},
        {'title': 'Y', 'ctr': 25, 'retention_rate': 30},
        {'title': 'Z', 'ctr': 28, 'retention_rate': 35},
    ]
    report = ClickbaitReport()
    result = report.generate(data)
    assert [r['ctr'] for r in result] == [30, 28, 25]

def test_get_report_known():
    """Проверка, что функция get_report() возвращает правильный объект для известного типа отчёта.

        Для имени отчёта 'clickbait' функция должна вернуть экземпляр класса ClickbaitReport.
        Тест использует isinstance() для проверки типа. Это гарантирует, что регистрация отчётов работает,
        и что при добавлении нового отчёта (например, 'trending') он будет корректно распознаваться.
        """
    report = get_report('clickbait')
    assert isinstance(report, ClickbaitReport)

def test_get_report_unknown():
    """Проверка при запросе неизвестного типа отчёта.

        При вызове get_report('unknown') должно быть выброшено исключение ValueError
        с сообщением, содержащим текст "Неизвестный тип отчёта".

        Это защита от ошибочных параметров командной строки. Вместо молчаливого отказа
        или непредсказуемого поведения программа должна явно сообщить пользователю,
        что запрошенный отчёт не существует. Тест использует pytest.raises для проверки
        и исключения, и соответствия сообщения об ошибке.
        """
    with pytest.raises(ValueError, match="Неизвестный тип отчёта"):
        get_report('unknown')