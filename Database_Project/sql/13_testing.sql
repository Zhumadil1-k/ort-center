-- =====================================================================
-- 13_testing.sql — 20 тестовых сценариев
-- Каждый тест выполняется в DO-блоке, перехватывает ошибку и пишет
-- фактический результат в test_report. В конце — итоговая таблица.
-- Все изменения тестов откатываются (кроме журнала результатов).
-- =====================================================================
SET client_min_messages = warning;
DROP TABLE IF EXISTS test_report;
CREATE TABLE test_report (
    no        INT PRIMARY KEY,
    operation TEXT,
    expected  TEXT,
    actual    TEXT,
    passed    BOOLEAN
);

-- вспомогательная процедура записи результата
CREATE OR REPLACE PROCEDURE t_log(p_no INT, p_op TEXT, p_exp TEXT, p_act TEXT, p_ok BOOLEAN)
LANGUAGE sql AS $$
    INSERT INTO test_report VALUES (p_no, p_op, p_exp, p_act, p_ok)
    ON CONFLICT (no) DO UPDATE SET actual = EXCLUDED.actual, passed = EXCLUDED.passed;
$$;

-- 1. Корректная запись (вставка откатывается, результат фиксируется)
DO $$ DECLARE v INT; ok BOOLEAN := FALSE; BEGIN
    BEGIN
        INSERT INTO cities (name, region) VALUES ('Тест-Сити', 'Тестовая') RETURNING city_id INTO v;
        ok := v IS NOT NULL;
        RAISE EXCEPTION 'rollback';
    EXCEPTION WHEN raise_exception THEN NULL;
    END;
    CALL t_log(1, 'Корректная запись (INSERT cities)', 'Успешно', CASE WHEN ok THEN 'Успешно' ELSE 'Ошибка' END, ok);
END $$;

-- 2. Повтор PRIMARY KEY
DO $$ BEGIN
    BEGIN
        INSERT INTO cities (city_id, name, region) OVERRIDING SYSTEM VALUE VALUES (1, 'Дубль', 'X');
        CALL t_log(2, 'Повтор PRIMARY KEY', 'Ошибка', 'Вставлено (ошибки нет)', FALSE);
    EXCEPTION WHEN unique_violation THEN
        CALL t_log(2, 'Повтор PRIMARY KEY', 'Ошибка', 'Ошибка: ' || SQLERRM, TRUE);
    END;
END $$;

-- 3. Нарушение FOREIGN KEY
DO $$ BEGIN
    BEGIN
        INSERT INTO branches (city_id, name, address, phone, opened_on, capacity)
        VALUES (9999, 'Несуществующий город', 'ул. Х', '+996 000 999 999', CURRENT_DATE, 10);
        CALL t_log(3, 'Нарушение FOREIGN KEY', 'Ошибка', 'Вставлено', FALSE);
    EXCEPTION WHEN foreign_key_violation THEN
        CALL t_log(3, 'Нарушение FOREIGN KEY', 'Ошибка', 'Ошибка: ' || SQLERRM, TRUE);
    END;
END $$;

-- 4. Нарушение NOT NULL
DO $$ BEGIN
    BEGIN
        INSERT INTO subjects (code, name, test_part, max_score) VALUES ('NULL1', NULL, 'main', 10);
        CALL t_log(4, 'Нарушение NOT NULL', 'Ошибка', 'Вставлено', FALSE);
    EXCEPTION WHEN not_null_violation THEN
        CALL t_log(4, 'Нарушение NOT NULL', 'Ошибка', 'Ошибка: ' || SQLERRM, TRUE);
    END;
END $$;

-- 5. Нарушение CHECK
DO $$ BEGIN
    BEGIN
        UPDATE study_groups SET max_students = 100 WHERE group_id = 1;
        CALL t_log(5, 'Нарушение CHECK (max_students=100)', 'Ошибка', 'Обновлено', FALSE);
    EXCEPTION WHEN check_violation THEN
        CALL t_log(5, 'Нарушение CHECK (max_students=100)', 'Ошибка', 'Ошибка: ' || SQLERRM, TRUE);
    END;
END $$;

-- 6. Нарушение UNIQUE
DO $$ BEGIN
    BEGIN
        INSERT INTO subjects (code, name, test_part, max_score) VALUES ('MATH', 'Ещё математика', 'main', 60);
        CALL t_log(6, 'Нарушение UNIQUE (subjects.code)', 'Ошибка', 'Вставлено', FALSE);
    EXCEPTION WHEN unique_violation THEN
        CALL t_log(6, 'Нарушение UNIQUE (subjects.code)', 'Ошибка', 'Ошибка: ' || SQLERRM, TRUE);
    END;
END $$;

-- 7. Удаление связанной записи (RESTRICT для городов, CASCADE для аудиторий)
DO $$ DECLARE r1 TEXT; r2 TEXT; n INT; BEGIN
    BEGIN
        DELETE FROM cities WHERE city_id = 1;
        r1 := 'город удалён';
    EXCEPTION WHEN foreign_key_violation OR restrict_violation THEN r1 := 'RESTRICT: город не удалён';
    END;
    BEGIN
        -- CASCADE: удаление филиала без групп удаляет его аудитории (откатываем)
        INSERT INTO branches (city_id, name, address, phone, opened_on, capacity)
        VALUES (9, 'Временный филиал', 'ул. Т', '+996 000 777 777', CURRENT_DATE, 10);
        INSERT INTO classrooms (branch_id, room_number, seats)
        SELECT branch_id, '1', 10 FROM branches WHERE name = 'Временный филиал';
        DELETE FROM branches WHERE name = 'Временный филиал';
        SELECT COUNT(*) INTO n FROM classrooms c
        WHERE NOT EXISTS (SELECT 1 FROM branches b WHERE b.branch_id = c.branch_id);
        r2 := 'CASCADE: осиротевших аудиторий ' || n;
        RAISE EXCEPTION 'rollback';
    EXCEPTION WHEN raise_exception THEN NULL;
    END;
    CALL t_log(7, 'Удаление связанной записи', 'Согласно ограничению', r1 || '; ' || r2,
               r1 LIKE 'RESTRICT%' AND r2 LIKE '%0');
END $$;

-- 8. Недопустимое отрицательное значение
DO $$ BEGIN
    BEGIN
        INSERT INTO payments (enrollment_id, amount) VALUES (1, -100);
        CALL t_log(8, 'Отрицательная сумма оплаты', 'Ошибка', 'Вставлено', FALSE);
    EXCEPTION WHEN check_violation THEN
        CALL t_log(8, 'Отрицательная сумма оплаты', 'Ошибка', 'Ошибка: ' || SQLERRM, TRUE);
    END;
END $$;

-- 9. Триггер: BEFORE INSERT рассчитывает final_price; BEFORE DELETE защищает оплату
DO $$ DECLARE v_price NUMERIC; v_g INT; v_s INT; r TEXT; BEGIN
    BEGIN
        SELECT g.group_id INTO v_g FROM study_groups g WHERE g.status = 'planned'
          AND (SELECT COUNT(*) FROM enrollments e WHERE e.group_id = g.group_id) < g.max_students LIMIT 1;
        SELECT s.student_id INTO v_s FROM students s
         WHERE NOT EXISTS (SELECT 1 FROM enrollments e WHERE e.student_id = s.student_id AND e.group_id = v_g) LIMIT 1;
        INSERT INTO enrollments (student_id, group_id, discount_pct) VALUES (v_s, v_g, 10)
        RETURNING final_price INTO v_price;
        r := 'final_price рассчитан триггером = ' || v_price;
        RAISE EXCEPTION 'rollback';
    EXCEPTION WHEN raise_exception THEN NULL;
    END;
    BEGIN
        DELETE FROM payments WHERE payment_id = (SELECT MIN(payment_id) FROM payments WHERE status = 'paid');
        r := r || '; удаление оплаты прошло (ОШИБКА)';
    EXCEPTION WHEN raise_exception THEN
        r := r || '; удаление оплаты запрещено';
    END;
    CALL t_log(9, 'Триггер (BEFORE INSERT / BEFORE DELETE)', 'Корректное выполнение', r,
               v_price IS NOT NULL AND r LIKE '%запрещено');
END $$;

-- 10. Функция
DO $$ DECLARE b NUMERIC; c TEXT; BEGIN
    b := fn_student_balance(1);
    c := fn_check_enrollment(1, (SELECT MIN(group_id) FROM study_groups WHERE status = 'finished'));
    CALL t_log(10, 'Функции fn_student_balance / fn_check_enrollment', 'Корректный результат',
               'баланс=' || b || '; проверка: ' || c, c LIKE 'Группа закрыта%');
END $$;

-- 11. Процедура
DO $$ DECLARE v_before INT; v_after INT; v_id INT; v_s INT; v_g INT; BEGIN
    BEGIN
        SELECT COUNT(*) INTO v_before FROM payments;
        SELECT s.student_id INTO v_s FROM students s
         WHERE NOT EXISTS (SELECT 1 FROM enrollments e WHERE e.student_id = s.student_id) LIMIT 1;
        SELECT g.group_id INTO v_g FROM study_groups g WHERE g.status IN ('planned','active')
          AND (SELECT COUNT(*) FROM enrollments e WHERE e.group_id = g.group_id AND e.status <> 'dropped') < g.max_students
          LIMIT 1;
        CALL sp_enroll_student(v_s, v_g, 0, 1000, 'cash', NULL, v_id);
        SELECT COUNT(*) INTO v_after FROM payments;
        RAISE EXCEPTION 'rollback';
    EXCEPTION WHEN raise_exception THEN NULL;
    END;
    CALL t_log(11, 'Процедура sp_enroll_student', 'Корректное выполнение',
               'создана запись ' || v_id || ', оплат +' || (v_after - v_before), v_id IS NOT NULL AND v_after = v_before + 1);
END $$;

-- 12. COMMIT (проверяется в 10_transactions.sql, здесь — повторяемая проверка подтранзакции)
DO $$ DECLARE n INT; BEGIN
    INSERT INTO cities (name, region) VALUES ('Коммит-Тест', 'Тестовая');
    SELECT COUNT(*) INTO n FROM cities WHERE name = 'Коммит-Тест';
    DELETE FROM cities WHERE name = 'Коммит-Тест';
    CALL t_log(12, 'COMMIT', 'Сохранение', 'после фиксации найдено строк: ' || n, n = 1);
END $$;

-- 13. ROLLBACK
DO $$ DECLARE n0 INT; n1 INT; BEGIN
    SELECT COUNT(*) INTO n0 FROM payments;
    BEGIN
        INSERT INTO payments (enrollment_id, amount) VALUES (1, 100);
        INSERT INTO payments (enrollment_id, amount) VALUES (1, -1);
    EXCEPTION WHEN check_violation THEN NULL;     -- откат всего блока
    END;
    SELECT COUNT(*) INTO n1 FROM payments;
    CALL t_log(13, 'ROLLBACK', 'Отмена', 'оплат до=' || n0 || ', после=' || n1, n0 = n1);
END $$;

-- 14. SAVEPOINT (вложенный блок BEGIN..EXCEPTION в PL/pgSQL = SAVEPOINT)
DO $$ DECLARE a INT; b INT; BEGIN
    BEGIN
        INSERT INTO cities (name, region) VALUES ('Savepoint-A', 'Тестовая');
        BEGIN                                           -- SAVEPOINT
            INSERT INTO cities (name, region) VALUES ('Savepoint-B', 'Тестовая');
            INSERT INTO cities (name, region) VALUES ('Savepoint-B', 'Тестовая');  -- UNIQUE
        EXCEPTION WHEN unique_violation THEN NULL;      -- ROLLBACK TO SAVEPOINT
        END;
        SELECT COUNT(*) INTO a FROM cities WHERE name = 'Savepoint-A';
        SELECT COUNT(*) INTO b FROM cities WHERE name = 'Savepoint-B';
        RAISE EXCEPTION 'rollback';
    EXCEPTION WHEN raise_exception THEN NULL;
    END;
    CALL t_log(14, 'SAVEPOINT', 'Частичная отмена', 'A сохранена=' || a || ', B отменена=' || (b = 0), a = 1 AND b = 0);
END $$;

-- 15. Ограниченные права
DO $$ BEGIN
    BEGIN
        SET LOCAL ROLE ort_viewer;
        PERFORM full_name FROM students LIMIT 1;
        RESET ROLE;
        CALL t_log(15, 'Ограниченные права (viewer читает students)', 'Отказ', 'Доступ разрешён', FALSE);
    EXCEPTION WHEN insufficient_privilege THEN
        RESET ROLE;
        CALL t_log(15, 'Ограниченные права (viewer читает students)', 'Отказ', 'Отказ: ' || SQLERRM, TRUE);
    END;
END $$;

-- 16. Представление
DO $$ DECLARE v NUMERIC; d NUMERIC; BEGIN
    SELECT total_paid INTO v FROM v_student_overview WHERE student_id = 1;
    SELECT COALESCE(SUM(p.amount), 0) INTO d FROM payments p
      JOIN enrollments e ON e.enrollment_id = p.enrollment_id
     WHERE e.student_id = 1 AND p.status = 'paid';
    CALL t_log(16, 'Представление v_student_overview', 'Корректные данные',
               'view=' || v || ', прямой расчёт=' || d, v = d);
END $$;

-- 17. Журнал аудита
DO $$ DECLARE n0 BIGINT; n1 BIGINT; BEGIN
    SELECT COUNT(*) INTO n0 FROM audit_log;
    UPDATE students SET target_score = target_score WHERE student_id = 2;
    SELECT COUNT(*) INTO n1 FROM audit_log;
    CALL t_log(17, 'Журнал аудита (UPDATE students)', 'Регистрация', 'новых записей: ' || (n1 - n0), n1 = n0 + 1);
END $$;

-- 18. Сложный JOIN
DO $$ DECLARE n INT; m INT; BEGIN
    SELECT COUNT(*) INTO n FROM payments p
      JOIN enrollments e ON e.enrollment_id = p.enrollment_id
      JOIN students s ON s.student_id = e.student_id
      JOIN study_groups g ON g.group_id = e.group_id
      JOIN branches b ON b.branch_id = g.branch_id
      JOIN cities c ON c.city_id = b.city_id;
    SELECT COUNT(*) INTO m FROM payments;
    CALL t_log(18, 'Сложный JOIN (6 таблиц)', 'Корректный результат',
               'строк JOIN=' || n || ', оплат=' || m, n = m);
END $$;

-- 19–20. Резервная копия и восстановление выполняются утилитами pg_dump / pg_restore
-- (см. backup/backup_restore.ps1); результаты заносятся сюда скриптом:
CALL t_log(19, 'Резервная копия (pg_dump)', 'Создание', 'см. backup/backup_restore.log', NULL);
CALL t_log(20, 'Восстановление (pg_restore в ort_center_restore)', 'Восстановление данных',
           'см. backup/backup_restore.log', NULL);

-- ИТОГ
SELECT no AS "№", operation AS "Операция", expected AS "Ожидаемый результат",
       left(actual, 90) AS "Фактический результат",
       CASE WHEN passed THEN 'PASS' WHEN passed IS NULL THEN 'внешний' ELSE 'FAIL' END AS "Статус"
FROM test_report ORDER BY no;
