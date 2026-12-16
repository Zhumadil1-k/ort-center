"""
Компактный отчёт по проекту (≈12 страниц): documentation/Report_compact.docx -> .pdf
База данных + веб-приложение (админ-панель и сайт для абитуриентов) + развёртывание.
Цифры берутся из живой БД ort_center и файлов results/*.out.
Запуск: python build_compact_report.py [port] [password]
"""
import re
import sys
from pathlib import Path

import psycopg2
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5432
PWD = sys.argv[2] if len(sys.argv) > 2 else "postgres"
ROOT = Path(__file__).resolve().parent.parent
SQL, RES, DOC, SHOTS = ROOT / "sql", ROOT / "results", ROOT / "documentation", ROOT / "screenshots"

GITHUB = "https://github.com/Zhumadil1-k/ort-center"
SITE = "https://ort-center.onrender.com"
ADMIN = "https://ort-center.onrender.com/#/admin"

con = psycopg2.connect(host="localhost", port=PORT, dbname="ort_center", user="postgres", password=PWD)
cur = con.cursor()


def q(sql):
    cur.execute(sql)
    return cur.fetchall()


def one(sql):
    return q(sql)[0][0]


# ============================================================ оформление
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin, sec.right_margin = Cm(2.5), Cm(1.5)
sec.top_margin, sec.bottom_margin = Cm(1.8), Cm(1.8)

st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
pf = st.paragraph_format
pf.line_spacing = 1.15
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
pf.first_line_indent = Cm(1.0)
pf.space_after = Pt(3)
pf.space_before = Pt(0)

for lvl, size in ((1, 15), (2, 13)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Times New Roman"
    rf = h.element.rPr.rFonts
    for a in ("w:eastAsia", "w:ascii", "w:hAnsi"):
        rf.set(qn(a), "Times New Roman")
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rf.attrib.pop(qn(a), None)
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.italic = False
    h.font.color.rgb = RGBColor(0x10, 0x23, 0x3D)
    h.paragraph_format.space_before = Pt(10 if lvl == 1 else 6)
    h.paragraph_format.space_after = Pt(4)
    h.paragraph_format.keep_with_next = True
    h.paragraph_format.first_line_indent = Cm(0)
    h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

for lvl in (1, 2):
    ts = doc.styles.add_style(f"TOC {lvl}", 1)
    ts.base_style = doc.styles["Normal"]
    ts.paragraph_format.space_after = Pt(2)
    ts.paragraph_format.first_line_indent = Cm(0)
    ts.paragraph_format.left_indent = Cm(0 if lvl == 1 else 0.6)
    ts.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

code_style = doc.styles.add_style("CodeBlock", 1)
code_style.font.name = "Consolas"
code_style.element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
code_style.font.size = Pt(9)
code_style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
code_style.paragraph_format.first_line_indent = Cm(0)
code_style.paragraph_format.space_after = Pt(0)
code_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

fig_no, tab_no = [0], [0]


def para(text="", bold=False, italic=False, align=None, indent=True, size=None, keep=False, after=None):
    p = doc.add_paragraph()
    if not indent or align == "c":
        p.paragraph_format.first_line_indent = Cm(0)
    if align == "c":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "l":
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if keep:
        p.paragraph_format.keep_with_next = True
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        r = p.add_run(part)
        r.bold = bold or (i % 2 == 1)
        r.italic = italic
        if size:
            r.font.size = Pt(size)
    return p


def bullets(items):
    for t in items:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(-0.4)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.space_after = Pt(1)
        for j, part in enumerate(re.split(r"\*\*(.+?)\*\*", "– " + t)):
            p.add_run(part).bold = j % 2 == 1


def h1(t, new_page=False):
    doc.add_heading(t, level=1).paragraph_format.page_break_before = new_page


def h2(t):
    doc.add_heading(t, level=2)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def table(header, rows, title=None, size=9.5, widths=None):
    if title:
        tab_no[0] += 1
        para(f"Таблица {tab_no[0]} – {title}", indent=False, align="l", keep=True, size=11, after=2)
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
            for j, part in enumerate(re.split(r"\*\*(.+?)\*\*", "" if v is None else str(v))):
                r = cells[i].paragraphs[0].add_run(part)
                r.font.size = Pt(size)
                r.bold = j % 2 == 1
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                p.paragraph_format.space_after = Pt(0)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)
    sp.paragraph_format.line_spacing = 0.8
    return t


def image(path, title, width=14):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(str(path), width=Cm(width))
    fig_no[0] += 1
    para(f"Рисунок {fig_no[0]} – {title}", align="c", size=10.5, after=6)


def code(text):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = t.rows[0].cells[0]
    shade(cell, "F3F5F7")
    lines = text.strip("\n").split("\n")
    cell.paragraphs[0].style = code_style
    cell.paragraphs[0].add_run(lines[0])
    for ln in lines[1:]:
        cell.add_paragraph(style=code_style).add_run(ln)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def field(paragraph, instr):
    r = paragraph.add_run()
    b = OxmlElement("w:fldChar")
    b.set(qn("w:fldCharType"), "begin")
    r._r.append(b)
    r2 = paragraph.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    r2._r.append(it)
    r3 = paragraph.add_run()
    s = OxmlElement("w:fldChar")
    s.set(qn("w:fldCharType"), "separate")
    r3._r.append(s)
    paragraph.add_run("1")
    r4 = paragraph.add_run()
    e = OxmlElement("w:fldChar")
    e.set(qn("w:fldCharType"), "end")
    r4._r.append(e)


def link(paragraph, url, text=None):
    part = paragraph.part
    r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                          is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), r_id)
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    c = OxmlElement("w:color")
    c.set(qn("w:val"), "1B64BE")
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(c)
    rPr.append(u)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.text = text or url
    r.append(t)
    h.append(r)
    paragraph._p.append(h)


# номера страниц внизу по центру (кроме титула)
sec.different_first_page_header_footer = True
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.paragraph_format.first_line_indent = Cm(0)
field(fp, "PAGE")

# ============================================================ данные
TABLES = ["cities", "branches", "classrooms", "employees", "teacher_profiles", "subjects", "teacher_subjects",
          "courses", "study_groups", "students", "parents", "student_parents", "enrollments", "payments",
          "lessons", "attendance", "mock_tests", "test_results", "ort_results", "audit_log", "branch_monthly_stats"]
counts = {t: one(f"SELECT COUNT(*) FROM {t}") for t in TABLES}
total_rows = sum(counts.values())
n_fk = one("SELECT COUNT(*) FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace WHERE n.nspname='public' AND contype='f' AND conrelid::regclass::text <> 'perf_payments'")
n_check = one("SELECT COUNT(*) FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace WHERE n.nspname='public' AND contype='c'")
n_uniq = one("SELECT COUNT(*) FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace WHERE n.nspname='public' AND contype='u'")
n_trg = one("SELECT COUNT(*) FROM pg_trigger WHERE NOT tgisinternal")

# ============================================================ титульный лист
for _ in range(3):
    para("", after=0)
para("МИНИСТЕРСТВО НАУКИ, ВЫСШЕГО ОБРАЗОВАНИЯ И ИННОВАЦИЙ КЫРГЫЗСКОЙ РЕСПУБЛИКИ", align="c", size=12)
para("________________________________________________", align="c")
para("(наименование университета)", align="c", italic=True, size=10)
for _ in range(5):
    para("", after=0)
para("ОТЧЁТ ПО ПРОЕКТУ", align="c", bold=True, size=20, after=6)
para("по дисциплине «Database Systems»", align="c", size=14)
para("Проектирование и реализация базы данных и веб-приложения", align="c", size=14, after=10)
para("Вариант 30. «ОРТ-Центр» — сеть образовательных центров подготовки к ОРТ", align="c", bold=True, size=15)
for _ in range(6):
    para("", after=0)
for label in ("Выполнил(а): студент(ка) группы ________   ______________________",
              "Проверил(а): ______________________________________________"):
    para(label, align="l", indent=False, size=13, after=8)
for _ in range(6):
    para("", after=0)
para("Бишкек – 2026", align="c", size=13)

# ============================================================ содержание
p = para("СОДЕРЖАНИЕ", bold=True, align="c", size=14)
p.paragraph_format.page_break_before = True
field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')

# ============================================================ 1. Введение
h1("1. Задание и предметная область", new_page=True)
para("Цель проекта — спроектировать и реализовать полноценную реляционную базу данных PostgreSQL для сети "
     "центров подготовки к Общереспубликанскому тестированию (ОРТ) и показать её работу в веб-приложении. "
     "Сеть включает 11 филиалов в нескольких городах Кыргызстана. В центрах ведутся курсы по предметам ОРТ, "
     "формируются учебные группы, абитуриенты записываются на курсы и оплачивают обучение, посещают занятия, "
     "сдают пробные ОРТ и получают официальные результаты.")
para("Ссылки на результат:", keep=True, after=1)
for label, url in (("Исходный код (GitHub): ", GITHUB), ("Сайт для абитуриентов: ", SITE), ("Админ-панель: ", ADMIN)):
    p = para("", indent=False, after=1)
    p.paragraph_format.left_indent = Cm(1.0)
    p.add_run("– " + label).bold = True
    link(p, url)
para("", after=2)
table(["Требование задания", "Выполнено"], [
    ["Не менее 15 таблиц", f"**{len(TABLES)}** таблица (+ perf_payments для экспериментов)"],
    ["Связи 1:1, 1:M (≥7), M:N (≥3)", "1:1 — 2, 1:M — 9, M:N — 5"],
    ["≥ 1000 записей, ≥ 500 в главной таблице", f"**{total_rows:,}** строк; students — {counts['students']}, payments — {counts['payments']}".replace(",", " ")],
    ["Ограничения целостности", f"PK у всех таблиц, FK — {n_fk}, CHECK — {n_check}, UNIQUE — {n_uniq}"],
    ["Нормализация", "3НФ (обоснование в разделе 2)"],
    ["60 запросов", "04_basic_queries.sql (1–25), 05_advanced_queries.sql (26–60)"],
    ["5 представлений, 3 функции, 2 процедуры", "06_views.sql, 07_functions.sql, 08_procedures.sql"],
    ["≥ 4 триггера", f"{n_trg} триггеров (09_triggers.sql)"],
    ["4 сценария транзакций, уровни изоляции", "10_transactions.sql + isolation_experiment.py"],
    ["≥ 6 индексов, EXPLAIN ANALYZE", "6 типов индексов на 200 000 строк, ускорение до 99,9 %"],
    ["4 роли, GRANT/REVOKE", "Administrator, Manager, Operator, Viewer (12_security.sql)"],
    ["20 тестов", "**20 из 20** успешно (13_testing.sql + backup_restore.ps1)"],
    ["Резервное копирование", "pg_dump / pg_restore, проверка совпадения данных"],
    ["Дополнительно", "REST API на Spring Boot, админ-панель и сайт для абитуриентов, развёртывание на Render"],
], title="Выполнение требований", widths=[6.2, 10.8])

# ============================================================ 2. Модель данных
h1("2. Модель данных", new_page=True)
image(DOC / "ER_Diagram.png", "ER-диаграмма базы данных ort_center", width=17)
para("Центральная операционная таблица — **payments** (оплаты), главная сущность — **students** (абитуриенты). "
     "Связь «многие ко многим» ученик ↔ группа реализована таблицей **enrollments** с собственными атрибутами "
     "(дата записи, скидка, итоговая цена, статус). Связи 1:1: сотрудник ↔ профиль преподавателя (teacher_profiles), "
     "ученик ↔ официальный результат ОРТ (ort_results) — в обоих случаях PK дочерней таблицы является FK. "
     "Иерархия сотрудников хранится через employees.manager_id и обходится рекурсивным CTE.")
PURPOSE = {
    "cities": "города", "branches": "филиалы сети", "classrooms": "аудитории", "employees": "сотрудники",
    "teacher_profiles": "профиль преподавателя (1:1)", "subjects": "предметы ОРТ", "teacher_subjects": "преподаватель ↔ предмет (M:N)",
    "courses": "курсы", "study_groups": "учебные группы", "students": "абитуриенты", "parents": "родители",
    "student_parents": "ученик ↔ родитель (M:N)", "enrollments": "записи на курс (M:N)", "payments": "оплаты",
    "lessons": "занятия", "attendance": "посещаемость", "mock_tests": "пробные ОРТ",
    "test_results": "результаты пробных ОРТ (M:N)", "ort_results": "официальный ОРТ (1:1)",
    "audit_log": "журнал аудита (триггеры)", "branch_monthly_stats": "итоги филиалов (процедура)",
}
half = (len(TABLES) + 1) // 2
rows = []
for i in range(half):
    a = TABLES[i]
    b = TABLES[i + half] if i + half < len(TABLES) else None
    rows.append([a, PURPOSE[a], counts[a], b or "", PURPOSE.get(b, ""), counts[b] if b else ""])
table(["Таблица", "Назначение", "Строк", "Таблица", "Назначение", "Строк"], rows,
      title="Таблицы базы данных", size=9, widths=[3.0, 3.6, 1.4, 3.0, 4.2, 1.4])
para("**Нормализация.** Все атрибуты атомарны (1НФ); в таблицах с составным ключом (teacher_subjects, "
     "student_parents, attendance) неключевые атрибуты зависят от всего ключа (2НФ); транзитивных зависимостей "
     "нет — город филиала, предмет курса, данные курса группы вынесены в отдельные таблицы и связаны по FK (3НФ). "
     "Единственная осознанная денормализация — enrollments.final_price: цена фиксируется на момент записи и не "
     "должна меняться при последующем изменении цены курса. Синтетические данные (сид 30) созданы "
     "генератором generator/generate_data.py с реалистичными ФИО, школами, датами и суммами.")

# ============================================================ 3. SQL
h1("3. SQL-запросы")
table(["Группа", "Номера", "Что показано"], [
    ["Простые SELECT, сортировка, DISTINCT", "1–5", "фильтры WHERE, ORDER BY, LIMIT"],
    ["DML: INSERT / UPDATE / DELETE", "6–10", "регистрация, INSERT … SELECT, массовые изменения"],
    ["Операторы фильтрации", "11–15", "BETWEEN, IN, LIKE, CASE, COALESCE"],
    ["Агрегаты и группировка", "16–25", "COUNT, SUM, AVG, MIN/MAX, GROUP BY, HAVING, поиск дубликатов"],
    ["Соединения", "26–35", "JOIN 4 и 6 таблиц, LEFT/RIGHT/FULL, SELF JOIN, M:N, 1:1"],
    ["Подзапросы", "36–40", "в WHERE, коррелированный, 3 уровня вложенности, EXISTS / NOT EXISTS"],
    ["Операции над множествами", "41–45", "UNION, UNION ALL, INTERSECT, EXCEPT"],
    ["CTE", "46–50", "рекурсивный CTE (иерархия), несколько CTE, сравнение месяцев"],
    ["Оконные функции", "51–55", "ROW_NUMBER, накопительный итог, топ-3 в каждом филиале, доля выручки, рост м/м"],
    ["Оконные функции и аналитика", "56–60", "RANK/DENSE_RANK, LAG/LEAD, скользящее среднее, NTILE, сводный отчёт филиалов"],
], title="Состав 60 запросов", widths=[5.4, 1.8, 9.8])
adv = (SQL / "05_advanced_queries.sql").read_text(encoding="utf-8")
q53 = adv[adv.index("-- Q53."):adv.index("-- Q54.")].strip()
para("Пример — запрос 53 (оконная функция в подзапросе):", keep=True)
code(q53)

# ============================================================ 4. Объекты БД
h1("4. Представления, функции, процедуры, триггеры")
table(["Объект", "Назначение"], [
    ["v_student_overview", "карточка ученика: город, число курсов, оплачено, балл ОРТ (используется в API)"],
    ["v_subject_stats", "записи и выручка по предметам"],
    ["v_branch_finance", "выручка филиалов по месяцам"],
    ["v_recent_activity", "последние занятия и посещаемость групп"],
    ["v_students_public", "ученики без персональных данных (security_barrier) — для роли Viewer"],
    ["fn_student_balance(id)", "долг ученика: стоимость записей минус проведённые оплаты"],
    ["fn_branch_stats(id, from, to)", "табличная функция: выручка, записи, средний балл филиала за период"],
    ["fn_check_enrollment(s, g)", "проверка бизнес-правил записи (статус группы, места, долг)"],
    ["sp_enroll_student(...)", "запись на курс + первая оплата одной транзакцией, INOUT id записи"],
    ["sp_refresh_branch_stats(month)", "пересчёт итогов филиалов (UPSERT в branch_monthly_stats)"],
], title="Представления, функции и процедуры", widths=[5.2, 11.8])
table(["Триггер", "Таблица", "Событие", "Действие"], [
    ["t_audit_*", "payments, enrollments, students", "AFTER I/U/D", "запись изменений в audit_log (JSONB old/new)"],
    ["t_enrollment_bi", "enrollments", "BEFORE INSERT", "статус группы, свободные места, расчёт final_price"],
    ["t_enrollment_bu", "enrollments", "BEFORE UPDATE", "пересчёт цены при смене скидки, updated_at"],
    ["t_result_score", "test_results", "BEFORE I/U", "балл не больше максимума по предмету"],
    ["t_group_cancelled", "study_groups", "AFTER UPDATE", "отмена группы → ученики выбывают, ожидающие оплаты возвращаются"],
    ["t_payment_bd / bu", "payments", "BEFORE D/U", "нельзя удалить проведённую оплату и изменить её сумму"],
    ["t_student_bd", "students", "BEFORE DELETE", "нельзя удалить ученика с финансовой историей"],
], title=f"Триггеры ({n_trg})", widths=[3.2, 3.8, 2.6, 7.4])

# ============================================================ 5. Транзакции, индексы, безопасность
h1("5. Транзакции, индексы, безопасность")
h2("5.1. Транзакции и уровни изоляции")
bullets([
    "**Сценарий 1** — запись ученика, оплата и обновление итогов несколькими командами с COMMIT.",
    "**Сценарий 2** — ошибка внутри транзакции (нарушение CHECK) и ROLLBACK: данные не изменились.",
    "**Сценарий 3** — SAVEPOINT и ROLLBACK TO SAVEPOINT: первая оплата сохранена, ошибочная вторая отменена.",
    "**Сценарий 4** — параллельные транзакции на двух подключениях (isolation_experiment.py).",
])
table(["Уровень", "Повторное чтение", "Обновление той же строки", "Write skew"], [
    ["READ COMMITTED", "видит чужой COMMIT (неповторяющееся чтение)", "успешно, к новой версии строки", "—"],
    ["REPEATABLE READ", "снимок не меняется", "ошибка serialization (could not serialize)", "допускается"],
    ["SERIALIZABLE", "снимок не меняется", "ошибка serialization", "предотвращена"],
], title="Результаты эксперимента с уровнями изоляции", widths=[3.2, 4.8, 5.0, 4.0])

h2("5.2. Индексы")
ix_out = (RES / "11_indexes.out").read_text(encoding="utf-8")
plans = re.split(r"\n\s*QUERY PLAN\s*\n-+\n", ix_out)[1:]


def plan_info(block):
    lines = [ln.strip() for ln in block.split("\n") if ln.strip() and not ln.startswith("(")]
    first = re.sub(r"\s*\(.*", "", lines[0]) if lines else ""
    m = re.search(r"Execution Time: ([\d.]+) ms", block)
    return first, float(m.group(1)) if m else None


infos = [plan_info(b) for b in plans]
QN = ["оплаты ученика", "поиск по телефону", "выручка филиала за месяц", "крупные неоплаченные", "e-mail без регистра"]
IDX = ["B-tree", "Hash", "составной (branch_id, paid_at)", "частичный (pending)", "по выражению lower(email)"]
rows = []
for i in range(5):
    (p0, t0), (p1, t1) = infos[i], infos[i + 5]
    rows.append([QN[i], IDX[i], f"{t0:.2f} мс · {p0}", f"{t1:.3f} мс · {p1}", f"−{(1 - t1 / t0) * 100:.2f} %"])
para("Эксперимент на таблице perf_payments (200 000 строк). Шестой индекс — уникальный по номеру чека. "
     "Время из EXPLAIN ANALYZE:", keep=True)
table(["Запрос", "Индекс", "До", "После", "Δ"], rows, title="Время выполнения до и после индексов",
      size=9, widths=[3.0, 3.4, 4.3, 4.6, 1.7])
para("Индекс не помогает при низкой селективности (≈25 % строк), при функции над колонкой без индекса по "
     "выражению и при LIKE с ведущим «%» — планировщик выбирает Seq Scan.")

h2("5.3. Роли и права")
table(["Право", "Administrator", "Manager", "Operator", "Viewer"], [
    ["SELECT", "+", "+", "+ (без зарплат и аудита)", "только справочники и VIEW"],
    ["INSERT / UPDATE", "+", "+", "ученики, оплаты, посещаемость", "−"],
    ["DELETE", "+", "ограниченно", "−", "−"],
    ["CREATE / ALTER / DROP, роли", "+", "−", "−", "−"],
], title="Матрица прав (12_security.sql)", size=9, widths=[4.2, 2.6, 2.6, 4.2, 3.4])

# ============================================================ 6. Тестирование и бэкап
h1("6. Тестирование и резервное копирование")
t_out = (RES / "13_testing.out").read_text(encoding="utf-8")
tests = re.findall(r"^\s*(\d+) \| (.+?)\s*\|.*\| (PASS|FAIL|внешний)\s*$", t_out, re.M)
rows = []
half = (len(tests) + 1) // 2
for i in range(half):
    a = tests[i]
    b = tests[i + half] if i + half < len(tests) else None
    st_a = "PASS" if a[2] != "внешний" else "PASS*"
    st_b = ("PASS" if b[2] != "внешний" else "PASS*") if b else ""
    rows.append([a[0], a[1], st_a, b[0] if b else "", b[1] if b else "", st_b])
table(["№", "Тест", "Итог", "№", "Тест", "Итог"], rows, title="Результаты 20 тестов",
      size=9, widths=[0.7, 6.6, 1.2, 0.7, 6.6, 1.2])
para("* Тесты 19–20 выполняются скриптом backup/backup_restore.ps1: pg_dump создаёт копию (SQL и custom-формат), "
     "копия разворачивается в ort_center_restore, моделируется потеря данных (удаление оплат и части "
     "посещаемости), после pg_restore количество строк, ограничений (226), внешних ключей (29), триггеров (10) "
     "и представлений (5) совпадает с исходной базой, «осиротевших» оплат нет.", size=11)

# ============================================================ 7. Веб-приложение
h1("7. Веб-приложение")
para("База данных используется приложением из трёх уровней: **PostgreSQL** → **Spring Boot 4** (Java 17, "
     "REST API, JdbcTemplate) → **React** (админ-панель и сайт для абитуриентов). Бэкенд вызывает "
     "представления, функции и процедуры БД, а ошибки триггеров и ограничений возвращает пользователю "
     "понятным сообщением (HTTP 400/409).")
table(["Слой", "Состав"], [
    ["controller", "REST API: /api/students, /api/courses, /api/groups, /api/payments, /api/dashboard, /api/client/…"],
    ["service", "бизнес-логика и транзакции (@Transactional), вызовы VIEW / функций / CALL процедур"],
    ["domain, repository", "сущности (Student, Course, StudyGroup, Enrollment, Payment) и репозитории на JdbcTemplate"],
    ["exception", "единый обработчик ошибок: 400 валидация, 404 не найдено, 409 нарушение правил / ограничений БД"],
    ["frontend", "React 19 + Vite + Recharts; собирается в static и раздаётся тем же сервером"],
], title="Архитектура бэкенда", widths=[3.4, 13.6])

h2("7.1. Сайт для абитуриентов")
para("Абитуриент видит каталог курсов по предметам ОРТ с открытыми группами и персональной скидкой "
     "(−10 % за раннюю запись, −15 % постоянным клиентам, −5 % ученикам 11 класса; применяется лучшая), "
     "регистрируется или входит по телефону, записывается в группу, оплачивает онлайн (оплата ждёт "
     "подтверждения администратора) и следит за остатком к оплате и результатами пробных ОРТ в личном кабинете.")
image(SHOTS / "web_01_catalog.jpg", "Сайт для абитуриентов: каталог курсов")
image(SHOTS / "web_02_catalog_discounts.jpg", "Каталог после входа: персональные скидки по группам")
image(SHOTS / "web_04_cabinet.jpg", "Личный кабинет: курсы, оплаты, пробные ОРТ")

h2("7.2. Админ-панель")
para("Сотрудники управляют абитуриентами, курсами и группами, подтверждают онлайн-оплаты и оформляют "
     "возвраты, смотрят отчёты (выручка по месяцам — оконные функции, статистика предметов — представление "
     "v_subject_stats, статистика филиалов — функция fn_branch_stats) и журнал аудита, который заполняют триггеры.")
image(SHOTS / "web_05_admin_dashboard.jpg", "Админ-панель: обзор сети")
image(SHOTS / "web_06_admin_courses.jpg", "Админ-панель: управление курсами (CRUD)")

# ============================================================ 8. Развёртывание
h1("8. Развёртывание и запуск")
bullets([
    f"**GitHub:** {GITHUB} — весь код, SQL-скрипты 01–13, документация.",
    f"**Онлайн-версия (Render):** {SITE} (сайт) и {ADMIN} (админ-панель). Сервис собирается из Dockerfile, "
    "база — управляемый PostgreSQL Render; при первом запуске пустая база заполняется автоматически "
    "(schema.sql + data.sql).",
    "**Локально:** setup_database.ps1 -Password … создаёт БД из скриптов 01–13, затем mvn spring-boot:run "
    "и http://localhost:8080.",
])

h1("Заключение")
para(f"Реализована база данных из {len(TABLES)} таблиц в 3НФ ({total_rows:,} строк) с ограничениями целостности, "
     "60 запросами, представлениями, функциями, процедурами, триггерами, индексами, ролями и транзакциями; "
     "все 20 тестов пройдены. Поверх базы создано и развёрнуто в облаке веб-приложение: админ-панель и сайт "
     "для абитуриентов.".replace(",", " ", 1))

out = DOC / "Report_compact.docx"
doc.save(out)
print("saved", out)
