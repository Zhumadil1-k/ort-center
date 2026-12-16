package com.example.demo.service;

import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Небольшая обёртка над NamedParameterJdbcTemplate.
 * Возвращает строки результата как Map с ключами в camelCase
 * (колонка total_paid -> поле totalPaid в JSON).
 */
@Component
public class Db {

    private final NamedParameterJdbcTemplate jdbc;

    public Db(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public NamedParameterJdbcTemplate jdbc() {
        return jdbc;
    }

    /** SELECT -> список строк. */
    public List<Map<String, Object>> list(String sql, MapSqlParameterSource params) {
        List<Map<String, Object>> rows = jdbc.queryForList(sql, params);
        List<Map<String, Object>> result = new ArrayList<>(rows.size());
        for (Map<String, Object> row : rows) {
            result.add(camel(row));
        }
        return result;
    }

    public List<Map<String, Object>> list(String sql) {
        return list(sql, new MapSqlParameterSource());
    }

    /** SELECT одной строки; null, если строк нет. */
    public Map<String, Object> one(String sql, MapSqlParameterSource params) {
        List<Map<String, Object>> rows = list(sql, params);
        return rows.isEmpty() ? null : rows.get(0);
    }

    public <T> T value(String sql, MapSqlParameterSource params, Class<T> type) {
        return jdbc.queryForObject(sql, params, type);
    }

    public int update(String sql, MapSqlParameterSource params) {
        return jdbc.update(sql, params);
    }

    public static MapSqlParameterSource params() {
        return new MapSqlParameterSource();
    }

    /**
     * snake_case -> camelCase для ключей строки.
     * java.sql.Date / Timestamp переводим в LocalDate / LocalDateTime,
     * чтобы в JSON была дата "2026-12-09", а не время в UTC со сдвигом часового пояса.
     */
    static Map<String, Object> camel(Map<String, Object> row) {
        Map<String, Object> m = new LinkedHashMap<>();
        row.forEach((k, v) -> {
            if (v instanceof java.sql.Date d) {
                v = d.toLocalDate();
            } else if (v instanceof java.sql.Timestamp t) {
                v = t.toLocalDateTime().withNano(0);
            }
            m.put(toCamel(k), v);
        });
        return m;
    }

    static String toCamel(String s) {
        StringBuilder sb = new StringBuilder();
        boolean up = false;
        for (char c : s.toCharArray()) {
            if (c == '_') {
                up = true;
            } else {
                sb.append(up ? Character.toUpperCase(c) : c);
                up = false;
            }
        }
        return sb.toString();
    }
}
