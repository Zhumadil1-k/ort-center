-- =====================================================================
-- 04_basic_queries.sql — запросы 1–25
-- =====================================================================

-- ---------------- 1–5: SELECT, WHERE, DISTINCT, ORDER BY ----------------

-- Q1. Активные филиалы сети, отсортированные по вместимости (по убыванию)
SELECT branch_id, name, address, capacity
FROM branches
WHERE is_active
ORDER BY capacity DESC;

-- Q2. Ученики-выпускники (11 класс) с целевым баллом ОРТ от 200
SELECT student_id, full_name, school, target_score
FROM students
WHERE grade = 11 AND target_score >= 200
ORDER BY target_score DESC, full_name
LIMIT 15;

-- Q3. Список уникальных школ, из которых пришли ученики (первые 15 по алфавиту)
SELECT DISTINCT school
FROM students
ORDER BY school
LIMIT 15;

-- Q4. Преподаватели с зарплатой выше 80 000 сом
SELECT employee_id, full_name, salary, hire_date
FROM employees
WHERE position = 'teacher' AND salary > 80000
ORDER BY salary DESC;

-- Q5. Курсы уровня "premium", упорядоченные по цене
SELECT course_id, title, duration_weeks, price
FROM courses
WHERE level = 'premium'
ORDER BY price DESC;

-- ---------------- 6–10: INSERT, UPDATE, DELETE ----------------

-- Q6. INSERT: регистрация нового абитуриента
INSERT INTO students (city_id, full_name, birth_date, gender, phone, email, school, grade, target_score)
VALUES (1, 'Тестов Демо', DATE '2009-03-14', 'M', '+996 000 000 001', 'demo.q6@gmail.com',
        'СШ №61', 11, 200)
RETURNING student_id, full_name, registered_at;

-- Q7. INSERT ... SELECT: запись нового ученика в ближайшую открытую группу, где есть места
INSERT INTO enrollments (student_id, group_id, enrolled_on, discount_pct, final_price)
SELECT s.student_id, g.group_id, CURRENT_DATE, 10, c.price * 0.9
FROM students s
CROSS JOIN LATERAL (
    SELECT g.group_id, g.course_id FROM study_groups g
    WHERE g.status IN ('planned','active')
      AND (SELECT COUNT(*) FROM enrollments e
           WHERE e.group_id = g.group_id AND e.status <> 'dropped') < g.max_students
    ORDER BY g.start_date DESC LIMIT 1) g
JOIN courses c ON c.course_id = g.course_id
WHERE s.phone = '+996 000 000 001'
RETURNING enrollment_id, student_id, group_id, final_price;

-- Q8. UPDATE: повысить зарплату преподавателям с рейтингом >= 4.8 на 5%
UPDATE employees e
SET salary = round(e.salary * 1.05, -2)
FROM teacher_profiles tp
WHERE tp.employee_id = e.employee_id AND tp.rating >= 4.8
RETURNING e.employee_id, e.full_name, e.salary;

-- Q9. UPDATE: перевести группы, у которых дата окончания прошла, в статус finished
UPDATE study_groups
SET status = 'finished'
WHERE status = 'active' AND end_date < CURRENT_DATE
RETURNING group_id, code, end_date;

-- Q10. DELETE: удалить тестовую запись и тестового ученика (из Q6–Q7)
DELETE FROM enrollments
WHERE student_id = (SELECT student_id FROM students WHERE phone = '+996 000 000 001')
RETURNING enrollment_id;
DELETE FROM students WHERE phone = '+996 000 000 001' RETURNING student_id, full_name;

-- ---------------- 11–15: BETWEEN, IN, LIKE, CASE, COALESCE ----------------

-- Q11. BETWEEN: оплаты за первый квартал 2026 года
SELECT payment_id, enrollment_id, amount, paid_at::date AS paid_on, method
FROM payments
WHERE paid_at BETWEEN TIMESTAMP '2026-01-01' AND TIMESTAMP '2026-03-31 23:59:59'
ORDER BY paid_at
LIMIT 20;

-- Q12. IN: ученики из Оша, Джалал-Абада и Баткена
SELECT s.full_name, c.name AS city, s.grade
FROM students s JOIN cities c ON c.city_id = s.city_id
WHERE c.name IN ('Ош', 'Джалал-Абад', 'Баткен')
ORDER BY c.name, s.full_name
LIMIT 20;

-- Q13. LIKE: ученики гимназий и лицеев, фамилия начинается на "Аса" / "Ниязбек"
SELECT full_name, school
FROM students
WHERE (school LIKE 'Гимназия%' OR school LIKE 'Лицей%')
  AND (full_name LIKE 'Аса%' OR full_name LIKE 'Ниязбек%')
ORDER BY full_name;

-- Q14. CASE: категория результата официального ОРТ
SELECT s.full_name, o.main_score,
       CASE
           WHEN o.main_score >= 200 THEN 'Отлично (грант)'
           WHEN o.main_score >= 150 THEN 'Хорошо'
           WHEN o.main_score >= 110 THEN 'Пороговый балл'
           ELSE 'Ниже порога'
       END AS category
FROM ort_results o JOIN students s ON s.student_id = o.student_id
ORDER BY o.main_score DESC
LIMIT 20;

-- Q15. COALESCE: контакты сотрудников, если нет телефона — "нет телефона"
SELECT full_name, position, COALESCE(phone, 'нет телефона') AS phone, email
FROM employees
ORDER BY phone NULLS FIRST, full_name
LIMIT 15;

-- ---------------- 16–20: COUNT, SUM, AVG, MIN, MAX ----------------

-- Q16. COUNT: количество учеников, записей и оплат
SELECT (SELECT COUNT(*) FROM students)    AS students,
       (SELECT COUNT(*) FROM enrollments) AS enrollments,
       (SELECT COUNT(*) FROM payments)    AS payments,
       (SELECT COUNT(DISTINCT student_id) FROM enrollments) AS students_with_courses;

-- Q17. SUM: общая выручка сети по статусам оплат
SELECT status, SUM(amount) AS total, COUNT(*) AS cnt
FROM payments
GROUP BY status
ORDER BY total DESC;

-- Q18. AVG: средний балл официального ОРТ по годам
SELECT exam_year, ROUND(AVG(main_score), 1) AS avg_score, COUNT(*) AS students
FROM ort_results
GROUP BY exam_year
ORDER BY exam_year;

-- Q19. MIN / MAX: самый дешёвый и самый дорогой активный курс
SELECT MIN(price) AS min_price, MAX(price) AS max_price, ROUND(AVG(price), 2) AS avg_price
FROM courses
WHERE is_active;

-- Q20. MIN/MAX/AVG баллов пробных тестов по предметам
SELECT sub.name, MIN(r.score) AS min_score, MAX(r.score) AS max_score,
       ROUND(AVG(r.score), 1) AS avg_score, sub.max_score
FROM test_results r JOIN subjects sub ON sub.subject_id = r.subject_id
GROUP BY sub.subject_id, sub.name, sub.max_score
ORDER BY sub.subject_id;

-- ---------------- 21–25: GROUP BY, HAVING ----------------

-- Q21. Количество групп по филиалам и статусам
SELECT b.name, g.status, COUNT(*) AS groups
FROM study_groups g JOIN branches b ON b.branch_id = g.branch_id
GROUP BY b.name, g.status
ORDER BY b.name, g.status;

-- Q22. HAVING: филиалы с выручкой более 1 000 000 сом
SELECT b.name, SUM(p.amount) AS revenue
FROM payments p
JOIN enrollments e ON e.enrollment_id = p.enrollment_id
JOIN study_groups g ON g.group_id = e.group_id
JOIN branches b ON b.branch_id = g.branch_id
WHERE p.status = 'paid'
GROUP BY b.name
HAVING SUM(p.amount) > 1000000
ORDER BY revenue DESC;

-- Q23. HAVING: ученики, записанные на 3 и более курса
SELECT s.student_id, s.full_name, COUNT(*) AS courses
FROM enrollments e JOIN students s ON s.student_id = e.student_id
GROUP BY s.student_id, s.full_name
HAVING COUNT(*) >= 3
ORDER BY courses DESC, s.full_name;

-- Q24. Популярность способов оплаты по годам
SELECT EXTRACT(YEAR FROM paid_at)::int AS year, method, COUNT(*) AS cnt, SUM(amount) AS total
FROM payments
GROUP BY 1, method
ORDER BY year, cnt DESC;

-- Q25. (Задание 11) Дублирующиеся записи: однофамильцы-тёзки среди учеников
SELECT full_name, COUNT(*) AS duplicates, string_agg(student_id::text, ', ') AS ids
FROM students
GROUP BY full_name
HAVING COUNT(*) > 1
ORDER BY duplicates DESC, full_name
LIMIT 15;
