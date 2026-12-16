package com.example.demo.service;

import com.example.demo.domain.Payment;
import com.example.demo.exception.NotFoundException;
import com.example.demo.repository.PaymentRepository;
import com.example.demo.dto.EnrollmentRequest;
import com.example.demo.dto.PageResult;
import com.example.demo.dto.PaymentRequest;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

import static com.example.demo.service.Db.params;

/** Оплаты и записи на курсы. Запись выполняется хранимой процедурой sp_enroll_student. */
@Service
public class PaymentService {

    private final Db db;
    private final PaymentRepository payments;

    public PaymentService(Db db, PaymentRepository payments) {
        this.db = db;
        this.payments = payments;
    }

    public PageResult<Map<String, Object>> search(String status, String method, Integer branchId,
                                                  LocalDate from, LocalDate to, String q, int page, int size) {
        StringBuilder where = new StringBuilder(" WHERE 1 = 1");
        MapSqlParameterSource p = params();
        if (status != null && !status.isBlank()) {
            where.append(" AND p.status = :status");
            p.addValue("status", status);
        }
        if (method != null && !method.isBlank()) {
            where.append(" AND p.method = :method");
            p.addValue("method", method);
        }
        if (branchId != null) {
            where.append(" AND g.branch_id = :branchId");
            p.addValue("branchId", branchId);
        }
        if (from != null) {
            where.append(" AND p.paid_at >= :from");
            p.addValue("from", from);
        }
        if (to != null) {
            where.append(" AND p.paid_at < CAST(:to AS date) + 1");
            p.addValue("to", to);
        }
        if (q != null && !q.isBlank()) {
            where.append(" AND (lower(s.full_name) LIKE :q OR g.code ILIKE :q)");
            p.addValue("q", "%" + q.trim().toLowerCase() + "%");
        }
        String fromSql = """
                 FROM payments p
                 JOIN enrollments e ON e.enrollment_id = p.enrollment_id
                 JOIN students s ON s.student_id = e.student_id
                 JOIN study_groups g ON g.group_id = e.group_id
                 JOIN branches b ON b.branch_id = g.branch_id
                 LEFT JOIN employees op ON op.employee_id = p.received_by
                """;
        size = Math.min(Math.max(size, 1), 100);
        page = Math.max(page, 0);
        p.addValue("limit", size).addValue("offset", page * size);
        Map<String, Object> totals = db.one("SELECT COUNT(*) AS cnt, COALESCE(SUM(p.amount), 0) AS amount"
                + fromSql + where, p);
        List<Map<String, Object>> items = db.list("""
                SELECT p.payment_id, p.paid_at, p.amount, p.method, p.status, p.note,
                       e.enrollment_id, s.student_id, s.full_name AS student, g.code AS group_code,
                       b.name AS branch, op.full_name AS operator
                """ + fromSql + where + " ORDER BY p.paid_at DESC, p.payment_id DESC LIMIT :limit OFFSET :offset", p);
        long total = ((Number) totals.get("cnt")).longValue();
        return new PageResult<>(items, total, page, size);
    }

    /** Доля способов оплаты в выручке (оконная функция SUM() OVER ()). */
    public Map<String, Object> methodsShare() {
        return Map.of("methods", db.list("""
                SELECT method, COUNT(*) AS cnt, SUM(amount) AS amount,
                       ROUND(100.0 * SUM(amount) / SUM(SUM(amount)) OVER (), 1) AS pct
                FROM payments WHERE status = 'paid' GROUP BY method ORDER BY amount DESC
                """));
    }

    @Transactional
    public Map<String, Object> create(PaymentRequest r) {
        Integer exists = db.value("SELECT COUNT(*) FROM enrollments WHERE enrollment_id = :id",
                params().addValue("id", r.enrollmentId()), Integer.class);
        if (exists == 0) {
            throw new NotFoundException("Запись на курс " + r.enrollmentId() + " не найдена");
        }
        Integer id = db.value("""
                INSERT INTO payments (enrollment_id, amount, method, status, received_by, note)
                VALUES (:enrollmentId, :amount, :method, COALESCE(:status, 'paid'), :receivedBy, :note)
                RETURNING payment_id
                """, params().addValue("enrollmentId", r.enrollmentId()).addValue("amount", r.amount())
                .addValue("method", r.method()).addValue("status", r.status())
                .addValue("receivedBy", r.receivedBy()).addValue("note", r.note()), Integer.class);
        return get(id);
    }

    public Map<String, Object> get(int id) {
        Map<String, Object> row = db.one("SELECT * FROM payments WHERE payment_id = :id", params().addValue("id", id));
        if (row == null) {
            throw new NotFoundException("Оплата " + id + " не найдена");
        }
        return row;
    }

    /** Возврат оплаты: правило перехода статуса — в Payment.refund(). */
    @Transactional
    public Map<String, Object> refund(int id) {
        Payment payment = load(id);
        payment.refund();
        payments.save(payment);
        return get(id);
    }

    /** Подтверждение онлайн-оплаты из личного кабинета: Payment.confirm() (только PENDING). */
    @Transactional
    public Map<String, Object> confirm(int id) {
        Payment payment = load(id);
        payment.confirm();
        payments.save(payment);
        return get(id);
    }

    /** Удаление. Триггер t_payment_bd запрещает удалять проведённые оплаты. */
    @Transactional
    public void delete(int id) {
        if (!payments.deleteById(id)) {
            throw new NotFoundException("Оплата " + id + " не найдена");
        }
    }

    private Payment load(int id) {
        return payments.findById(id).orElseThrow(() -> new NotFoundException("Оплата " + id + " не найдена"));
    }

    /** Запись на курс + первая оплата одной транзакцией (CALL sp_enroll_student). */
    @Transactional
    public Map<String, Object> enroll(EnrollmentRequest r) {
        Integer enrollmentId = db.value(
                "CALL sp_enroll_student(:s, :g, :d, :amount, CAST(:method AS varchar), CAST(:op AS int), NULL)",
                params().addValue("s", r.studentId()).addValue("g", r.groupId()).addValue("d", r.discountPct())
                        .addValue("amount", r.firstPayment()).addValue("method", r.method())
                        .addValue("op", r.operatorId()), Integer.class);
        return db.one("""
                SELECT e.*, g.code, c.title AS course, s.full_name AS student
                FROM enrollments e JOIN study_groups g ON g.group_id = e.group_id
                JOIN courses c ON c.course_id = g.course_id JOIN students s ON s.student_id = e.student_id
                WHERE e.enrollment_id = :id
                """, params().addValue("id", enrollmentId));
    }

    /** Смена статуса записи (active / completed / dropped). Триггер BEFORE UPDATE обновляет updated_at. */
    @Transactional
    public Map<String, Object> changeEnrollmentStatus(int id, String status) {
        if (!List.of("active", "completed", "dropped").contains(status)) {
            throw new IllegalArgumentException("Недопустимый статус записи: " + status);
        }
        int rows = db.update("UPDATE enrollments SET status = :st WHERE enrollment_id = :id",
                params().addValue("st", status).addValue("id", id));
        if (rows == 0) {
            throw new NotFoundException("Запись " + id + " не найдена");
        }
        return db.one("SELECT * FROM enrollments WHERE enrollment_id = :id", params().addValue("id", id));
    }
}
