package com.example.demo.repository.jdbc;

import com.example.demo.domain.Gender;
import com.example.demo.domain.MockTestResult;
import com.example.demo.domain.Student;
import com.example.demo.repository.StudentRepository;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

/** Реализация StudentRepository на NamedParameterJdbcTemplate. */
@Repository
public class JdbcStudentRepository implements StudentRepository {

    private static final String SELECT = """
            SELECT s.*, c.name AS city_name
            FROM students s LEFT JOIN cities c ON c.city_id = s.city_id
            """;

    /** Строка таблицы -> объект Student. */
    private static final RowMapper<Student> MAPPER = (rs, n) -> {
        Student s = new Student();
        s.setId(rs.getInt("student_id"));
        s.setFullName(rs.getString("full_name"));
        s.setPhone(rs.getString("phone"));
        s.setEmail(rs.getString("email"));
        int cityId = rs.getInt("city_id");
        s.setCityId(rs.wasNull() ? null : cityId);
        s.setCityName(rs.getString("city_name"));
        s.setBirthDate(rs.getObject("birth_date", LocalDate.class));
        s.setGender(Gender.valueOf(rs.getString("gender")));
        s.setSchool(rs.getString("school"));
        s.setGrade(rs.getInt("grade"));
        s.setTargetScore(rs.getInt("target_score"));
        s.setRegisteredAt(rs.getObject("registered_at", LocalDateTime.class).withNano(0));
        return s;
    };

    private final NamedParameterJdbcTemplate jdbc;

    public JdbcStudentRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @Override
    public Optional<Student> findById(Integer id) {
        return jdbc.query(SELECT + " WHERE s.student_id = :id", new MapSqlParameterSource("id", id), MAPPER)
                .stream().findFirst();
    }

    @Override
    public Optional<Student> findByPhone(String phone) {
        // сравниваем только цифры: "+996 700 123456" == "996700123456"
        return jdbc.query(SELECT + " WHERE regexp_replace(s.phone, '\\D', '', 'g') = regexp_replace(:phone, '\\D', '', 'g')",
                new MapSqlParameterSource("phone", phone), MAPPER).stream().findFirst();
    }

    @Override
    public List<Student> findAll() {
        return jdbc.query(SELECT + " ORDER BY s.full_name", MAPPER);
    }

    @Override
    public Student save(Student s) {
        MapSqlParameterSource p = new MapSqlParameterSource()
                .addValue("cityId", s.getCityId())
                .addValue("fullName", s.getFullName())
                .addValue("birthDate", s.getBirthDate())
                .addValue("gender", s.getGender().name())
                .addValue("phone", s.getPhone())
                .addValue("email", s.getEmail())
                .addValue("school", s.getSchool())
                .addValue("grade", s.getGrade())
                .addValue("targetScore", s.getTargetScore());
        if (s.isNew()) {
            Integer id = jdbc.queryForObject("""
                    INSERT INTO students (city_id, full_name, birth_date, gender, phone, email, school, grade, target_score)
                    VALUES (:cityId, :fullName, :birthDate, :gender, :phone, :email, :school, :grade, :targetScore)
                    RETURNING student_id
                    """, p, Integer.class);
            s.setId(id);
        } else {
            jdbc.update("""
                    UPDATE students SET city_id = :cityId, full_name = :fullName, birth_date = :birthDate,
                           gender = :gender, phone = :phone, email = :email, school = :school,
                           grade = :grade, target_score = :targetScore
                    WHERE student_id = :id
                    """, p.addValue("id", s.getId()));
        }
        return findById(s.getId()).orElseThrow();
    }

    /** Удаление. Триггер t_student_bd запрещает удалять ученика с финансовой историей. */
    @Override
    public boolean deleteById(Integer id) {
        MapSqlParameterSource p = new MapSqlParameterSource("id", id);
        // записи без оплат удаляются вместе с учеником (в enrollments стоит ON DELETE RESTRICT)
        jdbc.update("DELETE FROM attendance WHERE enrollment_id IN (SELECT enrollment_id FROM enrollments WHERE student_id = :id)", p);
        jdbc.update("""
                DELETE FROM enrollments e WHERE e.student_id = :id
                  AND NOT EXISTS (SELECT 1 FROM payments p WHERE p.enrollment_id = e.enrollment_id)
                """, p);
        return jdbc.update("DELETE FROM students WHERE student_id = :id", p) > 0;
    }

    @Override
    public long count() {
        return jdbc.getJdbcTemplate().queryForObject("SELECT COUNT(*) FROM students", Long.class);
    }

    @Override
    public List<MockTestResult> findMockResults(int studentId) {
        return jdbc.query("""
                SELECT t.test_id, t.title, t.test_date,
                       SUM(r.score) AS score, SUM(s.max_score) AS max_score,
                       string_agg(s.name || ': ' || r.score || '/' || s.max_score, ', ' ORDER BY s.subject_id) AS details
                FROM test_results r
                JOIN mock_tests t ON t.test_id = r.test_id
                JOIN subjects s ON s.subject_id = r.subject_id
                WHERE r.student_id = :id
                GROUP BY t.test_id
                ORDER BY t.test_date
                """, new MapSqlParameterSource("id", studentId),
                (rs, n) -> new MockTestResult(rs.getInt("test_id"), rs.getString("title"),
                        rs.getObject("test_date", LocalDate.class), rs.getInt("score"),
                        rs.getInt("max_score"), rs.getString("details")));
    }
}
