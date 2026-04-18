import csv
import logging
from typing import Any

logger = logging.getLogger(__name__)

def read_csv_files(file_paths: list[str]) -> list[dict[str, Any]]:
    """
    Читает один или несколько CSV-файлов с метриками видео.
    Возвращает список словарей, каждый содержит ключи: title, ctr, retention_rate.
    ctr и retention_rate преобразуются в float.
    При ошибках (отсутствие колонок, нечисловые значения) логирует и пропускает проблемные строки/файлы.
    """
    all_records = []
    for path in file_paths:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                required = {'title', 'ctr', 'retention_rate'}
                if not required.issubset(reader.fieldnames):
                    err_msg = f"Файл {path} не содержит нужных колонок: {required}"
                    logger.error(err_msg)
                    continue  # пропускаем весь файл

                for row_num, row in enumerate(reader, start=2):  # строка 1 — заголовки
                    try:
                        record = {
                            'title': row['title'],
                            'ctr': float(row['ctr']),
                            'retention_rate': float(row['retention_rate'])
                        }
                        all_records.append(record)
                    except ValueError:
                        logger.warning(f"Файл {path}, строка {row_num}: нечисловое значение ctr или retention_rate, строка пропущена")

        except FileNotFoundError:
            logger.error(f"Файл не найден: {path}")
        except Exception as e:
            logger.error(f"Ошибка при чтении файла {path}: {e}")

    return all_records