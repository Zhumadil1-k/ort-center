package com.example.demo.repository.jdbc;

import com.example.demo.domain.Course;
import com.example.demo.repository.CourseRepository;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public class JdbcCourseRepository implements CourseRepository {

    private static final String SELECT = """
            SELECT c.course_id, c.title AS course_title, c.level, c.duration_weeks, c.price, c.is_active,
                   s.subject_id, s.code AS subject_code, s.name AS subject_name, s.test_part, s.max_score
            FROM courses c JOIN subjects s ON s.subject_id = c.subject_id
            """;

    private final NamedParameterJdbcTemplate jdbc;

    public JdbcCourseRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @Override
    public Optional<Course> findById(Integer id) {
        return jdbc.query(SELECT + " WHERE c.course_id = :id", new MapSqlParameterSource("id", id),
                (rs, n) -> GroupSql.mapCourse(rs)).stream().findFirst();
    }

    @Override
    public List<Course> findAll() {
        return jdbc.query(SELECT + " ORDER BY s.subject_id, c.price", (rs, n) -> GroupSql.mapCourse(rs));
    }

    @Override
    public List<Course> findAllActive() {
        return jdbc.query(SELECT + " WHERE c.is_active ORDER BY s.subject_id, c.price", (rs, n) -> GroupSql.mapCourse(rs));
    }

    @Override
    public Course save(Course c) {
        MapSqlParameterSource p = new MapSqlParameterSource()
                .addValue("subjectId", c.getSubject().getId())
                .addValue("title", c.getTitle())
                .addValue("level", c.getLevel().getCode())
                .addValue("weeks", c.getDurationWeeks())
                .addValue("price", c.getPrice())
                .addValue("active", c.isActive());
        if (c.isNew()) {
            Integer id = jdbc.queryForObject("""
                    INSERT INTO courses (subject_id, title, level, duration_weeks, price, is_active)
                    VALUES (:subjectId, :title, :level, :weeks, :price, :active)
                    RETURNING course_id
                    """, p, Integer.class);
            c.setId(id);
        } else {
            jdbc.update("""
                    UPDATE courses SET subject_id = :subjectId, title = :title, level = :level,
                           duration_weeks = :weeks, price = :price, is_active = :active
                    WHERE course_id = :id
                    """, p.addValue("id", c.getId()));
        }
        return findById(c.getId()).orElseThrow();
    }

    @Override
    public boolean deleteById(Integer id) {
        return jdbc.update("DELETE FROM courses WHERE course_id = :id", new MapSqlParameterSource("id", id)) > 0;
    }

    @Override
    public long count() {
        return jdbc.getJdbcTemplate().queryForObject("SELECT COUNT(*) FROM courses", Long.class);
    }
}
