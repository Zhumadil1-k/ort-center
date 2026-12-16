"""
Собирает src/main/resources/schema.sql и data.sql для Spring Boot
из скриптов лабораторной по БД (Database_Project/sql).

schema.sql = таблицы (02) + представления (06) + функции (07) + процедуры (08)
             + триггеры (09) + индексы рабочих таблиц (11), без демонстрационных запросов.
data.sql   = данные (03). Пользовательские триггеры на время загрузки отключаются
             (ALTER TABLE ... DISABLE TRIGGER USER), т.к. исторические данные
             содержат завершённые группы, в которые триггер записи не пускает.

Запуск:  python Database_Project/generator/build_spring_sql.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SQL = ROOT / "Database_Project" / "sql"
OUT = ROOT / "src" / "main" / "resources"


def read(name: str) -> str:
    return (SQL / name).read_text(encoding="utf-8")


def cut(text: str, marker: str) -> str:
    """Отрезает демонстрационную часть файла, начиная со строки-маркера."""
    i = text.find(marker)
    if i < 0:
        raise SystemExit(f"marker not found: {marker!r}")
    return text[:i].rstrip() + "\n"


def indexes() -> str:
    lines = [l for l in read("11_indexes.sql").splitlines()
             if l.startswith("CREATE INDEX IF NOT EXISTS")]
    return "-- Индексы рабочих таблиц (из 11_indexes.sql)\n" + "\n".join(lines) + "\n"


HEADER = """-- =====================================================================
-- schema.sql — схема БД ort_center для Spring Boot (spring.sql.init)
-- Сгенерировано Database_Project/generator/build_spring_sql.py
-- из скриптов 02, 06, 07, 08, 09, 11 лабораторной по базам данных.
-- ВНИМАНИЕ: скрипт пересоздаёт все таблицы (DROP ... CASCADE).
-- =====================================================================
"""

parts = [
    HEADER,
    read("02_create_tables.sql"),
    cut(read("06_views.sql"), "-- Проверка представлений"),
    cut(read("07_functions.sql"), "-- -------------------- демонстрация"),
    cut(read("08_procedures.sql"), "-- -------------------- демонстрация"),
    cut(read("09_triggers.sql"), "-- -------------------- демонстрация"),
    indexes(),
]
schema = "\n".join(parts)
(OUT / "schema.sql").write_text(schema, encoding="utf-8", newline="\n")

TRIGGER_TABLES = ["students", "enrollments", "payments", "test_results", "study_groups"]
disable = "\n".join(f"ALTER TABLE {t} DISABLE TRIGGER USER;" for t in TRIGGER_TABLES)
enable = "\n".join(f"ALTER TABLE {t} ENABLE TRIGGER USER;" for t in TRIGGER_TABLES)
data = read("03_insert_data.sql")
# ALTER TABLE ... DISABLE TRIGGER USER может выполнить владелец таблиц,
# суперпользователь не нужен (важно для облачных PostgreSQL, например Render)
data = data.replace("BEGIN;", "BEGIN;\n-- пользовательские триггеры (аудит, проверки записи) на время загрузки отключены\n"
                    + disable, 1)
data = data.replace("COMMIT;", enable + "\nCOMMIT;", 1)
(OUT / "data.sql").write_text(data, encoding="utf-8", newline="\n")

print("schema.sql:", len(schema.splitlines()), "lines")
print("data.sql:  ", len(data.splitlines()), "lines")
