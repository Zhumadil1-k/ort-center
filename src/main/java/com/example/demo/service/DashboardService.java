package com.example.demo.service;

import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

import static com.example.demo.service.Db.params;

/** Аналитика для главной страницы: KPI, выручка по месяцам, предметы, рейтинг филиалов. */
@Service
public class DashboardService {

    private final Db db;

    public DashboardService(Db db) {
        this.db = db;
    }

    /** Ключевые показатели сети. */
    public Map<String, Object> summary() {
        return db.one("""
                SELECT (SELECT COUNT(*) FROM students)                                   AS students,
                       (SELECT COUNT(DISTINCT student_id) FROM enrollments WHERE status = 'active') AS active_students,
                       (SELECT COUNT(*) FROM branches WHERE is_active)                   AS branches,
                       (SELECT COUNT(*) FROM study_groups WHERE status = 'active')        AS active_groups,
                       (SELECT COUNT(*) FROM study_groups WHERE status = 'planned')       AS planned_groups,
                       (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE status = 'paid') AS revenue_total,
                       (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE status = 'paid'
                           AND paid_at >= date_trunc('year', CURRENT_DATE))               AS revenue_year,
                       (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE status = 'pending') AS pending_total,
                       (SELECT ROUND(AVG(main_score), 1) FROM ort_results)                AS avg_ort,
                       (SELECT COUNT(*) FROM ort_results WHERE grant_received)            AS grants,
                       (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE a.status IN ('present','late'))
                               / NULLIF(COUNT(*), 0), 1)
                          FROM attendance a JOIN lessons l ON l.lesson_id = a.lesson_id
                         WHERE l.lesson_date >= CURRENT_DATE - 90)                        AS attendance_90d
                """, params());
    }

    /** Выручка по месяцам с накопительным итогом, скользящим средним и ростом (оконные функции). */
    public List<Map<String, Object>> revenueByMonth() {
        return db.list("""
                SELECT to_char(month, 'YYYY-MM') AS month, revenue, payments,
                       SUM(revenue) OVER (ORDER BY month)                                         AS running_total,
                       ROUND(AVG(revenue) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0) AS moving_avg,
                       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
                             / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 1)                  AS growth_pct
                FROM (SELECT date_trunc('month', paid_at) AS month, SUM(amount) AS revenue, COUNT(*) AS payments
                      FROM payments WHERE status = 'paid' GROUP BY 1) m
                ORDER BY month
                """);
    }

    /** Статистика по предметам — представление v_subject_stats. */
    public List<Map<String, Object>> subjects() {
        return db.list("SELECT * FROM v_subject_stats ORDER BY enrollments DESC");
    }

    /** Аналитический отчёт по филиалам (запрос Q60: CTE + JOIN + агрегаты + оконные функции). */
    public List<Map<String, Object>> branchReport() {
        return db.list("""
                WITH revenue AS (
                    SELECT g.branch_id, SUM(p.amount) AS revenue, COUNT(DISTINCT e.student_id) AS students
                    FROM payments p
                    JOIN enrollments e ON e.enrollment_id = p.enrollment_id
                    JOIN study_groups g ON g.group_id = e.group_id
                    WHERE p.status = 'paid'
                    GROUP BY g.branch_id
                ), ort AS (
                    SELECT g.branch_id, ROUND(AVG(o.main_score), 1) AS avg_ort,
                           COUNT(DISTINCT o.student_id) FILTER (WHERE o.grant_received) AS grants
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
                SELECT b.branch_id, b.name AS branch, ci.name AS city, b.is_active,
                       COALESCE(r.students, 0) AS students, COALESCE(r.revenue, 0) AS revenue,
                       ROUND(r.revenue / NULLIF(r.students, 0), 0) AS revenue_per_student,
                       o.avg_ort, COALESCE(o.grants, 0) AS grants, a.attendance,
                       RANK() OVER (ORDER BY COALESCE(r.revenue, 0) DESC) AS revenue_rank,
                       RANK() OVER (ORDER BY o.avg_ort DESC NULLS LAST)   AS quality_rank,
                       ROUND(100.0 * r.revenue / SUM(r.revenue) OVER (), 1) AS share_pct
                FROM branches b
                JOIN cities ci ON ci.city_id = b.city_id
                LEFT JOIN revenue r ON r.branch_id = b.branch_id
                LEFT JOIN ort o ON o.branch_id = b.branch_id
                LEFT JOIN att a ON a.branch_id = b.branch_id
                ORDER BY revenue_rank
                """);
    }

    /** Лучшие результаты официального ОРТ. */
    public List<Map<String, Object>> topStudents(int limit) {
        return db.list("""
                SELECT s.student_id, s.full_name, s.school, o.main_score, o.exam_year, o.grant_received,
                       DENSE_RANK() OVER (ORDER BY o.main_score DESC) AS place
                FROM ort_results o JOIN students s ON s.student_id = o.student_id
                ORDER BY o.main_score DESC, s.full_name
                LIMIT :limit
                """, params().addValue("limit", Math.min(Math.max(limit, 1), 100)));
    }

    /** Распределение баллов ОРТ по диапазонам (для гистограммы). */
    public List<Map<String, Object>> ortDistribution() {
        return db.list("""
                SELECT (main_score / 20) * 20 AS from_score, (main_score / 20) * 20 + 19 AS to_score, COUNT(*) AS students
                FROM ort_results GROUP BY 1, 2 ORDER BY 1
                """);
    }

    /** Активность групп за 90 дней — представление v_recent_activity. */
    public List<Map<String, Object>> recentActivity() {
        return db.list("SELECT * FROM v_recent_activity ORDER BY last_lesson DESC, code LIMIT 30");
    }
}
