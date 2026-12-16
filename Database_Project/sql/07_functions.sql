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

-- -------------------- демонстрация: по 3 вызова --------------------
SELECT fn_student_balance(1)   AS balance_1,
       fn_student_balance(25)  AS balance_25,
       fn_student_balance(300) AS balance_300;
-- некорректный параметр (ожидается ошибка):  SELECT fn_student_balance(-5);

SELECT * FROM fn_branch_stats(1, DATE '2025-09-01', DATE '2025-12-31');
SELECT * FROM fn_branch_stats(5, DATE '2026-01-01', DATE '2026-06-30');
SELECT * FROM fn_branch_stats(8, DATE '2024-09-01', DATE '2026-12-31');
-- некорректный период (ожидается ошибка):  SELECT * FROM fn_branch_stats(1, '2026-12-01', '2026-01-01');

SELECT fn_check_enrollment(1, (SELECT MIN(group_id) FROM study_groups WHERE status = 'planned')) AS check_planned,
       fn_check_enrollment(1, (SELECT MIN(group_id) FROM study_groups WHERE status = 'finished')) AS check_finished,
       (SELECT fn_check_enrollment(student_id, group_id) FROM enrollments LIMIT 1)                AS check_duplicate;
