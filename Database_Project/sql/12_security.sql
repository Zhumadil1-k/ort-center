-- =====================================================================
-- 12_security.sql — разграничение доступа (DCL)
-- Роли: ort_admin, ort_manager, ort_operator, ort_viewer
-- + пользователи для входа, наследующие роли
-- Выполнять под postgres в БД ort_center (роли — объекты кластера)
-- =====================================================================
SET client_min_messages = warning;

-- очистка (для повторного запуска)
DO $$
DECLARE r TEXT;
BEGIN
    FOREACH r IN ARRAY ARRAY['admin_aibek','manager_asel','operator_nurlan','viewer_dinara',
                             'ort_admin','ort_manager','ort_operator','ort_viewer'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('REASSIGN OWNED BY %I TO postgres', r);
            EXECUTE format('DROP OWNED BY %I', r);
            EXECUTE format('DROP ROLE %I', r);
        END IF;
    END LOOP;
END $$;

-- групповые роли (без входа)
CREATE ROLE ort_admin    NOLOGIN CREATEROLE;
CREATE ROLE ort_manager  NOLOGIN;
CREATE ROLE ort_operator NOLOGIN;
CREATE ROLE ort_viewer   NOLOGIN;

-- пользователи
CREATE ROLE admin_aibek     LOGIN PASSWORD 'Admin#2026'    IN ROLE ort_admin;
CREATE ROLE manager_asel    LOGIN PASSWORD 'Manager#2026'  IN ROLE ort_manager;
CREATE ROLE operator_nurlan LOGIN PASSWORD 'Operator#2026' IN ROLE ort_operator;
CREATE ROLE viewer_dinara   LOGIN PASSWORD 'Viewer#2026'   IN ROLE ort_viewer;

-- базовый доступ к БД и схеме
REVOKE ALL ON DATABASE ort_center FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE ort_center TO ort_admin, ort_manager, ort_operator, ort_viewer;
GRANT USAGE ON SCHEMA public TO ort_admin, ort_manager, ort_operator, ort_viewer;

-- ---------------- Administrator: всё, включая DDL и управление ролями ----------------
GRANT ALL PRIVILEGES ON ALL TABLES    IN SCHEMA public TO ort_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO ort_admin;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO ort_admin;
GRANT ALL PRIVILEGES ON ALL PROCEDURES IN SCHEMA public TO ort_admin;
GRANT CREATE ON SCHEMA public TO ort_admin;                 -- CREATE TABLE
GRANT ort_manager, ort_operator, ort_viewer TO ort_admin WITH ADMIN OPTION;  -- управление ролями
-- ALTER/DROP своих таблиц: передаём владение ключевыми таблицами роли администратора
DO $$
DECLARE t TEXT;
BEGIN
    FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
        EXECUTE format('ALTER TABLE %I OWNER TO ort_admin', t);
    END LOOP;
END $$;

-- ---------------- Manager: SELECT/INSERT/UPDATE всё, DELETE ограниченно ----------------
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO ort_manager;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO ort_manager;
GRANT DELETE ON enrollments, lessons, attendance, mock_tests, test_results,
               student_parents, parents TO ort_manager;     -- ограниченное удаление
REVOKE UPDATE ON audit_log FROM ort_manager;               -- журнал аудита: только чтение и запись триггером
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO ort_manager;
GRANT EXECUTE ON PROCEDURE sp_enroll_student(INT, INT, INT, NUMERIC, VARCHAR, INT, INT),
                           sp_refresh_branch_stats(DATE) TO ort_manager;

-- ---------------- Operator: SELECT, INSERT, UPDATE ограниченно, без DELETE ----------------
GRANT SELECT ON ALL TABLES IN SCHEMA public TO ort_operator;
REVOKE SELECT ON audit_log, employees FROM ort_operator;    -- зарплаты и аудит скрыты
GRANT SELECT (employee_id, branch_id, full_name, position, email, phone) ON employees TO ort_operator;
GRANT INSERT ON students, parents, student_parents, enrollments, payments, attendance, test_results
      TO ort_operator;
GRANT INSERT ON audit_log TO ort_operator;                   -- нужно триггеру аудита (без SELECT/UPDATE/DELETE)
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO ort_operator;
-- UPDATE только отдельных колонок
GRANT UPDATE (phone, email, school, grade, target_score) ON students TO ort_operator;
GRANT UPDATE (status) ON attendance TO ort_operator;
GRANT UPDATE (status, note) ON payments TO ort_operator;
GRANT EXECUTE ON FUNCTION fn_student_balance(INT), fn_check_enrollment(INT, INT) TO ort_operator;
GRANT EXECUTE ON PROCEDURE sp_enroll_student(INT, INT, INT, NUMERIC, VARCHAR, INT, INT) TO ort_operator;

-- ---------------- Viewer: только чтение, без персональных данных ----------------
GRANT SELECT ON cities, branches, classrooms, subjects, courses, study_groups, lessons,
                mock_tests, v_subject_stats, v_branch_finance, v_recent_activity,
                v_students_public, branch_monthly_stats TO ort_viewer;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;
GRANT EXECUTE ON FUNCTION fn_branch_stats(INT, DATE, DATE) TO ort_viewer, ort_manager, ort_admin;
-- функции аудита/триггеров вызываются от имени владельца таблицы, EXECUTE пользователям не нужен
GRANT EXECUTE ON FUNCTION fn_student_balance(INT), fn_check_enrollment(INT, INT) TO ort_manager, ort_admin;

-- =====================================================================
-- Проверка прав (ошибки ожидаемы — запускать без ON_ERROR_STOP)
-- =====================================================================
SET ROLE viewer_dinara;
SELECT COUNT(*) AS viewer_can_read_courses FROM courses;              -- OK
SELECT * FROM v_students_public LIMIT 3;                              -- OK
SELECT full_name, phone FROM students LIMIT 1;                        -- ОТКАЗ
INSERT INTO cities (name, region) VALUES ('Кызыл-Кия', 'Баткенская'); -- ОТКАЗ
RESET ROLE;

SET ROLE operator_nurlan;
SELECT COUNT(*) AS operator_reads_students FROM students;             -- OK
UPDATE students SET target_score = 190 WHERE student_id = 3;          -- OK (разрешённая колонка)
UPDATE students SET full_name = 'X' WHERE student_id = 3;             -- ОТКАЗ (колонка не разрешена)
SELECT salary FROM employees LIMIT 1;                                 -- ОТКАЗ
DELETE FROM attendance WHERE lesson_id = 1;                           -- ОТКАЗ
RESET ROLE;

SET ROLE manager_asel;
UPDATE courses SET price = price WHERE course_id = 1;                 -- OK
DELETE FROM test_results WHERE result_id = -1;                        -- OK (0 строк)
DELETE FROM payments WHERE payment_id = -1;                           -- ОТКАЗ
CREATE TABLE manager_tmp (id INT);                                    -- ОТКАЗ
RESET ROLE;

SET ROLE admin_aibek;
CREATE TABLE admin_tmp (id INT);                                      -- OK
ALTER TABLE admin_tmp ADD COLUMN note TEXT;                           -- OK
DROP TABLE admin_tmp;                                                 -- OK
GRANT ort_viewer TO manager_asel;                                     -- OK (управление ролями)
REVOKE ort_viewer FROM manager_asel;                                  -- OK
RESET ROLE;

-- сводка привилегий
SELECT grantee, table_name, string_agg(privilege_type, ', ' ORDER BY privilege_type) AS privileges
FROM information_schema.role_table_grants
WHERE grantee IN ('ort_manager','ort_operator','ort_viewer') AND table_name IN ('students','payments','courses')
GROUP BY grantee, table_name
ORDER BY grantee, table_name;
