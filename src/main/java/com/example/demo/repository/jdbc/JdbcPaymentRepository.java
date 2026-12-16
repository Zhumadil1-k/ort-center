package com.example.demo.repository.jdbc;

import com.example.demo.domain.Enrollment;
import com.example.demo.domain.Payment;
import com.example.demo.domain.PaymentMethod;
import com.example.demo.domain.PaymentStatus;
import com.example.demo.repository.PaymentRepository;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Repository
public class JdbcPaymentRepository implements PaymentRepository {

    /** Строка payments -> Payment (без загрузки записи; enrollment_id см. mapWithEnrollment). */
    static final RowMapper<Payment> MAPPER = (rs, n) -> {
        Payment p = new Payment();
        p.setId(rs.getInt("payment_id"));
        p.setAmount(rs.getBigDecimal("amount"));
        p.setMethod(PaymentMethod.fromCode(rs.getString("method")));
        p.setStatus(PaymentStatus.fromCode(rs.getString("status")));
        p.setPaidAt(rs.getObject("paid_at", LocalDateTime.class).withNano(0));
        p.setNote(rs.getString("note"));
        return p;
    };

    /** Оплата + «заглушка» записи (только id), чтобы знать, к какой записи она относится. */
    private static final RowMapper<Payment> WITH_ENROLLMENT = (rs, n) -> {
        Payment p = MAPPER.mapRow(rs, n);
        Enrollment e = new Enrollment();
        e.setId(rs.getInt("enrollment_id"));
        e.addPayment(p);
        return p;
    };

    private final NamedParameterJdbcTemplate jdbc;

    public JdbcPaymentRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @Override
    public Optional<Payment> findById(Integer id) {
        return jdbc.query("SELECT * FROM payments WHERE payment_id = :id", new MapSqlParameterSource("id", id), WITH_ENROLLMENT)
                .stream().findFirst();
    }

    @Override
    public List<Payment> findAll() {
        return jdbc.query("SELECT * FROM payments ORDER BY paid_at DESC", WITH_ENROLLMENT);
    }

    @Override
    public List<Payment> findByEnrollmentId(int enrollmentId) {
        return jdbc.query("SELECT * FROM payments WHERE enrollment_id = :id ORDER BY paid_at",
                new MapSqlParameterSource("id", enrollmentId), MAPPER);
    }

    @Override
    public Payment save(Payment p) {
        if (p.isNew()) {
            Integer id = jdbc.queryForObject("""
                    INSERT INTO payments (enrollment_id, amount, method, status, note)
                    VALUES (:enrollmentId, :amount, :method, :status, :note)
                    RETURNING payment_id
                    """, new MapSqlParameterSource()
                    .addValue("enrollmentId", p.getEnrollment().getId())
                    .addValue("amount", p.getAmount())
                    .addValue("method", p.getMethod().getCode())
                    .addValue("status", p.getStatus().getCode())
                    .addValue("note", p.getNote()), Integer.class);
            p.setId(id);
        } else {
            // сумму проведённой оплаты менять нельзя (триггер t_payment_bu), меняем статус и комментарий
            jdbc.update("UPDATE payments SET status = :status, note = :note WHERE payment_id = :id",
                    new MapSqlParameterSource().addValue("status", p.getStatus().getCode())
                            .addValue("note", p.getNote()).addValue("id", p.getId()));
        }
        return findById(p.getId()).orElseThrow();
    }

    /** Триггер t_payment_bd не даст удалить проведённую оплату. */
    @Override
    public boolean deleteById(Integer id) {
        return jdbc.update("DELETE FROM payments WHERE payment_id = :id", new MapSqlParameterSource("id", id)) > 0;
    }

    @Override
    public long count() {
        return jdbc.getJdbcTemplate().queryForObject("SELECT COUNT(*) FROM payments", Long.class);
    }
}
