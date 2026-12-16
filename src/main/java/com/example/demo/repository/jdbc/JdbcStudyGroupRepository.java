package com.example.demo.repository.jdbc;

import com.example.demo.domain.StudyGroup;
import com.example.demo.repository.StudyGroupRepository;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public class JdbcStudyGroupRepository implements StudyGroupRepository {

    private final NamedParameterJdbcTemplate jdbc;

    public JdbcStudyGroupRepository(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @Override
    public Optional<StudyGroup> findById(int id) {
        return jdbc.query(GroupSql.SELECT + " WHERE g.group_id = :id",
                        new MapSqlParameterSource("id", id), (rs, n) -> GroupSql.map(rs))
                .stream().findFirst();
    }

    @Override
    public List<StudyGroup> findOpen() {
        return jdbc.query(GroupSql.SELECT + """
                 WHERE g.status IN ('planned', 'active') AND c.is_active
                 ORDER BY g.start_date, g.code
                """, (rs, n) -> GroupSql.map(rs));
    }
}
