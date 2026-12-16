"""
Генератор синтетических данных для БД ort_center.
Запуск:  python generate_data.py  -> ../sql/03_insert_data.sql
Данные детерминированные (seed=30), логически связанные, за период 2024-09 .. 2026-12.
"""
import random
from datetime import date, datetime, timedelta
from pathlib import Path

random.seed(30)
TODAY = date(2026, 12, 9)
OUT = Path(__file__).resolve().parent.parent / "sql" / "03_insert_data.sql"

lines = []


def q(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, datetime):
        return "'" + v.strftime("%Y-%m-%d %H:%M:%S") + "'"
    if isinstance(v, date):
        return "'" + v.isoformat() + "'"
    return "'" + str(v).replace("'", "''") + "'"


def insert(table, cols, rows, override=True, chunk=500):
    if not rows:
        return
    lines.append(f"\n-- {table}: {len(rows)} rows")
    for i in range(0, len(rows), chunk):
        part = rows[i:i + chunk]
        ov = " OVERRIDING SYSTEM VALUE" if override else ""
        lines.append(f"INSERT INTO {table} ({', '.join(cols)}){ov} VALUES")
        lines.append(",\n".join("(" + ", ".join(q(v) for v in r) + ")" for r in part) + ";")


def rand_date(a, b):
    if b <= a:
        return a
    return a + timedelta(days=random.randint(0, (b - a).days))


# ---------------------------------------------------------------- names
M_FIRST = ["Айбек", "Нурсултан", "Бакыт", "Эрлан", "Азамат", "Тимур", "Данияр", "Улан", "Адилет", "Бекзат",
           "Эмир", "Арсен", "Нурлан", "Жоомарт", "Санжар", "Илияс", "Атай", "Мирлан", "Темирлан", "Канат",
           "Руслан", "Алмаз", "Эрмек", "Чынгыз", "Байэл", "Аскар", "Исмаил", "Нурбек", "Жанибек", "Артур"]
F_FIRST = ["Айгерим", "Айпери", "Нургуль", "Асель", "Бермет", "Жылдыз", "Динара", "Айжан", "Акылай", "Камила",
           "Мээрим", "Алина", "Эльвира", "Гулзат", "Чолпон", "Аруузат", "Нурайым", "Сезим", "Элиза", "Айдана",
           "Малика", "Самира", "Назира", "Каныкей", "Томирис", "Адель", "Аделина", "Жибек", "Айсулуу", "Диана"]
SURN = ["Абдыкадыров", "Асанов", "Мамытов", "Токтогулов", "Жумабаев", "Иманалиев", "Садыков", "Кадыров",
        "Осмонов", "Бекмуратов", "Турдубаев", "Алиев", "Эсенов", "Сыдыков", "Омуралиев", "Касымов", "Ниязбеков",
        "Акматов", "Шаршеев", "Байсалов", "Таштанов", "Мырзаев", "Чыныбаев", "Карабаев", "Исаков", "Орозбеков",
        "Усенов", "Камчыбеков", "Дуйшеев", "Сапаров", "Ибраев", "Рахманов", "Жусупов", "Борубаев", "Тологонов"]


def person(gender=None):
    g = gender or random.choice("MF")
    s = random.choice(SURN)
    if g == "F":
        s = s + "а"
        return g, f"{s} {random.choice(F_FIRST)}"
    return g, f"{s} {random.choice(M_FIRST)}"


used_phones = set()


def phone(prefix="+996"):
    while True:
        p = f"{prefix} {random.choice(['500','550','555','700','701','702','705','707','770','777','990','995'])} " \
            f"{random.randint(100, 999)} {random.randint(100, 999)}"
        if p not in used_phones:
            used_phones.add(p)
            return p


TRANSLIT = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяөүң",
                    ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "i", "k", "l", "m", "n", "o", "p", "r", "s",
                     "t", "u", "f", "h", "ts", "ch", "sh", "sh", "", "y", "", "e", "yu", "ya", "o", "u", "n"]))


def latin(s):
    return "".join(TRANSLIT.get(c, c) for c in s.lower())


used_emails = set()


def email(name, domain):
    parts = name.split()
    base = latin(parts[1])[:12] + "." + latin(parts[0])[:12]
    e, k = f"{base}@{domain}", 1
    while e in used_emails:
        k += 1
        e = f"{base}{k}@{domain}"
    used_emails.add(e)
    return e


# ---------------------------------------------------------------- cities & branches
cities = [("Бишкек", "Чуйская"), ("Ош", "Ошская"), ("Джалал-Абад", "Джалал-Абадская"),
          ("Каракол", "Иссык-Кульская"), ("Нарын", "Нарынская"), ("Талас", "Таласская"),
          ("Баткен", "Баткенская"), ("Токмок", "Чуйская"), ("Кара-Балта", "Чуйская")]
insert("cities", ["city_id", "name", "region"], [(i + 1, c, r) for i, (c, r) in enumerate(cities)])

branch_specs = [(1, "ОРТ-Центр Бишкек Центр", "ул. Киевская, 96", date(2018, 8, 20), 220),
                (1, "ОРТ-Центр Бишкек Джал", "мкр. Джал, 23/1", date(2019, 9, 1), 160),
                (1, "ОРТ-Центр Бишкек Восток-5", "мкр. Восток-5, 12", date(2021, 2, 15), 140),
                (1, "ОРТ-Центр Бишкек Аламедин", "ул. Ахунбаева, 129", date(2023, 9, 1), 120),
                (2, "ОРТ-Центр Ош Центр", "ул. Ленина, 205", date(2019, 3, 1), 180),
                (2, "ОРТ-Центр Ош Черемушки", "ул. Масалиева, 44", date(2022, 8, 1), 110),
                (3, "ОРТ-Центр Джалал-Абад", "ул. Токтогула, 17", date(2020, 9, 1), 120),
                (4, "ОРТ-Центр Каракол", "ул. Абдрахманова, 130", date(2021, 9, 1), 90),
                (5, "ОРТ-Центр Нарын", "ул. Ленина, 60", date(2022, 9, 1), 70),
                (6, "ОРТ-Центр Талас", "ул. Бердике Баатыра, 21", date(2022, 2, 1), 70),
                (7, "ОРТ-Центр Баткен", "ул. Мамасаидова, 5", date(2023, 8, 15), 60),
                (8, "ОРТ-Центр Токмок", "ул. Шамсинская, 3", date(2024, 1, 10), 80)]
branches = []
for i, (cid, n, a, d, cap) in enumerate(branch_specs, 1):
    branches.append(dict(id=i, city=cid, name=n, opened=d, cap=cap,
                         phone=phone(), active=(i != 11)))  # Баткен временно закрыт
insert("branches", ["branch_id", "city_id", "name", "address", "phone", "opened_on", "capacity", "is_active"],
       [(b["id"], b["city"], b["name"], branch_specs[b["id"] - 1][2], b["phone"], b["opened"], b["cap"], b["active"])
        for b in branches])

# classrooms
classrooms, cr_by_branch = [], {}
cid = 0
for b in branches:
    n = max(2, b["cap"] // 40)
    for k in range(n):
        cid += 1
        seats = random.choice([12, 15, 16, 18, 20, 24])
        classrooms.append((cid, b["id"], f"{100 + k + 1 if k < 3 else 200 + k - 2}", seats, random.random() < 0.6))
        cr_by_branch.setdefault(b["id"], []).append((cid, seats))
insert("classrooms", ["classroom_id", "branch_id", "room_number", "seats", "has_projector"], classrooms)

# ---------------------------------------------------------------- subjects
subjects = [("MATH", "Математика", "main", 60), ("ANLG", "Аналогии и дополнения предложений", "main", 30),
            ("READ", "Чтение и понимание", "main", 30), ("GRAM", "Практическая грамматика", "main", 30),
            ("PHYS", "Физика", "subject", 40), ("CHEM", "Химия", "subject", 40), ("BIOL", "Биология", "subject", 40),
            ("HIST", "История", "subject", 40), ("ENGL", "Английский язык", "subject", 40),
            ("KYRG", "Кыргызский язык и литература", "subject", 40)]
insert("subjects", ["subject_id", "code", "name", "test_part", "max_score"],
       [(i + 1, *s) for i, s in enumerate(subjects)])
SUBJ_MAX = {i + 1: s[3] for i, s in enumerate(subjects)}
MAIN_SUBJ = [1, 2, 3, 4]

# ---------------------------------------------------------------- employees (иерархия)
employees, emp_rows = [], []
eid = 0


def add_emp(branch, mgr, pos, hire, salary):
    global eid
    eid += 1
    g, n = person()
    e = dict(id=eid, branch=branch, mgr=mgr, pos=pos, name=n, hire=hire, salary=salary)
    employees.append(e)
    emp_rows.append((eid, branch, mgr, n, pos, hire, salary, email(n, "ortcenter.kg"),
                     phone() if random.random() < 0.85 else None))
    return e


ceo = add_emp(1, None, "director", date(2018, 6, 1), 180000)
teachers_by_branch, operators_by_branch, directors = {}, {}, {}
for b in branches:
    hire0 = max(b["opened"] - timedelta(days=60), date(2018, 6, 1))
    d = ceo if b["id"] == 1 else add_emp(b["id"], ceo["id"], "director", hire0,
                                         random.randrange(90000, 130000, 5000))
    directors[b["id"]] = d
    m = add_emp(b["id"], d["id"], "manager", rand_date(hire0, hire0 + timedelta(days=300)),
                random.randrange(55000, 80000, 2500))
    meth = None
    if b["cap"] >= 110:
        meth = add_emp(b["id"], d["id"], "methodist", rand_date(hire0, date(2024, 1, 1)),
                       random.randrange(60000, 85000, 2500))
    ops = [add_emp(b["id"], m["id"], "operator", rand_date(hire0, date(2025, 9, 1)),
                   random.randrange(30000, 42000, 1000)) for _ in range(1 if b["cap"] < 150 else 2)]
    operators_by_branch[b["id"]] = ops + [m]
    tcount = max(3, b["cap"] // 28)
    head = meth or m
    teachers_by_branch[b["id"]] = [add_emp(b["id"], head["id"], "teacher",
                                           rand_date(hire0, date(2025, 8, 1)),
                                           random.randrange(45000, 95000, 2500)) for _ in range(tcount)]
    if meth:
        teachers_by_branch[b["id"]].append(meth)  # методист тоже ведёт группы
insert("employees", ["employee_id", "branch_id", "manager_id", "full_name", "position", "hire_date", "salary",
                     "email", "phone"], emp_rows)
lines.append("\n-- директоры филиалов (ALTER TABLE добавил колонку director_id)")
for bid, d in directors.items():
    lines.append(f"UPDATE branches SET director_id = {d['id']} WHERE branch_id = {bid};")

# teacher profiles (1:1) + teacher_subjects (M:N)
UNIS = ["КНУ им. Ж. Баласагына", "КГТУ им. И. Раззакова", "АУЦА", "КРСУ им. Б. Ельцина", "ОшГУ",
        "БГУ им. К. Карасаева", "КГМА", "Манас (КТМУ)", "ЖАГУ", "ИГУ им. К. Тыныстанова"]
DEG = ["бакалавр", "магистр", "специалист", "к.п.н.", "к.ф.-м.н."]
tp_rows, ts_rows, teacher_subj = [], [], {}
for e in employees:
    if e["pos"] not in ("teacher", "methodist"):
        continue
    exp = random.randint(1, 25)
    tp_rows.append((e["id"], f"{random.choice(UNIS)}, {random.choice(DEG)}", exp,
                    random.choice([None, random.randint(170, 240)]), round(random.uniform(3.4, 5.0), 2)))
    main_pick = random.random() < 0.6
    pool = MAIN_SUBJ if main_pick else [5, 6, 7, 8, 9, 10]
    subs = random.sample(pool, random.choice([1, 1, 2, 2, 3]) if main_pick else random.choice([1, 1, 2]))
    if 1 not in subs and random.random() < 0.25:
        subs.append(1)
    teacher_subj[e["id"]] = subs
    for s in subs:
        ts_rows.append((e["id"], s, rand_date(e["hire"] - timedelta(days=1500), e["hire"])))
insert("teacher_profiles", ["employee_id", "education", "experience_years", "own_ort_score", "rating"], tp_rows,
       override=False)
insert("teacher_subjects", ["employee_id", "subject_id", "qualified_since"], ts_rows, override=False)

# ---------------------------------------------------------------- courses
LEVELS = {"basic": (12, 1.0), "intensive": (8, 1.35), "premium": (16, 2.0)}
BASE_PRICE = {1: 6000, 2: 4500, 3: 4500, 4: 4500, 5: 5000, 6: 5000, 7: 5000, 8: 4500, 9: 5500, 10: 4000}
SNAME = {i + 1: s[1] for i, s in enumerate(subjects)}
courses, crs_rows = [], []
cid = 0
for s in range(1, 11):
    lv = ["basic", "intensive", "premium"] if s in MAIN_SUBJ or s == 9 else random.sample(
        ["basic", "intensive", "premium"], 2)
    for l in lv:
        cid += 1
        w, k = LEVELS[l]
        price = round(BASE_PRICE[s] * k * w / 4 / 100) * 100  # цена за курс
        title = f"{SNAME[s]}: {dict(basic='базовый курс', intensive='интенсив', premium='премиум с наставником')[l]}"
        courses.append(dict(id=cid, subj=s, level=l, weeks=w, price=price))
        crs_rows.append((cid, s, title, l, w, price, not (s == 10 and l == "premium")))
# курс-архив без групп (для запроса "без связанных записей")
cid += 1
crs_rows.append((cid, 8, "История: летняя школа (архив)", "basic", 4, 3000, False))
insert("courses", ["course_id", "subject_id", "title", "level", "duration_weeks", "price", "is_active"], crs_rows)

# ---------------------------------------------------------------- study groups
groups, grp_rows = [], []
gid = 0
starts = [date(2024, 9, 9), date(2024, 10, 14), date(2025, 1, 13), date(2025, 2, 17), date(2025, 3, 17),
          date(2025, 9, 8), date(2025, 10, 13), date(2025, 11, 17), date(2026, 1, 12), date(2026, 2, 16),
          date(2026, 3, 16), date(2026, 9, 7), date(2026, 10, 12), date(2026, 11, 16), date(2027, 1, 11)]
BR_W = {b["id"]: b["cap"] for b in branches}
for st in starts:
    n = random.randint(5, 8)
    for _ in range(n):
        b = random.choices(branches, weights=[BR_W[x["id"]] for x in branches])[0]
        if st < b["opened"] or (not b["active"] and st > date(2026, 3, 1)):
            continue
        c = random.choice(courses)
        cands = [t for t in teachers_by_branch[b["id"]] if c["subj"] in teacher_subj.get(t["id"], [])]
        if not cands:
            cands = [t for t in teachers_by_branch[b["id"]]]
            teacher_subj[cands[0]["id"]].append(c["subj"])
            ts_rows_extra = (cands[0]["id"], c["subj"], cands[0]["hire"])
            lines.append(f"INSERT INTO teacher_subjects VALUES ({cands[0]['id']}, {c['subj']}, "
                         f"{q(cands[0]['hire'])}) ON CONFLICT DO NOTHING;")
        t = random.choice(cands)
        room, seats = random.choice(cr_by_branch[b["id"]])
        s0 = st + timedelta(days=random.randint(0, 6))
        end = s0 + timedelta(weeks=c["weeks"]) - timedelta(days=1)
        if end < TODAY:
            # несколько недавно закончившихся групп "забыли" закрыть (для запроса Q9)
            status = "active" if (TODAY - end).days < 45 and random.random() < 0.5 else "finished"
        elif s0 <= TODAY:
            status = "active"
        else:
            status = "planned"
        if random.random() < 0.04 and status != "active":
            status = "cancelled"
        gid += 1
        code = f"{subjects[c['subj'] - 1][0]}-{b['id']:02d}-{s0.strftime('%y%m')}-{gid}"
        maxs = min(seats, random.choice([10, 12, 14, 15, 16]))
        g = dict(id=gid, course=c, branch=b["id"], teacher=t["id"], start=s0, end=end, max=maxs, status=status)
        groups.append(g)
        grp_rows.append((gid, c["id"], b["id"], t["id"] if random.random() > 0.02 else None, room, code, s0, end,
                         maxs, status))
insert("study_groups", ["group_id", "course_id", "branch_id", "teacher_id", "classroom_id", "code", "start_date",
                        "end_date", "max_students", "status"], grp_rows)

# ---------------------------------------------------------------- students & parents
SCHOOLS = ["СШ №{}", "Гимназия №{}", "Лицей №{}", "Школа-гимназия №{}"]
students, st_rows = [], []
CITY_OF_BRANCH = {b["id"]: b["city"] for b in branches}
for sid in range(1, 701):
    g, n = person()
    b = random.choices(branches, weights=[BR_W[x["id"]] for x in branches])[0]
    city = CITY_OF_BRANCH[b["id"]] if random.random() < 0.9 else random.choice([1, 8, 9, None])
    reg = datetime.combine(rand_date(date(2024, 7, 1), date(2026, 11, 30)), datetime.min.time()) + \
          timedelta(hours=random.randint(9, 19), minutes=random.randint(0, 59))
    grade = random.choices([10, 11, 12], weights=[25, 60, 15])[0]
    # возраст на момент регистрации
    age = {10: 16, 11: 17, 12: 18}[grade]
    bd = date(reg.year - age, 1, 1) + timedelta(days=random.randint(-200, 300))
    ability = random.gauss(0.55, 0.15)
    students.append(dict(id=sid, branch=b["id"], reg=reg, grade=grade, ability=min(max(ability, 0.12), 0.97)))
    target = random.choice([130, 140, 150, 160, 170, 180, 190, 200, 210, 220])
    em = email(n, random.choice(["gmail.com", "mail.ru", "list.ru"])) if random.random() < 0.8 else None
    st_rows.append((sid, city, n, bd, g, phone(), em,
                    random.choice(SCHOOLS).format(random.randint(1, 95)), grade, target, reg))
insert("students", ["student_id", "city_id", "full_name", "birth_date", "gender", "phone", "email", "school",
                    "grade", "target_score", "registered_at"], st_rows)

OCC = ["врач", "учитель", "инженер", "предприниматель", "водитель", "бухгалтер", "госслужащий", "фермер",
       "продавец", "строитель", None]
par_rows, sp_rows = [], []
pid = 0
for s in students:
    k = random.choices([1, 2], weights=[45, 55])[0]
    rels = random.sample(["mother", "father"], k) if random.random() > 0.05 else ["guardian"]
    for i, r in enumerate(rels):
        # иногда братья/сёстры — общий родитель
        if pid > 10 and random.random() < 0.04:
            p = random.randint(1, pid)
            if any(x[0] == s["id"] and x[1] == p for x in sp_rows):
                continue
        else:
            pid += 1
            p = pid
            gender = "F" if r == "mother" else ("M" if r == "father" else None)
            par_rows.append((pid, person(gender)[1], phone(), random.choice(OCC)))
        sp_rows.append((s["id"], p, r, i == 0))
insert("parents", ["parent_id", "full_name", "phone", "occupation"], par_rows)
insert("student_parents", ["student_id", "parent_id", "relation", "is_primary"], sp_rows, override=False)

# ---------------------------------------------------------------- enrollments, payments
enr_rows, pay_rows = [], []
enrollments = []
group_fill = {g["id"]: 0 for g in groups}
eid_ = 0
pay_id = 0
METHODS = ["cash", "card", "transfer", "mbank"]
no_enroll = set(random.sample(range(1, 701), 45))  # зарегистрированы, но ещё не записаны
for s in students:
    if s["id"] in no_enroll:
        continue
    reg_d = s["reg"].date()
    opts = [g for g in groups if g["status"] != "cancelled" and g["start"] >= reg_d - timedelta(days=10)
            and g["start"] <= reg_d + timedelta(days=200) and group_fill[g["id"]] < g["max"]]
    same = [g for g in opts if g["branch"] == s["branch"]]
    opts = same if same else opts
    if not opts:
        continue
    k = random.choices([1, 2, 3], weights=[50, 35, 15])[0]
    chosen = []
    for g in sorted(opts, key=lambda x: (x["course"]["subj"] not in MAIN_SUBJ, random.random())):
        if len(chosen) >= k:
            break
        if all(c["course"]["subj"] != g["course"]["subj"] for c in chosen):
            chosen.append(g)
    for g in chosen:
        group_fill[g["id"]] += 1
        eid_ += 1
        enr_d = max(reg_d, g["start"] - timedelta(days=random.randint(1, 20)))
        enr_d = min(enr_d, TODAY)
        disc = random.choices([0, 5, 10, 15, 20, 30, 50], weights=[55, 10, 15, 7, 7, 4, 2])[0]
        price = round(g["course"]["price"] * (100 - disc) / 100, 2)
        if g["status"] == "finished":
            status = random.choices(["completed", "dropped"], weights=[88, 12])[0]
        elif g["status"] == "active":
            status = random.choices(["active", "dropped"], weights=[93, 7])[0]
        else:
            status = "active"
        e = dict(id=eid_, student=s, group=g, date=enr_d, status=status, price=price)
        enrollments.append(e)
        enr_rows.append((eid_, s["id"], g["id"], enr_d, status, disc, price))
        # оплаты: рассрочка 1..4 платежа
        if price == 0:
            continue
        n = random.choices([1, 2, 3, 4], weights=[35, 35, 20, 10])[0]
        part = round(price / n, 2)
        horizon = min(g["end"], TODAY)
        if status == "dropped":
            n = max(1, n // 2)
        if g["status"] == "planned":
            n = 1 if random.random() < 0.7 else 0
        for i in range(n):
            pay_d = enr_d + timedelta(days=int(i * max((horizon - enr_d).days, 1) / max(n, 1)))
            if pay_d > TODAY:
                break
            amount = part if i < n - 1 else round(price - part * (n - 1), 2)
            pstatus = "paid"
            if g["status"] == "active" and i == n - 1 and random.random() < 0.25:
                pstatus = "pending"
            if status == "dropped" and i == n - 1 and random.random() < 0.4:
                pstatus = "refunded"
            pay_id += 1
            # оплата "сегодня" — только утром, чтобы время не было в будущем
            hh = random.randint(8, 9) if pay_d == TODAY else random.randint(9, 19)
            ts = datetime.combine(pay_d, datetime.min.time()) + timedelta(hours=hh, minutes=random.randint(0, 59))
            ops = operators_by_branch[g["branch"]]
            pay_rows.append((pay_id, eid_, amount, ts, random.choices(METHODS, weights=[35, 20, 15, 30])[0],
                             pstatus, random.choice(ops)["id"] if random.random() > 0.03 else None,
                             None if random.random() > 0.08 else random.choice(
                                 ["рассрочка", "скидка за друга", "оплата родителем", "перевод из другого филиала"])))
insert("enrollments", ["enrollment_id", "student_id", "group_id", "enrolled_on", "status", "discount_pct",
                       "final_price"], enr_rows)
insert("payments", ["payment_id", "enrollment_id", "amount", "paid_at", "method", "status", "received_by", "note"],
       pay_rows)

# ---------------------------------------------------------------- lessons & attendance
TOPICS = {1: ["Дроби и проценты", "Уравнения", "Неравенства", "Текстовые задачи", "Геометрия: треугольники",
              "Геометрия: окружность", "Функции и графики", "Сравнение величин", "Логические задачи",
              "Разбор пробного теста"],
          2: ["Аналогии: типы связей", "Дополнение предложений", "Синонимы и антонимы", "Разбор ошибок"],
          3: ["Стратегии чтения", "Главная мысль текста", "Вопросы на вывод", "Работа со временем"],
          4: ["Орфография", "Пунктуация", "Синтаксис", "Стилистика"],
          5: ["Механика", "Термодинамика", "Электричество", "Оптика"], 6: ["Строение атома", "Реакции", "Органика"],
          7: ["Клетка", "Генетика", "Анатомия", "Экология"], 8: ["Древняя история", "История Кыргызстана", "XX век"],
          9: ["Grammar", "Reading", "Vocabulary", "Listening"], 10: ["Фонетика", "Морфология", "Литература"]}
les_rows, att_rows = [], []
lid = 0
enr_by_group = {}
for e in enrollments:
    enr_by_group.setdefault(e["group"]["id"], []).append(e)
for g in groups:
    if g["status"] in ("planned", "cancelled"):
        continue
    d = g["start"]
    k = 0
    while d <= min(g["end"], TODAY - timedelta(days=1)):
        for off in (0, 3):  # 2 занятия в неделю
            ld = d + timedelta(days=off)
            if ld > g["end"] or ld >= TODAY:
                continue
            lid += 1
            k += 1
            topic = random.choice(TOPICS[g["course"]["subj"]]) + f" (занятие {k})"
            les_rows.append((lid, g["id"], ld, topic, random.choice([90, 90, 90, 120, 60])))
            for e in enr_by_group.get(g["id"], []):
                if e["date"] > ld:
                    continue
                if e["status"] == "dropped" and ld > g["start"] + timedelta(days=21):
                    continue
                p = e["student"]["ability"]
                st = random.choices(["present", "late", "absent", "excused"],
                                    weights=[70 + 20 * p, 8, 12 - 8 * p, 5])[0]
                att_rows.append((lid, e["id"], st))
        d += timedelta(days=7)
insert("lessons", ["lesson_id", "group_id", "lesson_date", "topic", "duration_min"], les_rows)
insert("attendance", ["lesson_id", "enrollment_id", "status"], att_rows, override=False, chunk=2000)

# ---------------------------------------------------------------- mock tests & results
mt_rows, tr_rows = [], []
tid = 0
d = date(2024, 11, 23)
while d < TODAY:
    for typ in ("main", "subject"):
        if typ == "subject" and d.month not in (2, 3, 4, 5, 11, 12):
            continue
        tid += 1
        br = None if random.random() < 0.5 else random.choice([b for b in branches if b["opened"] < d])["id"]
        title = (f"Пробный ОРТ (основной) — {d.strftime('%m.%Y')}" if typ == "main"
                 else f"Пробный предметный тест — {d.strftime('%m.%Y')}")
        if br:
            title += f", филиал {br}"
        mt_rows.append((tid, br, title, d + timedelta(days=(1 if typ == "subject" else 0)), typ,
                        random.choice([0, 300, 500, 500, 700])))
        # участники: ученики, зарегистрированные до теста
        pool = [s for s in students if s["reg"].date() <= d and (br is None or s["branch"] == br)
                and (d - s["reg"].date()).days < 400]
        part = random.sample(pool, min(len(pool), random.randint(25, 70) if br is None else random.randint(10, 30)))
        for s in part:
            growth = min((d - s["reg"].date()).days / 300, 1) * 0.15
            subs = MAIN_SUBJ if typ == "main" else random.sample([5, 6, 7, 8, 9, 10], random.choice([1, 2]))
            for sub in subs:
                mx = SUBJ_MAX[sub]
                sc = int(round(mx * min(max(random.gauss(s["ability"] + growth, 0.1), 0.05), 1.0)))
                tr_rows.append((tid, s["id"], sub, sc))
    d += timedelta(days=random.choice([28, 35]))
insert("mock_tests", ["test_id", "branch_id", "title", "test_date", "test_type", "fee"], mt_rows)
insert("test_results", ["test_id", "student_id", "subject_id", "score"], tr_rows, override=False, chunk=2000)

# ---------------------------------------------------------------- official ORT (1:1)
ort_rows = []
cert = 100000
for s in students:
    reg = s["reg"].date()
    year = reg.year + (1 if reg.month >= 6 else 0)
    if s["grade"] == 10:
        year += 1
    if year > 2026 or s["id"] in no_enroll and random.random() < 0.7:
        continue
    cert += random.randint(1, 40)
    score = int(min(245, max(70, random.gauss(110 + s["ability"] * 150, 15))))
    ort_rows.append((s["id"], year, score, f"KG-{year}-{cert}", score >= 190 and random.random() < 0.8))
insert("ort_results", ["student_id", "exam_year", "main_score", "certificate_no", "grant_received"], ort_rows,
       override=False)

# ---------------------------------------------------------------- reset identity sequences
lines.append("\n-- синхронизация IDENTITY после вставки с явными id")
lines.append("DO $$ BEGIN")
for t, c in [("cities", "city_id"), ("branches", "branch_id"), ("classrooms", "classroom_id"),
             ("employees", "employee_id"), ("subjects", "subject_id"), ("courses", "course_id"),
             ("study_groups", "group_id"), ("students", "student_id"), ("parents", "parent_id"),
             ("enrollments", "enrollment_id"), ("payments", "payment_id"), ("lessons", "lesson_id"),
             ("mock_tests", "test_id"), ("test_results", "result_id")]:
    lines.append(f"  PERFORM setval(pg_get_serial_sequence('{t}','{c}'), (SELECT MAX({c}) FROM {t}));")
lines.append("END $$;")

header = ["-- =====================================================================",
          "-- 03_insert_data.sql — синтетические данные (сгенерировано generator/generate_data.py, seed=30)",
          "-- период данных: 2024-07 .. 2026-12",
          "-- =====================================================================",
          "SET client_min_messages = warning;", "BEGIN;"]
OUT.write_text("\n".join(header + lines + ["COMMIT;", "ANALYZE;", ""]), encoding="utf-8")
counts = dict(cities=len(cities), branches=len(branches), classrooms=len(classrooms), employees=len(emp_rows),
              teacher_profiles=len(tp_rows), subjects=len(subjects), courses=len(crs_rows), groups=len(grp_rows),
              students=len(st_rows), parents=len(par_rows), student_parents=len(sp_rows),
              enrollments=len(enr_rows), payments=len(pay_rows), lessons=len(les_rows),
              attendance=len(att_rows), mock_tests=len(mt_rows), test_results=len(tr_rows),
              ort_results=len(ort_rows))
print(counts, "total:", sum(counts.values()))
