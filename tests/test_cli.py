import sys
import logging
import pytest
from unittest.mock import patch, MagicMock
from cli import setup_logging, main

# ----------------------------------------------------------------------
# Тесты для setup_logging
# ----------------------------------------------------------------------

def test_setup_logging_creates_dir_and_log_file(tmp_path, monkeypatch):
    """Проверка, что setup_logging создаёт папку logs и формирует корректное имя лог-файла."""
    logging.root.handlers.clear()

    monkeypatch.chdir(tmp_path)

    # Создаём цепочку MagicMock для datetime.now().strftime()
    mock_now = MagicMock()
    mock_now.strftime.return_value = "20250101_120000"
    mock_datetime = MagicMock()
    mock_datetime.now.return_value = mock_now

    monkeypatch.setattr("cli.datetime", mock_datetime)

    files = ["data1.csv", "data2.csv"]
    logger = setup_logging(files)

    logs_dir = tmp_path / "logs"
    assert logs_dir.exists()
    assert logs_dir.is_dir()

    expected_log_path = logs_dir / "20250101_120000_data1_data2.log"
    assert expected_log_path.exists()

    # Проверяем, что лог-файл содержит сообщение
    with open(expected_log_path, 'r', encoding='utf-8') as f:
        content = f.read()
        assert "Лог-файл создан:" in content

    # Проверяем, что логгер вернулся (не None) и является экземпляром Logger
    assert logger is not None
    # Имя логгера может быть 'cli' или '__main__' в зависимости от контекста,
    # поэтому проверяем только, что оно не пустое и является строкой
    assert isinstance(logger.name, str)
    assert len(logger.name) > 0

def test_setup_logging_truncates_long_filename(tmp_path, monkeypatch):
    """Проверяет, что длинное имя файла усекается до 200 символов."""
    logging.root.handlers.clear()

    monkeypatch.chdir(tmp_path)

    # Создаём цепочку MagicMock для datetime.now().strftime()
    mock_now = MagicMock()
    mock_now.strftime.return_value = "20250101_120000"
    mock_datetime = MagicMock()
    mock_datetime.now.return_value = mock_now

    monkeypatch.setattr("cli.datetime", mock_datetime)

    long_name = "a" * 250
    files = [f"{long_name}.csv"]
    setup_logging(files)

    logs_dir = tmp_path / "logs"
    # Находим файл лога (он один)
    log_files = list(logs_dir.glob("*.log"))
    assert len(log_files) == 1
    log_filename = log_files[0].name
    # Имя файла должно быть усечено (не длиннее 255 символов с учётом пути)
    assert len(log_filename) < 255
    assert log_filename.endswith("....log")
    # Проверяем, что оригинальное длинное имя обрезано
    assert len(log_filename) < len("20250101_120000_" + "a"*250 + ".log")

# ----------------------------------------------------------------------
# Фикстура для main (с моком sys.exit, выбрасывающим SystemExit)
# ----------------------------------------------------------------------

@pytest.fixture
def mock_main_dependencies():
    """Подменяет зависимости main, включая sys.exit."""

    with patch('cli.setup_logging') as mock_setup_logging, \
         patch('cli.read_csv_files') as mock_read_csv, \
         patch('cli.get_report') as mock_get_report, \
         patch('cli.tabulate') as mock_tabulate, \
         patch('cli.print') as mock_print, \
         patch('sys.exit') as mock_exit, \
         patch('cli.logging.getLogger') as mock_logger_getter:

        # Настраиваем sys.exit так, чтобы он выбрасывал исключение, имитируя реальный выход
        mock_exit.side_effect = SystemExit

        mock_logger = MagicMock()
        mock_logger_getter.return_value = mock_logger
        mock_setup_logging.return_value = mock_logger

        yield {
            'setup_logging': mock_setup_logging,
            'read_csv': mock_read_csv,
            'get_report': mock_get_report,
            'tabulate': mock_tabulate,
            'print': mock_print,
            'exit': mock_exit,
            'logger': mock_logger
        }

# ----------------------------------------------------------------------
# Тесты для main
# ----------------------------------------------------------------------

def test_main_success_with_data(mock_main_dependencies):
    """Успешный сценарий: есть данные, отчёт не пуст, выводится таблица."""

    mock = mock_main_dependencies
    mock['read_csv'].return_value = [{'title': 'A', 'ctr': 20, 'retention_rate': 30}]
    mock_report = MagicMock()
    mock_report.generate.return_value = [{'title': 'A', 'ctr': 20, 'retention_rate': 30}]
    mock['get_report'].return_value = mock_report

    test_args = ['cli.py', '--files', 'file.csv', '--report', 'clickbait']
    with patch.object(sys, 'argv', test_args):
        main()

    mock['setup_logging'].assert_called_once_with(['file.csv'])
    mock['read_csv'].assert_called_once_with(['file.csv'])
    mock['get_report'].assert_called_once_with('clickbait')
    mock_report.generate.assert_called_once_with(mock['read_csv'].return_value)
    mock['tabulate'].assert_called_once()
    mock['print'].assert_called_once()
    mock['logger'].info.assert_any_call("Отчёт 'clickbait' сформирован: 1 записей")

def test_main_empty_report(mock_main_dependencies):
    """Сценарий: данные есть, но отчёт пуст (нет подходящих видео)."""

    mock = mock_main_dependencies
    mock['read_csv'].return_value = [{'title': 'B', 'ctr': 10, 'retention_rate': 50}]
    mock_report = MagicMock()
    mock_report.generate.return_value = []
    mock['get_report'].return_value = mock_report

    test_args = ['cli.py', '--files', 'file.csv', '--report', 'clickbait']
    with patch.object(sys, 'argv', test_args):
        main()

    mock['print'].assert_called_once_with("Нет видео, соответствующих условиям отчёта.")
    mock['logger'].info.assert_called_with("Отчёт пуст — нет подходящих видео")
    mock['tabulate'].assert_not_called()

def test_main_no_valid_data(mock_main_dependencies):
    """Сценарий: read_csv_files вернул пустой список (нет валидных данных)."""

    mock = mock_main_dependencies
    mock['read_csv'].return_value = []

    test_args = ['cli.py', '--files', 'file.csv']
    with patch.object(sys, 'argv', test_args):
        main()

    mock['logger'].warning.assert_called_with("Нет валидных данных для анализа.")
    mock['get_report'].assert_not_called()
    mock['print'].assert_not_called()

def test_main_read_csv_critical_error(mock_main_dependencies):
    """Сценарий: критическая ошибка при чтении файлов (исключение)."""

    mock = mock_main_dependencies
    mock['read_csv'].side_effect = Exception("Boom")

    test_args = ['cli.py', '--files', 'bad.csv']
    with patch.object(sys, 'argv', test_args):
        with pytest.raises(SystemExit):
            main()

    mock['logger'].exception.assert_called_with("Критическая ошибка при чтении файлов")
    mock['exit'].assert_called_once_with(1)

def test_main_unknown_report(mock_main_dependencies):
    """Сценарий: передан неизвестный тип отчёта -> ValueError."""

    mock = mock_main_dependencies
    mock['read_csv'].return_value = [{'title': 'A', 'ctr': 20, 'retention_rate': 30}]
    mock['get_report'].side_effect = ValueError("Неизвестный тип отчёта: unknown")

    test_args = ['cli.py', '--files', 'file.csv', '--report', 'unknown']
    with patch.object(sys, 'argv', test_args):
        main()

    mock['logger'].error.assert_called_with("Ошибка генерации отчёта: Неизвестный тип отчёта: unknown")
    mock['exit'].assert_not_called()

def test_main_unexpected_generate_error(mock_main_dependencies):
    """Сценарий: непредвиденная ошибка при генерации отчёта (не ValueError)."""

    mock = mock_main_dependencies
    mock['read_csv'].return_value = [{'title': 'A', 'ctr': 20, 'retention_rate': 30}]
    mock_report = MagicMock()
    mock_report.generate.side_effect = RuntimeError("Something went wrong")
    mock['get_report'].return_value = mock_report

    test_args = ['cli.py', '--files', 'file.csv']
    with patch.object(sys, 'argv', test_args):
        with pytest.raises(SystemExit):
            main()

    mock['logger'].exception.assert_called_with("Непредвиденная ошибка при генерации отчёта")
    mock['exit'].assert_called_once_with(1)
