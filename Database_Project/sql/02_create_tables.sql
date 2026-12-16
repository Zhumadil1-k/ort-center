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
