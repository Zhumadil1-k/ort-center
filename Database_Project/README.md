# Database_Project — вариант 30 «Сеть образовательных центров» (ОРТ)

| Папка / файл | Содержимое |
|---|---|
| `documentation/Report.docx` | отчёт: 39 стр. основной части + приложения А (60 запросов с результатами), Б (код объектов БД), В (экраны) |
| `documentation/ER_Diagram.png` | ER-диаграмма (21 таблица, 29 FK), построена по метаданным БД |
| `documentation/Data_Dictionary.xlsx` | словарь данных: таблицы, столбцы, связи, CHECK |
| `sql/01…13_*.sql` | создание БД, таблицы, данные, запросы, VIEW, функции, процедуры, триггеры, транзакции, индексы, роли, тесты |
| `backup/` | `database_backup.sql`, `database_backup.dump`, `backup_restore.ps1`, журнал `backup_restore.log` |
| `screenshots/` | интерфейс приложения и вывод консоли (EXPLAIN, изоляция, бэкап) |
| `presentation/Project_Presentation.pptx` | презентация для защиты (13 слайдов) |
| `results/*.out` | вывод каждого SQL-скрипта и эксперимента с изоляцией |
| `generator/` | `generate_data.py` (данные), `isolation_experiment.py`, `make_docs_assets.py`, `build_report.py`, `build_presentation.py` |
| `setup_database.ps1` | выполняет 01…13 по порядку |

Запуск: `powershell -ExecutionPolicy Bypass -File setup_database.ps1 -Password ВАШ_ПАРОЛЬ`.
Подробно о бэкенде и фронтенде — в `../README.md`.
