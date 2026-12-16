package com.example.demo.repository.jdbc;

import com.example.demo.domain.Branch;
import com.example.demo.domain.Course;
import com.example.demo.domain.CourseLevel;
import com.example.demo.domain.GroupStatus;
import com.example.demo.domain.StudyGroup;
import com.example.demo.domain.Subject;
import com.example.demo.domain.Teacher;

import java.sql.ResultSet;
import java.sql.SQLException;

/**
 * Общий SELECT группы со всеми связями (курс, предмет, филиал, преподаватель)
 * и сборка объекта StudyGroup из строки результата. Используется несколькими репозиториями.
 */
final class GroupSql {

    static final String SELECT = """
            SELECT g.group_id, g.code AS group_code, g.status AS group_status, g.start_date, g.end_date, g.max_students,
                   c.course_id, c.title AS course_title, c.level, c.duration_weeks, c.price, c.is_active,
                   s.subject_id, s.code AS subject_code, s.name AS subject_name, s.test_part, s.max_score,
                   b.branch_id, b.name AS branch_name, b.address AS branch_address, ci.name AS branch_city,
                   t.employee_id AS teacher_id, t.full_name AS teacher_name,
                   (SELECT COUNT(*) FROM enrollments x
                     WHERE x.group_id = g.group_id AND x.status <> 'dropped') AS enrolled_count
            FROM study_groups g
            JOIN courses c  ON c.course_id = g.course_id
            JOIN subjects s ON s.subject_id = c.subject_id
            JOIN branches b ON b.branch_id = g.branch_id
            JOIN cities ci  ON ci.city_id = b.city_id
            LEFT JOIN employees t ON t.employee_id = g.teacher_id
            """;

    private GroupSql() {
    }

    static StudyGroup map(ResultSet rs) throws SQLException {
        StudyGroup g = new StudyGroup();
        g.setId(rs.getInt("group_id"));
        g.setCode(rs.getString("group_code"));
        g.setStatus(GroupStatus.fromCode(rs.getString("group_status")));
        g.setStartDate(rs.getObject("start_date", java.time.LocalDate.class));
        g.setEndDate(rs.getObject("end_date", java.time.LocalDate.class));
        g.setMaxStudents(rs.getInt("max_students"));
        g.setEnrolledCount(rs.getInt("enrolled_count"));
        g.setCourse(mapCourse(rs));
        g.setBranch(new Branch(rs.getInt("branch_id"), rs.getString("branch_name"),
                rs.getString("branch_address"), rs.getString("branch_city")));
        int teacherId = rs.getInt("teacher_id");
        if (!rs.wasNull()) {
            g.setTeacher(new Teacher(teacherId, rs.getString("teacher_name")));
        }
        return g;
    }

    /** Курс + предмет из колонок course_title, subject_* (тот же набор, что в CourseRepository). */
    static Course mapCourse(ResultSet rs) throws SQLException {
        Subject subject = new Subject(rs.getInt("subject_id"), rs.getString("subject_code"), rs.getString("subject_name"));
        subject.setMainTest("main".equals(rs.getString("test_part")));
        subject.setMaxScore(rs.getInt("max_score"));

        Course c = new Course();
        c.setId(rs.getInt("course_id"));
        c.setSubject(subject);
        c.setTitle(rs.getString("course_title"));
        c.setLevel(CourseLevel.fromCode(rs.getString("level")));
        c.setDurationWeeks(rs.getInt("duration_weeks"));
        c.setPrice(rs.getBigDecimal("price"));
        c.setActive(rs.getBoolean("is_active"));
        return c;
    }
}
