# python cli.py --files stats1.csv stats2.csv --report clickbait

import argparse
import logging
import os
import sys
from datetime import datetime
from tabulate import tabulate
from csv_reader import read_csv_files
from reports import get_report

def setup_logging(files):
    """Настройка логирования: создаёт папку logs и файл с именем на основе даты+времени+имён файлов."""
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)

    # Базовые имена файлов (без пути) для имени лога
    base_names = []
    for f in files:
        name = os.path.basename(f).replace('.csv', '')  # убираем расширение
        base_names.append(name)
    files_str = "_".join(base_names)
    # Ограничим длину имени файла, чтобы избежать ошибок ОС (255 символов)
    if len(files_str) > 200:
        files_str = files_str[:200] + "..."
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"{timestamp}_{files_str}.log"
    log_path = os.path.join(log_dir, log_filename)

    # Настройка корневого логгера
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_path, encoding='utf-8'),
            logging.StreamHandler(sys.stderr)  # также выводим ошибки в stderr
        ]
    )
    logger = logging.getLogger(__name__)
    logger.info(f"Лог-файл создан: {log_path}")
    return logger

def main():
    """
        Главная точка входа для анализа метрик YouTube-видео.

        Считывает аргументы командной строки (пути к CSV-файлам и тип отчёта),
        настраивает логирование, загружает данные из указанных файлов,
        генерирует аналитический отчёт заданного типа и выводит результат
        в консоль в виде таблицы.

        Параметры командной строки:
            --files : одно или несколько имён CSV-файлов (обязательный параметр)
            --report : тип отчёта (по умолчанию 'clickbait')

        Возвращает:
            None. В случае критических ошибок завершает работу с кодом 1.
    """
    parser = argparse.ArgumentParser(description='Анализ метрик YouTube-видео')
    parser.add_argument('--files', nargs='+', required=True,
                        help='Пути к CSV-файлам с данными')
    parser.add_argument('--report', default='clickbait',
                        help='Тип отчёта (по умолчанию clickbait)')
    args = parser.parse_args()

    # Настройка логирования ДО чтения файлов, чтобы ошибки попали в лог
    logger = setup_logging(args.files)

    # Чтение данных из всех файлов
    try:
        all_data = read_csv_files(args.files)
    except Exception:
        logger.exception("Критическая ошибка при чтении файлов")
        sys.exit(1)

    if not all_data:
        logger.warning("Нет валидных данных для анализа.")
        return

    # Генерация отчёта
    try:
        report = get_report(args.report)
        result = report.generate(all_data)
    except ValueError as e:
        logger.error(f"Ошибка генерации отчёта: {e}")
        return
    except Exception as e:
        logger.exception("Непредвиденная ошибка при генерации отчёта")
        sys.exit(1)

    # Вывод в консоль
    if result:
        table = [[item['title'], item['ctr'], item['retention_rate']] for item in result]
        headers = ['title', 'ctr', 'retention_rate']
        print(tabulate(table, headers=headers, tablefmt='grid'))
        logger.info(f"Отчёт '{args.report}' сформирован: {len(result)} записей")
    else:
        print("Нет видео, соответствующих условиям отчёта.")
        logger.info("Отчёт пуст — нет подходящих видео")

if __name__ == '__main__':
    main()