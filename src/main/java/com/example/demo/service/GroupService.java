package com.example.demo.service;

import com.example.demo.exception.NotFoundException;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static com.example.demo.service.Db.params;

/** Учебные группы: список, карточка группы, проверка записи, смена статуса. */
@Service
public class GroupService {

    private static final Set<String> STATUSES = Set.of("planned", "active", "finished", "cancelled");
    private final Db db;

    public GroupService(Db db) {
        this.db = db;
    }

    public List<Map<String, Object>> list(String status, Integer branchId, Integer subjectId) {
        return query(status, branchId, subjectId, null);
    }

    private List<Map<String, Object>> query(String status, Integer branchId, Integer subjectId, Integer groupId) {
        StringBuilder where = new StringBuilder(" WHERE 1 = 1");
        MapSqlParameterSource p = params();
        if (groupId != null) {
            where.append(" AND g.group_id = :groupId");
            p.addValue("groupId", groupId);
        }
        if (status != null && !status.isBlank()) {
            where.append(" AND g.status = :status");
            p.addValue("status", status);
        }
        if (branchId != null) {
            where.append(" AND g.branch_id = :branchId");
            p.addValue("branchId", branchId);
        }
        if (subjectId != null) {
            where.append(" AND c.subject_id = :subjectId");
            p.addValue("subjectId", subjectId);
        }
        return db.list("""
                SELECT g.group_id, g.code, g.status, g.start_date, g.end_date, g.max_students,
                       c.course_id, c.title AS course, c.level, c.price, s.name AS subject, s.code AS subject_code,
                       b.branch_id, b.name AS branch, t.full_name AS teacher, cr.room_number,
                       (SELECT COUNT(*) FROM enrollments e WHERE e.group_id = g.group_id AND e.status <> 'dropped') AS students,
                       (SELECT COUNT(*) FROM lessons l WHERE l.group_id = g.group_id) AS lessons
                FROM study_groups g
                JOIN courses c ON c.course_id = g.course_id
                JOIN subjects s ON s.subject_id = c.subject_id
                JOIN branches b ON b.branch_id = g.branch_id
                LEFT JOIN employees t ON t.employee_id = g.teacher_id
                LEFT JOIN classrooms cr ON cr.classroom_id = g.classroom_id
                """ + where + """
                 ORDER BY CASE g.status WHEN 'active' THEN 0 WHEN 'planned' THEN 1 WHEN 'finished' THEN 2 ELSE 3 END,
                          g.start_date DESC
                """, p);
    }

    /** Карточка группы: ученики (с оплатой и посещаемостью) и занятия. */
    public Map<String, Object> details(int id) {
        MapSqlParameterSource p = params().addValue("id", id);
        List<Map<String, Object>> found = query(null, null, null, id);
        if (found.isEmpty()) {
            throw new NotFoundException("Группа с id " + id + " не найдена");
        }
        Map<String, Object> result = new LinkedHashMap<>(found.get(0));
        result.put("students", db.list("""
                SELECT e.enrollment_id, s.student_id, s.full_name, s.phone, e.status, e.enrolled_on,
                       e.discount_pct, e.final_price,
                       COALESCE((SELECT SUM(amount) FROM payments p
                                 WHERE p.enrollment_id = e.enrollment_id AND p.status = 'paid'), 0) AS paid,
                       (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE a.status IN ('present','late'))
                               / NULLIF(COUNT(*), 0), 1)
                          FROM attendance a WHERE a.enrollment_id = e.enrollment_id) AS attendance_pct
                FROM enrollments e JOIN students s ON s.student_id = e.student_id
                WHERE e.group_id = :id
                ORDER BY e.status, s.full_name
                """, p));
        result.put("lessonsList", db.list("""
                SELECT l.lesson_id, l.lesson_date, l.topic, l.duration_min,
                       COUNT(a.*) FILTER (WHERE a.status = 'present') AS present,
                       COUNT(a.*) FILTER (WHERE a.status = 'late')    AS late,
                       COUNT(a.*) FILTER (WHERE a.status IN ('absent','excused')) AS absent
                FROM lessons l LEFT JOIN attendance a ON a.lesson_id = l.lesson_id
                WHERE l.group_id = :id
                GROUP BY l.lesson_id
                ORDER BY l.lesson_date DESC
                """, p));
        return result;
    }

    /** Проверка бизнес-правила функцией БД fn_check_enrollment. */
    public Map<String, Object> checkEnrollment(int groupId, int studentId) {
        String result = db.value("SELECT fn_check_enrollment(:s, :g)",
                params().addValue("s", studentId).addValue("g", groupId), String.class);
        return Map.of("allowed", "OK".equals(result), "message", result);
    }

    /** Смена статуса. При отмене группы триггер t_group_cancelled снимает учеников и делает возвраты. */
    @Transactional
    public Map<String, Object> changeStatus(int id, String status) {
        if (!STATUSES.contains(status)) {
            throw new IllegalArgumentException("Недопустимый статус группы: " + status);
        }
        int rows = db.update("UPDATE study_groups SET status = :status WHERE group_id = :id",
                params().addValue("status", status).addValue("id", id));
        if (rows == 0) {
            throw new NotFoundException("Группа с id " + id + " не найдена");
        }
        return details(id);
    }
}
