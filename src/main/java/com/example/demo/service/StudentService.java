package com.example.demo.service;

import com.example.demo.domain.Student;
import com.example.demo.exception.BusinessException;
import com.example.demo.exception.NotFoundException;
import com.example.demo.repository.StudentRepository;
import com.example.demo.dto.PageResult;
import com.example.demo.dto.StudentRequest;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static com.example.demo.service.Db.params;

/**
 * Абитуриенты в админ-панели.
 * Чтение (поиск, карточка) — отчётные запросы к представлению v_student_overview через Db;
 * запись (добавить, изменить, удалить) — через доменную сущность Student и StudentRepository.
 */
@Service
public class StudentService {

    private final Db db;
    private final StudentRepository students;

    public StudentService(Db db, StudentRepository students) {
        this.db = db;
        this.students = students;
    }

    /** Поиск по представлению v_student_overview с фильтрами и пагинацией. */
    public PageResult<Map<String, Object>> search(String q, Integer grade, String city, String sort, int page, int size) {
        StringBuilder where = new StringBuilder(" WHERE 1 = 1");
        MapSqlParameterSource p = params();
        if (q != null && !q.isBlank()) {
            where.append(" AND (lower(full_name) LIKE :q OR phone LIKE :q OR lower(school) LIKE :q)");
            p.addValue("q", "%" + q.trim().toLowerCase() + "%");
        }
        if (grade != null) {
            where.append(" AND grade = :grade");
            p.addValue("grade", grade);
        }
        if (city != null && !city.isBlank()) {
            where.append(" AND city = :city");
            p.addValue("city", city);
        }
        // сортировка только по белому списку колонок (защита от SQL-инъекции)
        String order = switch (sort == null ? "" : sort) {
            case "paid" -> "total_paid DESC";
            case "ort" -> "ort_score DESC NULLS LAST";
            case "new" -> "registered_at DESC";
            default -> "full_name";
        };
        size = Math.min(Math.max(size, 1), 100);
        page = Math.max(page, 0);
        p.addValue("limit", size).addValue("offset", page * size);

        long total = db.value("SELECT COUNT(*) FROM v_student_overview" + where, p, Long.class);
        List<Map<String, Object>> items = db.list(
                "SELECT * FROM v_student_overview" + where + " ORDER BY " + order + ", student_id LIMIT :limit OFFSET :offset", p);
        return new PageResult<>(items, total, page, size);
    }

    /** Полная карточка ученика: данные, курсы, оплаты, пробные тесты, родители, баланс (функция БД). */
    public Map<String, Object> details(int id) {
        MapSqlParameterSource p = params().addValue("id", id);
        Map<String, Object> student = db.one("""
                SELECT s.*, c.name AS city, o.main_score AS ort_score, o.exam_year AS ort_year,
                       o.certificate_no, o.grant_received, fn_student_balance(s.student_id) AS balance
                FROM students s
                LEFT JOIN cities c ON c.city_id = s.city_id
                LEFT JOIN ort_results o ON o.student_id = s.student_id
                WHERE s.student_id = :id
                """, p);
        if (student == null) {
            throw new NotFoundException("Ученик с id " + id + " не найден");
        }
        Map<String, Object> result = new LinkedHashMap<>(student);
        result.put("enrollments", db.list("""
                SELECT e.enrollment_id, e.status, e.enrolled_on, e.discount_pct, e.final_price,
                       g.group_id, g.code, g.status AS group_status, g.start_date, g.end_date,
                       c.title AS course, b.name AS branch, t.full_name AS teacher,
                       COALESCE((SELECT SUM(amount) FROM payments p
                                 WHERE p.enrollment_id = e.enrollment_id AND p.status = 'paid'), 0) AS paid,
                       (SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE a.status IN ('present','late'))
                               / NULLIF(COUNT(*), 0), 1)
                          FROM attendance a WHERE a.enrollment_id = e.enrollment_id) AS attendance_pct
                FROM enrollments e
                JOIN study_groups g ON g.group_id = e.group_id
                JOIN courses c ON c.course_id = g.course_id
                JOIN branches b ON b.branch_id = g.branch_id
                LEFT JOIN employees t ON t.employee_id = g.teacher_id
                WHERE e.student_id = :id
                ORDER BY g.start_date DESC
                """, p));
        result.put("payments", db.list("""
                SELECT p.payment_id, p.enrollment_id, p.amount, p.paid_at, p.method, p.status, p.note, g.code
                FROM payments p
                JOIN enrollments e ON e.enrollment_id = p.enrollment_id
                JOIN study_groups g ON g.group_id = e.group_id
                WHERE e.student_id = :id
                ORDER BY p.paid_at DESC
                """, p));
        result.put("mockTests", db.list("""
                SELECT t.test_id, t.title, t.test_date, t.test_type,
                       SUM(r.score) AS total, SUM(s.max_score) AS max_total,
                       string_agg(s.code || ':' || r.score || '/' || s.max_score, '  ' ORDER BY s.subject_id) AS details
                FROM test_results r
                JOIN mock_tests t ON t.test_id = r.test_id
                JOIN subjects s ON s.subject_id = r.subject_id
                WHERE r.student_id = :id
                GROUP BY t.test_id
                ORDER BY t.test_date
                """, p));
        result.put("parents", db.list("""
                SELECT pa.parent_id, pa.full_name, pa.phone, pa.occupation, sp.relation, sp.is_primary
                FROM student_parents sp JOIN parents pa ON pa.parent_id = sp.parent_id
                WHERE sp.student_id = :id ORDER BY sp.is_primary DESC
                """, p));
        return result;
    }

    /** Добавление: запрос -> сущность Student -> репозиторий. */
    @Transactional
    public Map<String, Object> create(StudentRequest r) {
        if (students.findByPhone(r.phone()).isPresent()) {
            throw new BusinessException("Телефон " + r.phone() + " уже есть в базе");
        }
        Student saved = students.save(r.applyTo(new Student()));
        return details(saved.getId());
    }

    @Transactional
    public Map<String, Object> update(int id, StudentRequest r) {
        Student s = students.findById(id).orElseThrow(() -> new NotFoundException("Ученик с id " + id + " не найден"));
        students.save(r.applyTo(s));
        return details(id);
    }

    /** Удаление. Триггер t_student_bd запрещает удалять ученика с финансовой историей. */
    @Transactional
    public void delete(int id) {
        if (!students.deleteById(id)) {
            throw new NotFoundException("Ученик с id " + id + " не найден");
        }
    }
}
