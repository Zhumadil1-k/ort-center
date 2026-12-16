package com.example.demo.service;

import com.example.demo.exception.NotFoundException;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static com.example.demo.service.Db.params;

/**
 * Справочники, филиалы, сотрудники, пробные тесты, отчёты и журнал аудита.
 */
@Service
public class ReferenceService {

    private final Db db;

    public ReferenceService(Db db) {
        this.db = db;
    }

    /** Все справочники для выпадающих списков формы — одним запросом с фронтенда. */
    public Map<String, Object> lookups() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("cities", db.list("SELECT city_id, name, region FROM cities ORDER BY name"));
        m.put("branches", db.list("SELECT branch_id, name, is_active FROM branches ORDER BY branch_id"));
        m.put("subjects", db.list("SELECT subject_id, code, name, test_part, max_score FROM subjects ORDER BY subject_id"));
        m.put("courses", db.list("SELECT course_id, subject_id, title, level, duration_weeks, price, is_active FROM courses ORDER BY subject_id, price"));
        m.put("operators", db.list("""
                SELECT employee_id, full_name, branch_id, position FROM employees
                WHERE position IN ('operator','manager') ORDER BY branch_id, full_name
                """));
        return m;
    }

    /** Филиалы с показателями. */
    public List<Map<String, Object>> branches() {
        return db.list("""
                SELECT b.branch_id, b.name, b.address, b.phone, b.opened_on, b.capacity, b.is_active,
                       c.name AS city, c.region, d.full_name AS director,
                       (SELECT COUNT(*) FROM classrooms cr WHERE cr.branch_id = b.branch_id) AS classrooms,
                       (SELECT COUNT(*) FROM employees e WHERE e.branch_id = b.branch_id) AS employees,
                       (SELECT COUNT(*) FROM study_groups g WHERE g.branch_id = b.branch_id AND g.status = 'active') AS active_groups,
                       (SELECT COUNT(DISTINCT e.student_id) FROM enrollments e
                          JOIN study_groups g ON g.group_id = e.group_id
                         WHERE g.branch_id = b.branch_id AND e.status = 'active') AS active_students
                FROM branches b
                JOIN cities c ON c.city_id = b.city_id
                LEFT JOIN employees d ON d.employee_id = b.director_id
                ORDER BY b.branch_id
                """);
    }

    /** Статистика филиала за период — функция БД fn_branch_stats. */
    public Map<String, Object> branchStats(int id, LocalDate from, LocalDate to) {
        Map<String, Object> stats = db.one("SELECT * FROM fn_branch_stats(:id, :from, :to)",
                params().addValue("id", id).addValue("from", from).addValue("to", to));
        if (stats == null) {
            throw new NotFoundException("Филиал " + id + " не найден");
        }
        Map<String, Object> result = new LinkedHashMap<>(stats);
        result.put("monthly", db.list("""
                SELECT to_char(month, 'YYYY-MM') AS month, revenue, payments_count, new_enrollments
                FROM branch_monthly_stats
                WHERE branch_id = :id AND month BETWEEN date_trunc('month', CAST(:from AS date)) AND :to
                ORDER BY month
                """, params().addValue("id", id).addValue("from", from).addValue("to", to)));
        result.put("staff", db.list("""
                SELECT e.employee_id, e.full_name, e.position, e.hire_date, m.full_name AS manager,
                       tp.rating, tp.experience_years,
                       (SELECT string_agg(s.code, ', ') FROM teacher_subjects ts
                          JOIN subjects s ON s.subject_id = ts.subject_id WHERE ts.employee_id = e.employee_id) AS subjects
                FROM employees e
                LEFT JOIN employees m ON m.employee_id = e.manager_id
                LEFT JOIN teacher_profiles tp ON tp.employee_id = e.employee_id
                WHERE e.branch_id = :id
                ORDER BY CASE e.position WHEN 'director' THEN 0 WHEN 'manager' THEN 1 WHEN 'methodist' THEN 2
                         WHEN 'teacher' THEN 3 ELSE 4 END, e.full_name
                """, params().addValue("id", id)));
        return result;
    }

    /** Иерархия сотрудников (рекурсивный CTE). */
    public List<Map<String, Object>> orgChart() {
        return db.list("""
                WITH RECURSIVE org AS (
                    SELECT employee_id, full_name, position, manager_id, branch_id, 1 AS lvl,
                           ARRAY[employee_id] AS path
                    FROM employees WHERE manager_id IS NULL
                    UNION ALL
                    SELECT e.employee_id, e.full_name, e.position, e.manager_id, e.branch_id, o.lvl + 1, o.path || e.employee_id
                    FROM employees e JOIN org o ON e.manager_id = o.employee_id
                )
                SELECT o.employee_id, o.full_name, o.position, o.manager_id, o.lvl, b.name AS branch
                FROM org o JOIN branches b ON b.branch_id = o.branch_id
                ORDER BY o.path
                """);
    }

    /** Пробные тесты с числом участников и средним процентом. */
    public List<Map<String, Object>> mockTests() {
        return db.list("""
                SELECT t.test_id, t.title, t.test_date, t.test_type, t.fee, b.name AS branch,
                       COUNT(DISTINCT r.student_id) AS participants,
                       ROUND(AVG(100.0 * r.score / s.max_score), 1) AS avg_pct
                FROM mock_tests t
                LEFT JOIN branches b ON b.branch_id = t.branch_id
                LEFT JOIN test_results r ON r.test_id = t.test_id
                LEFT JOIN subjects s ON s.subject_id = r.subject_id
                GROUP BY t.test_id, b.name
                ORDER BY t.test_date DESC
                """);
    }

    /** Рейтинг участников пробного теста (RANK, процент от максимума). */
    public Map<String, Object> mockTestResults(int id) {
        Map<String, Object> test = db.one("SELECT * FROM mock_tests WHERE test_id = :id", params().addValue("id", id));
        if (test == null) {
            throw new NotFoundException("Тест " + id + " не найден");
        }
        Map<String, Object> result = new LinkedHashMap<>(test);
        result.put("bySubject", db.list("""
                SELECT s.code, s.name, s.max_score, ROUND(AVG(r.score), 1) AS avg_score,
                       MIN(r.score) AS min_score, MAX(r.score) AS max, COUNT(*) AS cnt
                FROM test_results r JOIN subjects s ON s.subject_id = r.subject_id
                WHERE r.test_id = :id GROUP BY s.subject_id ORDER BY s.subject_id
                """, params().addValue("id", id)));
        result.put("ranking", db.list("""
                SELECT RANK() OVER (ORDER BY SUM(r.score) DESC) AS place,
                       st.student_id, st.full_name, SUM(r.score) AS total, SUM(s.max_score) AS max_total,
                       ROUND(100.0 * SUM(r.score) / SUM(s.max_score), 1) AS pct,
                       string_agg(s.code || ' ' || r.score, ', ' ORDER BY s.subject_id) AS details
                FROM test_results r
                JOIN students st ON st.student_id = r.student_id
                JOIN subjects s ON s.subject_id = r.subject_id
                WHERE r.test_id = :id
                GROUP BY st.student_id
                ORDER BY place, st.full_name
                """, params().addValue("id", id)));
        return result;
    }

    /** Последние записи журнала аудита (заполняется триггерами). */
    public List<Map<String, Object>> audit(String table, int limit) {
        MapSqlParameterSource p = params().addValue("limit", Math.min(Math.max(limit, 1), 500));
        String where = "";
        if (table != null && !table.isBlank()) {
            where = " WHERE table_name = :table";
            p.addValue("table", table);
        }
        return db.list("SELECT audit_id, table_name, operation, record_id, old_data::text AS old_data, "
                + "new_data::text AS new_data, changed_by, changed_at FROM audit_log" + where
                + " ORDER BY audit_id DESC LIMIT :limit", p);
    }

    /** Пересчёт итогов филиалов — процедура sp_refresh_branch_stats. */
    @Transactional
    public Map<String, Object> refreshStats(LocalDate month) {
        db.update("CALL sp_refresh_branch_stats(CAST(:m AS date))", params().addValue("m", month));
        Long rows = db.value("SELECT COUNT(*) FROM branch_monthly_stats", params(), Long.class);
        return Map.of("message", "Итоги пересчитаны", "rows", rows);
    }
}
