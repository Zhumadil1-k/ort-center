package com.example.demo.config;

import jakarta.annotation.PostConstruct;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ClassPathResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.init.ResourceDatabasePopulator;
import org.springframework.jdbc.datasource.init.ScriptUtils;
import org.springframework.stereotype.Component;

import javax.sql.DataSource;

/**
 * Автонастройка пустой базы: если таблицы students ещё нет, выполняет schema.sql и data.sql.
 * Нужна для облачного запуска (Render), где база создаётся пустой.
 * На уже заполненной базе ничего не делает — данные между перезапусками сохраняются.
 * Отключается свойством app.db.auto-init=false.
 */
@Component
public class DatabaseInitializer {

    private static final Logger log = LoggerFactory.getLogger(DatabaseInitializer.class);

    private final DataSource dataSource;
    private final JdbcTemplate jdbc;
    private final boolean enabled;

    public DatabaseInitializer(DataSource dataSource, JdbcTemplate jdbc,
                               @Value("${app.db.auto-init:true}") boolean enabled) {
        this.dataSource = dataSource;
        this.jdbc = jdbc;
        this.enabled = enabled;
    }

    @PostConstruct
    public void initIfEmpty() {
        if (!enabled) {
            return;
        }
        Boolean exists = jdbc.queryForObject("SELECT to_regclass('public.students') IS NOT NULL", Boolean.class);
        if (Boolean.TRUE.equals(exists)) {
            return;
        }
        log.info("База пустая: создаю схему (schema.sql) и загружаю данные (data.sql)...");
        ResourceDatabasePopulator populator = new ResourceDatabasePopulator(
                new ClassPathResource("schema.sql"), new ClassPathResource("data.sql"));
        populator.setSqlScriptEncoding("UTF-8");
        // функции PL/pgSQL содержат ';' внутри $$...$$ — файл отправляется целиком, драйвер делит его сам
        populator.setSeparator(ScriptUtils.EOF_STATEMENT_SEPARATOR);
        populator.execute(dataSource);
        log.info("Готово: {} абитуриентов загружено", jdbc.queryForObject("SELECT COUNT(*) FROM students", Long.class));
    }
}
