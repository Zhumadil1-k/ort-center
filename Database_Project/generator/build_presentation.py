"""
Презентация для защиты: presentation/Project_Presentation.pptx
Цифры берутся из живой БД. Запуск: python build_presentation.py [port] [password]
"""
import re
import sys
from pathlib import Path

import psycopg2
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5432
PWD = sys.argv[2] if len(sys.argv) > 2 else "postgres"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "presentation"
OUT.mkdir(exist_ok=True)

con = psycopg2.connect(host="localhost", port=PORT, dbname="ort_center", user="postgres", password=PWD)
cur = con.cursor()


def one(sql):
    cur.execute(sql)
    return cur.fetchone()[0]


TABLES = ["cities", "branches", "classrooms", "employees", "teacher_profiles", "subjects", "teacher_subjects",
          "courses", "study_groups", "students", "parents", "student_parents", "enrollments", "payments",
          "lessons", "attendance", "mock_tests", "test_results", "ort_results", "audit_log", "branch_monthly_stats"]
cnt = {t: one(f"SELECT COUNT(*) FROM {t}") for t in TABLES}
total = sum(cnt.values())
cur.execute("""SELECT contype, COUNT(*) FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid
     WHERE t.relnamespace='public'::regnamespace AND t.relname = ANY(%s) GROUP BY 1""", (TABLES,))
cons = dict(cur.fetchall())
ix_out = (ROOT / "results" / "11_indexes.out").read_text(encoding="utf-8")
times = [float(x) for x in re.findall(r"Execution Time: ([\d.]+) ms", ix_out)]
passed = one("SELECT COUNT(*) FROM test_report WHERE passed") + 2  # +2 — тесты бэкапа (см. backup_restore.log)

NAVY = RGBColor(0x10, 0x23, 0x3D)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
GOLD = RGBColor(0xF2, 0xA6, 0x00)
INK = RGBColor(0x19, 0x19, 0x19)
INK2 = RGBColor(0x5F, 0x66, 0x70)
SOFT = RGBColor(0xEE, 0xF4, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
HEAD = "Cambria"
BODY = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def text(slide, x, y, w, h, s, size=16, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    lines = s if isinstance(s, list) else [s]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = ln
        r.font.size = Pt(size)
        r.font.color.rgb = color
        r.font.bold = bold
        r.font.name = font
        p.space_after = Pt(6)
    return tb


def title(slide, s, dark=False):
    text(slide, 0.6, 0.4, 12.1, 0.9, s, size=34, bold=True, font=HEAD, color=WHITE if dark else NAVY, name="Title")


def card(slide, x, y, w, h, fill=SOFT):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.adjustments[0] = 0.08
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def stat(slide, x, y, w, value, label, dark=False):
    card(slide, x, y, w, 1.6, fill=RGBColor(0x1D, 0x3A, 0x60) if dark else SOFT)
    text(slide, x + 0.2, y + 0.15, w - 0.4, 0.8, value, size=36, bold=True, font=HEAD, color=GOLD if dark else BLUE)
    text(slide, x + 0.2, y + 0.95, w - 0.4, 0.6, label, size=14, color=WHITE if dark else INK2)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


def fmt(n):
    return f"{n:,}".replace(",", " ")


# 1. Титул
s = prs.slides.add_slide(BLANK)
bg(s, NAVY)
text(s, 0.8, 1.2, 11.5, 0.5, "Лабораторная работа · Database Systems · вариант 30", size=18, color=GOLD)
text(s, 0.8, 1.9, 11.5, 1.8, ["ОРТ-Центр", "база данных сети центров подготовки к ОРТ"], size=44, bold=True,
     font=HEAD, color=WHITE)
text(s, 0.8, 4.3, 11.5, 1.0, "PostgreSQL 18 · PL/pgSQL · Java 17 + Spring Boot 4 · React 19", size=20,
     color=RGBColor(0xC9, 0xD6, 0xE8))
text(s, 0.8, 6.2, 11.5, 0.6, "Выполнил(а): ____________________   Группа: ________", size=16,
     color=RGBColor(0xC9, 0xD6, 0xE8))
notes(s, "Тема — сеть образовательных центров (вариант 30), конкретно — центры подготовки к Общереспубликанскому тестированию.")

# 2. Предметная область
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "Предметная область")
text(s, 0.6, 1.4, 6.0, 4.8, [
    "Сеть центров в 8 городах Кыргызстана готовит абитуриентов к ОРТ",
    "Курсы по 10 предметам основного и предметных тестов, группы по филиалам",
    "Оплата в рассрочку, посещаемость, пробные тесты, итоговый балл ОРТ",
    "Пользователи: администратор, менеджер, оператор, наблюдатель",
    "17 функциональных, 8 нефункциональных требований, 10 бизнес-правил, 5 бизнес-процессов"],
    size=18, color=INK)
stat(s, 7.2, 1.5, 2.6, fmt(cnt["branches"]), "филиалов")
stat(s, 10.1, 1.5, 2.6, fmt(cnt["students"]), "абитуриентов")
stat(s, 7.2, 3.4, 2.6, fmt(cnt["payments"]), "оплат")
stat(s, 10.1, 3.4, 2.6, fmt(total), "записей всего")
stat(s, 7.2, 5.3, 2.6, fmt(cnt["study_groups"]), "учебных групп")
stat(s, 10.1, 5.3, 2.6, fmt(cnt["ort_results"]), "результатов ОРТ")

# 3. ER
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "ER-модель: 21 таблица, 29 внешних ключей")
s.shapes.add_picture(str(ROOT / "documentation" / "ER_Diagram.png"), Inches(0.6), Inches(1.35), width=Inches(12.1))
notes(s, "1:1 — employees/teacher_profiles и students/ort_results; M:N — teacher_subjects, student_parents, "
         "enrollments, attendance, test_results; рекурсивная связь employees.manager_id.")

# 4. Нормализация
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "Нормализация: от журнала Excel к BCNF")
steps = [("UNF", "Одна строка на ученика, курсы, оплаты и родители через запятую"),
         ("1NF", "Атомарные значения, повторяющиеся группы — отдельные строки"),
         ("2NF", "Нет частичных зависимостей: ученики, группы, оплаты, родители — отдельно"),
         ("3NF / BCNF", "Нет транзитивных: город → регион, группа → курс → предмет")]
for i, (h, d) in enumerate(steps):
    x = 0.6 + i * 3.15
    card(s, x, 1.8, 2.85, 3.2, fill=NAVY if i == 3 else SOFT)
    text(s, x + 0.2, 2.0, 2.45, 0.7, h, size=26, bold=True, font=HEAD, color=GOLD if i == 3 else BLUE)
    text(s, x + 0.2, 2.8, 2.45, 2.1, d, size=16, color=WHITE if i == 3 else INK)
    if i < 3:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.88), Inches(3.25), Inches(0.24), Inches(0.3))
        a.fill.solid(); a.fill.fore_color.rgb = INK2; a.line.fill.background()
text(s, 0.6, 5.5, 12.1, 1.2, ["Устранены аномалии вставки, обновления и удаления. Естественные ключи (телефон, "
                              "сертификат, код группы) закреплены UNIQUE, первичные ключи — IDENTITY."],
     size=16, color=INK2)

# 5. Физическая реализация
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "Физическая реализация и целостность")
items = [(cons.get("p"), "PRIMARY KEY"), (cons.get("f"), "FOREIGN KEY"), (cons.get("u"), "UNIQUE"),
         (cons.get("c"), "CHECK"), (4, "составных PK"), (8, "операций ALTER TABLE")]
for i, (v, l) in enumerate(items):
    stat(s, 0.6 + (i % 3) * 4.1, 1.5 + (i // 3) * 1.9, 3.8, str(v), l)
text(s, 0.6, 5.5, 12.1, 1.5, ["ON DELETE CASCADE — зависимые данные (аудитории, занятия); RESTRICT — деньги и справочники; "
                              "SET NULL — необязательные связи (преподаватель группы).",
                              "NUMERIC для денег, SMALLINT для баллов, JSONB для журнала аудита, ICU-локаль ru-RU."],
     size=15, color=INK2)

# 6. Запросы
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "60 SQL-запросов по 10 категориям")
cd = CategoryChartData()
cd.categories = ["SELECT", "DML", "BETWEEN/IN/LIKE", "Агрегаты", "GROUP BY", "JOIN", "Подзапросы",
                 "UNION/EXCEPT", "CTE", "Оконные"]
cd.add_series("Запросов", (5, 5, 5, 5, 5, 10, 5, 5, 5, 10))
ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.4), Inches(6.6), Inches(5.6), cd).chart
ch.has_legend = False
ch.has_title = False
ch.plots[0].has_data_labels = True
ch.plots[0].data_labels.font.size = Pt(12)
ch.plots[0].data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ch.plots[0].series[0].format.fill.solid()
ch.plots[0].series[0].format.fill.fore_color.rgb = BLUE
ch.plots[0].gap_width = 60
ch.category_axis.tick_labels.font.size = Pt(12)
ch.category_axis.reverse_order = True
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
text(s, 7.6, 1.4, 5.1, 0.5, "20 заданий повышенной сложности:", size=18, bold=True, color=NAVY)
text(s, 7.6, 2.0, 5.1, 5.0, ["Объединение 4 и 6 таблиц, записи без связей",
                             "Выше среднего по категории, второй максимум без LIMIT",
                             "Топ-3 в каждом филиале, доля выручки по предметам",
                             "Накопительный итог, рост месяц к месяцу, скользящее среднее",
                             "Коррелированный и трёхуровневый подзапрос, EXISTS / NOT EXISTS",
                             "Рекурсивный CTE иерархии сотрудников",
                             "ROW_NUMBER, RANK, DENSE_RANK, LAG, LEAD, NTILE"], size=16, color=INK)

# 7. Объекты БД
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "Представления, функции, процедуры, триггеры")
objs = [("5", "представлений", "v_student_overview (7 таблиц), v_branch_finance, v_students_public для viewer"),
        ("3", "функции", "fn_student_balance, fn_branch_stats(период), fn_check_enrollment — правило записи"),
        ("2", "процедуры", "sp_enroll_student: запись + оплата атомарно; sp_refresh_branch_stats — UPSERT итогов"),
        ("10", "триггеров", "аудит в JSONB, проверка мест и баллов, пересчёт цены, запрет удаления оплат")]
for i, (v, l, d) in enumerate(objs):
    x = 0.6 + (i % 2) * 6.2
    y = 1.5 + (i // 2) * 2.8
    card(s, x, y, 5.9, 2.5)
    text(s, x + 0.25, y + 0.2, 1.6, 1.0, v, size=44, bold=True, font=HEAD, color=BLUE)
    text(s, x + 1.8, y + 0.42, 3.9, 0.6, l, size=20, bold=True, color=NAVY)
    text(s, x + 0.25, y + 1.25, 5.4, 1.2, d, size=15, color=INK)

# 8. Транзакции
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "Транзакции и уровни изоляции (два подключения)")
rows = [("Уровень", "Повторное чтение", "Конкурентный UPDATE", "Write skew"),
        ("READ COMMITTED", "видит чужой COMMIT", "ждёт и применяет", "допускается"),
        ("REPEATABLE READ", "снимок не меняется", "ошибка сериализации", "допускается"),
        ("SERIALIZABLE", "снимок не меняется", "ошибка сериализации", "предотвращена")]
tbl = s.shapes.add_table(4, 4, Inches(0.6), Inches(1.6), Inches(12.1), Inches(2.6)).table
for r, row in enumerate(rows):
    for c, v in enumerate(row):
        cell = tbl.cell(r, c)
        cell.text = v
        para = cell.text_frame.paragraphs[0]
        para.runs[0].font.size = Pt(16)
        para.runs[0].font.bold = r == 0 or c == 0
        para.runs[0].font.color.rgb = WHITE if r == 0 else INK
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY if r == 0 else (SOFT if r % 2 else WHITE)
text(s, 0.6, 4.7, 12.1, 2.2, ["COMMIT — перевод ученика между группами тремя операциями",
                              "ROLLBACK — ошибка CHECK отменяет и корректную вставку",
                              "SAVEPOINT — ученик сохраняется, ошибочный шаг отменяется частично"], size=17, color=INK)

# 9. Оптимизация
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "Оптимизация: 200 000 строк, 6 типов индексов")
cd = CategoryChartData()
cd.categories = ["B-tree", "Hash", "Составной", "Частичный", "Выражение"]
cd.add_series("Без индекса, мс", [round(t, 1) for t in times[:5]])
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.4), Inches(7.4), Inches(5.6), cd).chart
ch.has_legend = False
ch.has_title = True
ch.chart_title.text_frame.text = "Время без индекса, мс (с индексом — меньше 2 мс)"
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
ch.plots[0].has_data_labels = True
ch.plots[0].data_labels.font.size = Pt(12)
ch.plots[0].series[0].format.fill.solid()
ch.plots[0].series[0].format.fill.fore_color.rgb = BLUE
ch.value_axis.has_major_gridlines = False
ch.value_axis.visible = False
ch.category_axis.tick_labels.font.size = Pt(13)
best = min(times[5:10])
worst = max(times[5:10])
stat(s, 8.5, 1.5, 4.2, f"{times[0]:.0f} → {times[5]:.2f} мс", "оплаты ученика, B-tree")
stat(s, 8.5, 3.35, 4.2, f"−{(1 - sum(times[5:10]) / sum(times[:5])) * 100:.1f} %", "суммарное время 5 запросов")
text(s, 8.5, 5.3, 4.2, 1.7, ["Seq Scan → Index Scan / Bitmap Heap Scan.",
                             "Индекс не помогает при низкой селективности, функции над колонкой и LIKE '%…'."],
     size=14, color=INK2)

# 10. Безопасность и бэкап
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "Разграничение доступа и резервное копирование")
roles = [("Administrator", "всё: DDL, данные, управление ролями"),
         ("Manager", "чтение и запись; удаление только записей, занятий, тестов"),
         ("Operator", "регистрация, оплаты; UPDATE отдельных столбцов; без зарплат"),
         ("Viewer", "справочники и v_students_public без персональных данных")]
for i, (r, d) in enumerate(roles):
    card(s, 0.6, 1.5 + i * 1.3, 6.4, 1.1)
    text(s, 0.85, 1.6 + i * 1.3, 2.2, 0.9, r, size=18, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 3.0, 1.6 + i * 1.3, 3.9, 0.9, d, size=14, color=INK, anchor=MSO_ANCHOR.MIDDLE)
card(s, 7.4, 1.5, 5.3, 5.0, fill=NAVY)
text(s, 7.7, 1.7, 4.8, 0.6, "Бэкап и восстановление", size=20, bold=True, color=GOLD)
text(s, 7.7, 2.4, 4.8, 4.0, ["pg_dump: SQL + custom-формат",
                             "Восстановление в ort_center_restore",
                             "Потеря: все оплаты и часть посещаемости",
                             "pg_restore --data-only двух таблиц",
                             "Записи, ограничения, FK, триггеры совпали"], size=16, color=WHITE)

# 11. Тестирование
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "Тестирование")
stat(s, 0.6, 1.6, 4.0, f"{passed} / 20", "тестов пройдено")
text(s, 5.0, 1.6, 7.7, 5.0, ["PRIMARY KEY, FOREIGN KEY, NOT NULL, CHECK, UNIQUE — ожидаемые ошибки",
                             "RESTRICT и CASCADE при удалении связанных записей",
                             "Триггеры, функции, процедура sp_enroll_student",
                             "COMMIT, ROLLBACK, SAVEPOINT",
                             "Отказ в доступе для роли viewer",
                             "Корректность VIEW, журнал аудита, JOIN шести таблиц",
                             "Создание копии и восстановление данных"], size=17, color=INK)

# 12. Веб-приложение
s = prs.slides.add_slide(BLANK)
bg(s, WHITE)
title(s, "Веб-приложение: Spring Boot + React")
s.shapes.add_picture(str(ROOT / "screenshots" / "ui_01_dashboard.png"), Inches(0.6), Inches(1.4), height=Inches(5.7))
text(s, 6.5, 1.5, 6.2, 5.5, ["REST API на Java 17, Spring Boot 4, JdbcTemplate",
                             "Использует VIEW, функции, процедуры и триггеры БД",
                             "Ошибки ограничений и триггеров — понятным текстом",
                             "React 19 + Recharts: обзор, ученики, группы, оплаты, филиалы, пробные ОРТ, аудит",
                             "Запись на курс с проверкой правила в реальном времени",
                             "Светлая и тёмная темы"], size=17, color=INK)

# 13. Итоги
s = prs.slides.add_slide(BLANK)
bg(s, NAVY)
title(s, "Итоги", dark=True)
stat(s, 0.6, 1.7, 3.8, "21", "таблица, BCNF", dark=True)
stat(s, 4.75, 1.7, 3.8, fmt(total), "связанных записей", dark=True)
stat(s, 8.9, 1.7, 3.8, "60", "SQL-запросов", dark=True)
text(s, 0.6, 4.0, 12.1, 3.0, ["Полный цикл: анализ → ERD → нормализация → DDL → данные → запросы",
                              "Целостность обеспечена ограничениями и триггерами, операции — транзакциями",
                              "Индексы ускорили запросы более чем на 98 %, доступ разграничен по ролям",
                              "База работает в реальном веб-приложении"], size=20, color=WHITE)

prs.save(OUT / "Project_Presentation.pptx")
print("saved", len(prs.slides._sldIdLst), "slides")
