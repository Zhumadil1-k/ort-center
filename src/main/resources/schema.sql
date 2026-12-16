-- =====================================================================
-- schema.sql — схема БД ort_center для Spring Boot (spring.sql.init)
-- Сгенерировано Database_Project/generator/build_spring_sql.py
-- из скриптов 02, 06, 07, 08, 09, 11 лабораторной по базам данных.
-- ВНИМАНИЕ: скрипт пересоздаёт все таблицы (DROP ... CASCADE).
-- =====================================================================

-- =====================================================================
-- 02_create_tables.sql  —  физическая модель (DDL)
-- БД: ort_center (PostgreSQL 15+)
-- 19 рабочих таблиц + журнал аудита + таблица итогов
-- =====================================================================
SET client_min_messages = warning;

DROP TABLE IF EXISTS branch_monthly_stats, audit_log, ort_results, test_results,
    mock_tests, attendance, lessons, payments, enrollments, student_parents,
    parents, students, study_groups, courses, teacher_subjects, subjects,
    teacher_profiles, employees, classrooms, branches, cities CASCADE;

-- ---------------------------------------------------------------------
-- 1. Города (справочник)
-- ---------------------------------------------------------------------
CREATE TABLE cities (
    city_id     INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        VARCHAR(60)  NOT NULL,
    region      VARCHAR(60)  NOT NULL,
    CONSTRAINT uq_cities_name UNIQUE (name)
);

-- ---------------------------------------------------------------------
-- 2. Филиалы сети (город 1:M филиалы)
-- ---------------------------------------------------------------------
CREATE TABLE branches (
    branch_id   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    city_id     INT          NOT NULL REFERENCES cities(city_id) ON DELETE RESTRICT,
    name        VARCHAR(100) NOT NULL,
    address     VARCHAR(200) NOT NULL,
    phone       VARCHAR(20)  NOT NULL,
    opened_on   DATE         NOT NULL,
    capacity    INT          NOT NULL,
    is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_branches_name  UNIQUE (name),
    CONSTRAINT uq_branches_phone UNIQUE (phone),
    CONSTRAINT ck_branches_capacity CHECK (capacity > 0)
);

-- ---------------------------------------------------------------------
-- 3. Аудитории (филиал 1:M аудитории, каскадное удаление)
-- ---------------------------------------------------------------------
CREATE TABLE classrooms (
    classroom_id  INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    branch_id     INT         NOT NULL REFERENCES branches(branch_id) ON DELETE CASCADE,
    room_number   VARCHAR(10) NOT NULL,
    seats         SMALLINT    NOT NULL,
    has_projector BOOLEAN     NOT NULL DEFAULT FALSE,
    CONSTRAINT uq_classroom_room UNIQUE (branch_id, room_number),
    CONSTRAINT ck_classroom_seats CHECK (seats BETWEEN 1 AND 60)
);

-- ---------------------------------------------------------------------
-- 4. Сотрудники (иерархия через manager_id -> рекурсивный CTE)
-- ---------------------------------------------------------------------
CREATE TABLE employees (
    employee_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    branch_id   INT           NOT NULL REFERENCES branches(branch_id) ON DELETE RESTRICT,
    manager_id  INT           REFERENCES employees(employee_id) ON DELETE SET NULL,
    full_name   VARCHAR(100)  NOT NULL,
    position    VARCHAR(20)   NOT NULL,
    hire_date   DATE          NOT NULL DEFAULT CURRENT_DATE,
    salary      NUMERIC(10,2) NOT NULL,
    email       VARCHAR(100)  NOT NULL,
    phone       VARCHAR(20),
    CONSTRAINT uq_employees_email UNIQUE (email),
    CONSTRAINT ck_employees_position CHECK (position IN
        ('director','manager','methodist','teacher','operator')),
    CONSTRAINT ck_employees_salary CHECK (salary > 0)
);

-- ---------------------------------------------------------------------
-- 5. Профиль преподавателя — связь 1:1 с employees (PK = FK)
-- ---------------------------------------------------------------------
CREATE TABLE teacher_profiles (
    employee_id      INT PRIMARY KEY REFERENCES employees(employee_id) ON DELETE CASCADE,
    education        VARCHAR(150) NOT NULL,
    experience_years SMALLINT     NOT NULL DEFAULT 0,
    own_ort_score    SMALLINT,
    rating           NUMERIC(3,2) NOT NULL DEFAULT 4.00,
    CONSTRAINT ck_tp_experience CHECK (experience_years BETWEEN 0 AND 50),
    CONSTRAINT ck_tp_rating CHECK (rating BETWEEN 1 AND 5)
);

-- ---------------------------------------------------------------------
-- 6. Предметы ОРТ (основной тест и предметные тесты)
-- ---------------------------------------------------------------------
CREATE TABLE subjects (
    subject_id  INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code        VARCHAR(10)  NOT NULL,
    name        VARCHAR(80)  NOT NULL,
    test_part   VARCHAR(10)  NOT NULL,
    max_score   SMALLINT     NOT NULL,
    CONSTRAINT uq_subjects_code UNIQUE (code),
    CONSTRAINT ck_subjects_part CHECK (test_part IN ('main','subject')),
    CONSTRAINT ck_subjects_max CHECK (max_score > 0)
);

-- ---------------------------------------------------------------------
-- 7. Преподаватель <-> предмет  (M:N, составной PK)
-- ---------------------------------------------------------------------
CREATE TABLE teacher_subjects (
    employee_id     INT  NOT NULL REFERENCES employees(employee_id) ON DELETE CASCADE,
    subject_id      INT  NOT NULL REFERENCES subjects(subject_id) ON DELETE RESTRICT,
    qualified_since DATE NOT NULL DEFAULT CURRENT_DATE,
    PRIMARY KEY (employee_id, subject_id)
);

-- ---------------------------------------------------------------------
-- 8. Курсы (предмет 1:M курсы)
-- ---------------------------------------------------------------------
CREATE TABLE courses (
    course_id      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subject_id     INT           NOT NULL REFERENCES subjects(subject_id) ON DELETE RESTRICT,
    title          VARCHAR(120)  NOT NULL,
    level          VARCHAR(10)   NOT NULL DEFAULT 'basic',
    duration_weeks SMALLINT      NOT NULL,
    price          NUMERIC(10,2) NOT NULL,
    is_active      BOOLEAN       NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_courses_title UNIQUE (title),
    CONSTRAINT ck_courses_level CHECK (level IN ('basic','intensive','premium')),
    CONSTRAINT ck_courses_weeks CHECK (duration_weeks BETWEEN 1 AND 52),
    CONSTRAINT ck_courses_price CHECK (price >= 0)
);

-- ---------------------------------------------------------------------
-- 9. Учебные группы (курс, филиал, преподаватель, аудитория)
-- ---------------------------------------------------------------------
CREATE TABLE study_groups (
    group_id     INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    course_id    INT         NOT NULL REFERENCES courses(course_id) ON DELETE RESTRICT,
    branch_id    INT         NOT NULL REFERENCES branches(branch_id) ON DELETE RESTRICT,
    teacher_id   INT         REFERENCES employees(employee_id) ON DELETE SET NULL,
    classroom_id INT         REFERENCES classrooms(classroom_id) ON DELETE SET NULL,
    code         VARCHAR(20) NOT NULL,
    start_date   DATE        NOT NULL,
    end_date     DATE        NOT NULL,
    max_students SMALLINT    NOT NULL DEFAULT 15,
    status       VARCHAR(10) NOT NULL DEFAULT 'planned',
    CONSTRAINT uq_groups_code UNIQUE (code),
    CONSTRAINT ck_groups_dates CHECK (end_date > start_date),
    CONSTRAINT ck_groups_max CHECK (max_students BETWEEN 1 AND 40),
    CONSTRAINT ck_groups_status CHECK (status IN ('planned','active','finished','cancelled'))
);

-- ---------------------------------------------------------------------
-- 10. Абитуриенты (ученики)
-- ---------------------------------------------------------------------
CREATE TABLE students (
    student_id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    city_id       INT          REFERENCES cities(city_id) ON DELETE SET NULL,
    full_name     VARCHAR(100) NOT NULL,
    birth_date    DATE         NOT NULL,
    gender        CHAR(1)      NOT NULL,
    phone         VARCHAR(20)  NOT NULL,
    email         VARCHAR(100),
    school        VARCHAR(120) NOT NULL,
    grade         SMALLINT     NOT NULL,
    target_score  SMALLINT     NOT NULL DEFAULT 150,
    registered_at TIMESTAMP    NOT NULL DEFAULT now(),
    CONSTRAINT uq_students_phone UNIQUE (phone),
    CONSTRAINT ck_students_gender CHECK (gender IN ('M','F')),
    CONSTRAINT ck_students_grade CHECK (grade IN (10, 11, 12)),   -- 12 = выпускник прошлых лет
    CONSTRAINT ck_students_birth CHECK (birth_date > DATE '1995-01-01')
);

-- ---------------------------------------------------------------------
-- 11. Родители / законные представители
-- ---------------------------------------------------------------------
CREATE TABLE parents (
    parent_id   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name   VARCHAR(100) NOT NULL,
    phone       VARCHAR(20)  NOT NULL,
    occupation  VARCHAR(80),
    CONSTRAINT uq_parents_phone UNIQUE (phone)
);

-- ---------------------------------------------------------------------
-- 12. Ученик <-> родитель (M:N, составной PK)
-- ---------------------------------------------------------------------
CREATE TABLE student_parents (
    student_id  INT         NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    parent_id   INT         NOT NULL REFERENCES parents(parent_id) ON DELETE CASCADE,
    relation    VARCHAR(10) NOT NULL,
    is_primary  BOOLEAN     NOT NULL DEFAULT FALSE,
    PRIMARY KEY (student_id, parent_id),
    CONSTRAINT ck_sp_relation CHECK (relation IN ('mother','father','guardian'))
);

-- ---------------------------------------------------------------------
-- 13. Записи на курс: ученик <-> группа (M:N с атрибутами)
-- ---------------------------------------------------------------------
CREATE TABLE enrollments (
    enrollment_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id    INT           NOT NULL REFERENCES students(student_id) ON DELETE RESTRICT,
    group_id      INT           NOT NULL REFERENCES study_groups(group_id) ON DELETE RESTRICT,
    enrolled_on   DATE          NOT NULL DEFAULT CURRENT_DATE,
    status        VARCHAR(10)   NOT NULL DEFAULT 'active',
    discount_pct  SMALLINT      NOT NULL DEFAULT 0,
    final_price   NUMERIC(10,2) NOT NULL,
    CONSTRAINT uq_enroll_student_group UNIQUE (student_id, group_id),
    CONSTRAINT ck_enroll_status CHECK (status IN ('active','completed','dropped')),
    CONSTRAINT ck_enroll_discount CHECK (discount_pct BETWEEN 0 AND 50),
    CONSTRAINT ck_enroll_price CHECK (final_price >= 0)
);

-- ---------------------------------------------------------------------
-- 14. Оплаты (основная операционная таблица)
-- ---------------------------------------------------------------------
CREATE TABLE payments (
    payment_id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    enrollment_id INT           NOT NULL REFERENCES enrollments(enrollment_id) ON DELETE RESTRICT,
    amount        NUMERIC(10,2) NOT NULL,
    paid_at       TIMESTAMP     NOT NULL DEFAULT now(),
    method        VARCHAR(10)   NOT NULL DEFAULT 'cash',
    status        VARCHAR(10)   NOT NULL DEFAULT 'paid',
    received_by   INT           REFERENCES employees(employee_id) ON DELETE SET NULL,
    CONSTRAINT ck_payments_amount CHECK (amount > 0),
    CONSTRAINT ck_payments_method CHECK (method IN ('cash','card','transfer','mbank')),
    CONSTRAINT ck_payments_status CHECK (status IN ('paid','pending','refunded'))
);

-- ---------------------------------------------------------------------
-- 15. Занятия группы
-- ---------------------------------------------------------------------
CREATE TABLE lessons (
    lesson_id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    group_id     INT          NOT NULL REFERENCES study_groups(group_id) ON DELETE CASCADE,
    lesson_date  DATE         NOT NULL,
    topic        VARCHAR(150) NOT NULL,
    duration_min SMALLINT     NOT NULL DEFAULT 90,
    CONSTRAINT uq_lessons_group_date UNIQUE (group_id, lesson_date),
    CONSTRAINT ck_lessons_duration CHECK (duration_min BETWEEN 30 AND 240)
);

-- ---------------------------------------------------------------------
-- 16. Посещаемость (составной PK: занятие + запись)
-- ---------------------------------------------------------------------
CREATE TABLE attendance (
    lesson_id     INT         NOT NULL REFERENCES lessons(lesson_id) ON DELETE CASCADE,
    enrollment_id INT         NOT NULL REFERENCES enrollments(enrollment_id) ON DELETE CASCADE,
    status        VARCHAR(10) NOT NULL DEFAULT 'present',
    PRIMARY KEY (lesson_id, enrollment_id),
    CONSTRAINT ck_attendance_status CHECK (status IN ('present','late','absent','excused'))
);

-- ---------------------------------------------------------------------
-- 17. Пробные тестирования ОРТ
-- ---------------------------------------------------------------------
CREATE TABLE mock_tests (
    test_id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    branch_id  INT           REFERENCES branches(branch_id) ON DELETE SET NULL,
    title      VARCHAR(120)  NOT NULL,
    test_date  DATE          NOT NULL,
    test_type  VARCHAR(10)   NOT NULL,
    fee        NUMERIC(8,2)  NOT NULL DEFAULT 0,
    CONSTRAINT ck_mock_type CHECK (test_type IN ('main','subject')),
    CONSTRAINT ck_mock_fee CHECK (fee >= 0)
);

-- ---------------------------------------------------------------------
-- 18. Результаты пробных тестов: ученик <-> тест <-> предмет (M:N)
-- ---------------------------------------------------------------------
CREATE TABLE test_results (
    result_id   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    test_id     INT      NOT NULL REFERENCES mock_tests(test_id) ON DELETE CASCADE,
    student_id  INT      NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
    subject_id  INT      NOT NULL REFERENCES subjects(subject_id) ON DELETE RESTRICT,
    score       SMALLINT NOT NULL,
    CONSTRAINT uq_results UNIQUE (test_id, student_id, subject_id),
    CONSTRAINT ck_results_score CHECK (score >= 0)
);

-- ---------------------------------------------------------------------
-- 19. Официальный результат ОРТ — 1:1 с students
-- ---------------------------------------------------------------------
CREATE TABLE ort_results (
    student_id     INT PRIMARY KEY REFERENCES students(student_id) ON DELETE CASCADE,
    exam_year      SMALLINT    NOT NULL,
    main_score     SMALLINT    NOT NULL,
    certificate_no VARCHAR(20) NOT NULL,
    grant_received BOOLEAN     NOT NULL DEFAULT FALSE,
    CONSTRAINT uq_ort_certificate UNIQUE (certificate_no),
    CONSTRAINT ck_ort_score CHECK (main_score BETWEEN 0 AND 245),
    CONSTRAINT ck_ort_year CHECK (exam_year BETWEEN 2020 AND 2035)
);

-- ---------------------------------------------------------------------
-- 20. Журнал аудита (заполняется триггерами)
-- ---------------------------------------------------------------------
CREATE TABLE audit_log (
    audit_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    table_name  VARCHAR(50) NOT NULL,
    operation   VARCHAR(10) NOT NULL,
    record_id   TEXT,
    old_data    JSONB,
    new_data    JSONB,
    changed_by  VARCHAR(63) NOT NULL DEFAULT current_user,  -- роль, выполнившая операцию
    changed_at  TIMESTAMP   NOT NULL DEFAULT now(),
    CONSTRAINT ck_audit_op CHECK (operation IN ('INSERT','UPDATE','DELETE'))
);

-- ---------------------------------------------------------------------
-- 21. Итоговые показатели филиалов по месяцам (заполняет процедура)
-- ---------------------------------------------------------------------
CREATE TABLE branch_monthly_stats (
    branch_id       INT           NOT NULL REFERENCES branches(branch_id) ON DELETE CASCADE,
    month           DATE          NOT NULL,
    revenue         NUMERIC(12,2) NOT NULL DEFAULT 0,
    payments_count  INT           NOT NULL DEFAULT 0,
    new_enrollments INT           NOT NULL DEFAULT 0,
    updated_at      TIMESTAMP     NOT NULL DEFAULT now(),
    PRIMARY KEY (branch_id, month)
);

-- =====================================================================
-- ALTER TABLE — эволюция схемы (5+ операций)
-- =====================================================================
-- 1) у филиала появляется директор (ссылка на сотрудника, SET NULL при увольнении)
ALTER TABLE branches ADD COLUMN director_id INT;
ALTER TABLE branches ADD CONSTRAINT fk_branches_director
    FOREIGN KEY (director_id) REFERENCES employees(employee_id) ON DELETE SET NULL;
-- 2) e-mail ученика должен быть уникальным
ALTER TABLE students ADD CONSTRAINT uq_students_email UNIQUE (email);
-- 3) целевой балл в пределах шкалы ОРТ
ALTER TABLE students ADD CONSTRAINT ck_students_target CHECK (target_score BETWEEN 110 AND 245);
-- 4) комментарий к оплате
ALTER TABLE payments ADD COLUMN note VARCHAR(200);
-- 5) свой балл ОРТ преподавателя в пределах шкалы
ALTER TABLE teacher_profiles ADD CONSTRAINT ck_tp_ort CHECK (own_ort_score BETWEEN 110 AND 245);
-- 6) увеличили длину адреса
ALTER TABLE branches ALTER COLUMN address TYPE VARCHAR(250);
-- 7) время последнего изменения записи
ALTER TABLE enrollments ADD COLUMN updated_at TIMESTAMP NOT NULL DEFAULT now();

-- Индексы для внешних ключей (ускоряют JOIN; основные индексы — в 11_indexes.sql)
CREATE INDEX idx_payments_enrollment ON payments(enrollment_id);
CREATE INDEX idx_enrollments_group   ON enrollments(group_id);
CREATE INDEX idx_results_student     ON test_results(student_id);
CREATE INDEX idx_attendance_enroll   ON attendance(enrollment_id);

COMMENT ON TABLE payments IS 'Основная операционная таблица: оплаты за обучение';
COMMENT ON TABLE ort_results IS 'Официальный результат ОРТ (1:1 с students)';

-- =====================================================================
-- 06_views.sql — 5 представлений
-- =====================================================================

-- V1. Общая информация об учениках (объединяет 7 таблиц)
CREATE OR REPLACE VIEW v_student_overview AS
SELECT s.student_id,
       s.full_name,
       s.grade,
       s.school,
       ci.name                                             AS city,
       s.phone,
       s.email,
       s.target_score,
       COUNT(DISTINCT e.enrollment_id)                     AS courses_total,
       COUNT(DISTINCT e.enrollment_id) FILTER (WHERE e.status = 'active') AS courses_active,
       string_agg(DISTINCT b.name, ', ')                   AS branches,
       COALESCE((SELECT SUM(p.amount) FROM payments p
                 JOIN enrollments e2 ON e2.enrollment_id = p.enrollment_id
                 WHERE e2.student_id = s.student_id AND p.status = 'paid'), 0) AS total_paid,
       o.main_score                                        AS ort_score,
       o.exam_year                                         AS ort_year,
       s.registered_at
FROM students s
LEFT JOIN cities ci       ON ci.city_id = s.city_id
LEFT JOIN enrollments e   ON e.student_id = s.student_id
LEFT JOIN study_groups g  ON g.group_id = e.group_id
LEFT JOIN branches b      ON b.branch_id = g.branch_id
LEFT JOIN ort_results o   ON o.student_id = s.student_id
GROUP BY s.student_id, ci.name, o.main_score, o.exam_year;

-- V2. Статистика по предметам (категориям курсов)
CREATE OR REPLACE VIEW v_subject_stats AS
SELECT sub.subject_id,
       sub.code,
       sub.name                                         AS subject,
       sub.test_part,
       COUNT(DISTINCT c.course_id)                      AS courses,
       COUNT(DISTINCT g.group_id)                       AS groups,
       COUNT(DISTINCT e.enrollment_id)                  AS enrollments,
       ROUND(AVG(c.price), 2)                           AS avg_course_price,
       (SELECT ROUND(AVG(r.score)::numeric / sub.max_score * 100, 1)
        FROM test_results r WHERE r.subject_id = sub.subject_id) AS avg_mock_pct
FROM subjects sub
LEFT JOIN courses c       ON c.subject_id = sub.subject_id
LEFT JOIN study_groups g  ON g.course_id = c.course_id
LEFT JOIN enrollments e   ON e.group_id = g.group_id
GROUP BY sub.subject_id;

-- V3. Финансовый отчёт: выручка филиалов по месяцам
CREATE OR REPLACE VIEW v_branch_finance AS
SELECT b.branch_id,
       b.name                                         AS branch,
       date_trunc('month', p.paid_at)::date           AS month,
       COUNT(*) FILTER (WHERE p.status = 'paid')      AS payments,
       SUM(p.amount) FILTER (WHERE p.status = 'paid') AS revenue,
       SUM(p.amount) FILTER (WHERE p.status = 'pending')  AS pending,
       SUM(p.amount) FILTER (WHERE p.status = 'refunded') AS refunded
FROM payments p
JOIN enrollments e  ON e.enrollment_id = p.enrollment_id
JOIN study_groups g ON g.group_id = e.group_id
JOIN branches b     ON b.branch_id = g.branch_id
GROUP BY b.branch_id, b.name, date_trunc('month', p.paid_at);

-- V4. Активность за последние 90 дней: занятия и посещаемость по группам
CREATE OR REPLACE VIEW v_recent_activity AS
SELECT g.group_id,
       g.code,
       b.name                                   AS branch,
       e.full_name                              AS teacher,
       COUNT(DISTINCT l.lesson_id)              AS lessons,
       MAX(l.lesson_date)                       AS last_lesson,
       ROUND(100.0 * COUNT(*) FILTER (WHERE a.status IN ('present','late'))
             / NULLIF(COUNT(a.*), 0), 1)        AS attendance_pct
FROM lessons l
JOIN study_groups g    ON g.group_id = l.group_id
JOIN branches b        ON b.branch_id = g.branch_id
LEFT JOIN employees e  ON e.employee_id = g.teacher_id
LEFT JOIN attendance a ON a.lesson_id = l.lesson_id
WHERE l.lesson_date >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY g.group_id, g.code, b.name, e.full_name;

-- V5. Представление с ограниченным доступом (для роли viewer):
-- без телефона/e-mail/даты рождения, телефон замаскирован
CREATE OR REPLACE VIEW v_students_public WITH (security_barrier = true) AS
SELECT s.student_id,
       split_part(s.full_name, ' ', 2) || ' ' || left(s.full_name, 1) || '.' AS short_name,
       ci.name                                        AS city,
       s.grade,
       overlay(s.phone placing '*** ***' from length(s.phone) - 6) AS phone_masked,
       o.main_score                                   AS ort_score
FROM students s
LEFT JOIN cities ci     ON ci.city_id = s.city_id
LEFT JOIN ort_results o ON o.student_id = s.student_id;

-- =====================================================================
-- 07_functions.sql — 3 пользовательские функции (PL/pgSQL)
-- =====================================================================

-- F1. Вычисление по нескольким таблицам: баланс ученика
--     (стоимость всех его курсов − оплачено). Положительное значение = долг.
CREATE OR REPLACE FUNCTION fn_student_balance(p_student_id INT)
RETURNS NUMERIC
LANGUAGE plpgsql STABLE AS $$
DECLARE
    v_cost NUMERIC := 0;
    v_paid NUMERIC := 0;
BEGIN
    IF p_student_id IS NULL OR p_student_id <= 0 THEN
        RAISE EXCEPTION 'Некорректный id ученика: %', p_student_id
            USING ERRCODE = 'invalid_parameter_value';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM students WHERE student_id = p_student_id) THEN
        RAISE EXCEPTION 'Ученик с id % не найден', p_student_id
            USING ERRCODE = 'no_data_found';
    END IF;

    SELECT COALESCE(SUM(e.final_price), 0) INTO v_cost
    FROM enrollments e
    WHERE e.student_id = p_student_id AND e.status <> 'dropped';

    SELECT COALESCE(SUM(p.amount), 0) INTO v_paid
    FROM payments p
    JOIN enrollments e ON e.enrollment_id = p.enrollment_id
    WHERE e.student_id = p_student_id AND e.status <> 'dropped' AND p.status = 'paid';

    RETURN v_cost - v_paid;
END;
$$;

-- F2. Статистика филиала за заданный период
CREATE OR REPLACE FUNCTION fn_branch_stats(p_branch_id INT, p_from DATE, p_to DATE)
RETURNS TABLE (branch TEXT, revenue NUMERIC, payments_cnt BIGINT, new_enrollments BIGINT,
               lessons BIGINT, attendance_pct NUMERIC, avg_mock_pct NUMERIC)
LANGUAGE plpgsql STABLE AS $$
BEGIN
    IF p_from IS NULL OR p_to IS NULL OR p_from > p_to THEN
        RAISE EXCEPTION 'Некорректный период: % — %', p_from, p_to
            USING ERRCODE = 'invalid_parameter_value';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM branches WHERE branch_id = p_branch_id) THEN
        RAISE EXCEPTION 'Филиал с id % не найден', p_branch_id USING ERRCODE = 'no_data_found';
    END IF;

    RETURN QUERY
    SELECT b.name::text,
           (SELECT COALESCE(SUM(p.amount), 0) FROM payments p
              JOIN enrollments e ON e.enrollment_id = p.enrollment_id
              JOIN study_groups g ON g.group_id = e.group_id
             WHERE g.branch_id = b.branch_id AND p.status = 'paid'
               AND p.paid_at::date BETWEEN p_from AND p_to),
           (SELECT COUNT(*) FROM payments p
              JOIN enrollments e ON e.enrollment_id = p.enrollment_id
              JOIN study_groups g ON g.group_id = e.group_id
             WHERE g.branch_id = b.branch_id AND p.paid_at::date BETWEEN p_from AND p_to),
           (SELECT COUNT(*) FROM enrollments e
              JOIN study_groups g ON g.group_id = e.group_id
             WHERE g.branch_id = b.branch_id AND e.enrolled_on BETWEEN p_from AND p_to),
           (SELECT COUNT(*) FROM lessons l
              JOIN study_groups g ON g.group_id = l.group_id
             WHERE g.branch_id = b.branch_id AND l.lesson_date BETWEEN p_from AND p_to),
           (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE a.status IN ('present','late'))
                         / NULLIF(COUNT(*), 0), 1)
              FROM attendance a JOIN lessons l ON l.lesson_id = a.lesson_id
              JOIN study_groups g ON g.group_id = l.group_id
             WHERE g.branch_id = b.branch_id AND l.lesson_date BETWEEN p_from AND p_to),
           (SELECT ROUND(AVG(100.0 * r.score / s.max_score), 1)
              FROM test_results r JOIN mock_tests t ON t.test_id = r.test_id
              JOIN subjects s ON s.subject_id = r.subject_id
             WHERE t.branch_id = b.branch_id AND t.test_date BETWEEN p_from AND p_to)
    FROM branches b
    WHERE b.branch_id = p_branch_id;
END;
$$;

-- F3. Проверка бизнес-правила: можно ли записать ученика в группу.
--     Возвращает 'OK' или причину отказа.
CREATE OR REPLACE FUNCTION fn_check_enrollment(p_student_id INT, p_group_id INT)
RETURNS TEXT
LANGUAGE plpgsql STABLE AS $$
DECLARE
    g        study_groups%ROWTYPE;
    v_count  INT;
    v_debt   NUMERIC;
BEGIN
    IF p_student_id IS NULL OR p_group_id IS NULL THEN
        RETURN 'Не указан ученик или группа';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM students WHERE student_id = p_student_id) THEN
        RETURN 'Ученик не найден';
    END IF;
    SELECT * INTO g FROM study_groups WHERE group_id = p_group_id;
    IF NOT FOUND THEN
        RETURN 'Группа не найдена';
    END IF;
    IF g.status NOT IN ('planned', 'active') THEN
        RETURN 'Группа закрыта для записи (статус ' || g.status || ')';
    END IF;
    IF EXISTS (SELECT 1 FROM enrollments WHERE student_id = p_student_id AND group_id = p_group_id) THEN
        RETURN 'Ученик уже записан в эту группу';
    END IF;
    SELECT COUNT(*) INTO v_count FROM enrollments
    WHERE group_id = p_group_id AND status <> 'dropped';
    IF v_count >= g.max_students THEN
        RETURN 'В группе нет свободных мест (' || v_count || '/' || g.max_students || ')';
    END IF;
    v_debt := fn_student_balance(p_student_id);
    IF v_debt > 20000 THEN
        RETURN 'Задолженность ученика превышает 20 000 сом: ' || v_debt;
    END IF;
    RETURN 'OK';
END;
$$;

-- =====================================================================
-- 08_procedures.sql — 2 хранимые процедуры
-- =====================================================================

-- P1. Бизнес-процесс "Запись ученика на курс с первой оплатой"
--     Таблицы: study_groups, courses, enrollments, payments (+ audit_log через триггер)
--     Всё выполняется атомарно: при любой ошибке изменения откатываются.
CREATE OR REPLACE PROCEDURE sp_enroll_student(
    p_student_id    INT,
    p_group_id      INT,
    p_discount_pct  INT,
    p_first_payment NUMERIC,
    p_method        VARCHAR,
    p_operator_id   INT,
    INOUT p_enrollment_id INT DEFAULT NULL)
LANGUAGE plpgsql AS $$
DECLARE
    v_check TEXT;
    v_price NUMERIC;
BEGIN
    -- 1. проверка параметров
    IF p_discount_pct IS NULL OR p_discount_pct NOT BETWEEN 0 AND 50 THEN
        RAISE EXCEPTION 'Скидка должна быть от 0 до 50%%, получено %', p_discount_pct;
    END IF;
    IF p_first_payment IS NULL OR p_first_payment < 0 THEN
        RAISE EXCEPTION 'Сумма первого платежа не может быть отрицательной: %', p_first_payment;
    END IF;
    IF p_method NOT IN ('cash','card','transfer','mbank') THEN
        RAISE EXCEPTION 'Неизвестный способ оплаты: %', p_method;
    END IF;

    -- 2. бизнес-правило (функция F3); блокируем строку группы от параллельной записи
    PERFORM 1 FROM study_groups WHERE group_id = p_group_id FOR UPDATE;
    v_check := fn_check_enrollment(p_student_id, p_group_id);
    IF v_check <> 'OK' THEN
        RAISE EXCEPTION 'Запись невозможна: %', v_check;
    END IF;

    -- 3. цена курса со скидкой
    SELECT ROUND(c.price * (100 - p_discount_pct) / 100.0, 2) INTO v_price
    FROM study_groups g JOIN courses c ON c.course_id = g.course_id
    WHERE g.group_id = p_group_id;

    IF p_first_payment > v_price THEN
        RAISE EXCEPTION 'Первый платёж (%) больше стоимости курса (%)', p_first_payment, v_price;
    END IF;

    -- 4. запись
    INSERT INTO enrollments (student_id, group_id, enrolled_on, status, discount_pct, final_price)
    VALUES (p_student_id, p_group_id, CURRENT_DATE, 'active', p_discount_pct, v_price)
    RETURNING enrollment_id INTO p_enrollment_id;

    -- 5. первая оплата
    IF p_first_payment > 0 THEN
        INSERT INTO payments (enrollment_id, amount, method, status, received_by, note)
        VALUES (p_enrollment_id, p_first_payment, p_method, 'paid', p_operator_id, 'первый платёж при записи');
    END IF;

    -- 6. запланированная группа, в которой появились ученики и наступила дата старта, становится активной
    UPDATE study_groups SET status = 'active'
    WHERE group_id = p_group_id AND status = 'planned' AND start_date <= CURRENT_DATE;

    RAISE NOTICE 'Ученик % записан в группу %, запись %, к оплате %',
        p_student_id, p_group_id, p_enrollment_id, v_price;
EXCEPTION
    WHEN unique_violation THEN
        RAISE EXCEPTION 'Ученик % уже записан в группу %', p_student_id, p_group_id;
    WHEN foreign_key_violation THEN
        RAISE EXCEPTION 'Ссылка на несуществующую запись: %', SQLERRM;
END;
$$;

-- P2. Формирование / обновление итоговых показателей филиалов за месяц
--     (UPSERT в branch_monthly_stats). p_month = NULL -> пересчитать все месяцы.
CREATE OR REPLACE PROCEDURE sp_refresh_branch_stats(p_month DATE DEFAULT NULL)
LANGUAGE plpgsql AS $$
DECLARE
    v_rows INT;
BEGIN
    IF p_month IS NOT NULL AND p_month > CURRENT_DATE THEN
        RAISE EXCEPTION 'Нельзя считать итоги за будущий месяц: %', p_month;
    END IF;

    IF p_month IS NULL THEN
        DELETE FROM branch_monthly_stats;
    ELSE
        DELETE FROM branch_monthly_stats WHERE month = date_trunc('month', p_month)::date;
    END IF;

    INSERT INTO branch_monthly_stats (branch_id, month, revenue, payments_count, new_enrollments, updated_at)
    SELECT b.branch_id, m.month,
           COALESCE(pay.revenue, 0), COALESCE(pay.cnt, 0), COALESCE(en.cnt, 0), now()
    FROM branches b
    CROSS JOIN (
        SELECT DISTINCT date_trunc('month', paid_at)::date AS month FROM payments
        WHERE p_month IS NULL OR date_trunc('month', paid_at) = date_trunc('month', p_month)
    ) m
    LEFT JOIN (
        SELECT g.branch_id, date_trunc('month', p.paid_at)::date AS month,
               SUM(p.amount) AS revenue, COUNT(*) AS cnt
        FROM payments p
        JOIN enrollments e ON e.enrollment_id = p.enrollment_id
        JOIN study_groups g ON g.group_id = e.group_id
        WHERE p.status = 'paid'
        GROUP BY 1, 2
    ) pay ON pay.branch_id = b.branch_id AND pay.month = m.month
    LEFT JOIN (
        SELECT g.branch_id, date_trunc('month', e.enrolled_on)::date AS month, COUNT(*) AS cnt
        FROM enrollments e JOIN study_groups g ON g.group_id = e.group_id
        GROUP BY 1, 2
    ) en ON en.branch_id = b.branch_id AND en.month = m.month
    ON CONFLICT (branch_id, month) DO UPDATE
        SET revenue = EXCLUDED.revenue,
            payments_count = EXCLUDED.payments_count,
            new_enrollments = EXCLUDED.new_enrollments,
            updated_at = now();

    GET DIAGNOSTICS v_rows = ROW_COUNT;
    RAISE NOTICE 'Обновлено строк итогов: %', v_rows;
END;
$$;

-- =====================================================================
-- 09_triggers.sql — триггеры
--   1) аудит изменений (AFTER INSERT/UPDATE/DELETE)
--   2) проверка бизнес-правил перед вставкой (BEFORE INSERT)
--   3) автоматическое обновление связанных данных (BEFORE UPDATE, AFTER UPDATE)
--   4) запрет недопустимого удаления / изменения (BEFORE DELETE, BEFORE UPDATE)
-- =====================================================================

-- ---------------------------------------------------------------------
-- T1. Универсальная функция аудита -> audit_log
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_audit()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_id TEXT;
BEGIN
    IF TG_OP = 'DELETE' THEN
        v_id := (to_jsonb(OLD) ->> TG_ARGV[0]);
        INSERT INTO audit_log (table_name, operation, record_id, old_data, new_data)
        VALUES (TG_TABLE_NAME, TG_OP, v_id, to_jsonb(OLD), NULL);
        RETURN OLD;
    ELSIF TG_OP = 'UPDATE' THEN
        v_id := (to_jsonb(NEW) ->> TG_ARGV[0]);
        INSERT INTO audit_log (table_name, operation, record_id, old_data, new_data)
        VALUES (TG_TABLE_NAME, TG_OP, v_id, to_jsonb(OLD), to_jsonb(NEW));
        RETURN NEW;
    ELSE
        v_id := (to_jsonb(NEW) ->> TG_ARGV[0]);
        INSERT INTO audit_log (table_name, operation, record_id, old_data, new_data)
        VALUES (TG_TABLE_NAME, TG_OP, v_id, NULL, to_jsonb(NEW));
        RETURN NEW;
    END IF;
END;
$$;

DROP TRIGGER IF EXISTS t_audit_payments ON payments;
CREATE TRIGGER t_audit_payments
    AFTER INSERT OR UPDATE OR DELETE ON payments
    FOR EACH ROW EXECUTE FUNCTION trg_audit('payment_id');

DROP TRIGGER IF EXISTS t_audit_enrollments ON enrollments;
CREATE TRIGGER t_audit_enrollments
    AFTER INSERT OR UPDATE OR DELETE ON enrollments
    FOR EACH ROW EXECUTE FUNCTION trg_audit('enrollment_id');

DROP TRIGGER IF EXISTS t_audit_students ON students;
CREATE TRIGGER t_audit_students
    AFTER INSERT OR UPDATE OR DELETE ON students
    FOR EACH ROW EXECUTE FUNCTION trg_audit('student_id');

-- ---------------------------------------------------------------------
-- T2. BEFORE INSERT: правила при записи в группу
--     - группа должна быть planned/active
--     - есть свободные места
--     - final_price рассчитывается автоматически, если не передан
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_enrollment_before_insert()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_status VARCHAR;
    v_max    SMALLINT;
    v_price  NUMERIC;
    v_count  INT;
BEGIN
    SELECT g.status, g.max_students, c.price INTO v_status, v_max, v_price
    FROM study_groups g JOIN courses c ON c.course_id = g.course_id
    WHERE g.group_id = NEW.group_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Группа % не существует', NEW.group_id;
    END IF;
    IF v_status NOT IN ('planned','active') THEN
        RAISE EXCEPTION 'Нельзя записаться в группу % со статусом %', NEW.group_id, v_status;
    END IF;

    SELECT COUNT(*) INTO v_count FROM enrollments
    WHERE group_id = NEW.group_id AND status <> 'dropped';
    IF v_count >= v_max THEN
        RAISE EXCEPTION 'Группа % заполнена (% из % мест)', NEW.group_id, v_count, v_max;
    END IF;

    IF NEW.final_price IS NULL THEN
        NEW.final_price := ROUND(v_price * (100 - NEW.discount_pct) / 100.0, 2);
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS t_enrollment_bi ON enrollments;
CREATE TRIGGER t_enrollment_bi
    BEFORE INSERT ON enrollments
    FOR EACH ROW EXECUTE FUNCTION trg_enrollment_before_insert();

-- BEFORE INSERT/UPDATE: балл пробного теста не может превышать максимум по предмету
CREATE OR REPLACE FUNCTION trg_result_check_score()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_max SMALLINT;
BEGIN
    SELECT max_score INTO v_max FROM subjects WHERE subject_id = NEW.subject_id;
    IF NEW.score > v_max THEN
        RAISE EXCEPTION 'Балл % превышает максимум % по предмету %', NEW.score, v_max, NEW.subject_id;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS t_result_score ON test_results;
CREATE TRIGGER t_result_score
    BEFORE INSERT OR UPDATE OF score ON test_results
    FOR EACH ROW EXECUTE FUNCTION trg_result_check_score();

-- ---------------------------------------------------------------------
-- T3. Автоматическое обновление связанных данных
--   a) BEFORE UPDATE: при изменении записи обновляется updated_at,
--      при изменении скидки пересчитывается final_price
--   b) AFTER UPDATE: при отмене группы все активные записи переводятся в dropped,
--      а ожидающие оплаты — в refunded
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_enrollment_before_update()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := now();
    IF NEW.discount_pct IS DISTINCT FROM OLD.discount_pct THEN
        NEW.final_price := ROUND(OLD.final_price / NULLIF(100 - OLD.discount_pct, 0)
                                 * (100 - NEW.discount_pct), 2);
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS t_enrollment_bu ON enrollments;
CREATE TRIGGER t_enrollment_bu
    BEFORE UPDATE ON enrollments
    FOR EACH ROW EXECUTE FUNCTION trg_enrollment_before_update();

CREATE OR REPLACE FUNCTION trg_group_cancelled()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    UPDATE enrollments SET status = 'dropped'
    WHERE group_id = NEW.group_id AND status = 'active';

    UPDATE payments p SET status = 'refunded', note = 'группа отменена'
    FROM enrollments e
    WHERE e.enrollment_id = p.enrollment_id AND e.group_id = NEW.group_id AND p.status = 'pending';
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS t_group_cancelled ON study_groups;
CREATE TRIGGER t_group_cancelled
    AFTER UPDATE OF status ON study_groups
    FOR EACH ROW
    WHEN (NEW.status = 'cancelled' AND OLD.status <> 'cancelled')
    EXECUTE FUNCTION trg_group_cancelled();

-- ---------------------------------------------------------------------
-- T4. Предотвращение недопустимых операций
--   a) BEFORE DELETE: нельзя удалить проведённую оплату (только возврат через refunded)
--   b) BEFORE UPDATE: нельзя менять сумму проведённой оплаты
--   c) BEFORE DELETE: нельзя удалить ученика, у которого есть оплаты
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION trg_payment_protect()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF OLD.status = 'paid' THEN
            RAISE EXCEPTION 'Оплату % удалить нельзя: проведённые оплаты только возвращаются (refunded)',
                OLD.payment_id;
        END IF;
        RETURN OLD;
    END IF;
    -- UPDATE
    IF OLD.status = 'paid' AND NEW.amount <> OLD.amount THEN
        RAISE EXCEPTION 'Нельзя изменить сумму проведённой оплаты % (% -> %)',
            OLD.payment_id, OLD.amount, NEW.amount;
    END IF;
    IF OLD.status = 'refunded' AND NEW.status <> 'refunded' THEN
        RAISE EXCEPTION 'Возвращённую оплату % нельзя провести повторно', OLD.payment_id;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS t_payment_bd ON payments;
CREATE TRIGGER t_payment_bd
    BEFORE DELETE ON payments
    FOR EACH ROW EXECUTE FUNCTION trg_payment_protect();

DROP TRIGGER IF EXISTS t_payment_bu ON payments;
CREATE TRIGGER t_payment_bu
    BEFORE UPDATE ON payments
    FOR EACH ROW EXECUTE FUNCTION trg_payment_protect();

CREATE OR REPLACE FUNCTION trg_student_protect()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM payments p JOIN enrollments e ON e.enrollment_id = p.enrollment_id
               WHERE e.student_id = OLD.student_id) THEN
        RAISE EXCEPTION 'Нельзя удалить ученика %: по нему есть финансовая история', OLD.student_id;
    END IF;
    RETURN OLD;
END;
$$;

DROP TRIGGER IF EXISTS t_student_bd ON students;
CREATE TRIGGER t_student_bd
    BEFORE DELETE ON students
    FOR EACH ROW EXECUTE FUNCTION trg_student_protect();

-- Индексы рабочих таблиц (из 11_indexes.sql)
CREATE INDEX IF NOT EXISTS ix_payments_paid_at   ON payments (paid_at);
CREATE INDEX IF NOT EXISTS ix_payments_pending   ON payments (enrollment_id) WHERE status = 'pending';
CREATE INDEX IF NOT EXISTS ix_students_lower_name ON students (lower(full_name));
CREATE INDEX IF NOT EXISTS ix_groups_branch_status ON study_groups (branch_id, status);
CREATE INDEX IF NOT EXISTS ix_lessons_date       ON lessons (lesson_date);
CREATE INDEX IF NOT EXISTS ix_results_test_subj  ON test_results (test_id, subject_id);
