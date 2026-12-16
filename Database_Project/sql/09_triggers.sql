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

-- -------------------- демонстрация --------------------
-- AFTER INSERT (аудит) + BEFORE INSERT (расчёт цены): запись без final_price
INSERT INTO enrollments (student_id, group_id, discount_pct)
SELECT (SELECT s.student_id FROM students s
         WHERE NOT EXISTS (SELECT 1 FROM enrollments e WHERE e.student_id = s.student_id)
         ORDER BY s.student_id DESC LIMIT 1),
       g.group_id, 15
FROM study_groups g
WHERE g.status = 'planned'
  AND (SELECT COUNT(*) FROM enrollments e WHERE e.group_id = g.group_id) < g.max_students
ORDER BY g.group_id LIMIT 1
RETURNING enrollment_id, final_price;

-- BEFORE UPDATE: изменение скидки пересчитывает цену и updated_at
UPDATE enrollments SET discount_pct = 20
WHERE enrollment_id = (SELECT MAX(enrollment_id) FROM enrollments)
RETURNING enrollment_id, discount_pct, final_price, updated_at;

SELECT audit_id, table_name, operation, record_id, changed_by, changed_at
FROM audit_log ORDER BY audit_id DESC LIMIT 5;

-- BEFORE DELETE (ожидается ошибка):
--   DELETE FROM payments WHERE payment_id = 1;
