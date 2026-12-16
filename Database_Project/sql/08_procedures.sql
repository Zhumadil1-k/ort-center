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

-- -------------------- демонстрация --------------------
CALL sp_refresh_branch_stats();
SELECT * FROM branch_monthly_stats WHERE month = DATE '2026-10-01' ORDER BY revenue DESC LIMIT 5;
CALL sp_refresh_branch_stats(DATE '2026-11-15');

-- запись ученика без курсов в запланированную группу с первой оплатой 2000 сом
-- (подзапросы в аргументах CALL запрещены, поэтому id выбираются в DO-блоке)
DO $$
DECLARE v_s INT; v_g INT; v_enr INT;
BEGIN
    SELECT s.student_id INTO v_s FROM students s
     WHERE NOT EXISTS (SELECT 1 FROM enrollments e WHERE e.student_id = s.student_id)
     ORDER BY s.student_id LIMIT 1;
    SELECT g.group_id INTO v_g FROM study_groups g WHERE g.status = 'planned'
       AND (SELECT COUNT(*) FROM enrollments e WHERE e.group_id = g.group_id) < g.max_students
     ORDER BY g.start_date LIMIT 1;
    CALL sp_enroll_student(v_s, v_g, 10, 2000, 'mbank', 2, v_enr);
    RAISE NOTICE 'Создана запись %', v_enr;
END $$;
SELECT e.enrollment_id, e.student_id, e.group_id, e.final_price, p.amount, p.method
FROM enrollments e JOIN payments p ON p.enrollment_id = e.enrollment_id
ORDER BY e.enrollment_id DESC LIMIT 1;
-- ошибка параметров (ожидается исключение):  CALL sp_enroll_student(1, 1, 80, 0, 'cash', 2, NULL);
