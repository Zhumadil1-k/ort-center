-- =====================================================================
-- 11_indexes.sql — оптимизация производительности
-- Тестовая таблица perf_payments: 200 000 синтетических оплат
-- =====================================================================
SET client_min_messages = warning;
DROP TABLE IF EXISTS perf_payments;

CREATE TABLE perf_payments (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    receipt_no  VARCHAR(20)   NOT NULL,
    student_id  INT           NOT NULL,
    branch_id   INT           NOT NULL,
    amount      NUMERIC(10,2) NOT NULL,
    paid_at     TIMESTAMP     NOT NULL,
    method      VARCHAR(10)   NOT NULL,
    status      VARCHAR(10)   NOT NULL,
    payer_phone VARCHAR(20)   NOT NULL,
    payer_email VARCHAR(100)  NOT NULL
);

-- генерация 200 000 строк
SELECT setseed(0.30);
INSERT INTO perf_payments (receipt_no, student_id, branch_id, amount, paid_at, method, status, payer_phone, payer_email)
SELECT 'R-' || lpad(n::text, 7, '0'),
       1 + (random() * 49999)::int,
       1 + (random() * 11)::int,
       round((500 + random() * 14500)::numeric, -1),
       TIMESTAMP '2022-01-01' + random() * INTERVAL '5 years',
       (ARRAY['cash','card','transfer','mbank'])[1 + (random() * 3)::int],
       CASE WHEN random() < 0.03 THEN 'pending' WHEN random() < 0.05 THEN 'refunded' ELSE 'paid' END,
       '+996 ' || (700000000 + n)::text,
       'Payer' || n || '@Mail.KG'
FROM generate_series(1, 200000) AS n;
ANALYZE perf_payments;

SELECT COUNT(*) AS perf_rows FROM perf_payments;

-- =====================================================================
-- ДО создания индексов
-- =====================================================================
-- Query 1: оплаты одного ученика (равенство по B-tree)
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM perf_payments WHERE student_id = 12345;

-- Query 2: поиск по телефону плательщика (равенство -> Hash)
EXPLAIN (ANALYZE, COSTS OFF)
SELECT * FROM perf_payments WHERE payer_phone = '+996 700123456';

-- Query 3: выручка филиала за месяц (составной индекс branch_id, paid_at)
EXPLAIN (ANALYZE, COSTS OFF)
SELECT SUM(amount) FROM perf_payments
WHERE branch_id = 3 AND paid_at >= '2025-03-01' AND paid_at < '2025-04-01';

-- Query 4: крупные неоплаченные счета (частичный индекс WHERE status = 'pending')
EXPLAIN (ANALYZE, COSTS OFF)
SELECT id, student_id, amount FROM perf_payments
WHERE status = 'pending' AND amount > 14000 ORDER BY amount DESC;

-- Query 5: поиск по e-mail без учёта регистра (индекс по выражению lower(email))
EXPLAIN (ANALYZE, COSTS OFF)
SELECT * FROM perf_payments WHERE lower(payer_email) = 'payer777@mail.kg';

-- =====================================================================
-- Создание 6 индексов
-- =====================================================================
CREATE INDEX        ix_perf_student      ON perf_payments USING btree (student_id);          -- B-tree
CREATE INDEX        ix_perf_phone_hash   ON perf_payments USING hash  (payer_phone);         -- Hash
CREATE INDEX        ix_perf_branch_date  ON perf_payments (branch_id, paid_at);              -- составной
CREATE UNIQUE INDEX ux_perf_receipt      ON perf_payments (receipt_no);                      -- уникальный
CREATE INDEX        ix_perf_pending      ON perf_payments (amount) WHERE status = 'pending'; -- частичный
CREATE INDEX        ix_perf_email_lower  ON perf_payments (lower(payer_email));              -- по выражению
ANALYZE perf_payments;

-- Индексы основной БД (для реальных запросов приложения)
CREATE INDEX IF NOT EXISTS ix_payments_paid_at   ON payments (paid_at);
CREATE INDEX IF NOT EXISTS ix_payments_pending   ON payments (enrollment_id) WHERE status = 'pending';
CREATE INDEX IF NOT EXISTS ix_students_lower_name ON students (lower(full_name));
CREATE INDEX IF NOT EXISTS ix_groups_branch_status ON study_groups (branch_id, status);
CREATE INDEX IF NOT EXISTS ix_lessons_date       ON lessons (lesson_date);
CREATE INDEX IF NOT EXISTS ix_results_test_subj  ON test_results (test_id, subject_id);

-- =====================================================================
-- ПОСЛЕ создания индексов
-- =====================================================================
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM perf_payments WHERE student_id = 12345;

EXPLAIN (ANALYZE, COSTS OFF)
SELECT * FROM perf_payments WHERE payer_phone = '+996 700123456';

EXPLAIN (ANALYZE, COSTS OFF)
SELECT SUM(amount) FROM perf_payments
WHERE branch_id = 3 AND paid_at >= '2025-03-01' AND paid_at < '2025-04-01';

EXPLAIN (ANALYZE, COSTS OFF)
SELECT id, student_id, amount FROM perf_payments
WHERE status = 'pending' AND amount > 14000 ORDER BY amount DESC;

EXPLAIN (ANALYZE, COSTS OFF)
SELECT * FROM perf_payments WHERE lower(payer_email) = 'payer777@mail.kg';

-- Уникальный индекс: поиск чека + защита от дубля
EXPLAIN (ANALYZE, COSTS OFF)
SELECT * FROM perf_payments WHERE receipt_no = 'R-0150000';

-- =====================================================================
-- Когда индекс НЕ ускоряет запрос
-- =====================================================================
-- 1) низкая селективность: ~25% строк -> планировщик выбирает Seq Scan
EXPLAIN (ANALYZE, COSTS OFF)
SELECT COUNT(*) FROM perf_payments WHERE method = 'cash';
-- 2) функция над колонкой без индекса по выражению -> индекс по student_id не используется
EXPLAIN (ANALYZE, COSTS OFF)
SELECT * FROM perf_payments WHERE student_id + 0 = 12345;
-- 3) LIKE с ведущим '%' -> B-tree не применим
EXPLAIN (ANALYZE, COSTS OFF)
SELECT * FROM perf_payments WHERE payer_email LIKE '%777@Mail.KG';

-- Типы соединений: Nested Loop / Hash Join / Merge Join
EXPLAIN (COSTS OFF)
SELECT s.full_name, e.status FROM students s JOIN enrollments e ON e.student_id = s.student_id
WHERE s.student_id = 10;                                                     -- Nested Loop
EXPLAIN (COSTS OFF)
SELECT b.name, SUM(p.amount) FROM perf_payments p JOIN branches b ON b.branch_id = p.branch_id
GROUP BY b.name;                                                             -- Hash Join
SET enable_hashjoin = off;
EXPLAIN (COSTS OFF)
SELECT p.id, q.id FROM perf_payments p JOIN perf_payments q ON q.receipt_no = p.receipt_no
WHERE p.id < 1000;                                                           -- Merge Join / NL
RESET enable_hashjoin;
