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

-- Проверка представлений
SELECT * FROM v_student_overview ORDER BY total_paid DESC LIMIT 5;
SELECT * FROM v_subject_stats ORDER BY subject_id;
SELECT * FROM v_branch_finance WHERE month = DATE '2026-10-01' ORDER BY revenue DESC NULLS LAST;
SELECT * FROM v_recent_activity ORDER BY last_lesson DESC LIMIT 10;
SELECT * FROM v_students_public LIMIT 5;
