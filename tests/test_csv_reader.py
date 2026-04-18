# python -m pytest

import pytest
import logging
import tempfile
from csv_reader import read_csv_files

def test_read_csv_files_single():
    """ Проверка, что базовая функциональность чтения и преобразования типов работает """

    # Создаём временный CSV
    content = (
        "title,ctr,retention_rate,views,likes,avg_watch_time\n"
        "Видео1,15.5,35,100,10,5.0\n"
        "Видео2,22.0,20,200,20,3.0\n"
    )
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write(content)
        path = f.name

    data = read_csv_files([path])
    assert len(data) == 2
    assert data[0]['title'] == 'Видео1'
    assert data[0]['ctr'] == 15.5
    assert data[0]['retention_rate'] == 35.0
    assert data[1]['ctr'] == 22.0

def test_read_csv_files_multiple():
    """ Проверка, что функция корректно объединяет данные из нескольких CSV-файлов """
    content1 = "title,ctr,retention_rate\nA,10.0,50\nB,20.0,30"
    content2 = "title,ctr,retention_rate\nC,30.0,20"
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f1, \
         tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f2:
        f1.write(content1)
        f2.write(content2)
        path1, path2 = f1.name, f2.name

    data = read_csv_files([path1, path2])
    assert len(data) == 3
    titles = [d['title'] for d in data]
    assert 'A' in titles and 'B' in titles and 'C' in titles

def test_missing_columns():
    """Проверка на файл, в котором отсутствуют обязательные колонки (title, ctr, retention_rate)"""

    content = "title,views\nВидео1,100"
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write(content)
        path = f.name

    data = read_csv_files([path])
    assert data == []

def test_invalid_numbers_skipped(caplog):
    """Проверка, что строки с нечисловыми значениями в колонках ctr или retention_rate пропускаются,
    а корректные строки сохраняются.
    Дополнительно проверяется, что в лог записываются предупреждения с указанием номеров проблемных строк (3 и 4).
    """

    caplog.set_level(logging.WARNING)
    content = "title,ctr,retention_rate\nGood,15.0,30\nBad,abc,40\nAnother,20,xyz"
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write(content)
        path = f.name
    data = read_csv_files([path])
    assert len(data) == 1
    assert data[0]['title'] == 'Good'
    warning_messages = [rec.message for rec in caplog.records if rec.levelno == logging.WARNING]
    assert len(warning_messages) == 2
    # Проверяем, что в сообщениях указаны номера строк (2 и 3)
    assert any("строка 3" in msg for msg in warning_messages)
    assert any("строка 4" in msg for msg in warning_messages)

def test_file_not_found(caplog):
    """Проверка обработки несуществующего файла."""

    caplog.set_level(logging.ERROR)
    data = read_csv_files(["nonexistent_file.csv"])
    assert data == []  # Несуществующий файл не даёт записей
    # Проверяем, что ошибка залогирована
    assert any("Файл не найден" in rec.message for rec in caplog.records)

def test_general_io_error(caplog):
    """Проверка обработки ошибки ввода-вывода (например, передана директория вместо файла)."""

    caplog.set_level(logging.ERROR)
    with tempfile.TemporaryDirectory() as tmpdir:
        data = read_csv_files([tmpdir])
        assert data == []
        assert any("Ошибка при чтении файла" in rec.message for rec in caplog.records)