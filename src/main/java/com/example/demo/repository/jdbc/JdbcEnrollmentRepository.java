package com.example.demo.repository.jdbc;

import com.example.demo.domain.Enrollment;
import com.example.demo.domain.EnrollmentStatus;
import com.example.demo.domain.Payment;
import com.example.demo.domain.Student;
import com.example.demo.repository.EnrollmentRepository;
import com.example.demo.repository.PaymentRepository;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;

/**
 * Записи на курсы. Каждая загруженная запись содержит группу (с курсом и филиалом)
 * и список своих оплат — связь 1:N собирается здесь из двух запросов.
 */
@Repository
public class JdbcEnrollmentRepository implements EnrollmentRepository {

    private static final String SELECT = """
            SELECT e.enrollment_id, e.student_id, e.enrolled_on, e.status AS enrollment_status,
                   e.discount_pct, e.final_price, gv.*
            FROM enrollments e
            JOIN (%s) gv ON gv.group_id = e.group_id
            """.formatted(GroupSql.SELECT);

    private final NamedParameterJdbcTemplate jdbc;
    private final PaymentRepository payments;

    public JdbcEnrollmentRepository(NamedParameterJdbcTemplate jdbc, PaymentRepository payments) {
        this.jdbc = jdbc;
        this.payments = payments;
    }

    @Override
    public Optional<Enrollment> findById(Integer id) {
        return query(SELECT + " WHERE e.enrollment_id = :id", new MapSqlParameterSource("id", id))
                .stream().findFirst();
    }

    @Override
    public List<Enrollment> findByStudentId(int studentId) {
        return query(SELECT + " WHERE e.student_id = :id ORDER BY gv.start_date DESC",
                new MapSqlParameterSource("id", studentId));
    }

    @Override
    public List<Enrollment> findAll() {
        return query(SELECT + " ORDER BY e.enrollment_id", new MapSqlParameterSource());
    }

    private List<Enrollment> query(String sql, MapSqlParameterSource params) {
        List<Enrollment> list = jdbc.query(sql, params, (rs, n) -> {
            Enrollment e = new Enrollment();
            e.setId(rs.getInt("enrollment_id"));
            Student s = new Student();
            s.setId(rs.getInt("student_id"));
            e.setStudent(s);
            e.setGroup(GroupSql.map(rs));
            e.setEnrolledOn(rs.getObject("enrolled_on", LocalDate.class));
            e.setStatus(EnrollmentStatus.fromCode(rs.getString("enrollment_status")));
            e.setDiscountPct(rs.getInt("discount_pct"));
            e.setFinalPrice(rs.getBigDecimal("final_price"));
            return e;
        });
        for (Enrollment e : list) {
            for (Payment p : payments.findByEnrollmentId(e.getId())) {
                e.addPayment(p);
            }
        }
        return list;
    }

    @Override
    public Enrollment save(Enrollment e) {
        MapSqlParameterSource p = new MapSqlParameterSource()
                .addValue("studentId", e.getStudent().getId())
                .addValue("groupId", e.getGroup().getId())
                .addValue("status", e.getStatus().getCode())
                .addValue("discount", e.getDiscountPct())
                .addValue("price", e.getFinalPrice())
                .addValue("enrolledOn", e.getEnrolledOn());
        if (e.isNew()) {
            // триггер t_enrollment_bi ещё раз проверит статус группы и свободные места
            Integer id = jdbc.queryForObject("""
                    INSERT INTO enrollments (student_id, group_id, status, discount_pct, final_price)
                    VALUES (:studentId, :groupId, :status, :discount, :price)
                    RETURNING enrollment_id
                    """, p, Integer.class);
            e.setId(id);
        } else {
            jdbc.update("""
                    UPDATE enrollments SET status = :status, discount_pct = :discount, final_price = :price,
                           enrolled_on = :enrolledOn
                    WHERE enrollment_id = :id
                    """, p.addValue("id", e.getId()));
        }
        return findById(e.getId()).orElseThrow();
    }

    @Override
    public boolean deleteById(Integer id) {
        return jdbc.update("DELETE FROM enrollments WHERE enrollment_id = :id", new MapSqlParameterSource("id", id)) > 0;
    }

    @Override
    public long count() {
        return jdbc.getJdbcTemplate().queryForObject("SELECT COUNT(*) FROM enrollments", Long.class);
    }
}
