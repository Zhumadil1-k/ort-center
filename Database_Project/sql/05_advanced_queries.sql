-- =====================================================================
-- 05_advanced_queries.sql — запросы 26–60
-- (в скобках — номер обязательного задания повышенной сложности)
-- =====================================================================

-- ---------------- 26–35: JOIN ----------------

-- Q26. (Задание 1) JOIN четырёх таблиц: ученик — запись — группа — курс
SELECT s.full_name, g.code, c.title, e.status, e.final_price
FROM students s
JOIN enrollments e  ON e.student_id = s.student_id
JOIN study_groups g ON g.group_id = e.group_id
JOIN courses c      ON c.course_id = g.course_id
WHERE g.status = 'active'
ORDER BY s.full_name
LIMIT 20;

-- Q27. (Задание 2) JOIN шести таблиц: оплата — запись — ученик — группа — филиал — город
SELECT p.payment_id, p.paid_at::date AS paid_on, p.amount, s.full_name,
       g.code, b.name AS branch, ci.name AS city
FROM payments p
JOIN enrollments e  ON e.enrollment_id = p.enrollment_id
JOIN students s     ON s.student_id = e.student_id
JOIN study_groups g ON g.group_id = e.group_id
JOIN branches b     ON b.branch_id = g.branch_id
JOIN cities ci      ON ci.city_id = b.city_id
ORDER BY p.paid_at DESC
LIMIT 20;

-- Q28. LEFT JOIN: все филиалы и количество аудиторий (включая филиалы без аудиторий)
SELECT b.name, COUNT(cr.classroom_id) AS rooms, COALESCE(SUM(cr.seats), 0) AS seats
FROM branches b
LEFT JOIN classrooms cr ON cr.branch_id = b.branch_id
GROUP BY b.branch_id, b.name
ORDER BY rooms DESC;

-- Q29. RIGHT JOIN: все предметы и число преподавателей, которые их ведут
SELECT sub.name, COUNT(ts.employee_id) AS teachers
FROM teacher_subjects ts
RIGHT JOIN subjects sub ON sub.subject_id = ts.subject_id
GROUP BY sub.subject_id, sub.name
ORDER BY teachers DESC;

-- Q30. FULL OUTER JOIN: города и филиалы (город без филиала / филиал без города)
SELECT ci.name AS city, b.name AS branch
FROM cities ci
FULL OUTER JOIN branches b ON b.city_id = ci.city_id
ORDER BY ci.name, b.name;

-- Q31. (Задание 3) Записи без связанных записей: курсы, по которым ещё не открыто ни одной группы
SELECT c.course_id, c.title, c.is_active
FROM courses c
LEFT JOIN study_groups g ON g.course_id = c.course_id
WHERE g.group_id IS NULL;

-- Q32. SELF JOIN: сотрудник и его непосредственный руководитель
SELECT e.full_name AS employee, e.position, m.full_name AS manager, m.position AS manager_position
FROM employees e
LEFT JOIN employees m ON m.employee_id = e.manager_id
ORDER BY m.full_name NULLS FIRST, e.position
LIMIT 20;

-- Q33. JOIN M:N: преподаватели и предметы, которые они ведут
SELECT e.full_name, string_agg(sub.name, ', ' ORDER BY sub.name) AS subjects
FROM employees e
JOIN teacher_subjects ts ON ts.employee_id = e.employee_id
JOIN subjects sub        ON sub.subject_id = ts.subject_id
GROUP BY e.employee_id, e.full_name
ORDER BY e.full_name
LIMIT 20;

-- Q34. JOIN 1:1: преподаватели с профилем (образование, стаж, рейтинг)
SELECT e.full_name, b.name AS branch, tp.education, tp.experience_years, tp.rating
FROM employees e
JOIN teacher_profiles tp ON tp.employee_id = e.employee_id
JOIN branches b ON b.branch_id = e.branch_id
ORDER BY tp.rating DESC
LIMIT 15;

-- Q35. JOIN + агрегат: посещаемость по группам (доля присутствий)
SELECT g.code, COUNT(*) AS marks,
       ROUND(100.0 * COUNT(*) FILTER (WHERE a.status IN ('present','late')) / COUNT(*), 1) AS attendance_pct
FROM attendance a
JOIN lessons l      ON l.lesson_id = a.lesson_id
JOIN study_groups g ON g.group_id = l.group_id
GROUP BY g.group_id, g.code
ORDER BY attendance_pct
LIMIT 15;

-- ---------------- 36–40: подзапросы ----------------

-- Q36. Подзапрос в WHERE: ученики, чей балл ОРТ выше среднего по сети
SELECT s.full_name, o.main_score
FROM ort_results o JOIN students s ON s.student_id = o.student_id
WHERE o.main_score > (SELECT AVG(main_score) FROM ort_results)
ORDER BY o.main_score DESC
LIMIT 15;

-- Q37. (Задания 4, 12) Коррелированный подзапрос: курсы дороже среднего в своей категории (уровне)
SELECT c.title, c.level, c.price,
       (SELECT ROUND(AVG(c2.price), 2) FROM courses c2 WHERE c2.level = c.level) AS avg_in_level
FROM courses c
WHERE c.price > (SELECT AVG(c2.price) FROM courses c2 WHERE c2.level = c.level)
ORDER BY c.level, c.price DESC;

-- Q38. (Задание 5) Второе максимальное значение без LIMIT: вторая по величине зарплата
SELECT MAX(salary) AS second_max_salary
FROM employees
WHERE salary < (SELECT MAX(salary) FROM employees);

-- Q39. (Задание 13) Вложенный подзапрос из трёх уровней:
-- ученики филиалов того города, где находится филиал с наибольшей вместимостью
SELECT DISTINCT s.full_name
FROM students s
WHERE s.student_id IN (
    SELECT e.student_id FROM enrollments e
    WHERE e.group_id IN (
        SELECT g.group_id FROM study_groups g
        WHERE g.branch_id IN (
            SELECT b.branch_id FROM branches b
            WHERE b.city_id = (SELECT city_id FROM branches ORDER BY capacity DESC LIMIT 1))))
ORDER BY s.full_name
LIMIT 15;

-- Q40. (Задание 14) EXISTS и NOT EXISTS:
-- ученики, которые писали пробный ОРТ, но ещё не сдавали официальный ОРТ
SELECT s.student_id, s.full_name, s.grade
FROM students s
WHERE EXISTS (SELECT 1 FROM test_results r WHERE r.student_id = s.student_id)
  AND NOT EXISTS (SELECT 1 FROM ort_results o WHERE o.student_id = s.student_id)
ORDER BY s.full_name
LIMIT 15;

-- ---------------- 41–45: UNION, INTERSECT, EXCEPT ----------------

-- Q41. UNION: единый телефонный справочник (сотрудники + родители)
SELECT full_name, phone, 'сотрудник' AS who FROM employees WHERE phone IS NOT NULL
UNION
SELECT full_name, phone, 'родитель' FROM parents
ORDER BY full_name
LIMIT 20;

-- Q42. UNION ALL: все финансовые события (оплаты и сборы за пробные тесты)
SELECT 'оплата курса' AS kind, paid_at::date AS day, amount FROM payments WHERE status = 'paid'
UNION ALL
SELECT 'пробный тест', t.test_date, t.fee * COUNT(DISTINCT r.student_id)
FROM mock_tests t JOIN test_results r ON r.test_id = t.test_id
GROUP BY t.test_id, t.test_date, t.fee
ORDER BY day DESC
LIMIT 20;

-- Q43. INTERSECT: ученики, записанные и на математику, и на английский
SELECT e.student_id FROM enrollments e
JOIN study_groups g ON g.group_id = e.group_id JOIN courses c ON c.course_id = g.course_id
WHERE c.subject_id = 1
INTERSECT
SELECT e.student_id FROM enrollments e
JOIN study_groups g ON g.group_id = e.group_id JOIN courses c ON c.course_id = g.course_id
WHERE c.subject_id = 9
ORDER BY 1;

-- Q44. EXCEPT: зарегистрированные ученики, которые ни разу не были записаны на курс
SELECT student_id FROM students
EXCEPT
SELECT student_id FROM enrollments
ORDER BY 1;

-- Q45. EXCEPT: преподаватели, не ведущие ни одной группы
SELECT employee_id, full_name FROM employees WHERE position IN ('teacher','methodist')
EXCEPT
SELECT e.employee_id, e.full_name FROM employees e JOIN study_groups g ON g.teacher_id = e.employee_id
ORDER BY 1;

-- ---------------- 46–50: CTE ----------------

-- Q46. (Задание 15) Рекурсивный CTE: иерархия подчинения сотрудников сети
WITH RECURSIVE org AS (
    SELECT employee_id, full_name, position, manager_id, 1 AS lvl, full_name::text AS path
    FROM employees WHERE manager_id IS NULL
    UNION ALL
    SELECT e.employee_id, e.full_name, e.position, e.manager_id, o.lvl + 1,
           o.path || ' → ' || e.full_name
    FROM employees e JOIN org o ON e.manager_id = o.employee_id
)
SELECT lvl, repeat('    ', lvl - 1) || full_name AS employee, position
FROM org
ORDER BY path
LIMIT 25;

-- Q47. CTE: долг учеников — стоимость курса минус оплаченная сумма
WITH paid AS (
    SELECT enrollment_id, SUM(amount) FILTER (WHERE status = 'paid') AS paid
    FROM payments GROUP BY enrollment_id
)
SELECT s.full_name, g.code, e.final_price, COALESCE(p.paid, 0) AS paid,
       e.final_price - COALESCE(p.paid, 0) AS debt
FROM enrollments e
JOIN students s ON s.student_id = e.student_id
JOIN study_groups g ON g.group_id = e.group_id
LEFT JOIN paid p ON p.enrollment_id = e.enrollment_id
WHERE e.status = 'active' AND e.final_price - COALESCE(p.paid, 0) > 0
ORDER BY debt DESC
LIMIT 15;

-- Q48. (Задание 9) CTE: сравнение выручки текущего и предыдущего месяца по филиалам
WITH m AS (
    SELECT g.branch_id, date_trunc('month', p.paid_at)::date AS month, SUM(p.amount) AS revenue
    FROM payments p
    JOIN enrollments e ON e.enrollment_id = p.enrollment_id
    JOIN study_groups g ON g.group_id = e.group_id
    WHERE p.status = 'paid'
    GROUP BY 1, 2
)
SELECT b.name,
       COALESCE(cur.revenue, 0)  AS this_month,
       COALESCE(prev.revenue, 0) AS prev_month,
       COALESCE(cur.revenue, 0) - COALESCE(prev.revenue, 0) AS diff
FROM branches b
LEFT JOIN m cur  ON cur.branch_id = b.branch_id  AND cur.month  = DATE '2026-11-01'
LEFT JOIN m prev ON prev.branch_id = b.branch_id AND prev.month = DATE '2026-10-01'
ORDER BY diff DESC;

-- Q49. Несколько CTE: прогресс ученика между первым и последним пробным ОРТ
WITH totals AS (
    SELECT r.student_id, t.test_id, t.test_date, SUM(r.score) AS total
    FROM test_results r JOIN mock_tests t ON t.test_id = r.test_id
    WHERE t.test_type = 'main'
    GROUP BY r.student_id, t.test_id, t.test_date
), bounds AS (
    SELECT student_id, MIN(test_date) AS first_d, MAX(test_date) AS last_d, COUNT(*) AS tests
    FROM totals GROUP BY student_id HAVING COUNT(*) >= 3
)
SELECT s.full_name, b.tests, f.total AS first_total, l.total AS last_total, l.total - f.total AS progress
FROM bounds b
JOIN totals f ON f.student_id = b.student_id AND f.test_date = b.first_d
JOIN totals l ON l.student_id = b.student_id AND l.test_date = b.last_d
JOIN students s ON s.student_id = b.student_id
ORDER BY progress DESC
LIMIT 15;

-- Q50. CTE: заполняемость групп (записано / мест) для активных групп
WITH fill AS (
    SELECT group_id, COUNT(*) FILTER (WHERE status <> 'dropped') AS students
    FROM enrollments GROUP BY group_id
)
SELECT g.code, b.name AS branch, COALESCE(f.students, 0) AS students, g.max_students,
       ROUND(100.0 * COALESCE(f.students, 0) / g.max_students, 1) AS fill_pct
FROM study_groups g
JOIN branches b ON b.branch_id = g.branch_id
LEFT JOIN fill f ON f.group_id = g.group_id
WHERE g.status IN ('active','planned')
ORDER BY fill_pct DESC;

-- ---------------- 51–60: оконные функции ----------------

-- Q51. (Задание 16) ROW_NUMBER(): нумерация оплат каждого ученика по времени
SELECT * FROM (
    SELECT e.student_id, p.payment_id, p.paid_at::date AS paid_on, p.amount,
           ROW_NUMBER() OVER (PARTITION BY e.student_id ORDER BY p.paid_at) AS payment_no
    FROM payments p JOIN enrollments e ON e.enrollment_id = p.enrollment_id
) t
WHERE student_id <= 5
ORDER BY student_id, payment_no;

-- Q52. (Задание 8) Накопительный итог выручки сети по месяцам 2026 года
SELECT month, revenue,
       SUM(revenue) OVER (ORDER BY month) AS running_total
FROM (
    SELECT date_trunc('month', paid_at)::date AS month, SUM(amount) AS revenue
    FROM payments
    WHERE status = 'paid' AND paid_at >= DATE '2026-01-01'
    GROUP BY 1
) m
ORDER BY month;

-- Q53. (Задание 6) Три лучших ученика по официальному ОРТ в каждом филиале
SELECT branch, full_name, main_score, place
FROM (
    SELECT DISTINCT ON (b.branch_id, s.student_id)
           b.branch_id, b.name AS branch, s.full_name, o.main_score,
           DENSE_RANK() OVER (PARTITION BY b.branch_id ORDER BY o.main_score DESC) AS place
    FROM ort_results o
    JOIN students s ON s.student_id = o.student_id
    JOIN enrollments e ON e.student_id = s.student_id
    JOIN study_groups g ON g.group_id = e.group_id
    JOIN branches b ON b.branch_id = g.branch_id
) t
WHERE place <= 3
ORDER BY branch, place;

-- Q54. (Задание 7) Процентное соотношение выручки по предметам (категориям курсов)
SELECT sub.name, SUM(p.amount) AS revenue,
       ROUND(100.0 * SUM(p.amount) / SUM(SUM(p.amount)) OVER (), 2) AS pct
FROM payments p
JOIN enrollments e ON e.enrollment_id = p.enrollment_id
JOIN study_groups g ON g.group_id = e.group_id
JOIN courses c ON c.course_id = g.course_id
JOIN subjects sub ON sub.subject_id = c.subject_id
WHERE p.status = 'paid'
GROUP BY sub.name
ORDER BY revenue DESC;

-- Q55. (Задание 10) Процент роста / снижения выручки месяц к месяцу
SELECT month, revenue,
       LAG(revenue) OVER (ORDER BY month) AS prev,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 1) AS growth_pct
FROM (
    SELECT date_trunc('month', paid_at)::date AS month, SUM(amount) AS revenue
    FROM payments WHERE status = 'paid'
    GROUP BY 1
) m
ORDER BY month;

-- Q56. (Задание 17) RANK() и DENSE_RANK(): рейтинг преподавателей по числу учеников
SELECT e.full_name, COUNT(en.enrollment_id) AS students,
       RANK()       OVER (ORDER BY COUNT(en.enrollment_id) DESC) AS rnk,
       DENSE_RANK() OVER (ORDER BY COUNT(en.enrollment_id) DESC) AS dense_rnk
FROM employees e
JOIN study_groups g ON g.teacher_id = e.employee_id
LEFT JOIN enrollments en ON en.group_id = g.group_id
GROUP BY e.employee_id, e.full_name
ORDER BY rnk
LIMIT 20;

-- Q57. (Задание 18) LAG() и LEAD(): предыдущий и следующий результат ученика в пробных ОРТ
WITH t AS (
    SELECT r.student_id, mt.test_date, SUM(r.score) AS total
    FROM test_results r JOIN mock_tests mt ON mt.test_id = r.test_id
    WHERE mt.test_type = 'main'
    GROUP BY r.student_id, mt.test_date
)
SELECT student_id, test_date, total,
       LAG(total)  OVER w AS prev_total,
       LEAD(total) OVER w AS next_total,
       total - LAG(total) OVER w AS delta
FROM t
WINDOW w AS (PARTITION BY student_id ORDER BY test_date)
ORDER BY student_id, test_date
LIMIT 25;

-- Q58. (Задание 19) Скользящее среднее выручки за 3 месяца
SELECT month, revenue,
       ROUND(AVG(revenue) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3m
FROM (
    SELECT date_trunc('month', paid_at)::date AS month, SUM(amount) AS revenue
    FROM payments WHERE status = 'paid'
    GROUP BY 1
) m
ORDER BY month;

-- Q59. NTILE() и PERCENT_RANK(): квартили учеников по баллу ОРТ
SELECT s.full_name, o.main_score,
       NTILE(4) OVER (ORDER BY o.main_score DESC) AS quartile,
       ROUND(PERCENT_RANK() OVER (ORDER BY o.main_score)::numeric * 100, 1) AS percentile
FROM ort_results o JOIN students s ON s.student_id = o.student_id
ORDER BY o.main_score DESC
LIMIT 20;

-- Q60. (Задание 20) Аналитический отчёт по филиалам: CTE + JOIN + агрегаты + оконные функции
WITH revenue AS (
    SELECT g.branch_id, SUM(p.amount) AS revenue, COUNT(DISTINCT e.student_id) AS students
    FROM payments p
    JOIN enrollments e ON e.enrollment_id = p.enrollment_id
    JOIN study_groups g ON g.group_id = e.group_id
    WHERE p.status = 'paid'
    GROUP BY g.branch_id
), ort AS (
    SELECT g.branch_id, ROUND(AVG(o.main_score), 1) AS avg_ort,
           COUNT(*) FILTER (WHERE o.grant_received) AS grants
    FROM ort_results o
    JOIN enrollments e ON e.student_id = o.student_id
    JOIN study_groups g ON g.group_id = e.group_id
    GROUP BY g.branch_id
), att AS (
    SELECT g.branch_id,
           ROUND(100.0 * COUNT(*) FILTER (WHERE a.status IN ('present','late')) / COUNT(*), 1) AS attendance
    FROM attendance a
    JOIN lessons l ON l.lesson_id = a.lesson_id
    JOIN study_groups g ON g.group_id = l.group_id
    GROUP BY g.branch_id
)
SELECT b.name AS branch, ci.name AS city, r.students, r.revenue,
       ROUND(r.revenue / NULLIF(r.students, 0), 0) AS revenue_per_student,
       o.avg_ort, o.grants, a.attendance,
       RANK() OVER (ORDER BY r.revenue DESC)  AS revenue_rank,
       RANK() OVER (ORDER BY o.avg_ort DESC)  AS quality_rank,
       ROUND(100.0 * r.revenue / SUM(r.revenue) OVER (), 1) AS share_pct
FROM branches b
JOIN cities ci ON ci.city_id = b.city_id
LEFT JOIN revenue r ON r.branch_id = b.branch_id
LEFT JOIN ort o ON o.branch_id = b.branch_id
LEFT JOIN att a ON a.branch_id = b.branch_id
ORDER BY revenue_rank;
