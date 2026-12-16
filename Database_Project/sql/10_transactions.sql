-- =====================================================================
-- 10_transactions.sql — транзакционные сценарии (TCL)
-- =====================================================================

-- ---------------------------------------------------------------------
-- Сценарий 1. Несколько связанных операций + COMMIT
-- Перевод ученика из одной группы в другую того же курса: старая запись -> dropped,
-- новая запись, перенос оплаты (возврат + новая оплата). Atomicity: всё или ничего.
-- ---------------------------------------------------------------------
BEGIN;
    CREATE TEMP TABLE tx_ctx ON COMMIT DROP AS
    SELECT e.enrollment_id AS old_enr, e.student_id, e.final_price, e.discount_pct,
           g2.group_id AS new_group
    FROM enrollments e
    JOIN study_groups g1 ON g1.group_id = e.group_id
    JOIN study_groups g2 ON g2.course_id = g1.course_id AND g2.group_id <> g1.group_id
                        AND g2.status IN ('planned','active')
    WHERE e.status = 'active' AND g1.status IN ('planned','active')
      AND NOT EXISTS (SELECT 1 FROM enrollments x WHERE x.student_id = e.student_id AND x.group_id = g2.group_id)
      AND (SELECT COUNT(*) FROM enrollments x WHERE x.group_id = g2.group_id AND x.status <> 'dropped') < g2.max_students
    LIMIT 1;

    UPDATE enrollments SET status = 'dropped'
    WHERE enrollment_id = (SELECT old_enr FROM tx_ctx);

    INSERT INTO enrollments (student_id, group_id, discount_pct, final_price)
    SELECT student_id, new_group, discount_pct, final_price FROM tx_ctx;

    INSERT INTO payments (enrollment_id, amount, method, status, note)
    SELECT e.enrollment_id, 1000, 'transfer', 'paid', 'перевод из другой группы'
    FROM enrollments e JOIN tx_ctx t ON t.student_id = e.student_id AND e.group_id = t.new_group;

    SELECT e.enrollment_id, e.student_id, e.group_id, e.status
    FROM enrollments e JOIN tx_ctx t ON t.student_id = e.student_id
    WHERE e.enrollment_id = t.old_enr OR e.group_id = t.new_group
    ORDER BY e.enrollment_id;
COMMIT;

-- ---------------------------------------------------------------------
-- Сценарий 2. Ошибка внутри транзакции -> ROLLBACK
-- Вторая операция нарушает CHECK (отрицательная сумма), транзакция переходит в
-- состояние aborted; ROLLBACK отменяет и первую операцию (Atomicity, Consistency).
-- ---------------------------------------------------------------------
SELECT COUNT(*) AS payments_before FROM payments;
BEGIN;
    INSERT INTO payments (enrollment_id, amount, method) VALUES (1, 1500, 'cash');
    INSERT INTO payments (enrollment_id, amount, method) VALUES (1, -500, 'cash');  -- ОШИБКА: ck_payments_amount
ROLLBACK;
SELECT COUNT(*) AS payments_after FROM payments;   -- то же количество

-- ---------------------------------------------------------------------
-- Сценарий 3. SAVEPOINT и ROLLBACK TO SAVEPOINT
-- Регистрация ученика сохраняется, а ошибочная запись на курс частично отменяется.
-- ---------------------------------------------------------------------
BEGIN;
    INSERT INTO students (city_id, full_name, birth_date, gender, phone, school, grade)
    VALUES (2, 'Савепойнтов Тест', DATE '2009-05-05', 'F', '+996 000 000 333', 'СШ №5', 11);
    SAVEPOINT after_student;

    UPDATE students SET target_score = 300            -- ОШИБКА: ck_students_target (110..245)
    WHERE phone = '+996 000 000 333';
    ROLLBACK TO SAVEPOINT after_student;               -- отменяем только неудачный шаг

    UPDATE students SET target_score = 210 WHERE phone = '+996 000 000 333';
COMMIT;
SELECT student_id, full_name, target_score FROM students WHERE phone = '+996 000 000 333';

-- ---------------------------------------------------------------------
-- Сценарий 4. Два подключения и одновременное изменение (выполнять в двух окнах psql)
-- ---------------------------------------------------------------------
/*
-- ===== A) READ COMMITTED (по умолчанию): неповторяющееся чтение =====
-- Сеанс 1                                         | Сеанс 2
BEGIN ISOLATION LEVEL READ COMMITTED;             |
SELECT price FROM courses WHERE course_id = 1;    |
  -- 6000                                         | BEGIN;
                                                  | UPDATE courses SET price = price + 500 WHERE course_id = 1;
                                                  | COMMIT;
SELECT price FROM courses WHERE course_id = 1;    |
  -- 6500  (видим чужой COMMIT внутри транзакции)  |
COMMIT;

-- ===== B) REPEATABLE READ: снимок данных на начало транзакции =====
BEGIN ISOLATION LEVEL REPEATABLE READ;            |
SELECT price FROM courses WHERE course_id = 1;    |
  -- 6500                                         | UPDATE courses SET price = price + 500 WHERE course_id = 1;  -- autocommit
SELECT price FROM courses WHERE course_id = 1;    |
  -- 6500 (изменение не видно)                     |
UPDATE courses SET price = price + 1 WHERE course_id = 1;
  -- ERROR: could not serialize access due to concurrent update
ROLLBACK;

-- ===== C) SERIALIZABLE: аномалия write skew предотвращается =====
-- Правило: в группе должен остаться хотя бы один активный ученик.
BEGIN ISOLATION LEVEL SERIALIZABLE;               | BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT COUNT(*) FROM enrollments                  | SELECT COUNT(*) FROM enrollments
 WHERE group_id = 5 AND status='active'; -- 2     |  WHERE group_id = 5 AND status='active'; -- 2
UPDATE enrollments SET status='dropped'           | UPDATE enrollments SET status='dropped'
 WHERE enrollment_id = <первый>;                  |  WHERE enrollment_id = <второй>;
COMMIT;  -- OK                                    | COMMIT;
                                                  | -- ERROR: could not serialize access due to
                                                  | --        read/write dependencies among transactions

-- ===== D) Блокировка строки (lost update невозможен) =====
BEGIN;                                            | BEGIN;
UPDATE payments SET note='A' WHERE payment_id=10; |
                                                  | UPDATE payments SET note='B' WHERE payment_id=10;
                                                  | -- ждёт снятия блокировки ...
COMMIT;                                           | -- продолжает, применяет 'B'
                                                  | COMMIT;
*/

-- Автоматическая (однопроцессная) демонстрация сценария 4 через dblink недоступна без
-- расширения, поэтому результаты эксперимента приведены в отчёте (таблица уровней изоляции).
SHOW default_transaction_isolation;
