from abc import ABC, abstractmethod
from typing import Any

class Report(ABC):
    """
        Абстрактный базовый класс для всех отчётов.
        Определяет интерфейс, которому должны следовать все конкретные отчёты.
    """
    @abstractmethod
    def generate(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
                Абстрактный метод генерации отчёта.
                Args:
                    data: Список словарей с данными о видео.
                          Каждый словарь должен содержать как минимум ключи:
                          'title' (название видео), 'ctr' (кликабельность в %),
                          'retention_rate' (удержание в %).
                Returns:
                    Отфильтрованный и отсортированный список словарей,
                    соответствующих критериям конкретного отчёта.
        """
        pass

class ClickbaitReport(Report):
    """
        Отчёт для выявления кликбейтных видео.
        Критерии:
            - CTR > 15%
            - Удержание (retention_rate) < 40%
        Результат сортируется по убыванию CTR.
    """
    def generate(self, data: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
         Генерирует список кликбейтных видео.
         Args:
             data: Список словарей с данными видео.
         Returns:
             Список видео, удовлетворяющих условиям, отсортированный по CTR.
         """
        filtered = [
            item for item in data
            if item['ctr'] > 15 and item['retention_rate'] < 40
        ]
        return sorted(filtered, key=lambda x: x['ctr'], reverse=True)

# Реестр доступных типов отчётов.
# Ключ — имя отчёта (строковый идентификатор), значение — экземпляр соответствующего класса.
REPORTS = {
    'clickbait': ClickbaitReport(),
}

def get_report(name: str) -> Report:
    """
        Возвращает экземпляр отчёта по его имени.
        Args:
            name: Строковый идентификатор отчёта (например, 'clickbait').
        Returns:
            Экземпляр класса, реализующего интерфейс Report.
        Raises:
            ValueError: Если отчёт с указанным именем не зарегистрирован в REPORTS.
    """
    if name not in REPORTS:
        raise ValueError(f"Неизвестный тип отчёта: {name}. Доступны: {list(REPORTS.keys())}")
    return REPORTS[name]