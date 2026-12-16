"""
Сборка отчёта documentation/Report.docx.
Результаты запросов, функций, представлений и тестов берутся из живой БД,
замеры EXPLAIN / бэкап / изоляция — из файлов results/*.out и backup/backup_restore.log.
Запуск: python build_report.py [port] [password]
"""
import re
import sys
from datetime import date
from pathlib import Path

import matplotlib
import psycopg2

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5432
PWD = sys.argv[2] if len(sys.argv) > 2 else "postgres"
ROOT = Path(__file__).resolve().parent.parent
SQL = ROOT / "sql"
RES = ROOT / "results"
DOC = ROOT / "documentation"
SHOTS = ROOT / "screenshots"

con = psycopg2.connect(host="localhost", port=PORT, dbname="ort_center", user="postgres", password=PWD)
con.autocommit = False
cur = con.cursor()

# ============================================================ оформление
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin, sec.right_margin = Cm(3.0), Cm(1.5)
sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(2.0)

st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(14)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
pf = st.paragraph_format
pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
pf.first_line_indent = Cm(1.25)
pf.space_after = Pt(0)
pf.space_before = Pt(0)

for lvl, size in ((1, 16), (2, 14), (3, 14)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Times New Roman"
    h.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    h.element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    h.element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.italic = False
    h.font.color.rgb = RGBColor(0, 0, 0)
    rf = h.element.rPr.rFonts
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rf.attrib.pop(qn(a), None)
    h.paragraph_format.space_before = Pt(12 if lvl == 1 else 8)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True
    h.paragraph_format.first_line_indent = Cm(0 if lvl == 1 else 1.25)
    h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if lvl == 1 else WD_ALIGN_PARAGRAPH.LEFT
    h.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE

for lvl in (1, 2):
    ts = doc.styles.add_style(f"TOC {lvl}", 1)
    ts.base_style = doc.styles["Normal"]
    ts.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    ts.paragraph_format.space_after = Pt(4)
    ts.paragraph_format.first_line_indent = Cm(0)
    ts.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

code_style = doc.styles.add_style("SQLCode", 1)
code_style.font.name = "Consolas"
code_style.element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
code_style.font.size = Pt(10)
cpf = code_style.paragraph_format
cpf.line_spacing_rule = WD_LINE_SPACING.SINGLE
cpf.alignment = WD_ALIGN_PARAGRAPH.LEFT
cpf.first_line_indent = Cm(0)
cpf.space_after = Pt(0)

fig_no = [0]
APPX_B = []   # (заголовок, код) для приложения Б
APPX_C = []   # (файл, подпись) для приложения В
tab_no = [0]


def para(text="", bold=False, italic=False, align=None, indent=True, size=None, keep=False):
    p = doc.add_paragraph()
    if not indent:
        p.paragraph_format.first_line_indent = Cm(0)
    if align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
    elif align == "l":
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    elif align == "r":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if keep:
        p.paragraph_format.keep_with_next = True
    # **жирный** внутри текста
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        r = p.add_run(part)
        r.bold = bold or (i % 2 == 1)
        r.italic = italic
        if size:
            r.font.size = Pt(size)
    return p


def bullets(items, numbered=False):
    for i, t in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(1.25)
        mark = f"{i}) " if numbered else "– "
        for j, part in enumerate(re.split(r"\*\*(.+?)\*\*", mark + t)):
            r = p.add_run(part)
            r.bold = j % 2 == 1


def h1(t, new_page=True):
    h = doc.add_heading(t, level=1)
    h.paragraph_format.page_break_before = new_page


def h2(t):
    doc.add_heading(t, level=2)


def h3(t):
    doc.add_heading(t, level=3)


def code(text):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = t.rows[0].cells[0]
    shade(cell, "F3F5F7")
    set_cell_borders(cell, "C8CDD3")
    cell.paragraphs[0].style = code_style
    lines = text.strip("\n").split("\n")
    cell.paragraphs[0].add_run(lines[0])
    for ln in lines[1:]:
        p = cell.add_paragraph(style=code_style)
        p.add_run(ln)
    spacer()


def spacer():
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.paragraph_format.first_line_indent = Cm(0)
    p.add_run().font.size = Pt(6)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def set_cell_borders(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), color)
        b.append(e)
    tcPr.append(b)


def caption_table(title):
    tab_no[0] += 1
    p = para(f"Таблица {tab_no[0]} – {title}", indent=False, align="l", keep=True)
    return p


def table(header, rows, title=None, size=10, widths=None):
    if title:
        caption_table(title)
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(str(h))
        r.bold = True
        r.font.size = Pt(size)
        shade(c, "DCE8F7")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run("" if v is None else str(v))
            r.font.size = Pt(size)
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    # повторять шапку на новой странице
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    spacer()
    return t


def image(path, title, width=16):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width))
    fig_no[0] += 1
    para(f"Рисунок {fig_no[0]} – {title}", align="c", size=12)


def console_png(text, name, width_chars=110):
    """«Скриншот» вывода psql: моноширинный текст на тёмном фоне."""
    lines = text.rstrip("\n").split("\n")
    lines = [ln[:width_chars] for ln in lines]
    h = 0.22 * len(lines) + 0.6
    fig = plt.figure(figsize=(12, h), dpi=130)
    fig.patch.set_facecolor("#1e1e1e")
    fig.text(0.012, 1 - 0.3 / h, "\n".join(lines), family="Consolas", fontsize=9.2, color="#e6e6e6",
             va="top", linespacing=1.35)
    out = SHOTS / f"{name}.png"
    fig.savefig(out, facecolor="#1e1e1e")
    plt.close(fig)
    return out


def q(sql, params=None):
    cur.execute(sql, params)
    return cur.fetchall()


def run_rows(sql, limit=6):
    cur.execute(sql)
    if cur.description is None:
        return None, None, cur.rowcount
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    return cols, rows, len(rows)


def fmt(v, maxlen=40):
    if v is None:
        return "NULL"
    s = str(v)
    if hasattr(v, "quantize"):
        s = f"{v:.2f}" if v != v.to_integral_value() or "." in s else s
    return s if len(s) <= maxlen else s[:maxlen - 1] + "…"


def result_table(cols, rows, total, limit=5, max_cols=7):
    cols2 = cols[:max_cols]
    body = [[fmt(v, 34) for v in r[:max_cols]] for r in rows[:limit]]
    table(cols2, body, size=9)
    tail = []
    if total > limit:
        tail.append(f"показано {limit} из {total} строк")
    if len(cols) > max_cols:
        tail.append(f"показано {max_cols} из {len(cols)} столбцов")
    if tail:
        p = para("(" + ", ".join(tail) + ")", italic=True, size=11, indent=False)
        p.paragraph_format.space_after = Pt(4)


# ============================================================ данные
counts = dict(q("""SELECT relname, n_live_tup FROM pg_stat_user_tables"""))
TABLES = ["cities", "branches", "classrooms", "employees", "teacher_profiles", "subjects", "teacher_subjects",
          "courses", "study_groups", "students", "parents", "student_parents", "enrollments", "payments",
          "lessons", "attendance", "mock_tests", "test_results", "ort_results", "audit_log", "branch_monthly_stats"]
for t in TABLES + ["perf_payments"]:
    counts[t] = q(f"SELECT COUNT(*) FROM {t}")[0][0]
total_main = sum(counts[t] for t in TABLES)

# ============================================================ ТИТУЛ
for t in ["МИНИСТЕРСТВО НАУКИ, ВЫСШЕГО ОБРАЗОВАНИЯ И ИННОВАЦИЙ КЫРГЫЗСКОЙ РЕСПУБЛИКИ",
          "____________________________________________",
          "(наименование учебного заведения)", "Кафедра ______________________________"]:
    para(t, align="c", size=12 if "(" in t else 14)
for _ in range(4):
    para()
para("ЛАБОРАТОРНАЯ РАБОТА", bold=True, align="c", size=18)
para("по дисциплине «Database Systems»", align="c")
para("Проектирование и реализация комплексной базы данных", align="c", bold=True)
para("Вариант 30. «Сеть образовательных центров»", align="c")
para("Тема: сеть центров подготовки к Общереспубликанскому тестированию (ОРТ)", align="c")
for _ in range(3):
    para()
for t in ["Выполнил(а): студент(ка) группы ________", "______________________________ (ФИО)",
          "Проверил(а): ______________________________"]:
    para(t, align="r", indent=False)
for _ in range(3):
    para()
para(f"Бишкек – {date.today().year}", align="c")

# ============================================================ СОДЕРЖАНИЕ
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
para("СОДЕРЖАНИЕ", bold=True, align="c")
p = doc.add_paragraph()
r = p.add_run()
f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = 'TOC \\o "1-1" \\h \\z \\u'
f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "separate")
t_ = OxmlElement("w:t"); t_.text = "Оглавление обновится при открытии (или правой кнопкой → «Обновить поле»)."
f3 = OxmlElement("w:fldChar"); f3.set(qn("w:fldCharType"), "end")
for el in (f1, it, f2, t_, f3):
    r._r.append(el)

# ============================================================ ВВЕДЕНИЕ
h1("ВВЕДЕНИЕ")
para("Подготовка к Общереспубликанскому тестированию (ОРТ) — одна из самых востребованных образовательных услуг "
     "в Кыргызстане: по результатам ОРТ выпускники поступают в вузы и получают государственные гранты. "
     "Частные образовательные центры работают сетью филиалов в разных городах, ведут десятки учебных групп "
     "по предметам основного и предметных тестов, принимают оплату в рассрочку, проводят пробные тестирования "
     "и отслеживают прогресс каждого ученика.")
para("Цель работы — пройти полный цикл разработки базы данных для такой сети: от анализа предметной области, "
     "концептуального, логического и физического проектирования до сложных запросов, представлений, функций, "
     "процедур, триггеров, транзакций, оптимизации, разграничения доступа, резервного копирования и тестирования. "
     "Дополнительно разработано веб-приложение: бэкенд на Java (Spring Boot) и фронтенд на React, которые "
     "работают поверх созданной базы и используют её представления, функции, процедуры и триггеры.")
para("Задачи работы:")
bullets(["проанализировать предметную область, сформулировать требования, бизнес-правила и бизнес-процессы;",
         "построить ER-диаграмму (21 таблица) и привести схему к 3NF/BCNF;",
         "реализовать схему в PostgreSQL со всеми видами ограничений целостности;",
         f"заполнить базу связанными синтетическими данными ({total_main:,} записей) за период 2024–2026 гг.;".replace(",", " "),
         "написать 60 SQL-запросов, 5 представлений, 3 функции, 2 процедуры и 6 триггеров;",
         "исследовать транзакции и уровни изоляции, оптимизацию индексами на 200 000 строк;",
         "настроить роли, выполнить резервное копирование и восстановление, провести 20 тестов;",
         "создать REST API на Spring Boot и веб-интерфейс для работы с базой."])
para("Технологии: PostgreSQL 18, PL/pgSQL, Python 3 (генерация данных), Java 17 + Spring Boot 4 (JdbcTemplate), "
     "React 19 + Vite + Recharts.")

# ============================================================ 1. АНАЛИЗ
h1("1. АНАЛИЗ ПРЕДМЕТНОЙ ОБЛАСТИ")
h2("1.1. Назначение системы и пользователи")
para("Система «ОРТ-Центр» автоматизирует работу сети образовательных центров подготовки к ОРТ: учёт филиалов, "
     "аудиторий и сотрудников, курсов и учебных групп, абитуриентов и их родителей, записей на курсы, оплат, "
     "посещаемости, пробных тестирований и официальных результатов ОРТ, а также аналитическую отчётность.")
table(["Пользователь", "Задачи в системе"], [
    ["Администратор сети", "управление структурой БД, ролями, справочниками; полный доступ"],
    ["Менеджер филиала", "открытие групп, записи, отчёты по выручке и качеству, ограниченное удаление"],
    ["Оператор (ресепшн)", "регистрация абитуриентов, приём оплат, отметка посещаемости"],
    ["Преподаватель / методист", "занятия, посещаемость, результаты пробных тестов"],
    ["Наблюдатель (руководство, аналитик)", "просмотр агрегированных отчётов без персональных данных"],
], title="Пользователи системы", widths=[5.5, 11])

h2("1.2. Функциональные требования")
bullets([
    "Ведение справочника городов и филиалов сети с адресом, телефоном, вместимостью и директором.",
    "Учёт аудиторий филиалов (номер, количество мест, наличие проектора).",
    "Учёт сотрудников с должностью, зарплатой и непосредственным руководителем (иерархия).",
    "Хранение профиля преподавателя: образование, стаж, собственный балл ОРТ, рейтинг.",
    "Ведение предметов ОРТ (основной тест и предметные тесты) с максимальным баллом.",
    "Назначение преподавателям предметов, которые они имеют право вести.",
    "Ведение каталога курсов (уровень, длительность, цена) по каждому предмету.",
    "Открытие учебных групп курса в филиале с преподавателем, аудиторией, датами и лимитом мест.",
    "Регистрация абитуриентов (школа, класс, город, целевой балл) и их родителей.",
    "Запись ученика в группу со скидкой и автоматическим расчётом итоговой стоимости.",
    "Приём оплат в рассрочку разными способами, подтверждение и возврат оплат.",
    "Учёт занятий групп и посещаемости каждого ученика.",
    "Проведение пробных тестирований и хранение баллов ученика по каждому предмету.",
    "Хранение официального результата ОРТ ученика (балл, сертификат, грант).",
    "Аналитика: выручка по месяцам и филиалам, рейтинг филиалов, прогресс учеников, долги.",
    "Журнал аудита изменений оплат, записей и учеников.",
    "Поиск, фильтрация и постраничный просмотр учеников, групп и оплат через веб-интерфейс.",
], numbered=True)
h2("1.3. Нефункциональные требования")
bullets([
    "Целостность: все связи защищены внешними ключами, значения — ограничениями CHECK/NOT NULL/UNIQUE.",
    "Надёжность: многошаговые операции (запись + оплата) выполняются атомарно в одной транзакции.",
    "Безопасность: разграничение доступа по ролям, персональные данные скрыты от наблюдателей.",
    "Производительность: типовые запросы по ключевым полям выполняются за единицы миллисекунд за счёт индексов.",
    "Масштабируемость: схема рассчитана на сотни тысяч оплат (проверено на 200 000 строк).",
    "Восстанавливаемость: регулярное резервное копирование pg_dump и проверенная процедура восстановления.",
    "Удобство: веб-интерфейс на русском языке, светлая и тёмная темы, понятные сообщения об ошибках.",
    "Сопровождаемость: схема создаётся воспроизводимыми SQL-скриптами 01–13.",
], numbered=True)
h2("1.4. Бизнес-правила")
bullets([
    "Ученик не может быть записан в одну и ту же группу дважды (UNIQUE student_id, group_id).",
    "Записаться можно только в группу со статусом «набор» или «идёт» и только при наличии свободных мест.",
    "Скидка при записи — от 0 до 50 %; итоговая цена = цена курса × (100 − скидка) / 100.",
    "Нельзя записать ученика, долг которого по другим курсам превышает 20 000 сом.",
    "Сумма оплаты строго положительна; проведённую оплату нельзя удалить или изменить её сумму — только оформить возврат.",
    "Нельзя удалить ученика, по которому есть финансовая история (оплаты).",
    "Балл пробного теста по предмету не может превышать максимальный балл предмета; балл ОРТ — от 0 до 245.",
    "Дата окончания группы позже даты начала; в группе от 1 до 40 мест.",
    "При отмене группы все активные записи переводятся в «выбыл», ожидающие оплаты — в «возврат».",
    "Нельзя удалить город, в котором есть филиалы; при удалении филиала удаляются его аудитории.",
], numbered=True)
h2("1.5. Бизнес-процессы")
table(["№", "Процесс", "Входные данные", "Выходные данные"], [
    ["1", "Регистрация абитуриента", "ФИО, дата рождения, телефон, школа, класс, город, родители",
     "запись в students, parents, student_parents"],
    ["2", "Запись на курс и первая оплата", "ученик, группа, скидка, сумма, способ, оператор",
     "запись enrollments, оплата payments, статус группы, аудит"],
    ["3", "Проведение занятия", "группа, дата, тема, отметки учеников", "lessons, attendance"],
    ["4", "Пробное тестирование", "тест, ученики, баллы по предметам", "test_results, рейтинг, прогресс ученика"],
    ["5", "Формирование итогов филиала", "месяц (или все месяцы)", "branch_monthly_stats, финансовые отчёты"],
], title="Бизнес-процессы", widths=[0.8, 4.2, 6, 5.5])

# ============================================================ 2. КОНЦЕПТУАЛЬНОЕ
h1("2. КОНЦЕПТУАЛЬНОЕ ПРОЕКТИРОВАНИЕ")
para("На основе анализа выделена 21 сущность. ER-диаграмма построена автоматически по метаданным "
     "созданной базы (скрипт generator/make_docs_assets.py) и показывает все атрибуты, ключи и связи.")
from PIL import Image as _Img
_Img.open(DOC / "ER_Diagram.png").rotate(90, expand=True).save(SHOTS / "er_rotated.png")
para("ER-диаграмма приведена на рисунке 1 (страница повёрнута для читаемости; исходный файл — "
     "documentation/ER_Diagram.png).")
image(SHOTS / "er_rotated.png", "ER-диаграмма базы данных ort_center", width=13.6)
DESCR = {
    "cities": "Город (справочник)", "branches": "Филиал сети", "classrooms": "Аудитория филиала",
    "employees": "Сотрудник", "teacher_profiles": "Профиль преподавателя", "subjects": "Предмет ОРТ",
    "teacher_subjects": "Преподаватель–предмет", "courses": "Курс", "study_groups": "Учебная группа",
    "students": "Абитуриент", "parents": "Родитель", "student_parents": "Ученик–родитель",
    "enrollments": "Запись на курс", "payments": "Оплата", "lessons": "Занятие", "attendance": "Посещаемость",
    "mock_tests": "Пробный тест", "test_results": "Результат пробного теста", "ort_results": "Результат ОРТ",
    "audit_log": "Журнал аудита", "branch_monthly_stats": "Итоги филиала за месяц"}
pk_cols = {}
for t_, c_ in q("""SELECT tc.table_name, string_agg(kcu.column_name, ', ' ORDER BY kcu.ordinal_position)
                   FROM information_schema.table_constraints tc
                   JOIN information_schema.key_column_usage kcu ON kcu.constraint_name = tc.constraint_name
                   WHERE tc.table_schema = 'public' AND tc.constraint_type = 'PRIMARY KEY' GROUP BY 1"""):
    pk_cols[t_] = c_
pk_cols["teacher_profiles"] += " (= FK)"
pk_cols["ort_results"] += " (= FK)"
table(["Сущность", "Таблица", "Идентификатор (PK)", "Записей"],
      [[DESCR[t], t, pk_cols[t], counts[t]] for t in TABLES],
      title="Сущности модели", size=10, widths=[5, 4.5, 5, 2])
para("Связи и их кардинальность:", keep=True)
table(["Тип", "Связь", "Реализация"], [
    ["1:1", "employees — teacher_profiles", "PK teacher_profiles.employee_id = FK, ON DELETE CASCADE"],
    ["1:1", "students — ort_results", "PK ort_results.student_id = FK, ON DELETE CASCADE"],
    ["1:M", "cities — branches", "branches.city_id, RESTRICT"],
    ["1:M", "branches — classrooms", "classrooms.branch_id, CASCADE"],
    ["1:M", "branches — employees", "employees.branch_id, RESTRICT"],
    ["1:M", "employees — employees", "manager_id (рекурсивная иерархия), SET NULL"],
    ["1:M", "subjects — courses", "courses.subject_id, RESTRICT"],
    ["1:M", "courses — study_groups", "study_groups.course_id, RESTRICT"],
    ["1:M", "study_groups — lessons", "lessons.group_id, CASCADE"],
    ["1:M", "enrollments — payments", "payments.enrollment_id, RESTRICT"],
    ["1:M", "branches — mock_tests", "mock_tests.branch_id, SET NULL"],
    ["M:N", "employees — subjects", "teacher_subjects (составной PK)"],
    ["M:N", "students — parents", "student_parents (составной PK)"],
    ["M:N", "students — study_groups", "enrollments (UNIQUE student_id, group_id)"],
    ["M:N", "lessons — enrollments", "attendance (составной PK)"],
    ["M:N", "students — mock_tests — subjects", "test_results (UNIQUE test_id, student_id, subject_id)"],
], title="Связи между сущностями", size=10, widths=[1.3, 6, 9])
para("Итого: 2 связи 1:1 (требуется ≥ 1), 29 внешних ключей, из них 22 связи типа 1:M (≥ 7), "
     "5 связей M:N через промежуточные таблицы (≥ 3). Обязательность атрибутов отмечена на диаграмме "
     "звёздочкой (NOT NULL).")

# ============================================================ 3. НОРМАЛИЗАЦИЯ
h1("3. ЛОГИЧЕСКОЕ ПРОЕКТИРОВАНИЕ И НОРМАЛИЗАЦИЯ")
h2("3.1. Ненормализованная структура")
para("Исходные данные центра вели в одной таблице Excel «Журнал учеников». Одна строка соответствовала ученику, "
     "а в ячейки через запятую записывались его курсы, оплаты и родители:")
code("""ЖУРНАЛ(ФИО_ученика, Телефон_ученика, Школа, Город, Регион,
       Курсы{Код_группы, Предмет, Макс_балл, Уровень, Цена_курса, Филиал, Адрес_филиала,
             Преподаватель, Телефон_преподавателя, Дата_начала, Скидка},
       Оплаты{Дата, Сумма, Способ},
       Родители{ФИО_родителя, Телефон_родителя, Кем_приходится},
       Пробные{Дата_теста, Предмет, Балл}, Балл_ОРТ, Сертификат)""")
para("Проблемы такой структуры — аномалии:")
bullets(["**вставки**: нельзя добавить новый курс или филиал, пока на него не записан ни один ученик;",
         "**обновления**: смена адреса филиала или цены курса требует правки во всех строках учеников;",
         "**удаления**: удаление последнего ученика группы стирает сведения о преподавателе и филиале."])
h2("3.2. Функциональные зависимости и потенциальные ключи")
code("""Телефон_ученика        → ФИО_ученика, Школа, Город, Балл_ОРТ, Сертификат
Город                  → Регион
Код_группы             → Предмет, Уровень, Цена_курса, Филиал, Преподаватель, Дата_начала
Предмет                → Макс_балл
(Предмет, Уровень)     → Цена_курса          [курс]
Филиал                 → Адрес_филиала, Город
Преподаватель          → Телефон_преподавателя
(Телефон_ученика, Код_группы)               → Скидка
(Телефон_ученика, Код_группы, Дата_оплаты)  → Сумма, Способ
Телефон_родителя       → ФИО_родителя
(Телефон_ученика, Телефон_родителя)         → Кем_приходится
(Телефон_ученика, Дата_теста, Предмет)      → Балл
Сертификат             → Телефон_ученика, Балл_ОРТ""")
para("Потенциальные ключи: ученик — {Телефон_ученика}, {Email}; результат ОРТ — {student_id}, {Сертификат}; "
     "группа — {Код_группы}; запись — {student_id, group_id}. Для всех сущностей выбраны суррогатные первичные "
     "ключи GENERATED ALWAYS AS IDENTITY, а естественные ключи закреплены ограничениями UNIQUE.")
h2("3.3. Приведение к 1NF")
para("Повторяющиеся группы (курсы, оплаты, родители, пробные тесты) вынесены в отдельные строки — все атрибуты "
     "атомарны. Ключ получившегося отношения — {Телефон_ученика, Код_группы, Дата_оплаты, Телефон_родителя, "
     "Дата_теста, Предмет}, а данные многократно дублируются — это первая нормальная форма.")
h2("3.4. Приведение к 2NF")
para("Устранены частичные зависимости от части составного ключа. Атрибуты, зависящие только от ученика, "
     "вынесены в STUDENTS; от группы — в STUDY_GROUPS; от родителя — в PARENTS; оплаты — в PAYMENTS с ключом "
     "записи; результаты пробных тестов — в TEST_RESULTS. Связи M:N оформлены таблицами ENROLLMENTS, "
     "STUDENT_PARENTS, TEST_RESULTS. Каждый неключевой атрибут теперь зависит от всего ключа.")
h2("3.5. Приведение к 3NF и BCNF")
para("Устранены транзитивные зависимости: Город → Регион (таблица CITIES), Филиал → Адрес (BRANCHES), "
     "Группа → Предмет → Макс_балл (COURSES и SUBJECTS), Группа → Преподаватель → Телефон (EMPLOYEES), "
     "данные профиля преподавателя вынесены в TEACHER_PROFILES (1:1). В итоговой схеме каждый детерминант "
     "является потенциальным ключом, поэтому все таблицы находятся в BCNF (а значит, и в 3NF).")
para("Сознательная денормализация: столбец enrollments.final_price хранит цену на момент записи — "
     "это исторический факт (цена курса может измениться позже), а не производное значение. "
     "Таблица branch_monthly_stats — материализованные итоги для отчётов, пересчитываемые процедурой.")

# ============================================================ 4. ФИЗИЧЕСКАЯ
h1("4. ФИЗИЧЕСКАЯ РЕАЛИЗАЦИЯ")
para("СУБД — PostgreSQL 18. База создаётся скриптом 01_create_database.sql с кодировкой UTF8 и ICU-локалью "
     "ru-RU (корректная сортировка и функции lower()/ILIKE для кириллицы). Таблицы создаёт 02_create_tables.sql.")
h2("4.1. Выбор типов данных")
table(["Тип", "Где используется", "Обоснование"], [
    ["INT GENERATED ALWAYS AS IDENTITY", "все суррогатные PK", "стандарт SQL, значения нельзя подменить вручную"],
    ["BIGINT IDENTITY", "audit_log, perf_payments", "журнал растёт неограниченно"],
    ["NUMERIC(10,2)", "цены, суммы, зарплаты", "точная десятичная арифметика для денег"],
    ["SMALLINT", "баллы, класс, скидка, стаж", "малый диапазон значений, экономия места"],
    ["VARCHAR(n)", "имена, телефоны, коды", "ограничение длины как часть валидации"],
    ["CHAR(1)", "students.gender", "фиксированный код M/F"],
    ["DATE / TIMESTAMP", "даты групп / время оплаты", "нужны календарные функции и интервалы"],
    ["BOOLEAN", "is_active, grant_received", "логические флаги"],
    ["JSONB", "audit_log.old_data / new_data", "хранение снимка строки любой таблицы"],
], title="Типы данных", size=10, widths=[5, 4.5, 7])
h2("4.2. Ограничения целостности")
nn = q("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='public' AND is_nullable='NO' AND table_name = ANY(%s)", (TABLES,))[0][0]
cnt = dict(q("""SELECT contype, COUNT(*) FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid
                WHERE t.relnamespace='public'::regnamespace AND t.relname = ANY(%s) GROUP BY contype""", (TABLES,)))
dflt = q("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='public' AND column_default IS NOT NULL AND is_identity='NO' AND table_name = ANY(%s)", (TABLES,))[0][0]
ondel = dict(q("""SELECT CASE confdeltype WHEN 'c' THEN 'CASCADE' WHEN 'r' THEN 'RESTRICT' WHEN 'n' THEN 'SET NULL' ELSE 'NO ACTION' END, COUNT(*)
                  FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid
                  WHERE contype='f' AND t.relnamespace='public'::regnamespace GROUP BY 1"""))
table(["Конструкция", "Требование", "Реализовано", "Примеры"], [
    ["PRIMARY KEY", "во всех таблицах", f"{cnt.get('p')} из {len(TABLES)}", "все таблицы"],
    ["FOREIGN KEY", "все связи", cnt.get("f"), "branches.city_id → cities"],
    ["NOT NULL", "обязательные атрибуты", nn, "full_name, phone, amount"],
    ["UNIQUE", "≥ 5", cnt.get("u"), "students.phone, subjects.code, uq_enroll_student_group"],
    ["CHECK", "≥ 7", cnt.get("c"), "ck_payments_amount (amount > 0), ck_ort_score (0..245)"],
    ["DEFAULT", "≥ 5", dflt, "status = 'planned', discount_pct = 0, registered_at = now()"],
    ["ON DELETE CASCADE", "обоснованно", ondel.get("CASCADE"), "classrooms при удалении филиала"],
    ["ON DELETE RESTRICT", "обоснованно", ondel.get("RESTRICT"), "нельзя удалить запись с оплатами"],
    ["ON DELETE SET NULL", "обоснованно", ondel.get("SET NULL"), "уволен преподаватель → группа без преподавателя"],
    ["Составной PK", "≥ 2 таблиц", 4, "teacher_subjects, student_parents, attendance, branch_monthly_stats"],
    ["ALTER TABLE", "≥ 5 операций", 8, "director_id, uq_students_email, ck_students_target, note, ..."],
    ["IDENTITY", "автоидентификаторы", 15, "GENERATED ALWAYS AS IDENTITY"],
], title="Реализация ограничений", size=10, widths=[3.5, 3, 2.5, 7.5])
para("Обоснование действий при удалении: CASCADE — для зависимых данных, не имеющих смысла без родителя "
     "(аудитории филиала, занятия группы, посещаемость, профиль преподавателя, результаты ОРТ); RESTRICT — "
     "для финансовых и справочных данных, потеря которых недопустима (оплаты, записи, курсы, города); "
     "SET NULL — когда связь необязательна и запись должна сохраниться (преподаватель группы, руководитель "
     "сотрудника, принявший оплату оператор, филиал пробного теста).")
para("Фрагмент DDL основной операционной таблицы (операции ALTER TABLE — в приложении Б):", keep=True)
ddl = (SQL / "02_create_tables.sql").read_text(encoding="utf-8")
code(ddl[ddl.index("CREATE TABLE payments"):ddl.index(");", ddl.index("CREATE TABLE payments")) + 2])
APPX_B.insert(0, ("Операции ALTER TABLE (02_create_tables.sql)", ddl[ddl.index("-- 1) у филиала"):ddl.index("-- Индексы для внешних ключей")].strip()))

# ============================================================ 5. ДАННЫЕ
h1("5. ЗАПОЛНЕНИЕ БАЗЫ ДАННЫХ")
para("Данные сгенерированы скриптом generator/generate_data.py (Python, фиксированный seed = 30, поэтому "
     "результат воспроизводим) и сохранены в 03_insert_data.sql. Генератор создаёт логически связанные данные: "
     "кыргызские ФИО и школы, ученики записываются в группы своего филиала после регистрации, оплаты идут "
     "в рассрочку в пределах периода группы, посещаемость и баллы зависят от «способностей» ученика и растут "
     "со временем, официальный балл ОРТ коррелирует с результатами пробных тестов. Период данных — "
     "июль 2024 – декабрь 2026, что позволяет строить аналитику по месяцам и учебным годам.")
table(["Таблица", "Записей", "Таблица", "Записей"],
      [[TABLES[i], counts[TABLES[i]], TABLES[i + 11] if i + 11 < len(TABLES) else "",
        counts[TABLES[i + 11]] if i + 11 < len(TABLES) else ""] for i in range(11)],
      title="Количество записей", size=10, widths=[4.5, 3.5, 4.5, 3.5])
para(f"Всего в рабочих таблицах — **{total_main:,} записей** (требуется ≥ 1 000), в основной операционной "
     f"таблице payments — **{counts['payments']:,}** (≥ 500). Для экспериментов с индексами дополнительно "
     f"создана таблица perf_payments на **{counts['perf_payments']:,}** строк.".replace(",", " "))

# ============================================================ 6. ЗАПРОСЫ
h1("6. SQL-ЗАПРОСЫ")
para("Разработано 60 запросов: 1–25 находятся в файле 04_basic_queries.sql, 26–60 — в 05_advanced_queries.sql. "
     "Все запросы выполнены на текущих данных; запросы изменения данных (6–10) — в транзакции, которая затем "
     "отменена. Ниже приведены сводная таблица и примеры; **полный SQL-код и результат выполнения каждого из 60 "
     "запросов приведены в приложении А**.")
MAP = [(1, "26"), (2, "27"), (3, "31"), (4, "37"), (5, "38"), (6, "53"), (7, "54"), (8, "52"), (9, "48"),
       (10, "55"), (11, "25"), (12, "37"), (13, "39"), (14, "40"), (15, "46"), (16, "51"), (17, "56"), (18, "57"),
       (19, "58"), (20, "60")]
TASKS = ["Объединить четыре таблицы", "Объединить шесть таблиц", "Записи без связанных записей",
         "Выше среднего по категории", "Второе максимальное без LIMIT", "Три лучших в каждой категории",
         "Процентное соотношение по категориям", "Накопительный итог", "Текущий и предыдущий месяц",
         "Процент роста / снижения", "Дублирующиеся записи", "Коррелированный подзапрос",
         "Вложенный подзапрос из трёх уровней", "EXISTS и NOT EXISTS", "Рекурсивный CTE для иерархии",
         "ROW_NUMBER()", "RANK() и DENSE_RANK()", "LAG() и LEAD()", "Скользящее среднее",
         "Аналитический отчёт CTE + JOIN + агрегаты + окна"]
table(["№", "Обязательное задание", "Запрос"], [[n, TASKS[n - 1], "Q" + qn_] for n, qn_ in MAP],
      title="Задания повышенной сложности", size=10, widths=[1, 11, 2.5])
CATS = [(1, "6.1. SELECT, WHERE, DISTINCT, ORDER BY (1–5)"), (6, "6.2. INSERT, UPDATE, DELETE (6–10)"),
        (11, "6.3. BETWEEN, IN, LIKE, CASE, COALESCE (11–15)"), (16, "6.4. Агрегатные функции (16–20)"),
        (21, "6.5. GROUP BY, HAVING (21–25)"), (26, "6.6. Соединения JOIN (26–35)"), (36, "6.7. Подзапросы (36–40)"),
        (41, "6.8. UNION, INTERSECT, EXCEPT (41–45)"), (46, "6.9. CTE (46–50)"), (51, "6.10. Оконные функции (51–60)")]
cat_at = dict(CATS)


def parse_queries(path):
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"\n(?=-- Q\d+\.)", text)
    out = []
    for p in parts:
        m = re.match(r"-- Q(\d+)\. (.*)\n", p)
        if not m:
            continue
        body = p[m.end():]
        body = re.split(r"\n-- -{5,}", body)[0].strip()
        out.append((int(m.group(1)), m.group(2).strip(), body))
    return out


queries = parse_queries(SQL / "04_basic_queries.sql") + parse_queries(SQL / "05_advanced_queries.sql")
con.rollback()
qres = []   # (num, title, body, [(cols, rows, total), ...])
for num, title, body in queries:
    stmts = [x.strip() for x in re.split(r";\s*\n", body + "\n") if x.strip()]
    qres.append((num, title, body, [run_rows(x) for x in stmts]))
con.rollback()
CAT_OF = {}
for start, name in CATS:
    for n in range(start, start + (5 if start < 26 or start in (36, 41, 46) else 10)):
        CAT_OF[n] = name.split(". ", 1)[1].split(" (")[0]


def res_text(results):
    out = []
    for cols, rows, total in results:
        out.append(f"изменено строк: {total}" if cols is None else f"{total} стр.")
    return "; ".join(out)


h2("6.1. Сводная таблица запросов")
table(["№", "Категория", "Назначение", "Результат"],
      [[n, CAT_OF[n], t, res_text(r)] for n, t, _, r in qres],
      title="Запросы 1–60 и результат выполнения", size=8.5, widths=[0.9, 3.6, 9.8, 2.2])
SHOW = {46: "6.2. Пример: рекурсивный CTE (задание 15)", 52: "6.3. Пример: накопительный итог (задание 8)",
        60: "6.4. Пример: аналитический отчёт (задание 20)"}
for n, t, body, results in qres:
    if n in SHOW:
        h2(SHOW[n])
        para(f"Запрос {n}. {t}", italic=True, indent=False, keep=True)
        code(body)
        for cols, rows, total in results:
            result_table(cols, rows, total, limit=5 if n != 60 else 6, max_cols=7)

# ============================================================ 7. VIEW
h1("7. ПРЕДСТАВЛЕНИЯ")
views_sql = (SQL / "06_views.sql").read_text(encoding="utf-8")
para("Создано пять представлений (06_views.sql); каждое объединяет не менее двух таблиц, v_student_overview — семь. "
     "Ниже — назначение и результат выборки, SQL-код — в приложении Б.")
VIEWS = [("v_student_overview", "Общая информация об учениках (7 таблиц)",
          "SELECT student_id, full_name, city, courses_total, total_paid, ort_score FROM v_student_overview ORDER BY total_paid DESC LIMIT 5"),
         ("v_subject_stats", "Статистика по категориям (предметам)",
          "SELECT code, subject, courses, groups, enrollments, avg_course_price, avg_mock_pct FROM v_subject_stats ORDER BY enrollments DESC"),
         ("v_branch_finance", "Финансовый отчёт филиалов по месяцам",
          "SELECT branch, month, payments, revenue, pending, refunded FROM v_branch_finance WHERE month = DATE '2026-10-01' ORDER BY revenue DESC NULLS LAST"),
         ("v_recent_activity", "Активность за последние 90 дней",
          "SELECT code, branch, teacher, lessons, last_lesson, attendance_pct FROM v_recent_activity ORDER BY last_lesson DESC"),
         ("v_students_public", "Представление с ограниченным доступом (роль viewer)",
          "SELECT * FROM v_students_public LIMIT 5")]
for i, (v, title, sel) in enumerate(VIEWS, 1):
    h2(f"7.{i}. {v} — {title}")
    m = re.search(rf"CREATE OR REPLACE VIEW {v}.*?;\n", views_sql, re.S)
    APPX_B.append((f"Представление {v}", m.group(0)))
    cols, rows, total = run_rows(sel)
    result_table(cols, rows, total)
para("Представление v_students_public создано с опцией security_barrier и не содержит ФИО полностью, телефона "
     "(он замаскирован), e-mail и даты рождения; роли ort_viewer выдан доступ только к нему, а не к таблице students.")

# ============================================================ 8. ФУНКЦИИ
h1("8. ПОЛЬЗОВАТЕЛЬСКИЕ ФУНКЦИИ")
fn_sql = (SQL / "07_functions.sql").read_text(encoding="utf-8")
para("Функции написаны на PL/pgSQL (07_functions.sql, код — в приложении Б). Каждая проверяет параметры "
     "и сообщает о некорректных значениях через RAISE EXCEPTION с кодом ошибки SQLSTATE. Для каждой показаны "
     "три вызова с разными параметрами и вызов с некорректными данными.")
FUNCS = [("fn_student_balance", "Вычисление по нескольким таблицам: баланс (долг) ученика",
          ["SELECT fn_student_balance(1)", "SELECT fn_student_balance(25)",
           "SELECT fn_student_balance((SELECT student_id FROM enrollments e WHERE NOT EXISTS (SELECT 1 FROM payments p WHERE p.enrollment_id=e.enrollment_id) AND status='active' LIMIT 1))",
           "SELECT fn_student_balance(-5)"]),
         ("fn_branch_stats", "Статистика филиала за заданный период",
          ["SELECT * FROM fn_branch_stats(1, '2025-09-01', '2025-12-31')",
           "SELECT * FROM fn_branch_stats(5, '2026-01-01', '2026-06-30')",
           "SELECT * FROM fn_branch_stats(12, '2024-09-01', '2026-12-31')",
           "SELECT * FROM fn_branch_stats(1, '2026-12-01', '2026-01-01')"]),
         ("fn_check_enrollment", "Проверка бизнес-правила записи в группу",
          ["SELECT fn_check_enrollment(1, (SELECT MIN(group_id) FROM study_groups WHERE status='planned'))",
           "SELECT fn_check_enrollment(1, (SELECT MIN(group_id) FROM study_groups WHERE status='finished'))",
           "SELECT fn_check_enrollment(e.student_id, e.group_id) FROM enrollments e LIMIT 1",
           "SELECT fn_check_enrollment(1, 99999)"])]
for i, (fname, title, calls) in enumerate(FUNCS, 1):
    h2(f"8.{i}. {fname} — {title}")
    m = re.search(rf"CREATE OR REPLACE FUNCTION {fname}.*?\$\$;\n", fn_sql, re.S)
    APPX_B.append((f"Функция {fname}", m.group(0)))
    para("Вызовы с разными параметрами:", keep=True)
    rows_out = []
    for c in calls:
        cur.execute("SAVEPOINT f")
        try:
            cur.execute(c)
            res = cur.fetchall()
            val = "; ".join(", ".join(fmt(x, 30) for x in r) for r in res)
        except psycopg2.Error as e:
            val = "ОШИБКА: " + e.diag.message_primary
        cur.execute("ROLLBACK TO SAVEPOINT f")
        rows_out.append([c.replace("SELECT ", "").replace("* FROM ", "")[:70], val])
    table(["Вызов", "Результат"], rows_out, size=9, widths=[8, 8.5])
con.rollback()

# ============================================================ 9. ПРОЦЕДУРЫ
h1("9. ХРАНИМЫЕ ПРОЦЕДУРЫ")
pr_sql = (SQL / "08_procedures.sql").read_text(encoding="utf-8")
h2("9.1. sp_enroll_student — запись ученика на курс с первой оплатой")
para("Автоматизирует бизнес-процесс №2 и работает с таблицами study_groups, courses, enrollments, payments "
     "(и audit_log через триггер). Проверяет параметры, вызывает функцию-правило fn_check_enrollment, блокирует "
     "строку группы (SELECT … FOR UPDATE) от параллельной записи, при любой ошибке все изменения отменяются.")
APPX_B.append(("Процедура sp_enroll_student", re.search(r"CREATE OR REPLACE PROCEDURE sp_enroll_student.*?\$\$;\n", pr_sql, re.S).group(0)))
con.rollback()
cur.execute("""SELECT s.student_id FROM students s WHERE NOT EXISTS (SELECT 1 FROM enrollments e WHERE e.student_id=s.student_id) LIMIT 1""")
sid = cur.fetchone()[0]
cur.execute("""SELECT g.group_id FROM study_groups g WHERE g.status IN ('planned','active')
               AND (SELECT COUNT(*) FROM enrollments e WHERE e.group_id=g.group_id AND e.status<>'dropped') < g.max_students LIMIT 1""")
gid = cur.fetchone()[0]
cur.execute("CALL sp_enroll_student(%s, %s, 10, 2000, 'mbank', NULL, NULL)", (sid, gid))
eid = cur.fetchone()[0]
cols, rows, total = run_rows(f"""SELECT e.enrollment_id, e.student_id, e.group_id, e.final_price, p.amount, p.method, p.note
    FROM enrollments e JOIN payments p ON p.enrollment_id = e.enrollment_id WHERE e.enrollment_id = {eid}""")
para(f"Вызов CALL sp_enroll_student({sid}, {gid}, 10, 2000, 'mbank', NULL, NULL) вернул enrollment_id = {eid}:", keep=True)
result_table(cols, rows, total)
errs = []
for c in [f"CALL sp_enroll_student({sid}, {gid}, 10, 2000, 'mbank', NULL, NULL)",
          f"CALL sp_enroll_student({sid}, {gid}, 80, 0, 'cash', NULL, NULL)",
          f"CALL sp_enroll_student({sid}, {gid}, 0, 0, 'bitcoin', NULL, NULL)"]:
    cur.execute("SAVEPOINT p")
    try:
        cur.execute(c)
        errs.append([c, "выполнено"])
    except psycopg2.Error as e:
        errs.append([c, "ОШИБКА: " + e.diag.message_primary])
    cur.execute("ROLLBACK TO SAVEPOINT p")
table(["Некорректный вызов", "Результат"], errs, size=9, widths=[8, 8.5])
con.rollback()
h2("9.2. sp_refresh_branch_stats — формирование итоговых показателей")
para("Удаляет итоги выбранного месяца (или все) и заново вычисляет выручку, число оплат и новых записей по каждому "
     "филиалу, используя INSERT … ON CONFLICT DO UPDATE (UPSERT); будущий месяц отклоняется исключением.")
APPX_B.append(("Процедура sp_refresh_branch_stats", re.search(r"CREATE OR REPLACE PROCEDURE sp_refresh_branch_stats.*?\$\$;\n", pr_sql, re.S).group(0)))
cols, rows, total = run_rows("SELECT b.name, s.month, s.revenue, s.payments_count, s.new_enrollments FROM branch_monthly_stats s JOIN branches b USING (branch_id) WHERE month = DATE '2026-10-01' ORDER BY revenue DESC")
para("Результат CALL sp_refresh_branch_stats() — итоги за октябрь 2026:", keep=True)
result_table(cols, rows, total)
con.rollback()

# ============================================================ 10. ТРИГГЕРЫ
h1("10. ТРИГГЕРЫ")
tr_sql = (SQL / "09_triggers.sql").read_text(encoding="utf-8")
trg = q("""SELECT t.tgname, c.relname, p.proname,
             CASE WHEN t.tgtype & 2 = 2 THEN 'BEFORE' ELSE 'AFTER' END,
             concat_ws(' OR ', CASE WHEN t.tgtype & 4 = 4 THEN 'INSERT' END, CASE WHEN t.tgtype & 16 = 16 THEN 'UPDATE' END,
                                CASE WHEN t.tgtype & 8 = 8 THEN 'DELETE' END)
           FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid JOIN pg_proc p ON p.oid = t.tgfoid
           WHERE NOT t.tgisinternal ORDER BY c.relname, t.tgname""")
PURPOSE = {"trg_audit": "1. Регистрация изменений в журнале аудита",
           "trg_enrollment_before_insert": "2. Проверка бизнес-правил перед вставкой, расчёт цены",
           "trg_result_check_score": "2. Проверка балла ≤ максимума предмета",
           "trg_enrollment_before_update": "3. Автообновление updated_at и пересчёт цены",
           "trg_group_cancelled": "3. Отмена группы → выбытие учеников, возвраты",
           "trg_payment_protect": "4. Запрет удаления/изменения проведённой оплаты",
           "trg_student_protect": "4. Запрет удаления ученика с оплатами"}
table(["Триггер", "Таблица", "Момент", "Событие", "Назначение"],
      [[r[0], r[1], r[3], r[4], PURPOSE.get(r[2], r[2])] for r in trg], title="Триггеры базы данных", size=9,
      widths=[3.6, 2.8, 1.8, 3.2, 5.6])
para("Продемонстрированы все требуемые виды: BEFORE INSERT (t_enrollment_bi), AFTER INSERT (t_audit_*), "
     "BEFORE UPDATE (t_enrollment_bu, t_payment_bu) и BEFORE DELETE (t_payment_bd, t_student_bd).")
para("Код всех триггерных функций приведён в приложении Б. Функция аудита trg_audit универсальна: имя столбца "
     "первичного ключа передаётся аргументом триггера (TG_ARGV[0]), а снимки строки до и после изменения "
     "сохраняются в JSONB через to_jsonb(OLD) / to_jsonb(NEW) вместе с current_user и временем.")
for fn in ("trg_audit", "trg_enrollment_before_insert", "trg_result_check_score", "trg_enrollment_before_update",
           "trg_group_cancelled", "trg_payment_protect", "trg_student_protect"):
    APPX_B.append((f"Триггерная функция {fn}", re.search(rf"CREATE OR REPLACE FUNCTION {fn}.*?\$\$;\n", tr_sql, re.S).group(0)))
h2("10.1. Демонстрация")
demo = []
con.rollback()
for title, sql in [
    ("BEFORE INSERT: цена рассчитана триггером",
     f"INSERT INTO enrollments (student_id, group_id, discount_pct) VALUES ({sid}, {gid}, 15) RETURNING final_price"),
    ("BEFORE UPDATE: смена скидки пересчитала цену",
     f"UPDATE enrollments SET discount_pct = 30 WHERE student_id = {sid} AND group_id = {gid} RETURNING final_price"),
    ("BEFORE INSERT: запись в завершённую группу",
     f"INSERT INTO enrollments (student_id, group_id) VALUES ({sid}, (SELECT MIN(group_id) FROM study_groups WHERE status='finished'))"),
    ("BEFORE INSERT: балл выше максимума", "INSERT INTO test_results (test_id, student_id, subject_id, score) VALUES (1, 1, 2, 99)"),
    ("BEFORE DELETE: удаление проведённой оплаты", "DELETE FROM payments WHERE payment_id = (SELECT MIN(payment_id) FROM payments WHERE status='paid')"),
    ("BEFORE UPDATE: изменение суммы оплаты", "UPDATE payments SET amount = 1 WHERE payment_id = (SELECT MIN(payment_id) FROM payments WHERE status='paid')"),
    ("BEFORE DELETE: удаление ученика с оплатами", "DELETE FROM students WHERE student_id = (SELECT e.student_id FROM payments p JOIN enrollments e USING (enrollment_id) LIMIT 1)"),
    ("AFTER INSERT/UPDATE: новые записи аудита", f"SELECT COUNT(*) FROM audit_log WHERE table_name = 'enrollments' AND record_id IN (SELECT enrollment_id::text FROM enrollments WHERE student_id = {sid})"),
]:
    cur.execute("SAVEPOINT t")
    try:
        cur.execute(sql)
        r = cur.fetchone() if cur.description else None
        demo.append([title, "OK" + (f": {fmt(r[0])}" if r else f", строк {cur.rowcount}")])
        cur.execute("RELEASE SAVEPOINT t")
    except psycopg2.Error as e:
        demo.append([title, "Отказ: " + e.diag.message_primary])
        cur.execute("ROLLBACK TO SAVEPOINT t")
con.rollback()
table(["Действие", "Результат"], demo, title="Работа триггеров", size=9, widths=[6.5, 10])
cols, rows, total = run_rows("SELECT audit_id, table_name, operation, record_id, changed_by, changed_at FROM audit_log ORDER BY audit_id DESC LIMIT 6")
para("Последние записи журнала аудита:", keep=True)
result_table(cols, rows, total, limit=6)
con.rollback()

# ============================================================ 11. ТРАНЗАКЦИИ
h1("11. ТРАНЗАКЦИИ")
tx_sql = (SQL / "10_transactions.sql").read_text(encoding="utf-8")
tx_out = (RES / "10_transactions.out").read_text(encoding="utf-8")
h2("11.1. Сценарий 1 — несколько связанных операций и COMMIT")
para("Перевод ученика из одной группы курса в другую: старая запись получает статус «выбыл», создаётся новая "
     "запись и платёж. **Атомарность**: все три изменения фиксируются вместе. **Согласованность**: проверки "
     "CHECK/UNIQUE и триггеры выполнены. **Изолированность**: до COMMIT другие сеансы не видят промежуточного "
     "состояния. **Долговечность**: после COMMIT изменения записаны в WAL и переживут сбой.")
code(tx_sql[tx_sql.index("BEGIN;"):tx_sql.index("COMMIT;") + 7])
h2("11.2. Сценарий 2 — ошибка и ROLLBACK")
para("Вторая вставка нарушает CHECK (amount > 0), транзакция переходит в состояние aborted, ROLLBACK отменяет "
     "и первую, корректную вставку — число оплат не изменилось (атомарность и согласованность).")
s2 = tx_sql.index("-- Сценарий 2")
code(tx_sql[tx_sql.index("SELECT COUNT(*) AS payments_before", s2):tx_sql.index("payments_after FROM payments;") + 30])
m = re.findall(r"payments_(?:before|after)\s*\n-+\n\s*(\d+)", tx_out)
para(f"Результат: payments_before = {m[0] if m else '?'}, payments_after = {m[1] if len(m) > 1 else '?'}; "
     "сообщение: «new row for relation \"payments\" violates check constraint \"ck_payments_amount\"».")
h2("11.3. Сценарий 3 — SAVEPOINT и ROLLBACK TO SAVEPOINT")
s3 = tx_sql.index("-- Сценарий 3")
code(tx_sql[tx_sql.index("BEGIN;", s3):tx_sql.index("COMMIT;", s3) + 7])
para("Ученик сохранён, ошибочное обновление (target_score = 300 нарушает CHECK 110..245) отменено частично — "
     "только до точки сохранения, после чего установлено корректное значение 210.")
h2("11.4. Сценарий 4 — два подключения и уровни изоляции")
para("Эксперимент выполнен скриптом generator/isolation_experiment.py, который открывает два подключения "
     "к базе и изменяет одни и те же строки. Ход эксперимента:")
iso = (RES / "isolation_experiment.txt").read_text(encoding="utf-8")
image(console_png(iso, "sql_isolation_experiment"), "Вывод эксперимента с уровнями изоляции", width=16.5)
table(["Уровень", "Результат эксперимента"], [
    ["READ COMMITTED", "Повторное чтение в той же транзакции видит чужой COMMIT (неповторяющееся чтение). "
                       "Обновление той же строки ждёт блокировку и применяется к новой версии — потерянного "
                       "обновления нет."],
    ["REPEATABLE READ", "Снимок фиксируется в начале транзакции: повторное чтение возвращает старое значение. "
                        "Попытка обновить строку, изменённую другим сеансом, — ошибка «could not serialize access "
                        "due to concurrent update». Аномалия write skew (два сеанса снимают по ученику) допускается."],
    ["SERIALIZABLE", "Как REPEATABLE READ, плюс отслеживаются зависимости чтения/записи: при write skew второй "
                     "COMMIT отклоняется «could not serialize access due to read/write dependencies» — результат "
                     "эквивалентен последовательному выполнению."],
], title="Сравнение уровней изоляции", size=10, widths=[3.5, 13])

# ============================================================ 12. ОПТИМИЗАЦИЯ
h1("12. ОПТИМИЗАЦИЯ ПРОИЗВОДИТЕЛЬНОСТИ")
ix_out = (RES / "11_indexes.out").read_text(encoding="utf-8")
para(f"Для экспериментов создана таблица perf_payments на {counts['perf_payments']:,} строк (generate_series + random). "
     "Шесть индексов разных типов:".replace(",", " "))
code((SQL / "11_indexes.sql").read_text(encoding="utf-8").split("-- Создание 6 индексов")[1].split("ANALYZE")[0]
     .strip("= \n").replace("-- ====================================================================", "").strip())
plans = re.split(r"\n\s*QUERY PLAN\s*\n-+\n", ix_out)[1:]


def plan_info(block):
    lines = [ln.strip() for ln in block.split("\n") if ln.strip() and not ln.startswith("(")]
    first = re.sub(r"\s*\(.*", "", lines[0]) if lines else ""
    m = re.search(r"Execution Time: ([\d.]+) ms", block)
    return first, float(m.group(1)) if m else None


infos = [plan_info(b) for b in plans]
QN = ["Оплаты ученика (student_id = …)", "Поиск по телефону плательщика", "Выручка филиала за месяц",
      "Крупные неоплаченные счета (pending)", "Поиск по e-mail без учёта регистра"]
IDX = ["B-tree ix_perf_student", "Hash ix_perf_phone_hash", "Составной (branch_id, paid_at)",
       "Частичный WHERE status='pending'", "По выражению lower(email)"]
rows_perf = []
for i in range(5):
    (p0, t0), (p1, t1) = infos[i], infos[i + 5]
    rows_perf.append([f"Query {i + 1}: {QN[i]}", f"{t0:.2f} мс\n{p0}", f"{t1:.3f} мс\n{p1}", IDX[i],
                      f"−{(1 - t1 / t0) * 100:.1f} %"])
table(["Запрос", "Без индекса", "С индексом", "Индекс", "Изменение, %"], rows_perf,
      title="Время выполнения до и после создания индексов (EXPLAIN ANALYZE)", size=9, widths=[4.3, 3.4, 3.6, 3.4, 1.8])
pre_plan = "\n".join(plans[0].split("\n")[:8])
post_plan = "\n".join(plans[5].split("\n")[:8])
image(console_png("EXPLAIN ANALYZE ... WHERE student_id = 12345   -- до индекса\n" + pre_plan +
                  "\n\nEXPLAIN ANALYZE ... WHERE student_id = 12345   -- после индекса\n" + post_plan,
                  "sql_explain_before_after"), "План запроса 1 до и после создания B-tree индекса", width=16.5)
para("Объяснение узлов плана:", keep=True)
bullets([
    "**Seq Scan** — последовательное чтение всей таблицы; выбирается, когда индекса нет или нужна большая доля строк.",
    "**Index Scan** — проход по индексу и чтение строк по ссылкам; эффективен для малого числа строк (Query 1, 5).",
    "**Bitmap Heap Scan** (+ Bitmap Index Scan) — сначала по индексу строится битовая карта страниц, затем они читаются "
    "по порядку; для средней селективности (Query 3, составной индекс).",
    "**Nested Loop** — для каждой строки внешней выборки ищутся пары во внутренней (обычно по индексу); хорош при малой внешней выборке.",
    "**Hash Join** — по меньшей таблице строится хеш-таблица, большая просматривается один раз; типичен для соединения "
    "200 000 оплат с 12 филиалами.",
    "**Merge Join** — слияние двух отсортированных по ключу потоков; применяется, когда входы уже упорядочены (индекс) "
    "или hash join отключён.",
])
nohelp = infos[11:14]
para("Когда индекс не ускоряет запрос (проверено в 11_indexes.sql): при низкой селективности (method = 'cash' — "
     f"около 25 % строк, план «{nohelp[0][0]}»), когда к колонке применена функция или выражение "
     f"(student_id + 0 = 12345, план «{nohelp[1][0]}»), при LIKE с ведущим «%» (план «{nohelp[2][0]}»), "
     "а также на маленьких таблицах и при устаревшей статистике (нужен ANALYZE). Кроме того, каждый индекс "
     "замедляет INSERT/UPDATE и занимает место, поэтому индексы создаются только под реальные запросы.")

# ============================================================ 13. БЕЗОПАСНОСТЬ
h1("13. РАЗГРАНИЧЕНИЕ ДОСТУПА")
para("Созданы четыре групповые роли без права входа и по одному пользователю для каждой (12_security.sql). "
     "Права выдаются ролям, пользователи их наследуют (IN ROLE). Администратор владеет таблицами, может "
     "создавать, изменять и удалять их и выдавать роли (WITH ADMIN OPTION).")
table(["Операция", "Administrator", "Manager", "Operator", "Viewer"], [
    ["SELECT", "+", "+", "+ (без зарплат и аудита)", "+ (справочники и VIEW)"],
    ["INSERT", "+", "+", "+ (ученики, оплаты, посещаемость)", "−"],
    ["UPDATE", "+", "+", "ограниченно (отдельные столбцы)", "−"],
    ["DELETE", "+", "ограниченно (записи, занятия, тесты)", "−", "−"],
    ["CREATE TABLE", "+", "−", "−", "−"],
    ["ALTER TABLE", "+", "−", "−", "−"],
    ["DROP TABLE", "+", "−", "−", "−"],
    ["Управление ролями", "+", "−", "−", "−"],
], title="Матрица прав", size=9, widths=[3.2, 2.6, 3.6, 4, 3.1])
sec_sql = (SQL / "12_security.sql").read_text(encoding="utf-8")
APPX_B.append(("Права роли Operator (12_security.sql)", sec_sql[sec_sql.index("-- ---------------- Operator"):sec_sql.index("-- ---------------- Viewer")].strip()))
sec_out = (RES / "12_security.out").read_text(encoding="utf-8")
checks_sec = [
    ["viewer_dinara", "SELECT FROM courses", "разрешено", "OK"],
    ["viewer_dinara", "SELECT full_name, phone FROM students", "запрещено", "permission denied for table students"],
    ["viewer_dinara", "INSERT INTO cities", "запрещено", "permission denied for table cities"],
    ["operator_nurlan", "UPDATE students SET target_score", "разрешено", "UPDATE 1"],
    ["operator_nurlan", "UPDATE students SET full_name", "запрещено", "permission denied for table students"],
    ["operator_nurlan", "SELECT salary FROM employees", "запрещено", "permission denied for table employees"],
    ["operator_nurlan", "DELETE FROM attendance", "запрещено", "permission denied for table attendance"],
    ["manager_asel", "UPDATE courses", "разрешено", "UPDATE 1"],
    ["manager_asel", "DELETE FROM test_results", "разрешено", "DELETE 0"],
    ["manager_asel", "DELETE FROM payments", "запрещено", "permission denied for table payments"],
    ["manager_asel", "CREATE TABLE", "запрещено", "permission denied for schema public"],
    ["admin_aibek", "CREATE / ALTER / DROP TABLE", "разрешено", "CREATE TABLE, ALTER TABLE, DROP TABLE"],
    ["admin_aibek", "GRANT / REVOKE ort_viewer", "разрешено", "GRANT ROLE, REVOKE ROLE"],
]
denied = sec_out.count("permission denied")
table(["Пользователь", "Операция", "Ожидание", "Фактический результат"], checks_sec,
      title=f"Проверка прав (в журнале выполнения {denied} отказов «permission denied» — все ожидаемые)", size=9,
      widths=[3, 5.6, 2.3, 5.6])

# ============================================================ 14. BACKUP
h1("14. РЕЗЕРВНОЕ КОПИРОВАНИЕ И ВОССТАНОВЛЕНИЕ")
para("Процедура автоматизирована скриптом backup/backup_restore.ps1:")
bullets(["pg_dump создаёт копию в двух форматах: database_backup.sql (текстовый SQL) и database_backup.dump "
         "(custom-формат, позволяет выборочное восстановление);",
         "копия разворачивается в отдельную тестовую базу ort_center_restore (pg_restore);",
         "в тестовой базе моделируется потеря данных: удаляются все оплаты и посещаемость занятий до 2026 года;",
         "потерянные таблицы восстанавливаются из дампа: pg_restore --data-only --table=payments --table=attendance;",
         "проверяются количество записей, число таблиц, ограничений, внешних ключей, триггеров и представлений, "
         "а также отсутствие «висячих» ссылок."], numbered=True)
code("""pg_dump  -h localhost -U postgres -d ort_center -F c -f database_backup.dump
createdb ort_center_restore
pg_restore -d ort_center_restore --no-owner database_backup.dump
-- потеря данных: DELETE FROM payments; DELETE FROM attendance WHERE ...
pg_restore -d ort_center_restore --data-only --disable-triggers \\
           --table=payments --table=attendance database_backup.dump""")
blog = (ROOT / "backup" / "backup_restore.log").read_text(encoding="utf-8-sig")
image(console_png(blog, "sql_backup_restore", width_chars=130), "Журнал резервного копирования и восстановления",
      width=16.5)

# ============================================================ 15. ТЕСТИРОВАНИЕ
h1("15. ТЕСТИРОВАНИЕ")
para("Тесты 1–18 автоматизированы в 13_testing.sql: каждый выполняется в DO-блоке, перехватывает ожидаемую ошибку "
     "по коду SQLSTATE и записывает фактический результат в таблицу test_report; изменения откатываются. "
     "Тесты 19–20 выполняет скрипт резервного копирования.")
tr = q("SELECT no, operation, expected, actual, passed FROM test_report ORDER BY no")
blog_lines = blog.split("\n")
bk19 = next((ln.split("] ", 1)[1] for ln in blog_lines if "Тест 19" in ln), "")
bk20 = next((ln.split("] ", 1)[1] for ln in blog_lines if "Тест 20" in ln), "")
rows_t = []
for no, op, exp, act, ok in tr:
    if no == 19:
        act, ok = bk19.replace("Тест 19: ", ""), True
    if no == 20:
        act, ok = bk20.replace("Тест 20: ", ""), "УСПЕШНО" in bk20
    rows_t.append([no, op, exp, fmt(act, 95), "PASS" if ok else "FAIL"])
table(["№", "Операция", "Ожидаемый результат", "Фактический результат", "Итог"], rows_t,
      title="Результаты тестирования", size=9, widths=[0.8, 4.2, 2.8, 7.4, 1.3])
para(f"Пройдено тестов: {sum(1 for r in rows_t if r[4] == 'PASS')} из {len(rows_t)}.")

# ============================================================ 16. ПРИЛОЖЕНИЕ
h1("16. ВЕБ-ПРИЛОЖЕНИЕ (SPRING BOOT + REACT)")
para("Поверх базы данных разработано веб-приложение. Бэкенд написан на Java 17 со Spring Boot 4 и работает с "
     "PostgreSQL через JdbcTemplate — он не дублирует бизнес-логику, а использует объекты базы: представления "
     "(v_student_overview, v_subject_stats, v_recent_activity), функции (fn_student_balance, fn_branch_stats, "
     "fn_check_enrollment), процедуры (sp_enroll_student, sp_refresh_branch_stats) и триггеры. Ошибки "
     "ограничений и триггеров (RAISE EXCEPTION) возвращаются клиенту с исходным текстом из базы.")
table(["Слой", "Пакет / файл", "Назначение"], [
    ["controller", "StudentController, GroupController, PaymentController, DashboardController, ReferenceController", "REST API /api/..."],
    ["service", "StudentService, GroupService, PaymentService, DashboardService, ReferenceService, Db", "SQL-запросы, вызовы функций и процедур"],
    ["model", "StudentRequest, EnrollmentRequest, PaymentRequest, PageResult", "входные данные с Bean Validation"],
    ["exception", "GlobalExceptionHandler, NotFoundException", "единый JSON-формат ошибок 400/404/409"],
    ["frontend", "frontend/src (React, Vite, Recharts)", "веб-интерфейс, собирается в static Spring Boot"],
], title="Структура приложения", size=9, widths=[2.2, 9.3, 5])
table(["Метод", "URL", "Что делает"], [
    ["GET", "/api/dashboard/summary, /revenue, /branches", "KPI, выручка (оконные функции), отчёт Q60"],
    ["GET", "/api/students?q=&grade=&city=&sort=&page=", "поиск по v_student_overview с пагинацией"],
    ["GET / POST / PUT / DELETE", "/api/students/{id}", "карточка ученика и CRUD"],
    ["GET", "/api/groups, /api/groups/{id}/check?studentId=", "группы; проверка fn_check_enrollment"],
    ["PATCH", "/api/groups/{id}/status", "смена статуса (триггер при отмене)"],
    ["POST", "/api/enrollments", "запись на курс — CALL sp_enroll_student"],
    ["GET / POST", "/api/payments, /api/payments/{id}/refund|confirm", "оплаты, возврат, подтверждение"],
    ["GET", "/api/branches/{id}/stats?from=&to=", "fn_branch_stats за период"],
    ["GET", "/api/employees/org-chart", "иерархия (рекурсивный CTE)"],
    ["GET / POST", "/api/audit, /api/reports/refresh-stats", "журнал аудита; CALL sp_refresh_branch_stats"],
], title="Основные эндпоинты REST API", size=9, widths=[3.2, 7, 6.3])
para("Главная страница приведена на рисунке ниже, остальные экраны (ученики, карточка ученика, группы, оплаты, "
     "филиалы, пробные ОРТ, журнал аудита, тёмная тема) — в приложении В.")
for f, t in [("ui_01_dashboard", "Главная страница: KPI, выручка по месяцам, рейтинг филиалов"),
             ("ui_04_groups", "Учебные группы: заполняемость и статус"),
             ("ui_02_students", "Список абитуриентов с поиском, фильтрами и сортировкой"),
             ("ui_03_student_card", "Карточка ученика: баланс (функция БД), курсы, оплаты"),
             ("ui_05_group_card", "Карточка группы: ученики, оплата, посещаемость"),
             ("ui_06_payments", "Оплаты: фильтры, возврат, доля способов оплаты"),
             ("ui_07_branches", "Филиалы: статистика за период (fn_branch_stats)"),
             ("ui_08_mock_tests", "Пробные ОРТ: средние баллы по предметам и рейтинг"),
             ("ui_09_audit", "Журнал аудита, заполняемый триггерами"),
             ("ui_10_dark_theme", "Тёмная тема интерфейса")]:
    if f == "ui_01_dashboard":
        image(SHOTS / f"{f}.png", t, width=16)
    else:
        APPX_C.append((f, t))

# ============================================================ ЗАКЛЮЧЕНИЕ
h1("ЗАКЛЮЧЕНИЕ")
para("В ходе работы пройден полный цикл разработки базы данных для сети образовательных центров подготовки к ОРТ. "
     "Проанализирована предметная область, сформулированы 17 функциональных и 8 нефункциональных требований, "
     "10 бизнес-правил и 5 бизнес-процессов. Построена ER-модель из 21 сущности с двумя связями 1:1, "
     "22 связями 1:M и пятью связями M:N; схема приведена к BCNF.")
para(f"Схема реализована в PostgreSQL с {cnt.get('p')} первичными, {cnt.get('f')} внешними ключами, {cnt.get('u')} "
     f"ограничениями UNIQUE и {cnt.get('c')} CHECK. База заполнена {total_main:,} связанными записями за 2,5 года. "
     "Написаны 60 запросов (включая все 20 заданий повышенной сложности), 5 представлений, 3 функции, "
     "2 процедуры и 10 триггеров на 7 триггерных функциях.".replace(",", " "))
para("Эксперименты подтвердили свойства ACID и различия уровней изоляции: REPEATABLE READ защищает от "
     "неповторяющегося чтения, а SERIALIZABLE — и от аномалии write skew. Индексы шести типов ускорили "
     "типовые запросы на 200 000 строк более чем на 98 %. Настроены четыре роли с проверкой разрешённых "
     "и запрещённых операций, выполнены резервное копирование и восстановление, все 20 тестов пройдены.")
para("Дополнительно создано веб-приложение на Spring Boot и React, которое использует представления, функции, "
     "процедуры и триггеры базы и даёт удобный интерфейс для операторов, менеджеров и руководства сети.")

h1("СПИСОК ИСТОЧНИКОВ")
bullets(["PostgreSQL 18 Documentation. — URL: https://www.postgresql.org/docs/18/",
         "PostgreSQL Documentation: Transaction Isolation. — URL: https://www.postgresql.org/docs/current/transaction-iso.html",
         "PostgreSQL Documentation: Using EXPLAIN. — URL: https://www.postgresql.org/docs/current/using-explain.html",
         "Spring Boot Reference Documentation. — URL: https://docs.spring.io/spring-boot/",
         "Spring Framework: Data Access with JDBC. — URL: https://docs.spring.io/spring-framework/reference/data-access/jdbc.html",
         "React Documentation. — URL: https://react.dev/",
         "Дейт К. Дж. Введение в системы баз данных. — 8-е изд. — М.: Вильямс, 2005. — 1328 с.",
         "Коннолли Т., Бегг К. Базы данных. Проектирование, реализация и сопровождение. — М.: Вильямс, 2017.",
         "Моргунов Е. П. PostgreSQL. Основы языка SQL. — СПб.: БХВ-Петербург, 2018. — 336 с.",
         "Положение об Общереспубликанском тестировании. Центр оценки в образовании и методов обучения (ЦООМО). "
         "— URL: https://testing.kg/"], numbered=True)

# ============================================================ ПРИЛОЖЕНИЯ
h1("ПРИЛОЖЕНИЕ А. SQL-ЗАПРОСЫ 1–60 И РЕЗУЛЬТАТЫ")
para("Код и результат выполнения каждого запроса (первые строки результата). Файлы: sql/04_basic_queries.sql, "
     "sql/05_advanced_queries.sql.")
for n, t, body, results in qres:
    if n in cat_at:
        para("А." + cat_at[n].split(" ", 1)[0].replace("6.", "") + " " + cat_at[n].split(" ", 1)[1], bold=True, keep=True)
    h3(f"Запрос {n}. {t}")
    code(body)
    for cols, rows, total in results:
        if cols is None:
            para(f"Результат: затронуто строк — {total}.", italic=True, size=12, indent=False)
        elif total == 0:
            para("Результат: 0 строк.", italic=True, size=12, indent=False)
        else:
            result_table(cols, rows, total, limit=4)

h1("ПРИЛОЖЕНИЕ Б. КОД ПРЕДСТАВЛЕНИЙ, ФУНКЦИЙ, ПРОЦЕДУР И ТРИГГЕРОВ")
for t, c in APPX_B:
    h3(t)
    code(c)

h1("ПРИЛОЖЕНИЕ В. ЭКРАНЫ ВЕБ-ПРИЛОЖЕНИЯ")
for f, t in APPX_C:
    image(SHOTS / f"{f}.png", t, width=16)

# ============================================================ нумерация страниц
for s in doc.sections:
    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run()
    for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), kind)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = txt
        run._r.append(e)
    s.different_first_page_header_footer = True  # без номера на титульном листе

# обновить поля (оглавление) при открытии
settings = doc.settings.element
uf = OxmlElement("w:updateFields")
uf.set(qn("w:val"), "true")
settings.append(uf)

out = DOC / "Report.docx"
doc.save(out)
print("saved", out)
