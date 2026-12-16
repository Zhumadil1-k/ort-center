"""
ER-диаграмма (documentation/ER_Diagram.png) и словарь данных (documentation/Data_Dictionary.xlsx)
строятся по метаданным живой БД (information_schema / pg_catalog).
Запуск: python make_docs_assets.py [port] [password]
"""
import sys
from pathlib import Path

import matplotlib
import psycopg2

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5432
PWD = sys.argv[2] if len(sys.argv) > 2 else "postgres"
DOC = Path(__file__).resolve().parent.parent / "documentation"
DOC.mkdir(exist_ok=True)

con = psycopg2.connect(host="localhost", port=PORT, dbname="ort_center", user="postgres", password=PWD)
cur = con.cursor()

TABLES = ["cities", "branches", "classrooms", "employees", "teacher_profiles", "subjects", "teacher_subjects",
          "courses", "study_groups", "students", "parents", "student_parents", "enrollments", "payments",
          "lessons", "attendance", "mock_tests", "test_results", "ort_results", "audit_log", "branch_monthly_stats"]

cur.execute("""
    SELECT c.table_name, c.column_name, c.data_type, c.character_maximum_length, c.numeric_precision,
           c.numeric_scale, c.is_nullable, c.column_default, c.ordinal_position, c.udt_name, c.is_identity
    FROM information_schema.columns c
    WHERE c.table_schema = 'public' AND c.table_name = ANY(%s)
    ORDER BY c.table_name, c.ordinal_position""", (TABLES,))
columns = {}
for r in cur.fetchall():
    columns.setdefault(r[0], []).append(r)

cur.execute("""
    SELECT tc.table_name, kcu.column_name, tc.constraint_type, tc.constraint_name
    FROM information_schema.table_constraints tc
    JOIN information_schema.key_column_usage kcu
      ON kcu.constraint_name = tc.constraint_name AND kcu.table_schema = tc.table_schema
    WHERE tc.table_schema = 'public' AND tc.constraint_type IN ('PRIMARY KEY','UNIQUE','FOREIGN KEY')""")
keys = {}
for t, col, typ, name in cur.fetchall():
    keys.setdefault((t, col), set()).add(typ)

cur.execute("""
    SELECT con.conname, cl.relname AS child, att.attname AS child_col, pcl.relname AS parent, patt.attname AS parent_col,
           CASE con.confdeltype WHEN 'c' THEN 'CASCADE' WHEN 'r' THEN 'RESTRICT' WHEN 'n' THEN 'SET NULL'
                WHEN 'a' THEN 'NO ACTION' ELSE con.confdeltype::text END AS on_delete
    FROM pg_constraint con
    JOIN pg_class cl ON cl.oid = con.conrelid
    JOIN pg_class pcl ON pcl.oid = con.confrelid
    JOIN pg_attribute att ON att.attrelid = con.conrelid AND att.attnum = con.conkey[1]
    JOIN pg_attribute patt ON patt.attrelid = con.confrelid AND patt.attnum = con.confkey[1]
    WHERE con.contype = 'f' AND cl.relnamespace = 'public'::regnamespace AND cl.relname = ANY(%s)
    ORDER BY cl.relname""", (TABLES,))
fks = cur.fetchall()

cur.execute("""
    SELECT cl.relname, con.conname, pg_get_constraintdef(con.oid)
    FROM pg_constraint con JOIN pg_class cl ON cl.oid = con.conrelid
    WHERE con.contype = 'c' AND cl.relnamespace = 'public'::regnamespace AND cl.relname = ANY(%s)""", (TABLES,))
checks = {}
for t, n, d in cur.fetchall():
    checks.setdefault(t, []).append((n, d))

cur.execute("SELECT relname, n_live_tup FROM pg_stat_user_tables")
rows_cnt = dict(cur.fetchall())
for t in TABLES:
    cur.execute(f"SELECT COUNT(*) FROM {t}")
    rows_cnt[t] = cur.fetchone()[0]


def type_str(r):
    _, _, dt, ln, prec, scale, *_rest = r
    udt = r[9]
    if dt == "character varying":
        return f"VARCHAR({ln})"
    if dt == "character":
        return f"CHAR({ln})"
    if dt == "numeric":
        return f"NUMERIC({prec},{scale})"
    if dt.startswith("timestamp"):
        return "TIMESTAMP"
    return {"integer": "INT", "smallint": "SMALLINT", "bigint": "BIGINT", "boolean": "BOOLEAN", "date": "DATE",
            "text": "TEXT", "jsonb": "JSONB"}.get(dt, udt.upper())


# ===================================================== ER-диаграмма
POS = {  # (x, y) левого верхнего угла, в условных единицах
    "cities": (2, 96), "branches": (28, 96), "classrooms": (28, 62), "branch_monthly_stats": (2, 70),
    "employees": (54, 96), "teacher_profiles": (80, 96), "teacher_subjects": (80, 66),
    "subjects": (106, 96), "courses": (106, 64), "study_groups": (54, 58),
    "lessons": (54, 22), "attendance": (28, 22),
    "enrollments": (80, 38), "payments": (106, 30),
    "students": (132, 64), "ort_results": (132, 96), "student_parents": (158, 64), "parents": (158, 96),
    "mock_tests": (158, 30), "test_results": (132, 26), "audit_log": (2, 36),
}
W = 22
LINE = 2.15
HEAD = 3.2

fig, ax = plt.subplots(figsize=(26, 15.5), dpi=110)
ax.set_xlim(0, 184)
ax.set_ylim(-8, 100)
ax.axis("off")
boxes = {}
for t in TABLES:
    x, y = POS[t]
    cols = columns[t]
    h = HEAD + LINE * len(cols) + 0.6
    boxes[t] = (x, y, W, h)
    color = "#257de0" if t not in ("audit_log", "branch_monthly_stats") else "#666666"
    if t in ("teacher_subjects", "student_parents", "enrollments", "attendance", "test_results"):
        color = "#00a888"
    ax.add_patch(FancyBboxPatch((x, y - h), W, h, boxstyle="round,pad=0,rounding_size=0.8",
                                fc="white", ec=color, lw=1.6, zorder=3))
    ax.add_patch(FancyBboxPatch((x, y - HEAD), W, HEAD, boxstyle="round,pad=0,rounding_size=0.8",
                                fc=color, ec=color, lw=1.6, zorder=4))
    ax.text(x + W / 2, y - HEAD / 2, f"{t}  ({rows_cnt[t]})", ha="center", va="center", color="white",
            fontsize=8.6, fontweight="bold", zorder=5)
    for i, c in enumerate(cols):
        k = keys.get((t, c[1]), set())
        tag = ("PK " if "PRIMARY KEY" in k else "") + ("FK" if "FOREIGN KEY" in k else "")
        yy = y - HEAD - LINE * (i + 0.5) - 0.3
        ax.text(x + 0.8, yy, tag.strip(), fontsize=6.4, va="center", color="#c0392b" if "PK" in tag else "#1b64be",
                fontweight="bold", zorder=5)
        ax.text(x + 4.6, yy, c[1] + (" *" if c[6] == "NO" and "PK" not in tag else ""), fontsize=7.2, va="center",
                zorder=5, color="#191919", fontweight="bold" if "PK" in tag else "normal")
        ax.text(x + W - 0.6, yy, type_str(c).replace("VARCHAR", "VC"), fontsize=6.2, va="center", ha="right",
                color="#666666", zorder=5)


def anchor(t, other):
    x, y, w, h = boxes[t]
    ox, oy, ow, oh = boxes[other]
    cx, cy = x + w / 2, y - h / 2
    ocx, ocy = ox + ow / 2, oy - oh / 2
    if abs(ocx - cx) > (w + ow) / 2 - 2:  # слева / справа
        return (x + w, cy) if ocx > cx else (x, cy)
    return (cx, y - h) if ocy < cy else (cx, y)


one_to_one = {("teacher_profiles", "employees"), ("ort_results", "students")}
for name, child, ccol, parent, pcol, ondel in fks:
    if child == parent:
        x, y, w, h = boxes[child]
        ax.annotate("", xy=(x + w, y - 6), xytext=(x + w, y - 12),
                    arrowprops=dict(arrowstyle="-", connectionstyle="arc3,rad=-1.2", color="#f47230", lw=1.3))
        ax.text(x + w + 2.6, y - 9, "1:M\nmanager_id", fontsize=6.2, color="#f47230", va="center")
        continue
    p1 = anchor(parent, child)
    p2 = anchor(child, parent)
    style = {"CASCADE": "-", "RESTRICT": "-", "SET NULL": "--"}.get(ondel, "-")
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], ls=style, color="#8a8a8a", lw=1.1, zorder=1)
    is11 = (child, parent) in one_to_one
    ax.text(p1[0] + (p2[0] - p1[0]) * 0.07, p1[1] + (p2[1] - p1[1]) * 0.07, "1", fontsize=8, color="#c0392b",
            fontweight="bold", zorder=6, ha="center", va="center",
            bbox=dict(fc="white", ec="none", pad=0.4))
    ax.text(p1[0] + (p2[0] - p1[0]) * 0.93, p1[1] + (p2[1] - p1[1]) * 0.93, "1" if is11 else "M", fontsize=8,
            color="#1b64be", fontweight="bold", zorder=6, ha="center", va="center",
            bbox=dict(fc="white", ec="none", pad=0.4))

ax.text(2, -2.5, "ER-диаграмма БД ort_center — сеть образовательных центров подготовки к ОРТ (вариант 30). "
                 f"{len(TABLES)} таблиц, {len(fks)} внешних ключей. В скобках — число записей.",
        fontsize=10, fontweight="bold")
ax.text(2, -5.5, "PK — первичный ключ, FK — внешний ключ, * — NOT NULL.  Синие — сущности, зелёные — связующие "
                 "таблицы M:N (teacher_subjects, student_parents, enrollments, attendance, test_results), серые — "
                 "служебные.  Сплошная линия — ON DELETE CASCADE/RESTRICT, пунктир — SET NULL.  "
                 "1:1 — teacher_profiles↔employees, ort_results↔students.", fontsize=8.5, color="#444444")
fig.savefig(DOC / "ER_Diagram.png", bbox_inches="tight", facecolor="white")
print("ER_Diagram.png")

# ===================================================== словарь данных
DESCR = {
    "cities": "Справочник городов Кыргызстана", "branches": "Филиалы сети образовательных центров",
    "classrooms": "Аудитории филиалов", "employees": "Сотрудники (иерархия через manager_id)",
    "teacher_profiles": "Профиль преподавателя (1:1 с employees)", "subjects": "Предметы ОРТ",
    "teacher_subjects": "Преподаватель ↔ предмет (M:N)", "courses": "Курсы подготовки по предметам",
    "study_groups": "Учебные группы курса в филиале", "students": "Абитуриенты (ученики)",
    "parents": "Родители / законные представители", "student_parents": "Ученик ↔ родитель (M:N)",
    "enrollments": "Запись ученика в группу (M:N с атрибутами)", "payments": "Оплаты (основная операционная таблица)",
    "lessons": "Занятия группы", "attendance": "Посещаемость занятий", "mock_tests": "Пробные тестирования ОРТ",
    "test_results": "Баллы ученика по предметам пробного теста", "ort_results": "Официальный результат ОРТ (1:1 со students)",
    "audit_log": "Журнал аудита (заполняется триггерами)", "branch_monthly_stats": "Итоги филиала по месяцам (процедура)",
}
fk_map = {(c, cc): f"{p}({pc}) ON DELETE {od}" for _, c, cc, p, pc, od in fks}

wb = Workbook()
hdr_fill = PatternFill("solid", fgColor="257DE0")
thin = Side(style="thin", color="D0D0D0")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

ws = wb.active
ws.title = "Таблицы"
ws.append(["№", "Таблица", "Назначение", "Столбцов", "Записей", "Первичный ключ", "CHECK-ограничения"])
for i, t in enumerate(TABLES, 1):
    pk = ", ".join(c[1] for c in columns[t] if "PRIMARY KEY" in keys.get((t, c[1]), set()))
    ws.append([i, t, DESCR[t], len(columns[t]), rows_cnt[t], pk, len(checks.get(t, []))])

ws2 = wb.create_sheet("Столбцы")
ws2.append(["Таблица", "№", "Столбец", "Тип данных", "NULL", "По умолчанию", "Ключ", "Ссылка (FK)", "IDENTITY"])
for t in TABLES:
    for c in columns[t]:
        k = keys.get((t, c[1]), set())
        ktxt = ", ".join(sorted({"PRIMARY KEY": "PK", "FOREIGN KEY": "FK", "UNIQUE": "UNIQUE"}[x] for x in k))
        ws2.append([t, c[8], c[1], type_str(c), "нет" if c[6] == "NO" else "да",
                    (c[7] or "").replace("::character varying", "").replace("::text", ""), ktxt,
                    fk_map.get((t, c[1]), ""), "ALWAYS" if c[10] == "YES" else ""])

ws3 = wb.create_sheet("Связи")
ws3.append(["Ограничение", "Дочерняя таблица", "Столбец", "Родительская таблица", "Столбец", "ON DELETE", "Тип связи"])
for name, child, ccol, parent, pcol, od in fks:
    kind = "1:1" if (child, parent) in one_to_one else ("1:M (рекурсивная)" if child == parent else "1:M")
    ws3.append([name, child, ccol, parent, pcol, od, kind])

ws4 = wb.create_sheet("CHECK")
ws4.append(["Таблица", "Ограничение", "Условие"])
for t in TABLES:
    for n, d in checks.get(t, []):
        ws4.append([t, n, d])

for sh in wb.worksheets:
    for cell in sh[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = hdr_fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for row in sh.iter_rows():
        for cell in row:
            cell.border = border
            if cell.row > 1:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
    for i, col in enumerate(sh.columns, 1):
        width = max(len(str(c.value or "")) for c in col)
        sh.column_dimensions[get_column_letter(i)].width = min(max(10, width + 2), 60)
    sh.freeze_panes = "A2"
    sh.auto_filter.ref = sh.dimensions
wb.save(DOC / "Data_Dictionary.xlsx")
print("Data_Dictionary.xlsx", sum(len(v) for v in columns.values()), "columns")
